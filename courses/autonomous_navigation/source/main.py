#!/usr/bin/env python3
"""Ordinary ROS node extending the teleoperation lesson for an omni robot.

Course author: Lydia Chheng (>_terminal_gremlin / c-lydia).
Run in place of the preceding main node; retain the existing omni kinematics.
"""
from dataclasses import fields
import math
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile, qos_profile_sensor_data
from custom_messages.msg import BetterGamePad
from geometry_msgs.msg import PoseArray, Twist
from nav_msgs.msg import Odometry
from std_srvs.srv import Trigger

from .waypoint_control import (Controller, Feedback, Mode, Settings, Waypoint,
                               MAX_WAYPOINTS, ZERO, quaternion_yaw)


def decode_route(msg):
    """Validate the complete message before allowing any route replacement."""
    if msg.header.frame_id != 'odom':
        raise ValueError('Route frame must be odom')
    if len(msg.poses) > MAX_WAYPOINTS:
        raise ValueError('At most 100 waypoints are allowed')
    route = []
    for pose in msg.poses:
        if not math.isfinite(pose.position.z) or abs(pose.position.z) > 1e-6:
            raise ValueError('Waypoint z must be zero')
        q = pose.orientation
        route.append(Waypoint(pose.position.x, pose.position.y,
                              quaternion_yaw(q.x, q.y, q.z, q.w, planar=True)))
    return route


class Teleop(Node):
    def __init__(self):
        super().__init__('teleop_node')
        defaults = Settings()
        settings = Settings(**{f.name: self.declare_parameter(
            f.name, getattr(defaults, f.name)).value for f in fields(defaults)})
        self.control = Controller(settings)
        self.publisher = self.create_publisher(Twist, '/cmd_vel', QoSProfile(depth=1))
        self.pad_subscription = self.create_subscription(BetterGamePad, '/pad', self.pad_callback, 10)
        self.pose_subscription = self.create_subscription(Odometry, '/odom', self.odom_callback,
                                                          qos_profile_sensor_data)
        # Reliable, volatile: restarting the node does not replay a retained route.
        self.route_subscription = self.create_subscription(PoseArray, '/waypoints', self.route_callback,
                                                           QoSProfile(depth=1))
        self.reset_service = self.create_service(Trigger, '/prepare_odom_reset', self.prepare_reset)
        self.steady_clock = Clock(clock_type=ClockType.STEADY_TIME)
        self.timer = self.create_timer(settings.period, self.timer_callback, clock=self.steady_clock)
        self.last_status = None
        self.report()

    def report(self):
        c = self.control
        status = (c.mode.name, c.navigation.name, c.index, len(c.route), c.reason)
        if status != self.last_status:
            self.get_logger().info(
                f'{status[0]} / {status[1]} | target {c.index+1 if c.route else 0}/{len(c.route)} | {c.reason}')
            self.last_status = status

    def publish_command(self, values):
        msg = Twist()
        msg.linear.x, msg.linear.y, msg.angular.z = values
        self.publisher.publish(msg)

    def pad_callback(self, msg):
        c = self.control
        c.receive_pad((msg.left_analog_x, msg.left_analog_y,
                       msg.right_analog_x, msg.right_analog_y),
                      {key: getattr(msg, 'button_' + key) for key in ('x', 'a', 'lb', 'b', 'rt')},
                      time.monotonic())
        if c.mode in (Mode.IDLE, Mode.ESTOP) or c.zero_tick:
            self.publish_command(ZERO)
        self.report()

    def odom_callback(self, msg):
        try:
            if msg.header.frame_id != 'odom' or msg.child_frame_id != 'base_link':
                raise ValueError('Odometry frames must be odom / base_link')
            p, q, twist = msg.pose.pose.position, msg.pose.pose.orientation, msg.twist.twist
            stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            age = self.get_clock().now().nanoseconds * 1e-9 - stamp
            yaw = quaternion_yaw(q.x, q.y, q.z, q.w)
            if not all(math.isfinite(v) for v in (p.z, twist.linear.z, twist.angular.x, twist.angular.y)):
                raise ValueError('Odometry contains non-finite values')
            self.control.receive_pose(Feedback(p.x, p.y, yaw, twist.linear.x,
                                               twist.linear.y, twist.angular.z, stamp),
                                      time.monotonic(), age)
        except ValueError as error:
            self.control.invalidate_pose(str(error))
        if self.control.mode in (Mode.IDLE, Mode.ESTOP) or self.control.zero_tick:
            self.publish_command(ZERO)
        self.report()

    def route_callback(self, msg):
        try:
            _, result = self.control.load_route(decode_route(msg), time.monotonic())
        except ValueError as error:
            result = f'Route rejected: {error}; retained {len(self.control.route)} waypoints'
        self.get_logger().info(result)
        self.report()

    def prepare_reset(self, request, response):
        c = self.control
        if c.mode is not Mode.IDLE or not c.fresh_pose(time.monotonic()) or not c.stationary():
            response.success = False
            response.message = 'Requires IDLE and fresh stationary odometry'
        else:
            c.cancel_for_origin_reset()
            self.publish_command(ZERO)
            response.success = True
            response.message = 'Route cancelled. Reset estimator before loading another route.'
        self.report()
        return response

    def timer_callback(self):
        self.publish_command(self.control.tick(time.monotonic()))
        self.report()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = Teleop()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            if rclpy.ok():
                node.publish_command(ZERO)
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
