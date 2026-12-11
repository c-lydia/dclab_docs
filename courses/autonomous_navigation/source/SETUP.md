# Waypoint lesson source

By Lydia Chheng — `>_terminal_gremlin` / `c-lydia`.

- [main.py](main.py): ordinary ROS node, extending teleoperation with manual/auto/latched-stop modes.
- [waypoint_control.py](waypoint_control.py): pose control, settling, route progress, and input guards; no ROS imports.
- [waypoint_tui.py](waypoint_tui.py): provided terminal utility for route entry.
- [build_diagrams.py](build_diagrams.py): original figures for the note.

Selected control ideas come from Lydia Chheng's [swerve main node, commit 76ff150](https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py). This implementation targets an omni robot and consumes its existing tracking-wheel/IMU estimator. It contains no wheel kinematics, route loader, or mechanism control.

## Package setup

Place `main.py`, `waypoint_control.py`, and `waypoint_tui.py` in the existing inner `omni_robot/` Python package, alongside `__init__.py`. The reference main replaces the previous lesson's main; run one command publisher. Keep the existing gamepad receiver, estimator, kinematics, and motor driver.

The existing `custom_messages` package supplies [BetterGamePad](../../teleoperation/source/BetterGamePad.msg). Add missing dependencies to `omni_robot/package.xml`, each once:

```xml
<depend>rclpy</depend>
<depend>geometry_msgs</depend>
<depend>nav_msgs</depend>
<depend>std_srvs</depend>
<depend>custom_messages</depend>
```

Add these entries to the existing `console_scripts` list in `setup.py`:

```python
'main_node = omni_robot.main:main',
'waypoint_tui = omni_robot.waypoint_tui:main',
```

With your installed ROS distribution sourced:

```bash
cd ~/omni_robot_ws
colcon build --symlink-install --packages-up-to omni_robot
source install/setup.bash
```

In separate sourced terminals:

```bash
ros2 run omni_robot main_node
ros2 run omni_robot waypoint_tui
```

The TUI works with standard terminal input; no curses or extra UI library is needed. It prompts for x/y in metres and heading in degrees in the current `odom` frame. A adds, L lists, R removes the last entry, C clears the local draft, S sends after a preview, D explicitly clears the robot route, and Q exits. Invalid entries leave the draft unchanged. Exit does not stop a running robot; the gamepad retains control.

The publisher waits up to three seconds for discovery and uses reliable, volatile delivery. “Sent” reports publication, not acceptance. Read the main node's accepted/rejected log; a rejected edit preserves the previous route. No acknowledgement service or persistent route file is implied.

## Interfaces and controls

| Interface | Contract |
| --- | --- |
| `/pad` | `BetterGamePad`; local edges, neutral entry guards, 0.50 s reception watchdog |
| `/odom` | `Odometry`; pose frame `odom`, twist frame `base_link`; advancing stamps and finite feedback |
| `/waypoints` | `PoseArray`; frame `odom`, at most 100 planar poses; an empty list explicitly clears |
| `/cmd_vel` | Body-frame `Twist`; one publisher, 20 Hz, periodic zero while blocked |
| `/prepare_odom_reset` | `std_srvs/Trigger`; cancels route and timing baseline while idle and stationary |

LB selects manual; B selects auto; pressing the currently selected mode button pauses in IDLE. X latches ESTOP. With sticks neutral and other buttons released, a new A press resets to IDLE. Another mode selection is required. RT advances one arrived waypoint; an early or held press is consumed. Route edits require IDLE and fresh stationary feedback. All buttons must first be released after startup or faults.

Before a known estimator-origin reset, pause and call:

```bash
ros2 service call /prepare_odom_reset std_srvs/srv/Trigger '{}'
```

Check `success: true`, reset the estimator, then enter coordinates for its new origin. This service cancels the follower's route; it does not reset the estimator itself. The existing estimator must coordinate resets with this operation. Arbitrary pose-origin changes cannot be inferred reliably from an ordinary Odometry message.

`Settings` fields are startup ROS parameters; gains, speed limits, braking estimates, tolerances, and timeouts must be finite and positive. They are not dynamically updated. For example:

```bash
ros2 run omni_robot main_node --ros-args -p vmax:=0.15 -p wmax:=0.2
```

Manual speed defaults retain the previous lesson's 0.7 m/s and 0.5 rad/s; automatic limits start at 0.3 m/s and 0.4 rad/s. These are examples, not calibrated stopping guarantees. A combined translation/yaw request still passes through the existing drive limits. Software zero requests do not bypass downstream rate limiters or replace a drive watchdog.

The estimator and follower must share the same ROS clock. Header age is checked at reception; monotonic elapsed time continues the watchdog even if ROS time pauses. Non-advancing timestamps, invalid frames, or stale data fault auto and require a new guarded B press. Receipt checks cannot detect an estimator that republishes old measurements with new timestamps; estimator-side sensor freshness remains necessary.

## Checks

Pure logic and terminal interaction, from the documentation repository root:

```bash
python3 -m unittest discover -s courses/autonomous_navigation/tests -p test_control.py -v
```

With ROS, colcon, and interface build dependencies available:

```bash
source /opt/ros/lyrical/setup.bash  # or the distribution installed on this machine
bash courses/autonomous_navigation/tests/run_ros_smoke.sh
```

The script builds an isolated temporary package and message fixture under `/tmp`, uses localhost domain 175, remaps the test interfaces, and starts no motor drivers. It tests real message validation and the installed main/TUI over DDS. The production robot continues to use its complete existing message package. Hardware stopping, encoder calibration, IMU conventions, and real waypoint accuracy need bench verification.
