"""Installed console entry point over local DDS; synthetic sensors, no motors."""
import math
import os
import signal
import subprocess
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from custom_messages.msg import EncoderFeedback
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage


def main():
    rclpy.init()
    probe = Node('odometry_test_probe')
    odoms, transforms = [], []
    encoder = probe.create_publisher(EncoderFeedback, '/odometry_test/encoder', 10)
    imu = probe.create_publisher(Imu, '/odometry_test/imu', qos_profile_sensor_data)
    probe.create_subscription(Odometry, '/odometry_test/odom', odoms.append, 10)
    probe.create_subscription(TFMessage, '/odometry_test/tf',
                              lambda m: transforms.extend(m.transforms), 10)
    process = subprocess.Popen([
        'ros2', 'run', 'omni_robot', 'odometry_node', '--ros-args',
        '-r', '/encoder_feedback:=/odometry_test/encoder',
        '-r', '/imu/data_raw:=/odometry_test/imu', '-r', '/odom:=/odometry_test/odom',
        '-r', '/tf:=/odometry_test/tf'], start_new_session=True)

    sensor_yaw = [1.2]  # Nonzero absolute heading must become local yaw zero.

    def pump(seconds, missing=None, wz=0.0, bad_imu=None, speeds=(1., 1., 1., 1.)):
        end, send = time.monotonic()+seconds, 0.0
        previous_send = time.monotonic()
        while time.monotonic() < end:
            if process.poll() is not None:
                raise AssertionError('Odometry exited unexpectedly')
            if time.monotonic() >= send:
                current_send = time.monotonic()
                sensor_yaw[0] = sensor_yaw[0] + wz * (current_send - previous_send)
                previous_send = current_send
                for index in range(4):
                    if index != missing:
                        encoder.publish(EncoderFeedback(can_id=101+index,
                                                        speed=float(speeds[index]), position=0.0))
                if missing != 'imu':
                    msg = Imu()
                    msg.header.stamp = probe.get_clock().now().to_msg()
                    msg.header.frame_id = 'base_link'
                    msg.orientation.z = math.sin(sensor_yaw[0] / 2.0)
                    msg.orientation.w = math.cos(sensor_yaw[0] / 2.0)
                    if bad_imu == 'frame':
                        msg.header.frame_id = 'wrong_frame'
                    elif bad_imu == 'unavailable':
                        msg.orientation_covariance[0] = -1.0
                    elif bad_imu == 'zero':
                        msg.orientation.z = 0.0
                        msg.orientation.w = 0.0
                    elif bad_imu == 'nan':
                        msg.orientation.z = math.nan
                    imu.publish(msg)
                send = time.monotonic()+0.01
            rclpy.spin_once(probe, timeout_sec=0.005)

    try:
        end = time.monotonic()+10
        while encoder.get_subscription_count() < 1 and time.monotonic() < end:
            rclpy.spin_once(probe, timeout_sec=0.05)
        assert encoder.get_subscription_count() == 1
        pump(0.3, missing=3)
        assert not odoms, 'Incomplete wheel set published odometry'
        print('PASS: incomplete startup withheld')
        pump(0.4)
        assert len(odoms) >= 5 and transforms
        msg = odoms[-1]
        assert msg.header.frame_id == 'odom' and msg.child_frame_id == 'base_link'
        assert math.isclose(msg.twist.twist.linear.x, math.sqrt(2)*0.0635, rel_tol=1e-6)
        assert msg.pose.pose.position.x > 0.01
        assert abs(msg.pose.pose.position.y) < 1e-8
        assert abs(msg.pose.pose.orientation.z) < 1e-8
        print('PASS: nonzero HFI-A9 startup heading becomes local yaw zero')
        matched = [t for t in transforms if t.header.stamp == msg.header.stamp]
        # Drain in-flight TF before comparing the same update, not merely latest arrivals.
        deadline = time.monotonic()+1
        while not matched and time.monotonic() < deadline:
            rclpy.spin_once(probe, timeout_sec=0.01)
            matched = [t for t in transforms if t.header.stamp == msg.header.stamp]
        assert matched
        t = matched[-1]
        assert t.header.frame_id == msg.header.frame_id and t.child_frame_id == msg.child_frame_id
        assert t.transform.translation.x == msg.pose.pose.position.x
        assert t.transform.rotation == msg.pose.pose.orientation
        print('PASS: numerical forward speed, pose, quaternion and matched odom/TF timestamp')
        for missing in (0, 1, 2, 3, 'imu'):
            pump(0.3, missing=missing)
            count, tf_count, pose = len(odoms), len(transforms), odoms[-1].pose.pose.position.x
            pump(0.15, missing=missing)
            assert len(odoms) == count and len(transforms) == tf_count
            pump(0.15)
            assert len(odoms) > count
            assert math.isclose(odoms[count].pose.pose.position.x, pose, abs_tol=1e-10)
        print('PASS: all five sensor dropouts stop output; recovery never integrates outage')
        for bad in ('frame', 'unavailable', 'zero', 'nan'):
            pump(0.25, bad_imu=bad)
            count = len(odoms)
            pump(0.12, bad_imu=bad)
            assert len(odoms) == count, bad
            pump(0.15)
            assert len(odoms) > count, bad
        print('PASS: bad IMU frame, unavailable orientation, zero quaternion and NaN are rejected')
        before = odoms[-1].pose.pose.orientation.z
        pump(0.4, wz=0.5, speeds=(0., 0., 0., 0.))
        msg = odoms[-1]
        assert msg.twist.twist.angular.z > 0.1
        assert msg.pose.pose.orientation.z > before + 0.05
        assert math.isclose(msg.pose.pose.orientation.z**2+msg.pose.pose.orientation.w**2, 1)
        print('PASS: HFI-A9 quaternion changes drive yaw independently of stationary wheels')
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=5)
        probe.destroy_node()
        rclpy.shutdown()
    assert process.returncode == 0, process.returncode
    print('PASS: clean shutdown')


if __name__ == '__main__':
    main()
