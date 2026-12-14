# State-machine implementation setup

By Lydia Chheng / `>_terminal_gremlin` / `c-lydia`.

### Preparation

Use the ROS 2 workspace and `omni_robot` package from the [teleoperation lesson](../../teleoperation/notes/Teleoperation.md). Extend the `main.py` you wrote for that lesson in `~/omni_robot_ws/src/omni_robot/omni_robot/main.py`. Keep a copy of your working version for comparison. The separate [teleoperation reference](../../teleoperation/source/main.py) is available when checking mapping and callback behavior.

This is an implementation exercise. Extend that file inside `Teleop(Node)`. Retain `normalize()`, `map_sticks()`, `publish_command()`, the message types, topic names, speed limits, deadzones, and `main()` entry point.

Confirm the expected interface:

```bash
ros2 interface show custom_messages/msg/BetterGamePad
```

The relevant fields are `left_analog_x`, `left_analog_y`, `right_analog_x`, `button_x`, and `button_a`. The [course message definition](../../teleoperation/source/BetterGamePad.msg) documents the complete interface.

### Build and Test

Keep the existing console entry in `setup.py`:

```python
'main_node = omni_robot.main:main',
```

With the ROS distribution and dependencies sourced:

```bash
cd ~/omni_robot_ws
colcon build --packages-select omni_robot --symlink-install
source install/setup.bash
```

First validate command logic with the CAN and motor-driver nodes stopped. Run these commands in separate terminals with the workspace sourced:

```bash
# Terminal 1: existing gamepad receiver
ros2 run dc_controller_legacy gamepad_default_legacy

# Terminal 2: modified manual control node
ros2 run omni_robot main_node

# Terminal 3: inspect output
ros2 topic echo /cmd_vel
```

Use `ros2 topic info /cmd_vel --verbose` to confirm that only the modified manual control node publishes this topic. Observe transition logs as well as velocity messages: zero velocity alone cannot distinguish `IDLE` from `ESTOP`.
