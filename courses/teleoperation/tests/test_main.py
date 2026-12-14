"""Exercise main.py callbacks with controlled time; run via run_ros_smoke.sh."""

import math
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import rclpy
from omni_robot.main import PAD_TIMEOUT, V_MAX, W_MAX, ZERO, Teleop, map_sticks, normalize


class MappingTests(unittest.TestCase):
    def test_byte_endpoints_and_center(self):
        self.assertEqual([normalize(n) for n in (0, 128, 255)], [-1, 0, 1])

    def test_invalid_values(self):
        for raw in (-1, 256, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                normalize(raw)

    def test_center_and_small_offsets(self):
        for raw in (123, 128, 133):
            self.assertEqual(map_sticks(raw, raw, raw), ZERO)

    def test_body_axes(self):
        for sticks, expected in [
            ((128, 0, 128), (-V_MAX, 0, 0)),
            ((128, 255, 128), (V_MAX, 0, 0)),
            ((0, 128, 128), (0, -V_MAX, 0)),
            ((255, 128, 128), (0, V_MAX, 0)),
            ((128, 128, 0), (0, 0, -W_MAX)),
            ((128, 128, 255), (0, 0, W_MAX)),
        ]:
            with self.subTest(sticks=sticks):
                self.assertEqual(map_sticks(*sticks), expected)

    def test_every_translation_byte_pair_is_bounded(self):
        for x in range(256):
            for y in range(256):
                vx, vy, _ = map_sticks(x, y, 128)
                self.assertLessEqual(math.hypot(vx, vy), V_MAX + 1e-12)

    def test_all_yaw_bytes_are_bounded_and_monotonic(self):
        values = [map_sticks(128, 128, n)[2] for n in range(256)]
        self.assertTrue(all(-W_MAX <= n <= W_MAX for n in values))
        self.assertEqual(values, sorted(values))

    def test_diagonal_preserves_direction(self):
        vx, vy, _ = map_sticks(255, 255, 128)
        self.assertAlmostEqual(vx, V_MAX / math.sqrt(2))
        self.assertAlmostEqual(vx, vy)

    def test_deadzone_rescales_remaining_range(self):
        # Byte 64 is exactly -0.5, so the filtered magnitude is 4/9.
        self.assertAlmostEqual(map_sticks(128, 64, 128)[0], -V_MAX * 4 / 9)


class StopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def setUp(self):
        self.node = Teleop()
        self.node.publish_command = Mock()

    def tearDown(self):
        self.node.destroy_node()

    def send(self, now=0.0, x=128, y=128, yaw=128, button=False):
        msg = SimpleNamespace(left_analog_x=x, left_analog_y=y,
                              right_analog_x=yaw, button_x=button)
        with patch('omni_robot.main.time.monotonic', return_value=now):
            self.node.pad_callback(msg)

    def command(self, now):
        with patch('omni_robot.main.time.monotonic', return_value=now):
            self.node.timer_callback()
        return self.node.publish_command.call_args.args[0]

    def enable(self):
        self.send(now=0.0)
        self.send(now=0.1, button=True)
        self.send(now=0.2)
        self.assertFalse(self.node.estop)

    def test_startup_and_deflected_first_packet_stay_zero(self):
        self.assertEqual(self.command(0.0), ZERO)
        self.send(y=255)
        self.assertEqual(self.command(0.0), ZERO)

    def test_held_x_at_startup_does_not_enable(self):
        self.send(button=True)
        self.send(now=0.1, button=True)
        self.assertTrue(self.node.estop)

    def test_press_enables_and_accepts_deflected_sticks(self):
        self.send()
        self.send(now=0.1, y=255, button=True)
        self.assertEqual(self.command(0.1), (V_MAX, 0, 0))

    def test_each_press_toggles_once(self):
        self.enable()
        self.send(now=0.3, y=255, button=True)
        self.assertTrue(self.node.estop)
        self.assertEqual(self.node.target, ZERO)
        self.node.publish_command.assert_called_with(ZERO)
        self.send(now=0.4, y=255, button=True)
        self.assertTrue(self.node.estop)
        self.send(now=0.5, y=255)
        self.assertTrue(self.node.estop)
        self.send(now=0.6, y=255, button=True)
        self.assertEqual(self.command(0.6), (V_MAX, 0, 0))
        self.send(now=0.7, y=255, button=True)
        self.assertFalse(self.node.estop)

    def test_held_x_does_not_oscillate_on_enable(self):
        self.send()
        for tick in range(1, 101):
            self.send(now=tick * 0.02, button=True, y=255)
            self.assertEqual(self.command(tick * 0.02), (V_MAX, 0, 0))

    def test_held_x_does_not_oscillate_on_stop(self):
        self.enable()
        for tick in range(15, 115):
            self.send(now=tick * 0.02, button=True, y=255)
            self.assertEqual(self.command(tick * 0.02), ZERO)

    def test_timeout_boundary_and_no_automatic_reconnect(self):
        self.enable()
        self.send(now=0.25, y=255)
        self.assertNotEqual(self.command(0.25 + PAD_TIMEOUT - 1e-6), ZERO)
        self.assertEqual(self.command(0.25 + PAD_TIMEOUT), ZERO)
        self.send(now=0.8, y=255)
        self.assertEqual(self.command(0.8), ZERO)
        self.send(now=0.9, y=255, button=True)
        self.assertEqual(self.command(0.9), (V_MAX, 0, 0))

    def test_reconnect_cannot_hide_timeout_between_timer_calls(self):
        self.enable()
        self.send(now=0.3, y=255)
        self.send(now=1.0, y=255, button=True)
        self.assertEqual(self.command(1.0), ZERO)

    def test_timeout_while_x_held_requires_release_and_new_press(self):
        self.send()
        self.send(now=0.1, button=True, y=255)
        self.assertEqual(self.command(1.0), ZERO)
        self.send(now=1.1, button=True, y=255)
        self.assertTrue(self.node.estop)
        self.send(now=1.2, y=255)
        self.send(now=1.3, button=True, y=255)
        self.assertFalse(self.node.estop)

    def test_bad_input_stops_active_motion(self):
        self.enable()
        self.send(now=0.3, y=255)
        self.send(now=0.4, x=256)
        self.assertTrue(self.node.estop)
        self.assertEqual(self.command(0.4), ZERO)


if __name__ == '__main__':
    unittest.main()
