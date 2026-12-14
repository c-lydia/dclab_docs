# Teleoperation — source setup

By Lydia Chheng / `>_terminal_gremlin` / `c-lydia`.

Setup and operating steps accompany the [lesson note](../notes/Teleoperation.md).

### Preparation

Use the `~/omni_robot_ws` workspace and `omni_robot` package from the [kinematics lesson](../../omni_kinematic/notes/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.md). The commands below use ROS 2 Jazzy and Bash; substitute your installed distribution if needed.

1. Copy the provided `dc_controller_legacy` and `custom_messages` packages into `~/omni_robot_ws/src` if they are not already there.
2. Check that `custom_messages/msg/BetterGamePad.msg` is included in the interface package's existing `rosidl_generate_interfaces` list:

```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  # Keep the other message entries already present.
  "msg/BetterGamePad.msg"
)
```

3. Create `main.py` inside `~/omni_robot_ws/src/omni_robot/omni_robot/`.


### Package Configuration

In `omni_robot/setup.py`, add the executable to the existing `console_scripts` list:

```python
entry_points={
    'console_scripts': [
        # Keep the other executables already present.
        'main_node = omni_robot.main:main',
    ],
},
```

In `omni_robot/package.xml`, include these dependencies once:

```xml
<depend>rclpy</depend>
<depend>geometry_msgs</depend>
<depend>custom_messages</depend>
```


### Build

```bash
source /opt/ros/jazzy/setup.bash
cd ~/omni_robot_ws
colcon build --symlink-install --packages-up-to omni_robot dc_controller_legacy
source install/setup.bash
```

Check that the gamepad message was generated:

```bash
ros2 interface show custom_messages/msg/BetterGamePad
```


### Run

Connect the phone and computer to the same network, and enter the receiver's IP address in the controller app. Open separate terminals and source the workspace in each. Run one command per terminal:

```bash
# Terminal 1
ros2 run dc_controller_legacy gamepad_default_legacy

# Terminal 2
ros2 run omni_robot main_node

# Terminal 3
ros2 topic echo /cmd_vel
```
