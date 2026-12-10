#!/usr/bin/env python3
"""ROS 2 teleoperation: /pad -> /cmd_vel with an X-button stop toggle."""

import math
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile
from geometry_msgs.msg import Twist
from custom_messages.msg import BetterGamePad

V_MAX = 0.7
W_MAX = 0.5
DEADZONE = 0.10
PAD_TIMEOUT = 0.50
CONTROL_PERIOD = 0.05
FORWARD_SIGN = 1.0
LEFT_SIGN = 1.0
YAW_SIGN = 1.0
ZERO = (0.0, 0.0, 0.0)

def normalize(raw):
    """Map byte endpoints to -1/+1 and the center (128) to exactly zero."""
    if not 0 <= raw <= 255:
        raise ValueError('Joystick value must be in [0, 255]')

    return (raw - 128) / (128.0 if raw < 128 else 127.0)

def map_sticks(left_x, left_y, right_x):
    """Return body-frame (vx, vy, wz), with bounded radial translation."""
    x, y, yaw = map(normalize, (left_x, left_y, right_x))
    radius = math.hypot(x, y)

    if radius <= DEADZONE:
        x = y = 0.0
    else:
        magnitude = (min(radius, 1.0) - DEADZONE)/(1.0 - DEADZONE)
        x, y = x * magnitude/radius, y * magnitude/radius

    if abs(yaw) <= DEADZONE:
        yaw = 0.0
    else:
        yaw = math.copysign((abs(yaw) - DEADZONE)/(1.0 - DEADZONE), yaw)

    return FORWARD_SIGN * y * V_MAX, LEFT_SIGN * x * V_MAX, YAW_SIGN * yaw * W_MAX

class Teleop(Node):
    def __init__(self):
        super().__init__('teleop_node')
        self.estop = True
        self.previous_x = True
        self.last_pad_time = None
        self.target = ZERO
        self.publisher = self.create_publisher(Twist, '/cmd_vel', QoSProfile(depth=1))
        # Subscription and timer share the default mutually exclusive group.
        self.subscription = self.create_subscription(BetterGamePad, '/pad', self.pad_callback, QoSProfile(depth=10))
        self.steady_clock = Clock(clock_type=ClockType.STEADY_TIME)
        self.timer = self.create_timer(CONTROL_PERIOD, self.timer_callback, clock=self.steady_clock)
        self.get_logger().info('Stopped: release then press X to enable. Each new X press toggles stop.')

    def stop(self):
        self.estop = True
        self.previous_x = True
        self.target = ZERO

    def check_timeout(self, now):
        if self.last_pad_time is None or now - self.last_pad_time >= PAD_TIMEOUT:
            self.stop()

    def pad_callback(self, msg):
        was_stopped = self.estop
        now = time.monotonic()
        self.check_timeout(now)
        self.last_pad_time = now

        if msg.button_x and not self.previous_x:
            self.estop = not self.estop
            self.target = ZERO

        self.previous_x = bool(msg.button_x)

        if not self.estop:
            try:
                self.target = map_sticks(
                    msg.left_analog_x, msg.left_analog_y, msg.right_analog_x)
            except ValueError:
                self.stop()

        if self.estop:
            self.publish_command(ZERO)
        if was_stopped != self.estop:
            self.get_logger().info('Stopped' if self.estop else 'Teleop enabled')

    def publish_command(self, command):
        msg = Twist()
        msg.linear.x, msg.linear.y, msg.angular.z = command
        self.publisher.publish(msg)

    def timer_callback(self):
        was_stopped = self.estop
        self.check_timeout(time.monotonic())
        self.publish_command(ZERO if self.estop else self.target)

        if not was_stopped and self.estop:
            self.get_logger().warning('Pad timeout: stopped; release then press X to enable')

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
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
