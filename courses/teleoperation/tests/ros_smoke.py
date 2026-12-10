"""Black-box DDS test of the installed console entry point; no motor nodes."""

import math
import os
import signal
import subprocess
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from custom_messages.msg import BetterGamePad


def main():
    rclpy.init()
    probe = Node('teleop_smoke_probe')
    samples = []
    pub = probe.create_publisher(BetterGamePad, '/teleop_test/pad', 10)
    sub = probe.create_subscription(
        Twist, '/teleop_test/cmd_vel',
        lambda msg: samples.append((msg.linear.x, msg.linear.y, msg.angular.z,
                                    msg.linear.z, msg.angular.x, msg.angular.y)), 10)
    # No /clock publisher: the timer and watchdog must still run.
    process = subprocess.Popen([
        'ros2', 'run', 'omni_robot', 'main_node', '--ros-args',
        '-r', '/pad:=/teleop_test/pad', '-r', '/cmd_vel:=/teleop_test/cmd_vel',
        '-p', 'use_sim_time:=true'], start_new_session=True)

    def pump(seconds, packet=None):
        deadline, next_send = time.monotonic() + seconds, 0.0
        while time.monotonic() < deadline:
            if packet is not None and time.monotonic() >= next_send:
                pub.publish(packet)
                next_send = time.monotonic() + 0.02
            rclpy.spin_once(probe, timeout_sec=0.01)
            if process.poll() is not None:
                raise AssertionError('Teleop process exited unexpectedly')

    def packet(x=128, y=128, yaw=128, button=False, a=False):
        return BetterGamePad(left_analog_x=x, left_analog_y=y,
                             right_analog_x=yaw, right_analog_y=128,
                             button_x=button, button_a=a)

    def expect(expected, label):
        assert samples, f'{label}: no Twist received'
        assert all(math.isclose(a, b, abs_tol=1e-9)
                   for a, b in zip(samples[-1], (*expected, 0, 0, 0))), (label, samples[-1])
        print('PASS:', label)

    def enable():
        pump(0.12, packet())
        pump(0.12, packet(button=True))
        pump(0.12, packet())

    try:
        deadline = time.monotonic() + 10.0
        while (pub.get_subscription_count() < 1 or not samples) and time.monotonic() < deadline:
            pump(0.05)
        assert pub.get_subscription_count() == 1
        expect((0, 0, 0), 'startup zero with paused ROS time')
        pump(0.12, packet(y=255))
        expect((0, 0, 0), 'deflected sticks cannot arm at startup')
        enable()
        for pad, expected, label in [
            (packet(y=255), (0.7, 0, 0), 'forward'),
            (packet(x=255), (0, 0.7, 0), 'left'),
            (packet(yaw=255), (0, 0, 0.5), 'counterclockwise yaw'),
            (packet(x=255, y=255), (0.7 / math.sqrt(2), 0.7 / math.sqrt(2), 0), 'bounded diagonal'),
            (packet(x=133, y=123, yaw=133), (0, 0, 0), 'deadzone'),
        ]:
            pump(0.15, pad)
            expect(expected, label)
        pump(0.12, packet(y=255))
        pump(0.12, packet(y=255, button=True, a=True))
        expect((0, 0, 0), 'X toggles stop during motion; A has no effect')
        pump(0.20, packet(y=255, button=True))
        expect((0, 0, 0), 'holding X stays stopped')
        pump(0.12, packet(y=255))
        expect((0, 0, 0), 'releasing X stays stopped')
        pump(0.12, packet(y=255, a=True))
        expect((0, 0, 0), 'A does not reset the stop')
        pump(0.12, packet(y=255, button=True))
        expect((0.7, 0, 0), 'next X press enables, including a deflected stick')
        pump(0.20, packet(y=255, button=True))
        expect((0.7, 0, 0), 'holding X stays enabled')
        pump(0.70)
        expect((0, 0, 0), 'input timeout works with paused ROS time')
        pump(0.12, packet(y=255))
        expect((0, 0, 0), 'reconnection stays stopped')
        enable()
        pump(0.12, packet(y=255))
        expect((0.7, 0, 0), 'X enables after timeout')
        pump(0.12, packet(button=True))
        samples.clear()
        pump(0.30)  # Fresh input, no callback publications: only the 20 Hz timer.
        assert 3 <= len(samples) <= 9, len(samples)
        assert all(sample == (0, 0, 0, 0, 0, 0) for sample in samples)
        print('PASS: periodic stopped output; approximately 20 Hz')
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=5)
        probe.destroy_subscription(sub)
        probe.destroy_node()
        rclpy.shutdown()
    assert process.returncode == 0, process.returncode
    print('PASS: clean Ctrl-C shutdown')


if __name__ == '__main__':
    main()
