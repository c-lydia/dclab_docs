By: >_ terminal_gremlin (c-lydia^_^)
	Chheng Lydia

## Teleoperation Architecture and Command Mapping

### Velocity Vector Mapping ($v_x$, $v_y$, $\omega_z$)

An omnidirectional robot can move forward, sideways, and rotate at the same time. The left analog stick controls translation: its vertical axis requests forward/backward motion, and its horizontal axis requests sideways motion. The right analog stick's horizontal axis requests rotation. These three independent inputs form the planar body twist:

$$V_b = \begin{bmatrix}v_x \\ v_y \\ \omega_z\end{bmatrix}$$

Here $v_x$ is forward/backward velocity, $v_y$ is lateral velocity, and $\omega_z$ is yaw velocity. Following [ROS REP-103](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst), positive x points forward, positive y points left, and positive yaw turns counterclockwise viewed from above. Translation is measured in m/s and yaw in rad/s.

The gamepad does not send velocities in these units. It sends byte values describing the stick positions. The teleop node converts them in four steps:

1. **Normalize:** convert each analog byte to a signed value around zero.
2. **Apply deadzones:** remove small inputs around the released-stick position.
3. **Scale and set directions:** convert the filtered values into m/s and rad/s using the robot's axis convention.
4. **Publish:** place the result in a `Twist` message, unless E-stop or the input timeout requires zero.

The kinematics node then converts this body velocity into individual wheel speeds. Teleoperation ends at the body-velocity command; it does not calculate the wheel speeds itself.

### Normalize the Analog Inputs

The controller sends analog values from 0 to 255, with 128 at the center. Subtracting 128 makes the released-stick position zero. Values below 128 become negative; values above 128 become positive. Dividing by approximately half the byte range converts these offsets into dimensionless values near $[-1,1]$:

$$x_{\mathrm{norm}} = \frac{\text{left analog x}-128}{127.5}$$

$$y_{\mathrm{norm}} = \frac{\text{left analog y}-128}{127.5}$$

$$\omega_{\mathrm{norm}} = \frac{\text{right analog x}-128}{127.5}$$

**Endpoint correction:** these equations give approximately $-1.0039$ at raw 0 and $0.9961$ at raw 255. There are 128 steps below the center and 127 above it. To obtain exactly $[-1,1]$ while keeping 128 at zero, the code uses:

$$n(a)=\begin{cases}
\dfrac{a-128}{128}, & a<128 \\
\dfrac{a-128}{127}, & a\ge128
\end{cases}$$

This piecewise expression uses 128 for the negative side and 127 for the positive side. It gives $n(0)=-1$, $n(128)=0$, and $n(255)=1$, without shifting the neutral position. For example, raw 64 gives $(64-128)/128=-0.5$.

Apply the same normalization function to each of the three axes:

$$x_{\mathrm{norm}}=n(\text{left analog x}),\qquad
y_{\mathrm{norm}}=n(\text{left analog y}),\qquad
\omega_{\mathrm{norm}}=n(\text{right analog x})$$

### Scale to Physical Velocity

Normalization gives the fraction of available stick travel, but it does not yet give a physical velocity. Multiplying by a maximum speed sets the size of the command. The left stick's vertical input becomes $v_x$, its horizontal input becomes $v_y$, and the right stick's horizontal input becomes $\omega_z$.

For normalized inputs whose positive directions already match the robot, the basic mapping is:

$$v_x=y_{\mathrm{norm}}\,v_{\max}$$

$$v_y=x_{\mathrm{norm}}\,v_{\max}$$

$$\omega_z=\omega_{\mathrm{norm}}\,\omega_{\max}$$

For example, choosing $v_{\max}=1.0\ \mathrm{m/s}$ and $\omega_{\max}=2.0\ \mathrm{rad/s}$ maps a normalized input of 0.5 to 0.5 m/s or 1.0 rad/s. The implementation below uses lower limits of **0.7 m/s** and **0.5 rad/s**. It applies the deadzones described next before publishing the command in ROS coordinates.

### Analog Stick Radial Deadzone Filtering

A released stick may not return to exactly 128. For a physical joystick, potentiometer tolerances and the centering mechanism can leave a small offset, such as $128\pm5$. A touchscreen controller can also produce small unintended inputs. If every nonzero input becomes a velocity, the robot can drift when the operator expects it to remain still.

The left stick controls two translation axes together, so treat its input as a vector $(x_{\mathrm{norm}},y_{\mathrm{norm}})$. Its distance from the center is:

$$r_{\mathrm{raw}}=\sqrt{x_{\mathrm{norm}}^2+y_{\mathrm{norm}}^2}$$

The radius measures how far the stick has moved, independently of its direction. A deadzone radius of $r_{\mathrm{dead}}=0.10$ means that inputs inside the inner 10% of the normalized radius request no translation. A basic filter is:

$$(x_{\mathrm{filt}},y_{\mathrm{filt}})=\begin{cases}
(0,0), & r_{\mathrm{raw}}\le r_{\mathrm{dead}} \\
(x_{\mathrm{norm}},y_{\mathrm{norm}}), & r_{\mathrm{raw}}>r_{\mathrm{dead}}
\end{cases}$$

This basic filter removes drift, but it introduces a jump: an input just inside the deadzone produces zero, while an input just outside it produces a magnitude of about 0.10. We want the output to start at zero as the stick crosses the boundary.

Subtracting $r_{\mathrm{dead}}$ removes the unused inner region. Dividing by $1-r_{\mathrm{dead}}$ stretches the remaining travel back to the full range:

$$r_{\mathrm{scaled}}=\frac{r_{\mathrm{raw}}-r_{\mathrm{dead}}}{1-r_{\mathrm{dead}}}$$

At a diagonal, $r_{\mathrm{raw}}$ can reach $\sqrt{2}$. **Diagonal correction:** limit the radius to one before rescaling so diagonal motion cannot exceed $v_{\max}$. The code uses:

$$r_{\mathrm{scaled}}=\frac{\min(r_{\mathrm{raw}},1)-r_{\mathrm{dead}}}{1-r_{\mathrm{dead}}}$$

Clamping the magnitude should not change the direction the operator requested. Dividing the original vector by $r_{\mathrm{raw}}$ produces a unit vector in that direction. Multiplying this unit vector by $r_{\mathrm{scaled}}$ gives the filtered command:

$$(x_{\mathrm{filt}},y_{\mathrm{filt}})=\begin{cases}
(0,0), & r_{\mathrm{raw}}\le r_{\mathrm{dead}} \\
\dfrac{r_{\mathrm{scaled}}}{r_{\mathrm{raw}}}(x_{\mathrm{norm}},y_{\mathrm{norm}}), & r_{\mathrm{raw}}>r_{\mathrm{dead}}
\end{cases}$$

For example, consider $x_{\mathrm{norm}}=0.5$ and $y_{\mathrm{norm}}=0$. Then $r_{\mathrm{raw}}=0.5$, which is outside the deadzone:

$$r_{\mathrm{scaled}}=\frac{0.5-0.1}{1-0.1}=\frac{0.4}{0.9}\approx0.444$$

The filtered vector is $(0.444,0)$. At $v_{\max}=0.7\ \mathrm{m/s}$, it requests approximately $+0.311\ \mathrm{m/s}$ along the robot's y-axis: motion to the left.

At a full diagonal, $(x_{\mathrm{norm}},y_{\mathrm{norm}})=(1,1)$, the raw radius is $\sqrt{2}$. Clamping gives $r_{\mathrm{scaled}}=1$, so the filtered vector becomes:

$$(x_{\mathrm{filt}},y_{\mathrm{filt}})=\left(\frac{1}{\sqrt{2}},\frac{1}{\sqrt{2}}\right)$$

Both axes contribute to the motion, but the total translation magnitude remains one before velocity scaling.

### Single-Axis Yaw Deadzone

Yaw uses only the right stick's horizontal axis. It therefore needs a one-dimensional deadzone rather than the left stick's radial calculation. Compare the absolute input with $\omega_{\mathrm{dead}}=0.10$, then rescale the remaining magnitude:

$$\omega_{\mathrm{filt}}=\begin{cases}
0, & |\omega_{\mathrm{norm}}|\le\omega_{\mathrm{dead}} \\
\operatorname{sgn}(\omega_{\mathrm{norm}})\dfrac{|\omega_{\mathrm{norm}}|-\omega_{\mathrm{dead}}}{1-\omega_{\mathrm{dead}}}, & |\omega_{\mathrm{norm}}|>\omega_{\mathrm{dead}}
\end{cases}$$

The sign function returns $-1$ for a negative input and $+1$ for a positive input. This preserves the requested stick direction after the magnitude calculation. For example, $\omega_{\mathrm{norm}}=-0.5$ gives:

$$\omega_{\mathrm{filt}}=-\frac{0.5-0.1}{1-0.1}\approx-0.444$$

Multiplying by the 0.5 rad/s limit used in the code gives approximately $-0.222\ \mathrm{rad/s}$: clockwise rotation in the ROS body frame.

### ROS Body-Frame Mapping

Use the ROS body frame throughout this lesson: positive $v_x$ is forward, positive $v_y$ is left, and positive $\omega_z$ is counterclockwise rotation about the upward z-axis.

The controller inputs are assumed to be aligned with those directions. A value above 128 requests the positive direction, 128 is neutral, and a value below 128 requests the negative direction. The gamepad field names describe the stick axes: the left stick's vertical field (`left_analog_y`) controls robot $v_x$, while its horizontal field (`left_analog_x`) controls robot $v_y$.

| Controller input above 128 | Robot command | Positive direction |
| -------------------------- | ------------- | ------------------ |
| `left_analog_y`            | $v_x$         | Forward            |
| `left_analog_x`            | $v_y$         | Left               |
| `right_analog_x`           | $\omega_z$    | Counterclockwise   |

With these ROS-aligned inputs, scale the filtered values directly:

$$v_x=y_{\mathrm{filt}}\,v_{\max},\qquad
v_y=x_{\mathrm{filt}}\,v_{\max},\qquad
\omega_z=\omega_{\mathrm{filt}}\,\omega_{\max}$$

The resulting limits are:

$$\sqrt{v_x^2+v_y^2}\le v_{\max},\qquad |\omega_z|\le\omega_{\max}$$

The three sign constants in `main.py` are all `+1.0`. ROS defines the robot's axes, but does not define the direction of a gamepad's raw bytes. Check `/pad` once to confirm the controller follows the input convention above; change an individual sign constant only if that controller sends the corresponding axis in reverse.

## E-Stop and Input Watchdog

### X-Button Toggle

Use one Boolean, `self.estop`, to enable or stop the command:

- `True`: publish zero velocity.
- `False`: publish the joystick command.

The node starts with `self.estop = True`. Release X, center the sticks, then press X to enable teleop. Press X again to stop. A is unused.

The receiver sends button values repeatedly while a button is held. Toggling on every message containing `button_x = True` would repeatedly enable and stop the command. To count one physical press only once, remember the previous button value in `self.previous_x`. The expression `button_x and not previous_x` is true only when the received value changes from released to pressed. After checking it, save the current button value for the next callback.

When X stops teleop, the node clears the command and publishes zero immediately from the callback. Pressing X again enables the current stick input, so center the sticks first if you want the command to remain zero.

### Wi-Fi Input Timeout

Record the arrival time of each `/pad` message:

$$t_{\mathrm{age}}=t_{\mathrm{now}}-t_{\mathrm{last\ pad}}$$

If $t_{\mathrm{age}}\ge0.50\ \mathrm{s}$, set `self.estop = True` and clear the command. After reconnection, release X and press it again to enable teleop.

Checking the timeout must continue even when no new gamepad message arrives. That is why the check runs from a timer, rather than only inside the gamepad callback. The input callback also checks the old timestamp before recording a new one, so a long communication gap is still detected when the controller reconnects.

The timer checks every 0.05 s (20 Hz). A timeout is handled on the next check, with additional delay possible from scheduling. `time.monotonic()` measures elapsed time, and the timer uses a steady clock so a paused simulation clock cannot pause this check.

This is a software stop command. Actual stopping depends on the downstream motor controller; keep the robot's physical emergency stop available. The downstream controller also needs a command timeout because a crashed teleop process cannot publish zero.

## UDP Gamepad and ROS 2 Interface

### Command Architecture

Chanketta Kun's [DCLab `dc_controller_legacy` receiver](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/dc_controller_legacy/dc_controller_legacy/gamepad_default.py) decodes the Android controller's UDP input and publishes `/pad`. The teleop node converts it to `/cmd_vel`; the existing kinematics and CAN nodes convert that command into wheel motion.

![Gamepad input, teleoperation, and downstream motor-command path](figures/architecture.svg)

*Figure 1. Teleop handles joystick mapping, the X-button stop, and input timeout. Wheel-speed calculation and motor control remain in the existing drive nodes.*

| Signal             | Topic or socket  | Type                                | Rate                                        |
| ------------------ | ---------------- | ----------------------------------- | ------------------------------------------- |
| Android controller | UDP port `55555` | Legacy gamepad packet               | Nominal 50 Hz                               |
| Decoded gamepad    | `/pad`           | `custom_messages/msg/BetterGamePad` | Follows received input                      |
| Body velocity      | `/cmd_vel`       | `geometry_msgs/msg/Twist`           | 20 Hz, plus zero on stopped input callbacks |
| Wheel targets      | `/publish_motor` | `custom_messages/msg/MotorCommand`  | Set by the kinematics node                  |

### Gamepad Message

Use the provided [BetterGamePad.msg](source/BetterGamePad.msg) in the `custom_messages` package. The name is case-sensitive: **BetterGamePad** has a capital P. This lesson reads:

| Field            | Purpose                  |
| ---------------- | ------------------------ |
| `left_analog_x`  | Sideways motion          |
| `left_analog_y`  | Forward/backward motion  |
| `right_analog_x` | Yaw rotation             |
| `button_x`       | Toggle the software stop |

### Logic Flow

ROS calls `pad_callback()` whenever a gamepad message arrives. The callback checks the input age, handles a new X press, and calculates the latest joystick command. If E-stop is active, it publishes zero immediately.

Separately, `timer_callback()` runs every 0.05 s. It checks whether the last gamepad message is too old and then publishes either the stored command or zero. Separating these two callbacks lets the node keep publishing and checking the connection between gamepad messages.

![Joystick callback and periodic command publication](figures/logic_flow.svg)

*Figure 2. The X button changes the `estop` Boolean once per press. When `estop` is true, the output is zero.*

### Do These Callbacks Need a Mutex?

Both callbacks use `estop`, `target`, and `last_pad_time`. However, sharing variables does not by itself mean that two functions execute at the same time. This node leaves the subscription and timer in ROS 2's **default mutually exclusive callback group**. ROS finishes one of these callbacks before running the other. A separate thread lock is therefore unnecessary for these accesses in the supplied `main.py`. See [Using Callback Groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst).

The UDP receiver and teleop node are launched as separate processes. The receiver publishes a completed `BetterGamePad` message on `/pad`; its UDP thread does not directly modify the teleop node's Python fields. The nominal 50 Hz UDP input rate and the 20 Hz teleop timer describe how often work occurs, not whether these callbacks overlap.

| Execution arrangement                                         | What protects the data?                                                                        |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Current teleop subscription and timer                         | The same mutually exclusive ROS callback group                                                 |
| Separate UDP receiver and teleop processes                    | Messages transfer the input; there is no shared Python object between them                     |
| A future receiver thread sharing variables inside one process | The writer and reader need an explicit synchronization rule, such as the same `threading.Lock` |

A manually created Python thread is not controlled by ROS callback groups. If a future version shares a received input sample with such a thread, update and copy the **whole sample** under the same lock. Locking just one analog field would not protect the associated button values and reception time. Keep blocking socket reads outside that lock. Python's [`Lock` documentation](https://docs.python.org/3/library/threading.html#lock-objects) explains the `with lock:` syntax.

For this lesson, keep the current callback arrangement and the complete teleop implementation in `main.py`. If you later allow callbacks to overlap, revisit both the shared data and the order of stop/velocity publication. Compare this with the [encoder lesson](../quadrature_encoders/notes/Quadrature%20Encoders%2C%20Interrupts%2C%20and%20Speed%20Measurement.md), where the ISR and main loop explicitly use the same critical-section lock.

## Implementation

### Preparation

Use the `~/omni_robot_ws` workspace and `omni_robot` package from the [kinematics lesson](../omni_kinematic/notes/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.md). The commands below use ROS 2 Jazzy and Bash; substitute your installed distribution if needed.

1. Copy the provided `dc_controller_legacy` and `custom_messages` packages into `~/omni_robot_ws/src` if they are not already there.
2. Check that `custom_messages/msg/BetterGamePad.msg` is included in the interface package's existing `rosidl_generate_interfaces` list:

```cmake
rosidl_generate_interfaces(${PROJECT_NAME}
  # Keep the other message entries already present.
  "msg/BetterGamePad.msg"
)
```

3. Create `main.py` inside `~/omni_robot_ws/src/omni_robot/omni_robot/`.

### Teleoperation Code

Put all the following code in `main.py`. A downloadable copy is available as [main.py](source/main.py).

```python
#!/usr/bin/env python3
"""ROS 2 teleoperation: /pad -> /cmd_vel with an X-button stop toggle."""

import math
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import QoSProfile
from geometry_msgs.msg import Twist
from custom_messages.msg import BetterGamePad

V_MAX = 0.7
W_MAX = 0.5
DEADZONE = 0.10
PAD_TIMEOUT = 0.50
CONTROL_PERIOD = 0.05
FORWARD_SIGN = 1.0
LEFT_SIGN = 1.0
YAW_SIGN = 1.0
ZERO = (0.0, 0.0, 0.0)

def normalize(raw):
    """Map byte endpoints to -1/+1 and the center (128) to exactly zero."""
    if not 0 <= raw <= 255:
        raise ValueError('Joystick value must be in [0, 255]')

    return (raw - 128) / (128.0 if raw < 128 else 127.0)

def map_sticks(left_x, left_y, right_x):
    """Return body-frame (vx, vy, wz), with bounded radial translation."""
    x, y, yaw = map(normalize, (left_x, left_y, right_x))
    radius = math.hypot(x, y)

    if radius <= DEADZONE:
        x = y = 0.0
    else:
        magnitude = (min(radius, 1.0) - DEADZONE)/(1.0 - DEADZONE)
        x, y = x * magnitude/radius, y * magnitude/radius

    if abs(yaw) <= DEADZONE:
        yaw = 0.0
    else:
        yaw = math.copysign((abs(yaw) - DEADZONE)/(1.0 - DEADZONE), yaw)

    return FORWARD_SIGN * y * V_MAX, LEFT_SIGN * x * V_MAX, YAW_SIGN * yaw * W_MAX

class Teleop(Node):
    def __init__(self):
        super().__init__('teleop_node')
        self.estop = True
        self.previous_x = True
        self.last_pad_time = None
        self.target = ZERO
        self.publisher = self.create_publisher(Twist, '/cmd_vel', QoSProfile(depth=1))
        # Subscription and timer share the default mutually exclusive group.
        self.subscription = self.create_subscription(BetterGamePad, '/pad', self.pad_callback, QoSProfile(depth=10))
        self.steady_clock = Clock(clock_type=ClockType.STEADY_TIME)
        self.timer = self.create_timer(CONTROL_PERIOD, self.timer_callback, clock=self.steady_clock)
        self.get_logger().info('Stopped: release then press X to enable. Each new X press toggles stop.')

    def stop(self):
        self.estop = True
        self.previous_x = True
        self.target = ZERO

    def check_timeout(self, now):
        if self.last_pad_time is None or now - self.last_pad_time >= PAD_TIMEOUT:
            self.stop()

    def pad_callback(self, msg):
        was_stopped = self.estop
        now = time.monotonic()
        self.check_timeout(now)
        self.last_pad_time = now

        if msg.button_x and not self.previous_x:
            self.estop = not self.estop
            self.target = ZERO

        self.previous_x = bool(msg.button_x)

        if not self.estop:
            try:
                self.target = map_sticks(
                    msg.left_analog_x, msg.left_analog_y, msg.right_analog_x)
            except ValueError:
                self.stop()

        if self.estop:
            self.publish_command(ZERO)
        if was_stopped != self.estop:
            self.get_logger().info('Stopped' if self.estop else 'Teleop enabled')

    def publish_command(self, command):
        msg = Twist()
        msg.linear.x, msg.linear.y, msg.angular.z = command
        self.publisher.publish(msg)

    def timer_callback(self):
        was_stopped = self.estop
        self.check_timeout(time.monotonic())
        self.publish_command(ZERO if self.estop else self.target)

        if not was_stopped and self.estop:
            self.get_logger().warning('Pad timeout: stopped; release then press X to enable')

def main(args=None):
    rclpy.init(args=args)
    node = None

    try:
        node = Teleop()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### How the Code Works

1. **Initialization:** `Teleop` creates the `/pad` subscription, the `/cmd_vel` publisher, and a 20 Hz timer. The initial command is zero and `self.estop` starts as `True`.
2. **Normalization and filtering:** `normalize()` implements the corrected byte conversion. `map_sticks()` applies the radial translation deadzone, the yaw deadzone, the direction signs, and the speed limits derived above.
3. **Button handling:** `pad_callback()` compares the current X input with `self.previous_x`. A new press toggles `self.estop`; holding or releasing the button does not toggle it again.
4. **Timeout:** `check_timeout()` compares the current time with `self.last_pad_time`. If input is missing or too old, `stop()` enables E-stop and clears the stored command.
5. **Publication:** `publish_command()` writes the three command values into `linear.x`, `linear.y`, and `angular.z` of a new `Twist`. The unused axes remain zero. The timer publishes these messages regularly, including zero messages while stopped.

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
# Terminal 1: receive gamepad input
ros2 run dc_controller_legacy gamepad_default_legacy
```

```bash
# Terminal 2: run teleoperation
ros2 run omni_robot main_node
```

```bash
# Terminal 3: observe the velocity command
ros2 topic echo /cmd_vel
```

If your receiver package uses a different executable name, find it with `ros2 pkg executables dc_controller_legacy`.

### Test

1. Observe `/cmd_vel` before starting the motor drivers. It should initially be zero.
2. Release X, center the sticks, then press X. Move the left stick forward and left separately; expect positive `linear.x` and `linear.y`. Move the right stick left; expect positive `angular.z`.
3. Release both sticks. The deadzones should return the command to zero.
4. While commanding motion, press X. The command should become zero. Hold X, then release it; the command should stay zero. Press X once more to enable teleop.
5. Stop the receiver or disconnect Wi-Fi. The command should become zero after the 0.50 s timeout is detected. Reconnecting alone should not enable motion; release and press X again.
6. After these checks, secure the chassis on stands with the wheels clear and repeat using the existing kinematics and motor-driver setup. Check the physical stop before driving on the floor.

At full stick travel, straight-line speed should be at most 0.7 m/s and yaw at most 0.5 rad/s. A full diagonal command gives approximately 0.495 m/s on each translation axis:

$$\sqrt{0.495^2+0.495^2}\approx0.7\ \mathrm{m/s}$$

### Debugging

#### The Gamepad Message Cannot Be Imported

- Check the package name `custom_messages` and spelling `BetterGamePad`.
- Rebuild the message package and source `install/setup.bash`.

#### The Command Stays at Zero

- Check that `/pad` is updating with `ros2 topic echo /pad`.
- Release X before pressing it again; holding X does not count as another press.
- Use `ros2 topic info /pad --verbose` to check the message type and publisher. The code expects the lab receiver's reliable publisher.

#### The Robot Moves in the Wrong Direction

- Observe the analog values on `/pad` as you move each stick.
- Adjust `FORWARD_SIGN`, `LEFT_SIGN`, or `YAW_SIGN` to match the controller's directions.

## References

### **Textbooks & Primary Academic Literature**

1. **Lynch, K. M., & Park, F. C. (2017)**. _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/)_. Cambridge University Press.

   - _Chapters 3 and 13_: body-frame velocity representation and wheeled mobile robots; background for the planar twist passed from teleop to inverse kinematics.

### **ROS Conventions & Message Interfaces**

1. **Foote, T., & Purvis, M. (2010)**. _[REP-103: Standard Units of Measure and Coordinate Conventions](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)_. ROS Enhancement Proposals.

   - _Units, Axis Orientation, and Rotation Representation_: SI units, body axes, and positive yaw convention used by the joystick mapping.

2. **Open Source Robotics Foundation**. _[geometry_msgs/msg/Twist](https://github.com/ros2/common_interfaces/blob/jazzy/geometry_msgs/msg/Twist.msg)_. ROS 2 common interfaces, Jazzy source.

   - _Linear and angular vectors_: the output message fields; the lesson uses only `linear.x`, `linear.y`, and `angular.z`.

3. **Open Source Robotics Foundation**. _[Creating Custom ROS 2 Interfaces](https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Custom-ROS2-Interfaces.html)_. ROS 2 Jazzy documentation.

   - _Interface packages and generation_: `.msg` registration, `rosidl_default_generators`, runtime dependencies, and building the Python message class.

### **Timing & Middleware Documentation**

1. **Foote, T.**. _[Clock and Time](https://design.ros2.org/articles/clock_and_time.html)_. ROS 2 Design.

   - _ROS Time and Steady Time_: simulation pause/jump behavior and the use of independent clocks for hardware timeouts.

2. **Open Source Robotics Foundation**. _[rclpy Node Implementation](https://github.com/ros2/rclpy/blob/jazzy/rclpy/rclpy/node.py)_. ROS 2 Jazzy source.

   - _`create_subscription`, `create_publisher`, and `create_timer`_: callback registration, QoS configuration, and the explicit timer clock argument.

3. **Open Source Robotics Foundation**. _[Quality of Service Settings](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html)_. ROS 2 Jazzy documentation.

   - _History, Reliability, Durability, and QoS Compatibilities_: why publisher/subscriber settings must agree and why queue depth alone does not guarantee delivery.

### **Concurrency & Synchronization Documentation**

1. **Open Source Robotics Foundation**. _[Using Callback Groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst)_. ROS 2 Jazzy documentation.

   - _Basics of Callback Groups; Controlling Execution_: the default mutually exclusive group and how callback-group choices affect concurrent execution.

2. **Python Software Foundation**. _[threading — Lock Objects](https://docs.python.org/3/library/threading.html#lock-objects)_. Python documentation.

   - _Lock Objects; Using Locks in the with Statement_: protecting shared data when an application introduces its own threads.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Omni-robot teleoperation node](source/main.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Course teleoperation node for joystick mapping, command publication, stop state, and input timeout. The UDP gamepad receiver is a separate lab dependency with its own provenance below.

2. **Chanketta Kun (DCLab; `superevilgremlin`)**. _[Legacy UDP Gamepad Receiver](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/dc_controller_legacy/dc_controller_legacy/gamepad_default.py)_. `dc_controller_legacy`, executable `gamepad_default_legacy`.

   - _Receiver source_: Decodes the controller's UDP packets and publishes `custom_messages/msg/BetterGamePad` on `/pad`. This is the receiver used by the launch instructions above.
   - _Attribution_: The legacy package uses the alias `superevilgremlin`. Chanketta Kun also uses `kitkat` in the v3.3 package metadata; both aliases identify the gamepad author. The repository link points to the lab integration copy.

3. **Chanketta Kun (DCLab; `kitkat`)**. _DCLab Gamepad v3.3_. Local source distribution: `projects/dclab/dc-gamepad-v3.3`.

   - _`dc_gamepad_app/setup.py` and `dc_gamepad_app/package.xml`_: Both identify `kitkat` with `chankettakun@gmail.com`, the package maintainer identity used by Chanketta Kun.
   - _`dc_gamepad_app/dc_gamepad_app/gamepad_default.py`_: Related UDP receiver publishing `BetterGamePad` on `/pad`. Its executable is `gamepad_default_node`; the course's legacy launch command refers to the preceding source.
