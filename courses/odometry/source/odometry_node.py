#!/usr/bin/env python3
"""Odometry for the course's four-wheel omni robot.

New teaching implementation using the lesson's forward-kinematics matrix.
DCLab supplies the legacy can_drive_c EncoderFeedback interface. Feedback timeout and
odom/TF publication patterns are informed by the lab's swerve_robot_sim code.
"""
import math
import time
from threading import Lock

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from custom_messages.msg import EncoderFeedback
from geometry_msgs.msg import TransformStamped
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from tf2_ros import TransformBroadcaster

# Example settings: verify the order, units and signs on the omni robot.
WHEEL_RADIUS = 0.0635
WHEEL_IDS = [101, 102, 103, 104]
WHEEL_SCALES = [1.0, 1.0, 1.0, 1.0]
FEEDBACK_TIMEOUT = 0.20
UPDATE_PERIOD = 0.02
ODOM_FRAME = 'odom'
BASE_FRAME = 'base_link'
PUBLISH_TF = True


class OdometryNode(Node):
    def __init__(self):
        super().__init__('odometry_node')
        self.state_lock = Lock()
        self.wheel_speeds = [0.0, 0.0, 0.0, 0.0]
        self.wheel_times = [None, None, None, None]
        self.imu_yaw = 0.0
        self.yaw_offset = None
        self.previous_imu_yaw = None
        self.imu_time = None
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.previous_time = self.get_clock().now()
        self.feedback_was_fresh = False

        self.odom_publisher = self.create_publisher(Odometry, '/odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.encoder_subscription = self.create_subscription(
            EncoderFeedback, '/encoder_feedback', self.encoder_callback,
            qos_profile_sensor_data)
        self.imu_subscription = self.create_subscription(
            Imu, '/imu/data_raw', self.imu_callback, qos_profile_sensor_data)
        self.timer = self.create_timer(UPDATE_PERIOD, self.update_odometry)

    def encoder_callback(self, message):
        for index in range(4):
            if message.can_id != WHEEL_IDS[index]:
                continue

            speed = message.speed * WHEEL_SCALES[index]
            with self.state_lock:
                if not math.isfinite(speed):
                    self.wheel_times[index] = None
                    return
                self.wheel_speeds[index] = speed
                self.wheel_times[index] = time.monotonic()
            return

    def imu_callback(self, message):
        # HFI-A9 publishes orientation in sensor_msgs/Imu on /imu/data_raw.
        with self.state_lock:
            if message.header.frame_id != BASE_FRAME:
                self.imu_time = None
                return
            if message.orientation_covariance[0] == -1.0:
                self.imu_time = None
                return
            quaternion = message.orientation
            components = [quaternion.x, quaternion.y, quaternion.z, quaternion.w]
            for component in components:
                if not math.isfinite(component):
                    self.imu_time = None
                    return

            quaternion_norm = math.sqrt(
                quaternion.x * quaternion.x + quaternion.y * quaternion.y
                + quaternion.z * quaternion.z + quaternion.w * quaternion.w)
            if quaternion_norm < 0.000001:
                self.imu_time = None
                return

            quaternion_x = quaternion.x / quaternion_norm
            quaternion_y = quaternion.y / quaternion_norm
            quaternion_z = quaternion.z / quaternion_norm
            quaternion_w = quaternion.w / quaternion_norm
            sine_term = 2.0 * (
                quaternion_w * quaternion_z + quaternion_x * quaternion_y)
            cosine_term = 1.0 - 2.0 * (
                quaternion_y * quaternion_y + quaternion_z * quaternion_z)
            measured_yaw = math.atan2(sine_term, cosine_term)

            if self.yaw_offset is None:
                self.yaw_offset = measured_yaw
                self.imu_yaw = 0.0
            else:
                # Unwrap each step: +179 to -179 degrees is a +2 degree turn.
                # Assumes less than pi radians between valid IMU samples.
                yaw_difference = measured_yaw - self.previous_imu_yaw
                yaw_change = math.atan2(math.sin(yaw_difference), math.cos(yaw_difference))
                self.imu_yaw = self.imu_yaw + yaw_change
            self.previous_imu_yaw = measured_yaw
            self.imu_time = time.monotonic()

    def feedback_is_fresh(self, now):
        for sample_time in self.wheel_times:
            if sample_time is None:
                return False
            if now - sample_time > FEEDBACK_TIMEOUT:
                return False

        if self.imu_time is None:
            return False
        if now - self.imu_time > FEEDBACK_TIMEOUT:
            return False
        return True

    def calculate_body_velocity(self):
        first_speed = self.wheel_speeds[0]
        second_speed = self.wheel_speeds[1]
        third_speed = self.wheel_speeds[2]
        fourth_speed = self.wheel_speeds[3]
        translation_factor = WHEEL_RADIUS / (2.0 * math.sqrt(2.0))

        forward_velocity = translation_factor * (
            first_speed + second_speed + third_speed + fourth_speed)
        lateral_velocity = translation_factor * (
            -first_speed + second_speed - third_speed + fourth_speed)
        return forward_velocity, lateral_velocity

    def integrate_pose(self, forward_velocity, lateral_velocity, current_yaw, dt):
        # Both headings are continuous (unwrapped) relative to startup.
        yaw_change = current_yaw - self.yaw
        midpoint_heading = self.yaw + 0.5 * yaw_change
        odom_velocity_x = (
            forward_velocity * math.cos(midpoint_heading)
            - lateral_velocity * math.sin(midpoint_heading))
        odom_velocity_y = (
            forward_velocity * math.sin(midpoint_heading)
            + lateral_velocity * math.cos(midpoint_heading))

        self.x = self.x + odom_velocity_x * dt
        self.y = self.y + odom_velocity_y * dt
        self.yaw = current_yaw
        yaw_rate = 0.0
        if dt > 0.0:
            yaw_rate = yaw_change / dt
        return yaw_rate

    def update_odometry(self):
        current_time = self.get_clock().now()
        elapsed_time = current_time - self.previous_time
        dt = elapsed_time.nanoseconds / 1000000000.0
        self.previous_time = current_time

        with self.state_lock:
            if not self.feedback_is_fresh(time.monotonic()):
                self.feedback_was_fresh = False
                return
            if dt <= 0.0 or dt > FEEDBACK_TIMEOUT:
                self.feedback_was_fresh = False
                return
            if not self.feedback_was_fresh:
                dt = 0.0
                self.yaw = self.imu_yaw

            body_velocity = self.calculate_body_velocity()
            forward_velocity = body_velocity[0]
            lateral_velocity = body_velocity[1]
            yaw_rate = self.integrate_pose(
                forward_velocity, lateral_velocity, self.imu_yaw, dt)
            self.feedback_was_fresh = True

        self.publish_odometry(
            current_time.to_msg(), forward_velocity, lateral_velocity, yaw_rate)

    def publish_odometry(self, stamp, forward_velocity, lateral_velocity, yaw_rate):
        message = Odometry()
        message.header.stamp = stamp
        message.header.frame_id = ODOM_FRAME
        message.child_frame_id = BASE_FRAME
        message.pose.pose.position.x = self.x
        message.pose.pose.position.y = self.y
        message.pose.pose.orientation.z = math.sin(self.yaw / 2.0)
        message.pose.pose.orientation.w = math.cos(self.yaw / 2.0)
        message.twist.twist.linear.x = forward_velocity
        message.twist.twist.linear.y = lateral_velocity
        message.twist.twist.angular.z = yaw_rate

        # Illustrative variances only; these are not calibrated or propagated.
        pose_variances = [0.05, 0.05, 1000000.0, 1000000.0, 1000000.0, 0.1]
        twist_variances = [0.02, 0.02, 1000000.0, 1000000.0, 1000000.0, 0.03]
        for index in range(6):
            diagonal_index = index * 7
            message.pose.covariance[diagonal_index] = pose_variances[index]
            message.twist.covariance[diagonal_index] = twist_variances[index]
        self.odom_publisher.publish(message)

        if PUBLISH_TF:
            transform = TransformStamped()
            transform.header = message.header
            transform.child_frame_id = BASE_FRAME
            transform.transform.translation.x = self.x
            transform.transform.translation.y = self.y
            transform.transform.rotation = message.pose.pose.orientation
            self.tf_broadcaster.sendTransform(transform)


def main(args=None):
    rclpy.init(args=args)
    node = OdometryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
