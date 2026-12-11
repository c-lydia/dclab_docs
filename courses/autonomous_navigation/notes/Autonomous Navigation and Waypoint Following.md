By: `>_terminal_gremlin` (`c-lydia^_^`)
	Chheng Lydia

*Waypoint following for the omni robot.*

## Autonomous Navigation and Waypoint Following

### Position Feedback and Motion Commands

Manual control converts joystick input into a body-velocity command. A waypoint follower calculates that command from the difference between the robot's estimated pose and a target pose.

The same omni robot now gets its motion request from a target pose. Odometry-wheel encoders measure translation, and the IMU supplies heading to the existing pose estimator. The follower receives their combined estimate on `/odom` and publishes body velocity on `/cmd_vel`. The existing inverse-kinematics and motor-control nodes remain unchanged.

![Waypoint input, gamepad control, and tracking-wheel/IMU feedback meet in one main node.](../figures/interfaces.svg)

*Figure 1. The main node chooses a body-velocity command. The existing omni kinematics turns that command into wheel motion.*

The follower visits an ordered list of poses in a clear test area. It does not detect obstacles, plan a route around them, or correct localization drift. Each segment must have enough clear space for translation, rotation, and stopping.

### Waypoint Representation

A waypoint specifies position and heading in the odometry frame:

$$q_i^o=\begin{bmatrix}x_i^o & y_i^o & \psi_i^o\end{bmatrix}^{T}$$

The route is an ordered sequence $\mathcal{W}=[q_0^o,q_1^o,\ldots,q_{N-1}^o]$. Only one waypoint is active at a time. Its index advances after arrival has been checked and the operator confirms continuation.

Coordinates are absolute within the current `odom` frame. A waypoint `(1.0, 0.5, 90°)` means x = 1.0 m, y = 0.5 m, and heading = 90° relative to that frame. It does not mean move one metre forward from wherever the robot happens to be when the route starts.

Resetting the odometry origin changes the meaning of the stored coordinates. A route belongs to one origin, so resetting the estimator also means cancelling that route. New coordinates describe the new origin.

### Omni-Robot Motion

An omnidirectional robot can translate toward a target while controlling heading independently. It does not have to point toward the waypoint before moving. The waypoint's heading is the desired final orientation, which can differ from the direction of travel.

Here, position and heading converge together. The robot approaches each target directly; it does not track a separately planned curve between targets.

## Waypoint Input and Gamepad Control

### Terminal Waypoint Interface

A short route is easier to understand when its coordinates are visible. The provided [terminal interface](../source/waypoint_tui.py) holds an editable list, while the main node holds the accepted route. These are separate copies: changing an entry in the terminal does not change a target the robot is already following.

```text
Waypoint 1
x (m): 1.0
y (m): 0.5
heading (deg): 90

[A]dd  [L]ist  [R]emove last  [C]lear draft
[S]end  [D]elete robot route  [Q]uit
```

The preview shows the route order, frame, units, and waypoint count. Send publishes that list; Clear draft only empties the local editor. Delete robot route sends an explicit clear request. Keeping these actions separate makes the effect of an edit visible.

The utility publishes `geometry_msgs/msg/PoseArray` on `/waypoints`, with `header.frame_id = "odom"`. Each pose contains x/y position, z = 0, and a planar orientation quaternion. The message carries an ordered collection of poses under one frame header; see the [ROS interface definition](https://github.com/ros2/common_interfaces/blob/jazzy/geometry_msgs/msg/PoseArray.msg).

Degrees are convenient for entry, while the ROS orientation uses a quaternion. For planar motion, the conversion is:

$$\psi=\theta_{\mathrm{deg}}\frac{\pi}{180},\qquad q_x=q_y=0,\qquad q_z=\sin\frac{\psi}{2},\qquad q_w=\cos\frac{\psi}{2}$$

Sending a route does not start motion. The main node accepts route changes only in `IDLE`, with valid, fresh feedback indicating that the robot is stationary. The whole message is checked before replacement, so an invalid second waypoint cannot leave the robot with only the first one loaded.

The terminal reports that it sent the message. The main node's log reports whether it accepted it. That distinction matters: a route sent while auto is running reaches the subscription but is rejected because changing the active target mid-motion would change the task.

### Mode Selection

The gamepad remains the operator interface during automatic motion. The same rising-edge detection and connection watchdog still matter when a controller supplies the velocity.

| Input        | Action                                                                   |
| ------------ | ------------------------------------------------------------------------ |
| New LB press | Select manual control; pressing LB again while manual returns to `IDLE`  |
| New B press  | Select automatic following; pressing B again while auto pauses in `IDLE` |
| New X press  | Latch `ESTOP` from any operating mode                                    |
| New A press  | Reset `ESTOP` to `IDLE` after valid neutral input and button release     |
| New RT press | Confirm an arrived waypoint and continue to the next one                 |

The operating states are `IDLE`, `TELEOP`, `AUTO`, and `ESTOP`. `TELEOP` is manual mode, retaining the name used in the previous lesson. LB now selects manual mode; X is dedicated to stopping. This separates mode selection from the earlier X enable/stop behavior.

Changing mode clears the previous command and produces a zero-output tick. Neutral sticks and released competing buttons make the next selection deliberate. A press that fails its guard is still consumed; centering the sticks while holding B therefore does not start auto later.

In `ESTOP`, mode and confirmation requests have no effect. A returns to `IDLE`, where a separate mode selection can start motion. Resetting and starting are two distinct decisions.

### Route Start, Pause, and Confirmation

Selecting auto requires a loaded route, valid fresh odometry, a fresh gamepad connection, neutral sticks, and no latched stop. A newly loaded route starts at index zero. A paused route resumes its current unconfirmed waypoint.

Switching to manual pauses the route. Returning to auto recalculates the error from the current pose and rechecks arrival; it does not replay a stored velocity or skip a waypoint reached before manual movement.

Each arrival pauses the route with zero output until a new RT confirmation. Confirmation requires fresh feedback and the arrival conditions to remain satisfied. After the last confirmation, return to `IDLE`, clear the active route, and continue publishing zero. Re-running the route requires loading it again.

## Pose Error and Coordinate Transformation

### Feedback from Odometry Wheels and IMU

Odometry wheels measure chassis travel through their encoders, and the IMU supplies heading. Their existing estimator combines those measurements into a pose. The follower only needs that result; the tracking-wheel arrangement and calibration remain part of the estimator.

The follower needs position, heading, and measured body velocity:

| Input from `/odom`                        | Use                                                             |
| ----------------------------------------- | --------------------------------------------------------------- |
| `header.frame_id`                         | Must identify the route frame, `odom`                           |
| `child_frame_id`                          | Must identify the command body frame, `base_link`               |
| `pose.pose.position.x`, `.y`              | Estimated planar position                                       |
| `pose.pose.orientation`                   | Heading derived from the estimator's IMU input                  |
| `twist.twist.linear.x`, `.y`, `angular.z` | Measured motion for arrival checks                              |
| `header.stamp`                            | Measurement timing and detection of repeated or stale estimates |

ROS odometry expresses pose in the header frame and twist in the child frame. A robot facing 90° can therefore have increasing odom y while its measured forward velocity still appears in body x. See the [Odometry message definition](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/Odometry.msg).

A usable sample has finite values, a valid orientation, matching frames, and a recent advancing timestamp. Its measured velocity tells us whether the robot is settling. The command alone cannot establish that: zero requested velocity can coexist with wheels that are still moving.

### Position and Heading Error

For current pose $(x^o,y^o,\psi)$ and target $(x_g^o,y_g^o,\psi_g)$, the position error is

$$e_x^o=x_g^o-x^o,\qquad e_y^o=y_g^o-y^o$$

The remaining planar distance is

$$d=\sqrt{(e_x^o)^2+(e_y^o)^2}$$

Heading error uses the shortest angular difference:

$$e_\psi=\operatorname{atan2}\bigl(\sin(\psi_g-\psi),\cos(\psi_g-\psi)\bigr)$$

For example, a current heading of $179^\circ$ and a target of $-179^\circ$ give a positive error of $2^\circ$, rather than a negative error of $358^\circ$.

### Proportional Velocity Control

Proportional control turns each error into a requested rate of correction:

$$v_x^o=k_p e_x^o,\qquad v_y^o=k_p e_y^o,\qquad \omega_z=k_\psi e_\psi$$

Here $k_p$ and $k_\psi$ have units of $\mathrm{s}^{-1}$. Position error is in metres and heading error is in radians, giving m/s and rad/s respectively.

With an ideal velocity-controlled robot and a fixed target, $\dot e=-ke$ predicts exponential convergence. Real response also depends on feedback delay, motor control, friction, and command limits. Proportional control makes this relationship visible before additional controller terms complicate it.

### Convert the Command to the Body Frame

The existing omni kinematics expects body-frame velocity. Rotate the world-frame translation by the inverse of the current heading rotation:

$$\begin{bmatrix}v_x^b\\v_y^b\end{bmatrix}=R(\psi)^T\begin{bmatrix}v_x^o\\v_y^o\end{bmatrix}$$

$$v_x^b=\cos\psi\,v_x^o+\sin\psi\,v_y^o$$

$$v_y^b=-\sin\psi\,v_x^o+\cos\psi\,v_y^o$$

Yaw rate remains $\omega_z$. These are the values carried by `Twist.linear.x`, `linear.y`, and `angular.z`. The kinematics already expects this body-frame command, so the transformation happens once.

### Worked Direction Check

Suppose the robot is at $(0,0)$ with heading $90^\circ$, and the waypoint is $(1,0,90^\circ)$. With $k_p=0.8\ \mathrm{s}^{-1}$, the unconstrained world command is $(0.8,0)$ m/s and heading error is zero.

If the translation speed is limited to 0.3 m/s, the world command becomes $(0.3,0)$ m/s. Rotating into the body frame gives

$$v_x^b=0,\qquad v_y^b=-0.3\ \mathrm{m/s},\qquad\omega_z=0$$

The robot moves to its right while maintaining heading. That moves it along positive odom x without turning toward the waypoint.

![At a heading of 90 degrees, positive odom x is negative body y.](../figures/coordinate_frames.svg)

*Figure 2. The world and body vectors describe the same motion. Only their components change.*

## Velocity Limits and Arrival Detection

### Translation Magnitude and Yaw Rate

Limiting the translation vector as a whole preserves its direction and bounds diagonal motion:

$$s=\sqrt{(v_x^o)^2+(v_y^o)^2},\qquad\lambda=\begin{cases}\min(1,v_{\max}/s),&s>0\\1,&s=0\end{cases}$$

$$\begin{bmatrix}v_x^o\\v_y^o\end{bmatrix}_{\mathrm{limited}}=\lambda\begin{bmatrix}v_x^o\\v_y^o\end{bmatrix},\qquad\omega_{\mathrm{limited}}=\operatorname{clamp}(\omega_z,-\omega_{\max},\omega_{\max})$$

A planar rotation preserves vector magnitude, so this translation limit can be applied before the body-frame transformation. Combined translation and rotation still share the available wheel-speed range in the existing drive.

### Slow Down Near the Waypoint

The swerve reference's `waypoint_velocity()` combines proportional control with a distance-based braking cap. Assuming response delay $\tau$ followed by constant deceleration $a_b$, stopping travel is approximated by

$$d=v\tau+\frac{v^2}{2a_b}$$

Solving for the permitted speed gives

$$v_{\mathrm{brake}}=\sqrt{(a_b\tau)^2+2a_b d}-a_b\tau$$

The resulting translation limit is $\min(v_{\max},v_{\mathrm{brake}})$. The same relationship applies to $|e_\psi|$ with angular deceleration and an angular speed limit.

The reference estimates delay as feedback age plus a 0.15-second allowance. That allowance and the braking values are robot-specific estimates, not measured guarantees for the omni robot. Actual stopping also depends on the motor loop and its rate limiters. A very gentle downstream deceleration limit can still make the robot overshoot.

The proportional term explains the direction and size of the correction. The braking cap adds a second question: how much speed can the remaining distance reasonably accommodate? Its parameters come from measured stopping behavior.

### Arrival Requires Position, Heading, and Settling

Passing through the target is different from arriving there. Position and heading first need to be inside their tolerances together:

$$d\le\epsilon_p,\qquad |e_\psi|\le\epsilon_\psi$$

Inside that region the command is zero, while measured motion reveals whether the robot is still moving:

$$\sqrt{(v_{x,\mathrm{meas}}^b)^2+(v_{y,\mathrm{meas}}^b)^2}\le v_{\mathrm{settle}},\qquad |\omega_{\mathrm{meas}}|\le\omega_{\mathrm{settle}}$$

Arrival means these conditions have held across a settling interval of new feedback. Any excursion restarts that interval. Reading one frozen sample repeatedly cannot show that the robot remained still, so only advancing measurements contribute to settling.

After settling, `ARRIVED` holds zero while waiting for RT. If fresh feedback shows that the robot has moved outside the pose tolerance before confirmation, return to `NAVIGATING` and correct the same target. A feedback fault instead latches `FAULT` and requires deliberate recovery.

## Navigation State and Fault Handling

### Navigation State Within Auto Mode

Operating mode and navigation progress answer different questions: who may command motion, and where are we in the route? The following states describe the route, while `IDLE`, `TELEOP`, `AUTO`, and `ESTOP` determine which command source may control the robot.

| Navigation state | Meaning | Auto output |
| --- | --- | --- |
| `WAITING` | No active target; route start has not been accepted | Zero |
| `NAVIGATING` | Approach the indexed waypoint and evaluate arrival | Bounded waypoint command, or zero while settling |
| `ARRIVED` | Arrival confirmed by feedback; wait for a new RT press | Zero |
| `FAULT` | Feedback or route execution is invalid; retain the unconfirmed target | Zero |

A new RT press advances one index only while auto is active and arrival remains valid. An early press is not saved for later. This avoids an old button event unexpectedly continuing the route when the robot eventually reaches its target.

![Waypoint progress from route loading through settling and explicit confirmation.](../figures/waypoint_progress.svg)

*Figure 3. Arrival is measured; continuation is confirmed. A pause retains the current unconfirmed waypoint.*

### Feedback and Gamepad Watchdogs

The gamepad watchdog remains active in auto. Loss of `/pad` latches `ESTOP` using the preceding lesson's 0.50-second threshold. An autonomous command must not continue after the operator connection is lost.

While auto is active, stale, invalid, or incorrectly framed odometry enters navigation `FAULT`, forces zero output, and returns the operating mode to `IDLE`. Fresh feedback alone does not restart the route. After checking the cause, a new guarded B press can retry the same waypoint in the unchanged odometry frame.

Reception age and measurement age answer different questions. A monotonic watchdog catches a missing stream, while the ROS timestamp exposes stale or repeated estimates. The estimator and follower share a ROS clock for that comparison. A known origin reset is different again: it cancels the route because its coordinates no longer describe the same places.

### One Velocity Publisher

One main node owns `/cmd_vel`. Its timer selects the manual or waypoint command and applies the final stop condition. If two independent nodes published to that topic, a nonzero message could arrive immediately after the other node requested a stop.

Blocked motion clears the stored command, and the timer continues publishing zero. The existing motor controller still needs its own command timeout because a stopped or crashed ROS process cannot publish another message.

## Implementation

### From the Model to the Main Node

The application still lives in the ordinary `Teleop(Node)` introduced in teleoperation. The new part is the source of the velocity: manual mode uses the mapped sticks, while auto uses pose error. Both pass through the same stop decision before publication.

The full reference lives in [source/](../source/README.md): [main.py](../source/main.py) connects ROS messages to [waypoint_control.py](../source/waypoint_control.py), and [waypoint_tui.py](../source/waypoint_tui.py) supplies the route editor. Package setup and terminal commands are documented there. The lesson's implementation centres on the logic below.

### Error Becomes Body Velocity

The error calculation expresses how far the current pose is from the active target:

```python
error_x = goal_x - pose_x
error_y = goal_y - pose_y
error_yaw = math.atan2(math.sin(goal_yaw - yaw), math.cos(goal_yaw - yaw))
```

After proportional control and magnitude limiting, the inverse rotation expresses that correction in the robot's axes:

```python
body_vx = math.cos(yaw) * world_vx + math.sin(yaw) * world_vy
body_vy = -math.sin(yaw) * world_vx + math.cos(yaw) * world_vy
```

These few lines contain the geometric part of the follower. The surrounding state logic decides when their result is allowed to reach the drive.

### One Decision at a Time

The timer first checks input freshness. A stop or feedback fault overrides the motion source. Otherwise, manual mode uses the latest valid stick command and auto evaluates the current target. Arrival produces zero; a new confirmation advances exactly one target and also produces zero for that tick.

Mode changes and confirmations cannot share a tick. This matters when several buttons arrive together: selecting auto is not also permission to skip its first waypoint. Press events are consumed even when their guards fail, so they cannot become deferred actions.

### Selected Source Reference

The waypoint-only logic is adapted from [Lydia Chheng's swerve main node](https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py), inspected at commit `76ff150`:

| Reference | Logic to carry across |
| --- | --- |
| `SemiAutoMachine.calculate_error()` | Position difference and wrapped yaw error |
| `SemiAutoMachine.waypoint_velocity()` | Proportional commands and distance-based speed caps |
| `limit_velocity()` | Translation-norm saturation and yaw-rate clamp |
| `SemiAutoMachine.update()` | Feedback checks, settling, and world-to-body rotation |
| `confirm_waypoint()` | Advance one index only after arrival and confirmation |
| `Main.timer_callback()` | Manual/auto selection and a final stop override |

The reference names its reached-waypoint state `NAVIGATED`; this lesson uses `ARRIVED`. Its wrapped error, speed limits, settling, and confirmation apply to the omni robot through body velocity. Robot-specific mechanisms and route tooling stay outside this example.

### Initial Bench Settings

The reference starts with these values. Their effect depends on feedback noise, update rate, and the actual drive response:

| Setting | Initial example |
| --- | --- |
| Control period | 0.05 s |
| Translation gain $k_p$ | 0.8 s⁻¹ |
| Heading gain $k_\psi$ | 1.0 s⁻¹ |
| Translation / yaw speed limits | 0.3 m/s / 0.4 rad/s |
| Position / heading tolerances | 0.03 m / 3° |
| Settling speed thresholds | 0.03 m/s and 0.05 rad/s |
| Settling duration | 0.30 s of advancing feedback |
| Odometry reception timeout | 0.20 s |
| Gamepad timeout | 0.50 s |

Heading tolerance is converted to radians internally. Translation and yaw have separate gains and limits because they describe different physical quantities.

### Bench Checks

The first useful observation is that loading a route leaves the command at zero. With motor drivers disabled, the messages and mode log show how a new B press changes the command source. The checks below connect each behavior to the concept behind it.

| Check | Expected behavior |
| --- | --- |
| Invalid route or wrong frame | Reject the entire message; preserve the previously accepted route |
| Route edit during motion | Reject it; the active target does not change |
| Goal along odom x with robot at 90° | Negative body y command, using the worked example |
| Heading from 179° to −179° | Small positive yaw correction |
| Diagonal position error | Translation magnitude stays within its limit |
| Brief tolerance crossing while moving | No arrival confirmation until measured motion settles |
| Held RT or early RT press | No skipped waypoint and no deferred confirmation |
| Auto to manual and back | Zero at transition; resume the same unconfirmed target from current pose |
| Odometry loss or repeated old stamps | Zero output, latched navigation fault, deliberate retry required |
| Gamepad loss or X press | `ESTOP`; zero output until reset and a new mode selection |
| Last waypoint confirmed | `IDLE`; active route cleared; periodic zero output |

For motion tests, begin with one short straight target on a clear floor at low speed. Check lateral motion and heading separately before using a two-waypoint route. Odometry wheels must remain in contact with the floor for meaningful translation feedback; lifted drive-wheel tests cannot establish real waypoint accuracy.

An external endpoint measurement separates two errors that can look similar: the follower missing its estimated target, and the estimate drifting away from the real position.

## Debugging

### Motion Goes in the Wrong Direction

Check that waypoints and pose use the same frame. Verify the sign of each odometry-wheel measurement and the IMU heading convention. Then check the inverse rotation into `base_link`; applying the forward rotation or rotating twice produces heading-dependent direction errors.

### The Robot Oscillates Around the Goal

Reduce gains and speed limits, inspect feedback delay, and compare actual stopping behavior with the assumed braking model. Check whether arrival tolerances are smaller than odometry noise. Do not add an integral term before confirming units, signs, and frame transformations.

### A Waypoint Never Becomes Arrived

Inspect position error, wrapped heading error, measured translation/yaw speed, and settling duration separately. A heading outside tolerance or a repeated old sample must prevent arrival. Verify that encoder-derived speed returns close to zero when stationary.

### Auto Does Not Start

Check accepted route status, operating mode, gamepad freshness, centered sticks, released button history, and odometry validity. An input publish is not proof that the main node accepted the route. Inspect its acceptance or rejection log.

## References

### **Textbooks and Control Theory**

1. **Kevin M. Lynch & Frank C. Park (2017)**. _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/13-2-omnidirectional-wheeled-mobile-robots-part-2-of-2/)_. Cambridge University Press.

   - _Section 13.2: Omnidirectional Wheeled Mobile Robots_: feedback control of chassis pose and the relationship between chassis commands and wheel-speed limits. The linked author-produced supplement supports the distinction between pose control and the existing wheel kinematics.

2. **Karl J. Åström & Richard M. Murray (2020)**. _[Feedback Systems: An Introduction for Scientists and Engineers](https://fbsbook.org/)_, 2nd edition. Princeton University Press.

   - _Feedback and controller design_: proportional response, stability, and the effect of system dynamics. Use this as background for gain selection and interpreting overshoot; the waypoint algorithm here is adapted from the lab source.

### **ROS Coordinate Conventions and Interfaces**

1. **Tully Foote & Mike Purvis**. _[REP-103: Standard Units of Measure and Coordinate Conventions](https://www.ros.org/reps/rep-0103.html)_.

   - Metres, radians, right-handed axes, and the body-frame x-forward/y-left convention.

2. **ROS 2 common_interfaces contributors**. _[Odometry](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/Odometry.msg)_ and _[PoseArray](https://github.com/ros2/common_interfaces/blob/jazzy/geometry_msgs/msg/PoseArray.msg)_. Jazzy interfaces.

   - Pose versus twist frame identifiers, and an ordered pose collection sharing one header frame.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Swerve robot main node](https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py)_. Commit `76ff150c341f6ce7c09856168ab6590d2a24cdee`.

   - _Selected reference_: `SemiAutoMachine` waypoint-only control, wrapped error, speed limiting, settling, explicit confirmation, and final command gating. The inspected file history credits Lydia Chheng / `c-lydia`. Robot-specific geometry, localization, route tooling, and mechanisms are not copied.

2. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[State Machines, Lifecycle, and System Execution](../../state_machine/notes/State%20Machines%2C%20Lifecycle%2C%20and%20System%20Execution.md)_ and _[Odometry, IMU, and TF Tree](../../odometry/notes/Odometry%2C%20IMU%2C%20and%20TF%20Tree.md)_.

   - _Prerequisite concepts_: button edges, latched stops, callback execution, coordinate frames, and heading representation. Use the actual odometry-wheel estimator for this robot; the earlier lesson's four-drive-wheel geometry is not adopted here.

### **Figure Credits**

1. **Lydia Chheng / DCLab (`>_terminal_gremlin`, `c-lydia`)**. Original interface, coordinate-frame, and waypoint-progress figures for this lesson. Editable sources and SVG/PNG/PDF exports are in [figures/](../figures/); the generator is [build_diagrams.py](../source/build_diagrams.py). These illustrate the course adaptation and are not reproduced textbook figures.
