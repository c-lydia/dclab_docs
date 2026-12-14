# Omni Kinematic — source setup

By Lydia Chheng / `>_terminal_gremlin` / `c-lydia`.

Setup and operating steps accompany the [lesson note](../notes/Omnidirectional%20Kinematics,%20Matrix%20Transformation,%20and%20ROS%202%20Implementation.md).

### Preparation

#### Create a workspace and the package

```bash
mkdir -p ~/omni_robot_ws/src
cd ~/omni_robot_ws/src
ros2 pkg create --build-type ament_python omni_robot --dependencies rclpy geometry_msgs custom_messages
```

#### Prepare your custom messages

Copy the provided package into your workspace inside `src`, then build the workspace

```bash
cd ~/omni_robot_ws
colcon build
```


### Package Registration

Add this entry to the existing `console_scripts` list in `setup.py`:

```python
'inverse_kinematic_node = omni_robot.inverse_kinematic:main',
```

Keep `rclpy`, `geometry_msgs`, and `custom_messages` as dependencies in `package.xml`. Preserve the other nodes and package metadata.


### Build and Test

Now, in terminal, run

```bash
cd ~/omni_robot_ws
colcon build
source install/setup.bash
```

#### Test

1. Put the robot on chairs, so all wheels rotate in the air
2. Run the ROS 2 node

```bash
ros2 run omni_robot inverse_kinematic_node
ros2 run can_drive_c can_drive_c_node
```

3. Send `Twist` message

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5, y: 0.0, z: 0.0}}"
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.5, z: 0.0}}"
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 1.0}}"
```
