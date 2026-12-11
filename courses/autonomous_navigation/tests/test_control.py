"""Deterministic control and console tests. No ROS or motors needed."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from source.waypoint_control import (Controller, Feedback, Mode, Navigation, Settings,
                                     Waypoint, ZERO, command, map_sticks, quaternion_yaw, wrap)
from source.waypoint_tui import parse_waypoint, run_menu


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.c = Controller()
        self.now = 1.0
        self.pose()
        self.pad()

    def pose(self, x=0.0, y=0.0, yaw=0.0, vx=0.0, stamp=None):
        return self.c.receive_pose(Feedback(x, y, yaw, vx, 0, 0,
                                           self.now if stamp is None else stamp), self.now)

    def pad(self, axes=(128, 128, 128, 128), **buttons):
        self.c.receive_pad(axes, buttons, self.now)

    def step(self, dt=.05, **pose):
        self.now += dt
        self.pose(**pose)
        self.pad()
        return self.c.tick(self.now)

    def start(self, route=None):
        self.assertTrue(self.c.load_route(route or [Waypoint(1, 0, 0)], self.now)[0])
        self.c.tick(self.now)
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.AUTO)
        self.assertEqual(self.c.tick(self.now), ZERO)

    def test_route_load_does_not_move(self):
        self.c.load_route([Waypoint(1, 0, 0)], self.now)
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.assertEqual(self.c.tick(self.now), ZERO)

    def test_direction_and_auto(self):
        self.start()
        self.assertGreater(self.step()[0], 0)
        self.c.pose = Feedback(0, 0, math.pi/2, 0, 0, 0, self.now)
        self.c.route = [Waypoint(1, 0, math.pi/2)]
        vx, vy, wz = self.c.tick(self.now)
        self.assertAlmostEqual(vx, 0)
        self.assertAlmostEqual(vy, -.3)
        self.assertEqual(wz, 0)

    def test_stop_wins_over_every_button(self):
        self.start()
        self.pad(x=True, a=True, lb=True, b=True, rt=True)
        self.assertEqual(self.c.mode, Mode.ESTOP)
        self.assertEqual(self.c.tick(self.now), ZERO)
        self.pad(a=True, b=True)
        self.assertEqual(self.c.mode, Mode.ESTOP)
        self.pad()
        self.pad(a=True)
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.c.tick(self.now)
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.AUTO)

    def test_non_neutral_enable_is_consumed(self):
        self.c.load_route([Waypoint(1, 0, 0)], self.now)
        self.c.tick(self.now)
        self.pad(axes=(128, 255, 128, 128), b=True)
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.pad()
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.AUTO)

    def test_auto_pad_timeout_and_late_packet(self):
        self.start()
        self.now += .51
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.ESTOP)
        self.assertEqual(self.c.tick(self.now), ZERO)

    def test_no_initial_pad_stays_idle(self):
        c = Controller()
        self.assertEqual(c.tick(100), ZERO)
        self.assertEqual(c.mode, Mode.IDLE)

    def test_invalid_pad_stops(self):
        self.start()
        self.pad(axes=(math.nan, 128, 128, 128))
        self.assertEqual(self.c.mode, Mode.ESTOP)

    def test_odom_timeout_latches_and_keeps_target(self):
        self.start()
        self.now += .21
        self.pad()
        self.assertEqual(self.c.tick(self.now), ZERO)
        self.assertEqual(self.c.navigation, Navigation.FAULT)
        self.assertEqual(len(self.c.route), 1)
        self.step()
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.pad(b=True)
        self.assertEqual(self.c.mode, Mode.AUTO)

    def test_odom_gap_cannot_be_hidden_by_returning_sample(self):
        self.start()
        self.now += .21
        self.pose()
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.assertEqual(self.c.navigation, Navigation.FAULT)

    def test_nonadvancing_or_invalid_pose_faults(self):
        for stamp in (1.0, .5, math.nan):
            with self.subTest(stamp=stamp):
                self.setUp()
                self.start()
                self.now += .05
                self.assertFalse(self.pose(stamp=stamp))
                self.assertEqual(self.c.mode, Mode.IDLE)
                self.assertEqual(self.c.tick(self.now), ZERO)

    def test_header_age_checked(self):
        pose = Feedback(0, 0, 0, 0, 0, 0, 2)
        for age in (-.01, .2, math.inf):
            self.assertFalse(self.c.receive_pose(pose, 2, age))

    def test_route_replacement_is_guarded(self):
        self.start()
        self.assertFalse(self.c.load_route([Waypoint(2, 0, 0)], self.now)[0])
        self.assertEqual(self.c.route[0].x, 1)
        self.assertFalse(self.c.load_route([], self.now)[0])

    def test_clear_and_oversized_route(self):
        self.c.load_route([Waypoint(1, 0, 0)], self.now)
        self.assertFalse(self.c.load_route([Waypoint(2, 0, 0)]*101, self.now)[0])
        self.assertEqual(self.c.route[0].x, 1)
        self.assertTrue(self.c.load_route([], self.now)[0])
        self.assertEqual(self.c.route, [])

    def test_moving_pose_blocks_load(self):
        self.now += .01
        self.pose(vx=.1)
        self.assertFalse(self.c.load_route([Waypoint(1, 0, 0)], self.now)[0])

    def arrive(self):
        for _ in range(8):
            self.step()
        self.assertEqual(self.c.navigation, Navigation.ARRIVED)

    def test_settle_then_confirm_exactly_one(self):
        self.start([Waypoint(0, 0, 0), Waypoint(0, 0, 0)])
        self.arrive()
        self.pad(rt=True)
        self.assertEqual(self.c.tick(self.now), ZERO)
        self.assertEqual(self.c.index, 1)
        for _ in range(9):
            self.now += .05
            self.pose()
            self.pad(rt=True)
            self.c.tick(self.now)
        self.assertEqual(self.c.index, 1)
        self.pad()
        self.pad(rt=True)
        self.c.tick(self.now)
        self.assertEqual(self.c.route, [])
        self.assertEqual(self.c.mode, Mode.IDLE)

    def test_early_confirmation_is_not_deferred(self):
        self.start([Waypoint(0, 0, 0)])
        self.pad(rt=True)
        for _ in range(9):
            self.now += .05
            self.pose()
            self.pad(rt=True)
            self.c.tick(self.now)
        self.assertEqual(self.c.navigation, Navigation.ARRIVED)
        self.assertEqual(len(self.c.route), 1)

    def test_frozen_sample_never_settles(self):
        self.start([Waypoint(0, 0, 0)])
        for _ in range(10):
            self.c.tick(self.now)
        self.assertNotEqual(self.c.navigation, Navigation.ARRIVED)
        self.now += .3
        self.pad()
        self.c.tick(self.now)
        self.assertEqual(self.c.navigation, Navigation.FAULT)

    def test_measured_motion_and_excursion_reset_settling(self):
        self.start([Waypoint(0, 0, 0)])
        for _ in range(5):
            self.step()
        self.step(vx=.1)
        self.assertIsNone(self.c.settle_start)
        for _ in range(5):
            self.step()
        self.assertNotEqual(self.c.navigation, Navigation.ARRIVED)
        self.step(x=.1)
        self.assertIsNone(self.c.settle_start)
        self.arrive()
        self.step(x=.1)
        self.assertEqual(self.c.navigation, Navigation.NAVIGATING)

    def test_pause_manual_and_resume_rechecks_goal(self):
        self.start([Waypoint(0, 0, 0)])
        self.arrive()
        self.pad(lb=True)
        self.assertEqual(self.c.tick(self.now), ZERO)
        self.assertEqual(self.c.mode, Mode.TELEOP)
        self.step(x=.5)
        self.pad(b=True)
        self.assertEqual(self.c.tick(self.now), ZERO)
        self.assertEqual(self.c.index, 0)
        self.assertLess(self.step(x=.5)[0], 0)

    def test_origin_reset_cancels_coordinates(self):
        self.start()
        self.c.cancel_for_origin_reset()
        self.assertEqual(self.c.route, [])
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.assertIsNone(self.c.pose)

    def test_mode_and_confirmation_cannot_share_tick(self):
        self.start([Waypoint(0, 0, 0)])
        self.arrive()
        self.pad(b=True)
        self.pad()
        self.pad(b=True, rt=True)
        self.assertEqual(self.c.mode, Mode.IDLE)
        self.assertEqual(len(self.c.route), 1)


class MathAndTuiTests(unittest.TestCase):
    def test_wrap(self):
        self.assertAlmostEqual(wrap(math.radians(-179-179)), math.radians(2))

    def test_limits_and_delay(self):
        s = Settings()
        pose = Feedback(0, 0, 1.2, 0, 0, 0, 1)
        for goal in (Waypoint(10, 10, -2), Waypoint(.02, .02, 1.3)):
            vx, vy, wz = command(goal, pose, s)
            self.assertLessEqual(math.hypot(vx, vy), s.vmax + 1e-12)
            self.assertLessEqual(abs(wz), s.wmax)
            delayed = command(goal, pose, s, .15)
            self.assertLessEqual(math.hypot(*delayed[:2]), math.hypot(vx, vy)+1e-12)

    def test_mapping_matches_previous_axes(self):
        s = Settings()
        self.assertEqual(map_sticks(128, 128, 128, s), ZERO)
        self.assertEqual(map_sticks(128, 255, 128, s), (.7, 0, 0))
        self.assertAlmostEqual(math.hypot(*map_sticks(255, 255, 128, s)[:2]), .7)

    def test_invalid_settings(self):
        for value in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                Settings(vmax=value)

    def test_quaternion(self):
        self.assertAlmostEqual(quaternion_yaw(0, 0, 2**-.5, 2**-.5, planar=True), math.pi/2)
        for q in ((0, 0, 0, 0), (0, 0, math.nan, 1), (.1, 0, 0, math.sqrt(.99))):
            with self.assertRaises(ValueError):
                quaternion_yaw(*q, planar=True)

    def test_entry_validation(self):
        self.assertEqual(parse_waypoint('1', '.5', '450'), Waypoint(1, .5, math.pi/2))
        for value in ('nan', 'inf', 'abc'):
            with self.assertRaises(ValueError):
                parse_waypoint(value, '0', '0')

    def menu(self, inputs):
        sent, lines = [], []
        iterator = iter(inputs)
        run_menu(lambda route: sent.append(route), lambda _: next(iterator), lines.append)
        return sent, lines

    def test_draft_clear_does_not_publish(self):
        sent, _ = self.menu(['a', '1', '0', '90', 'c', 's', 'q'])
        self.assertEqual(sent, [])

    def test_send_snapshot_and_explicit_remote_clear(self):
        sent, _ = self.menu(['a', '1', '.5', '90', 's', 'y', 'r', 'd', 'CLEAR', 'q'])
        self.assertEqual(sent, [(Waypoint(1, .5, math.pi/2),), ()])

    def test_invalid_entry_preserves_draft(self):
        sent, lines = self.menu(['a', '1', '0', '0', 'a', 'nan', '0', '0', 's', 'y', 'q'])
        self.assertEqual(len(sent[0]), 1)
        self.assertTrue(any('Invalid entry' in line for line in lines))


if __name__ == '__main__':
    unittest.main()
