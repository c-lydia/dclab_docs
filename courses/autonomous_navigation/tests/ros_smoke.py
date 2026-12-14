"""DDS integration of main + provided TUI; isolated topics, no drive nodes."""
import math
import signal
import subprocess
import time

import rclpy
from rclpy.node import Node
from custom_messages.msg import BetterGamePad
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry


def main():
    rclpy.init()
    probe = Node('waypoint_probe')
    samples = []
    pad_pub = probe.create_publisher(BetterGamePad, '/waypoint_test/pad', 10)
    odom_pub = probe.create_publisher(Odometry, '/waypoint_test/odom', 10)
    sub = probe.create_subscription(Twist, '/waypoint_test/cmd_vel',
        lambda msg: samples.append((msg.linear.x, msg.linear.y, msg.angular.z)), 10)
    process = subprocess.Popen(['ros2', 'run', 'omni_robot', 'main_node', '--ros-args',
        '-r', '/pad:=/waypoint_test/pad', '-r', '/odom:=/waypoint_test/odom',
        '-r', '/waypoints:=/waypoint_test/waypoints', '-r', '/cmd_vel:=/waypoint_test/cmd_vel',
        '-r', '/prepare_odom_reset:=/waypoint_test/prepare_odom_reset'], start_new_session=True)
    pose_x = 0.0
    def packet(**buttons):
        return BetterGamePad(left_analog_x=128, left_analog_y=128,
                             right_analog_x=128, right_analog_y=128, **buttons)
    def pump(seconds, pad=None, odom=True):
        end, next_send = time.monotonic()+seconds, 0
        while time.monotonic() < end:
            if time.monotonic() >= next_send:
                if pad is not None: pad_pub.publish(pad)
                if odom:
                    msg = Odometry()
                    msg.header.frame_id, msg.child_frame_id = 'odom', 'base_link'
                    msg.header.stamp = probe.get_clock().now().to_msg()
                    msg.pose.pose.position.x = pose_x
                    msg.pose.pose.orientation.w = 1.0
                    odom_pub.publish(msg)
                next_send = time.monotonic()+.025
            rclpy.spin_once(probe, timeout_sec=.005)
            assert process.poll() is None, 'Main node exited'
    def zero(label):
        assert samples and all(abs(v) < 1e-9 for v in samples[-1]), (label, samples[-1:])
        print('PASS:', label)
    try:
        end = time.monotonic()+10
        while (pad_pub.get_subscription_count() == 0 or not samples) and time.monotonic() < end:
            pump(.05, packet())
        assert samples and pad_pub.get_subscription_count() == 1
        pump(.15, packet())
        zero('startup')
        # Exercise the actual terminal utility through its installed console entry.
        tui = subprocess.Popen(['ros2', 'run', 'omni_robot', 'waypoint_tui', '--ros-args',
                                '-r', '/waypoints:=/waypoint_test/waypoints'],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True)
        tui.stdin.write('a\n1\n0\n0\ns\ny\nq\n')
        tui.stdin.flush()
        deadline = time.monotonic()+8
        while tui.poll() is None and time.monotonic() < deadline:
            pump(.05, packet())
        if tui.poll() is None:
            tui.terminate()
            raise AssertionError('TUI did not exit')
        output = tui.communicate(timeout=2)[0]
        assert tui.returncode == 0 and 'Sent 1 waypoints' in output, output
        pump(.1, packet())
        zero('TUI loaded route without motion')
        pump(.12, packet(button_b=True))
        pump(.15, packet())
        assert samples[-1][0] > 0, samples[-1]
        print('PASS: gamepad starts the TUI route')
        pose_x = 1.0
        pump(.5, packet())
        zero('arrived and waiting')
        pump(.12, packet(button_rt=True))
        pump(.12, packet())
        pose_x = 0.0
        pump(.12, packet(button_b=True))
        zero('final confirmation cleared route')
        pump(.12, packet())
        pump(.12, packet(button_lb=True))
        manual = packet()
        manual.left_analog_y = 255
        pump(.12, manual)
        assert samples[-1][0] > 0
        pump(.12, packet(button_x=True))
        zero('X immediately stops manual control')
        pump(.12, packet())
        pump(.12, packet(button_a=True))
        pump(.12, packet())
        pump(.12, packet(button_lb=True))
        pump(.12, manual)
        pump(.65, pad=None)
        zero('gamepad watchdog')
    finally:
        process.send_signal(signal.SIGINT)
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        probe.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
