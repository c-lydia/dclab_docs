#!/usr/bin/env python3
"""
ROS 2 Omnidirectional Kinematic Publisher Node

DCLab course reference extracted from the lesson credited to Lydia Chheng
(>_terminal_gremlin / c-lydia). Transcription defects corrected on extraction.
Syntax and numerical logic checked; this extracted version is not hardware-tested.

Converts 3-DoF chassis velocity commands (/cmd_vel) into individual motor speed setpoints published as custom MotorCommand messages (/publish_motor) for the C++ can_drive_c driver node.
"""

import math
import rclpy
import time
from rclpy.node import Node
from geometry_msgs.msg import Twist
from custom_messages.msg import MotorCommand

A_MAX = 15.0
CMD_TIMEOUT_SEC = 0.5
CONTROL_PERIOD_SEC = 0.05

class InverseKinematic(Node):
	def __init__(self):
		super().__init__('inverse_kinematic')
		self.cmd_vel_subscriber = self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
		self.kinematic_publisher = self.create_publisher(MotorCommand, '/publish_motor', 10)
		self.l = (66.2 * 0.01)/2.0
		self.r = (127.0 * 0.001)/2.0

		self.desired_vx = 0.0
		self.desired_vy = 0.0
		self.desired_wz = 0.0

		self.prev_cmd_time = self.get_clock().now()
		self.prev_time = time.perf_counter()
		self.prev_motor_speed = [0.0] * 4

		self.control_timer = self.create_timer(CONTROL_PERIOD_SEC, self.control_loop)

		self.get_logger().info('Kinematic Publisher Node successfully initialized.')

	def cmd_vel_callback(self, msg: Twist):
		self.desired_vx = msg.linear.x
		self.desired_vy = msg.linear.y
		self.desired_wz = msg.angular.z

		self.prev_cmd_time = self.get_clock().now()

	def control_loop(self):
		current_cmd_time = self.get_clock().now()
		elapsed_time = (current_cmd_time - self.prev_cmd_time).nanoseconds/1e9

		if elapsed_time > CMD_TIMEOUT_SEC:
			vx, vy, wz = 0.0, 0.0, 0.0
		else:
			vx, vy, wz = self.desired_vx, self.desired_vy, self.desired_wz

		desired_speeds = self.inverse_kinematic(vx, vy, wz)
		current_time = time.perf_counter()
		dt = current_time - self.prev_time
		self.prev_time = current_time

		if dt <= 0.0:
			dt = CONTROL_PERIOD_SEC

		for i in range(4):
			limited_speed = self.rate_limit(desired_speeds[i], A_MAX, self.prev_motor_speed[i], dt)

			motor_msg = MotorCommand()
			motor_msg.speedmode = True
			motor_msg.can_id = i + 1
			motor_msg.goal = limited_speed

			self.kinematic_publisher.publish(motor_msg)

			self.prev_motor_speed[i] = limited_speed

	def inverse_kinematic(self, vx, vy, wz):
		k_trans = math.sqrt(2)/(2.0 * self.r)
		k_rot = self.l/self.r

		return [
			(k_trans * (vx - vy)) - (k_rot * wz),
			(k_trans * (vx + vy)) - (k_rot * wz),
			(k_trans * (vx - vy)) + (k_rot * wz),
			(k_trans * (vx + vy)) + (k_rot * wz)
		]

	def rate_limit(self, v, a_max, v_prev, dt):
		dv_max = a_max * dt
		dv = v - v_prev

		if abs(dv) > dv_max:
			if dv > 0:
				dv = dv_max
			else:
				dv = -dv_max

		return v_prev + dv

def main():
	rclpy.init()
	inverse_kinematic = InverseKinematic()

	try:
		rclpy.spin(inverse_kinematic)
	except KeyboardInterrupt:
		pass
	finally:
		inverse_kinematic.destroy_node()
		rclpy.shutdown()

if __name__ == '__main__':
	main()
