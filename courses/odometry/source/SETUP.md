# Odometry — source setup

By Lydia Chheng / `>_terminal_gremlin` / `c-lydia`.

Setup and operating steps accompany the [lesson note](../notes/Odometry%2C%20IMU%2C%20and%20TF%20Tree.md).

### Preparation

1. **Source the workspace** used in the kinematics and teleoperation lessons. Confirm that the shared message package resolves:

   ```bash
   ros2 pkg prefix custom_messages
   ros2 interface show custom_messages/msg/EncoderFeedback
   ```

2. **Prepare `omni_robot`.** If it already exists, keep it and add the missing dependencies. For a new workspace, first add the lab's real `custom_messages` package or source a compatible underlay, then create the Python package:

   ```bash
   mkdir -p ~/omni_robot_ws/src
   cd ~/omni_robot_ws/src
   ros2 pkg create --build-type ament_python omni_robot \
     --dependencies rclpy geometry_msgs nav_msgs sensor_msgs tf2_ros custom_messages
   ```

   An existing `package.xml` needs these dependencies, each declared once:

   ```xml
   <depend>rclpy</depend>
   <depend>geometry_msgs</depend>
   <depend>nav_msgs</depend>
   <depend>sensor_msgs</depend>
   <depend>tf2_ros</depend>
   <depend>custom_messages</depend>
   ```

3. **Create your node** as `odometry_node.py` in `~/omni_robot_ws/src/omni_robot/omni_robot/`. Keep the existing `__init__.py` and other nodes. Implement the sequence below; the separate source file is a reference.
4. **Register the executable** by adding this line to the existing `console_scripts` list in `setup.py`:

   ```python
   'odometry_node = omni_robot.odometry_node:main',
   ```

   The Python module belongs in the inner `omni_robot/` directory. The entry exposes `ros2 run omni_robot odometry_node`.


### HFI-A9 Package and Serial Input

Use the lab's `hfi_a9` package from `projects/dclab/swerve_robot_sim/swerve_robot/src/hfi_a9`. Its [driver source](https://github.com/c-lydia/swerve_robot/blob/f5d05c8da94f78b5b7ca3426be9ccd9d59c65783/src/hfi_a9/hfi_a9/hfi_a9_node.py) supplies the IMU input used throughout this lesson.

1. **Make the package available.** Source the workspace that already contains `hfi_a9`, or copy that package into `~/omni_robot_ws/src/`. The rest of the swerve robot packages are not needed for this input.
2. **Check dependencies.** The driver imports `sensor_msgs` and PySerial (`import serial`). The checked package metadata omits these runtime dependencies. Add them to `hfi_a9/package.xml` if they are missing:

   ```xml
   <exec_depend>sensor_msgs</exec_depend>
   <exec_depend>python3-serial</exec_depend>
   ```

   When building the copied package:

   ```bash
   cd ~/omni_robot_ws
   rosdep install --from-paths src/hfi_a9 --ignore-src -r -y
   colcon build --symlink-install --packages-select hfi_a9
   source install/setup.bash
   ros2 pkg executables hfi_a9
   ```

3. **Check the serial device.** `setup_serial_port()` opens `/dev/imu` at 921600 baud. Confirm that the lab's device alias points to the connected IMU and that your account has read/write access. This checked source hardcodes the port and baud rate; it does not expose them as ROS parameters.
4. **Inspect the input after starting `hfi_a9_node`.** In another sourced terminal:

   ```bash
   ros2 topic type /imu/data_raw
   ros2 topic echo /imu/data_raw --once
   ros2 topic hz /imu/data_raw
   ```

   Expect `sensor_msgs/msg/Imu`, `header.frame_id: base_link`, and a nonzero orientation quaternion. Despite the topic's `data_raw` name, this driver fills `orientation`. Its 0.01 s polling timer is not proof of a 100 Hz sensor measurement rate; measure the actual stream.
5. **Check yaw direction and startup.** With the sensor initialized and chassis stationary, start odometry to capture the initial heading. A counterclockwise chassis turn should increase corrected yaw. The HFI-A9 source already adjusts its angle signs before building the quaternion, so the odometry callback must not add another sign inversion. Only yaw is retained for this planar robot; output roll and pitch are zero.


### Build and Run

1. **Build and source the package:**

   ```bash
   cd ~/omni_robot_ws
   colcon build --symlink-install --packages-up-to omni_robot
   source install/setup.bash
   ros2 pkg executables omni_robot
   ```

2. **Start the legacy CAN driver** after bringing up the existing `can0` interface with the robot's configured bitrate:

   ```bash
   ros2 run can_drive_c can_drive_c_node
   ```

   Start the HFI-A9 driver in a separate sourced terminal:

   ```bash
   ros2 run hfi_a9 hfi_a9_node
   ```

   The checked driver opens `/dev/imu` at 921600 baud. Use the configured device path from the lab setup. Verify wheel feedback and `/imu/data_raw` before starting odometry.
3. **Start odometry** with `/encoder_feedback` from the old CAN driver and `/imu/data_raw` from HFI-A9:

   ```bash
   ros2 run omni_robot odometry_node
   ```

   The first valid quaternion sets the yaw offset. Keep the robot stationary while the sensor initializes. The subscription reads `message.orientation` from the `Imu` message; it does not subscribe to the CAN driver's `/imu/quaternion` topic.

4. **Check the frame convention.** The HFI-A9 output is already labeled `base_link`, which this node expects. Confirm that its orientation describes the chassis axes. A physical `imu_link` may still appear in the robot URDF, but publishing a static transform does not automatically transform data that a driver has labeled `base_link`.


### Basic Run Checks

Run these in separate terminals:

```bash
ros2 topic echo /odom --once
ros2 topic hz /odom
ros2 run tf2_ros tf2_echo odom base_link
ros2 run tf2_tools view_frames
```

- **Frames:** `/odom` should use parent `odom` and child `base_link`; its pose should agree with TF for the same timestamp.
- **Rate:** output is nominally 50 Hz while all required measurements are fresh. Actual executor scheduling may vary.
- **RViz:** use `odom` as the Fixed Frame and add TF and Odometry displays. `map` is introduced by global localization, so it need not exist yet.
- **Restart:** the node initializes its pose to zero. Coordinate an estimator restart with consumers that retain old odometry; a reset begins a new local estimate.
- **Software checks:** after sourcing ROS, run `bash courses/odometry/tests/run_ros_smoke.sh` from the documentation repository root. It builds a temporary message fixture and node under `/tmp`, uses localhost domain 174 and remapped test topics, and starts no motor driver.
