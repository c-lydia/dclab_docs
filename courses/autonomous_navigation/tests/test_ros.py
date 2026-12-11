"""Real ROS message / adapter checks in the isolated test workspace."""
import math
import unittest
from unittest.mock import patch

import rclpy
from geometry_msgs.msg import Pose, PoseArray
from nav_msgs.msg import Odometry
from omni_robot.main import Teleop, decode_route
from omni_robot.waypoint_control import Feedback, Mode, Navigation, Waypoint
from omni_robot.waypoint_tui import route_message


class MessageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def setUp(self):
        self.node = Teleop()

    def tearDown(self):
        self.node.destroy_node()

    def message(self):
        return route_message([Waypoint(1, .5, math.pi/2)], self.node.get_clock().now().to_msg())

    def test_tui_message_round_trip(self):
        msg = self.message()
        self.assertEqual(msg.header.frame_id, 'odom')
        self.assertAlmostEqual(decode_route(msg)[0].yaw, math.pi/2)

    def test_route_rejects_nonplanar_and_bad_frame(self):
        for kind in ('frame', 'z', 'norm', 'nan', 'tilt', 'size'):
            msg = self.message()
            if kind == 'frame': msg.header.frame_id = 'map'
            if kind == 'z': msg.poses[0].position.z = 1.0
            if kind == 'norm': msg.poses[0].orientation.w = 2.0
            if kind == 'nan': msg.poses[0].position.x = math.nan
            if kind == 'tilt': msg.poses[0].orientation.x = .1
            if kind == 'size': msg.poses = [msg.poses[0]]*101
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                decode_route(msg)

    def test_bad_later_pose_preserves_old_route(self):
        c = self.node.control
        c.receive_pose(Feedback(0, 0, 0, 0, 0, 0, 1), 1)
        c.load_route([Waypoint(3, 0, 0)], 1)
        msg = self.message()
        invalid = Pose()
        invalid.orientation.w = 0.0
        msg.poses.append(invalid)  # Explicit zero quaternion; defaults vary by ROS version.
        with patch('omni_robot.main.time.monotonic', return_value=1):
            self.node.route_callback(msg)
        self.assertEqual(c.route, [Waypoint(3, 0, 0)])

    def test_odom_frames_and_stamps(self):
        msg = Odometry()
        msg.header.frame_id, msg.child_frame_id = 'odom', 'base_link'
        msg.header.stamp = self.node.get_clock().now().to_msg()
        msg.pose.pose.orientation.w = 1.0
        self.node.odom_callback(msg)
        self.assertIsNotNone(self.node.control.pose)
        self.node.control.route = [Waypoint(1, 0, 0)]
        self.node.control.mode = Mode.AUTO
        self.node.odom_callback(msg)  # Repeated header cannot refresh freshness.
        self.assertEqual(self.node.control.navigation, Navigation.FAULT)
        self.assertEqual(self.node.control.mode, Mode.IDLE)
        msg.header.stamp = self.node.get_clock().now().to_msg()
        msg.child_frame_id = 'wrong_frame'
        self.node.odom_callback(msg)
        self.assertIsNone(self.node.control.pose)


if __name__ == '__main__':
    unittest.main()
