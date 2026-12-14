"""Check the teaching node's calculations and feedback policy without motors."""
import math
import time
import unittest
from threading import Lock
from types import MethodType, SimpleNamespace

from rclpy.time import Time
from custom_messages.msg import EncoderFeedback
from sensor_msgs.msg import Imu
from omni_robot.odometry_node import OdometryNode, WHEEL_RADIUS, WHEEL_IDS, BASE_FRAME


class OdometryTests(unittest.TestCase):
    def make_state(self):
        state = SimpleNamespace()
        state.wheel_speeds = [0.0, 0.0, 0.0, 0.0]
        state.wheel_times = [None, None, None, None]
        state.imu_time = None
        state.imu_yaw = 0.0
        state.yaw_offset = None
        state.previous_imu_yaw = None
        state.x = 0.0
        state.y = 0.0
        state.yaw = 0.0
        state.state_lock = Lock()
        state.feedback_was_fresh = False
        return state

    def test_forward_and_lateral_kinematics(self):
        state = self.make_state()
        state.wheel_speeds = [1.0, 1.0, 1.0, 1.0]
        velocity = OdometryNode.calculate_body_velocity(state)
        self.assertAlmostEqual(velocity[0], math.sqrt(2.0) * WHEEL_RADIUS)
        self.assertAlmostEqual(velocity[1], 0.0)
        state.wheel_speeds = [-1.0, 1.0, -1.0, 1.0]
        velocity = OdometryNode.calculate_body_velocity(state)
        self.assertAlmostEqual(velocity[0], 0.0)
        self.assertAlmostEqual(velocity[1], math.sqrt(2.0) * WHEEL_RADIUS)

    def test_straight_distance(self):
        state = self.make_state()
        OdometryNode.integrate_pose(state, 0.4, 0.0, 0.0, 2.0)
        self.assertAlmostEqual(state.x, 0.8)
        self.assertAlmostEqual(state.y, 0.0)

    def test_forward_at_ninety_degrees(self):
        state = self.make_state()
        state.yaw = math.pi / 2.0
        OdometryNode.integrate_pose(state, 1.0, 0.0, math.pi / 2.0, 1.0)
        self.assertAlmostEqual(state.x, 0.0)
        self.assertAlmostEqual(state.y, 1.0)

    def test_arc_matches_analytic_solution(self):
        state = self.make_state()
        for step in range(100):
            OdometryNode.integrate_pose(state, 0.5, 0.0, (step + 1) * 0.01, 0.01)
        self.assertAlmostEqual(state.x, 0.5 * math.sin(1.0), places=5)
        self.assertAlmostEqual(state.y, 0.5 * (1.0 - math.cos(1.0)), places=5)
        self.assertAlmostEqual(state.yaw, 1.0)

    def test_yaw_wrap(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                state = self.make_state()
                # Walk from startup through the boundary in either direction.
                for yaw in (0.0, direction * 2.0, direction * (math.pi - 0.01)):
                    OdometryNode.imu_callback(state, self.orientation_message(yaw))
                state.yaw = state.imu_yaw
                OdometryNode.imu_callback(
                    state, self.orientation_message(direction * (-math.pi + 0.01)))
                rate = OdometryNode.integrate_pose(state, 1.0, 0.0, state.imu_yaw, 0.02)
                self.assertAlmostEqual(rate, direction * 1.0)
                self.assertAlmostEqual(state.yaw, direction * (math.pi + 0.01))
                self.assertAlmostEqual(state.x, -0.02)
                self.assertAlmostEqual(state.y, 0.0)

    def test_continuous_yaw_over_multiple_turns_and_reversal(self):
        state = self.make_state()
        start_yaw = 1.2
        OdometryNode.imu_callback(state, self.orientation_message(start_yaw))
        previous_yaw = 0.0
        for step in list(range(1, 41)) + list(range(39, -41, -1)):
            expected_yaw = step * math.pi / 8.0
            OdometryNode.imu_callback(
                state, self.orientation_message(start_yaw + expected_yaw))
            self.assertAlmostEqual(state.imu_yaw, expected_yaw)
            rate = OdometryNode.integrate_pose(state, 0.0, 0.0, state.imu_yaw, 0.02)
            self.assertAlmostEqual(state.yaw, expected_yaw)
            self.assertAlmostEqual(rate, (expected_yaw - previous_yaw) / 0.02)
            previous_yaw = expected_yaw

    def test_invalid_sample_preserves_unwrap_reference(self):
        state = self.make_state()
        OdometryNode.imu_callback(state, self.orientation_message(math.radians(179)))
        invalid = self.orientation_message(0.0)
        invalid.orientation_covariance[0] = -1.0
        OdometryNode.imu_callback(state, invalid)
        self.assertIsNone(state.imu_time)
        OdometryNode.imu_callback(state, self.orientation_message(math.radians(-179)))
        self.assertAlmostEqual(state.imu_yaw, math.radians(2))

    def test_every_required_sensor(self):
        for missing in range(5):
            state = self.make_state()
            state.wheel_times = [1.0, 1.0, 1.0, 1.0]
            state.imu_time = 1.0
            if missing < 4:
                state.wheel_times[missing] = None
            else:
                state.imu_time = None
            self.assertFalse(OdometryNode.feedback_is_fresh(state, 1.01))

    def test_stale_feedback(self):
        state = self.make_state()
        state.wheel_times = [1.0, 1.0, 1.0, 1.0]
        state.imu_time = 1.0
        self.assertTrue(OdometryNode.feedback_is_fresh(state, 1.1))
        self.assertFalse(OdometryNode.feedback_is_fresh(state, 1.3))

    def test_encoder_identity_and_invalid_data(self):
        state = self.make_state()
        message = EncoderFeedback()
        message.can_id = WHEEL_IDS[2]
        message.speed = 2.0
        OdometryNode.encoder_callback(state, message)
        self.assertEqual(state.wheel_speeds, [0.0, 0.0, 2.0, 0.0])
        message.speed = math.nan
        OdometryNode.encoder_callback(state, message)
        self.assertIsNone(state.wheel_times[2])

    def orientation_message(self, yaw, scale=1.0):
        message = Imu()
        message.header.frame_id = BASE_FRAME
        message.orientation.z = scale * math.sin(yaw / 2.0)
        message.orientation.w = scale * math.cos(yaw / 2.0)
        return message

    def test_initial_yaw_offset_and_normalization(self):
        state = self.make_state()
        message = self.orientation_message(1.2, 2.0)
        OdometryNode.imu_callback(state, message)
        self.assertAlmostEqual(state.yaw_offset, 1.2)
        self.assertAlmostEqual(state.imu_yaw, 0.0)
        message = self.orientation_message(1.4, -3.0)
        OdometryNode.imu_callback(state, message)
        self.assertAlmostEqual(state.yaw_offset, 1.2)
        self.assertAlmostEqual(state.imu_yaw, 0.2)

    def test_quaternion_wraparound(self):
        state = self.make_state()
        OdometryNode.imu_callback(state, self.orientation_message(math.radians(179)))
        OdometryNode.imu_callback(state, self.orientation_message(math.radians(-179)))
        self.assertAlmostEqual(state.imu_yaw, math.radians(2))

    def test_unavailable_zero_and_nonfinite_orientation(self):
        state = self.make_state()
        message = self.orientation_message(1.0)
        message.orientation_covariance[0] = -1.0
        OdometryNode.imu_callback(state, message)
        self.assertIsNone(state.imu_time)
        self.assertIsNone(state.yaw_offset)
        message = self.orientation_message(0.0, 0.0)
        OdometryNode.imu_callback(state, message)
        self.assertIsNone(state.imu_time)
        message.orientation.x = math.nan
        OdometryNode.imu_callback(state, message)
        self.assertIsNone(state.imu_time)

    def test_recovery_does_not_integrate_outage(self):
        state = self.make_state()
        clock_time = [Time(seconds=1)]
        state.get_clock = lambda: SimpleNamespace(now=lambda: clock_time[0])
        state.previous_time = Time(nanoseconds=980000000)
        published = []
        state.publish_odometry = lambda *args: published.append((state.x, state.y))
        state.feedback_is_fresh = MethodType(OdometryNode.feedback_is_fresh, state)
        state.calculate_body_velocity = MethodType(OdometryNode.calculate_body_velocity, state)
        state.integrate_pose = MethodType(OdometryNode.integrate_pose, state)
        state.wheel_speeds = [1.0, 1.0, 1.0, 1.0]
        now = time.monotonic()
        state.wheel_times = [now, now, now, now]
        state.imu_time = now
        OdometryNode.update_odometry(state)
        clock_time[0] = Time(nanoseconds=1020000000)
        OdometryNode.update_odometry(state)
        position = state.x
        self.assertGreater(position, 0.0)
        state.imu_time = None
        clock_time[0] = Time(seconds=2)
        OdometryNode.update_odometry(state)
        state.imu_time = now
        clock_time[0] = Time(nanoseconds=2020000000)
        OdometryNode.update_odometry(state)
        self.assertEqual(state.x, position)
        clock_time[0] = Time(nanoseconds=2040000000)
        OdometryNode.update_odometry(state)
        self.assertGreater(state.x, position)


if __name__ == '__main__':
    unittest.main()
