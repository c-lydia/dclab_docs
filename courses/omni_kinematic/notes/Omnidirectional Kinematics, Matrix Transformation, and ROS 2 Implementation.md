By: >_ terminal_gremlin (c-lydia^_^)
	Chheng Lydia

## Omnidirectional Kinematics

### 3-DoF Planar Mobility Matrix

Standard differential-drive platforms operate under nonholonomic rolling constraints that limit lateral displacement. In contrast, an omnidirectional robot is holonomic, offering three controllable planar degrees of freedom ($v_x$, $v_y$, and $\omega_z$) within its local body frame $\{b\}$. This allows simultaneous linear translation along any 2D vector while independently adjusting the robot's heading angle.

The chassis planar twist $V_b$ is defined as: $$V_b = \begin{bmatrix} v_x \\ v_y \\ \omega_z \end{bmatrix}$$

Where $v_x$ is forward/backward translation (m/s), $v_y$ is lateral strafing (m/s), and $\omega_z$ is yaw rotation (rad/s).

![Body-frame axes and positive yaw viewed from above](figures/body_frame.svg)

*Figure 1. Body-frame axes follow [ROS REP-103](https://www.ros.org/reps/rep-0103.html): positive x points forward, positive y points left, and positive yaw is counterclockwise viewed from above. The chassis outline is schematic.*

### Wheel Geometry & Kinematic Transformation

For a 4-wheel omnidirectional chassis with roller angles mounted at $45^\circ$, the inverse kinematics maps target chassis velocities $(v_x, v_y, \omega_z)$ to individual wheel angular velocities $(\omega_1, \omega_2, \omega_3, \omega_4)$ in rad/s:

$$\begin{bmatrix} \omega_1 \\ \omega_2 \\ \omega_3 \\ \omega_4 \end{bmatrix} = \begin{bmatrix} \frac{\sqrt{2}}{2r}(v_x - v_y) - \frac{l}{r}\omega_z \\[6pt] \frac{\sqrt{2}}{2r}(v_x + v_y) - \frac{l}{r}\omega_z \\[6pt] \frac{\sqrt{2}}{2r}(v_x - v_y) + \frac{l}{r}\omega_z \\[6pt] \frac{\sqrt{2}}{2r}(v_x + v_y) + \frac{l}{r}\omega_z \end{bmatrix}$$

Where:

- $r = \frac{127.0\text{ mm}}{2} = 0.0635\text{ m}$ is the drive wheel radius.
- $l = \frac{66.2\text{ cm}}{2} = 0.331\text{ m}$ is the effective geometric chassis dimension.
- $\frac{\sqrt{2}}{2}$ represents the directional projection coefficient for $45^\circ$ omnidirectional rollers.

![Signed wheel-speed targets for separate forward, lateral, and yaw commands](figures/wheel_response.svg)

*Figure 2. Calculated targets for the three commands used in the bench test, with all other chassis inputs zero. Values use the equations and dimensions above, before acceleration limiting. Wheel IDs 1–4 follow the equation order; the plot does not assign physical mounting positions.*

## 2D Vector Acceleration

### Acceleration Slew Rate Limiting

Commanding abrupt velocity changes directly to electric motors generates high current spikes, tire scrubbing, and mechanical shock. To protect motor drivers and maintain smooth velocity trajectories, each wheel's angular acceleration is constrained by a maximum slew rate $A_{\text{max}} = 15.0\text{ rad/s}^2$.

Given a nominal target speed $v_{\text{target}}$, current speed $v_{\text{prev}}$, and loop time step $\Delta t$, the maximum allowable speed change $\Delta v_{\text{max}}$ is: $$\Delta v_{\text{max}} = A_{\text{max}} \cdot \Delta t$$

The rate-limited motor velocity $v_{\text{limited}}$ is updated as: $$v_{\text{limited}} = v_{\text{prev}} + \text{clamp}(v_{\text{target}} - v_{\text{prev}}, -\Delta v_{\text{max}}, \Delta v_{\text{max}})$$

### Command Timeout Watchdog Interlock

In distributed mobile robotics, host-to-robot communication over Wi-Fi or ROS 2 networks can experience latency or packet loss. To prevent uncontrolled runaway motion, the ROS 2 kinematics node implements a software watchdog interlock. If no new `/cmd_vel` message is received for more than $0.5\text{ seconds}$ ($500\text{ ms}$), the target chassis velocities $(v_x, v_y, \omega_z)$ automatically zero out. 

![Illustrative acceleration-limited wheel command and command-timeout timeline](figures/slew_timeout.svg)

*Figure 3. Illustrative command sequence at 20 Hz with a 6 rad/s wheel target and a 15 rad/s² acceleration limit. Messages arrive every 0.10 s from 0.20 s through 1.00 s. With the strict age > 0.50 s timeout, the first stale control tick is at 1.55 s; the limited command reaches zero at 1.90 s. These are calculated command values, not measured wheel motion.*

## Architecture

### C++ ROS 2 SocketCAN Driver Interface (`can_drive_c`)

To minimize runtime CPU overhead and eliminate Python serialization latency during high-rate CAN frame handling, we use `can_drive_c`

The SocketCAN link `can0` is brough up at $1 Mbps$ ($1000000 bps$)

```bash
sudo ip link set can0 up type can bitrate 1000000
```

The [legacy driver's `motor_callback()`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) is the source for the command packing used here. The shared [`MotorCommand.msg`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/MotorCommand.msg) belongs to Soubun Tang's lab message package; the omni-robot wheel matrix and order are defined in this lesson.

### Command and Feedback Flow

1. **Kinematic Calculation:** the high-level Python kinematics node (`omni_kinematics.py`) subscribes to `/cmd_vel` ($v_{x}, v_{y}, \omega_{z}$), applies 2D vector acceleration limits, calculates target wheel speeds ($u_{1}, u_{2}, u_{3}, u_{4}$), and publishes them to `/publish_motor` as a `custom_messages/msg/MotroCommand`
2. **CAN Serialization:** `can_drive_c_node` listens to `/publish_motor`, packs the motor setpoints into raw CAN protocol frames, and dispatches them over `can0` at 1 Mbps to the lower-level STM32 motr driver
3. **Telemetry:** the STM32 reads wheel encoders, run low-level PID velocity loops, and transmits measured wheel speeds back over CAN. `can_drive_c_node` parses incoming CAN frames and publishes `/encoder_feedback` as a `custom_messages/msg/EncoderFeedback`.

![ROS 2 and SocketCAN command path with STM32 local feedback and encoder telemetry](figures/command_flow.svg)

*Figure 4. Logical command and feedback paths. The kinematics node emits four motor commands per control cycle. The STM32 closes the wheel-velocity loop locally; `can_drive_c` returns encoder measurements through `/encoder_feedback`.*

### ROS 2 Interface and Custom Message

| Signal Name             | ROS 2 Topic      | Message Type                       | Rate / Direction                          |
| ----------------------- | ---------------- | ---------------------------------- | ----------------------------------------- |
| Target Twist Command    | `/cmd_vel`       | `geometry_msgs/msg/Twist`          | Subscriber (Input from Teleop/Nav)        |
| Individual Motor Target | `/publish_motor` | `custom_messages/msg/MotorCommand` | 20 Hz Publisher (Output to `can_drive_c`) |
| CAN Interface Link      | `can0`           | SocketCAN Bus                      | 1 Mbps Bitrate (`can_drive_c` Driver)     |


### `custom_messages/msg/MotorCommand` Fields:

- `speedmode` (`bool`): Set to `True` for closed-loop velocity control mode.
- `can_id` (`uint8`): Physical CAN identifier for the target motor driver (`1` to `4`).
- `goal` (`float32`): Rate-limited target angular velocity setpoint for the wheel ($\text{rad/s}$).

## Impementation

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

### Inverse Kinematics Node

Now, get into `omni_kinematics/omni_kinematics/`, and create a file calles `inverse_kinematic.py`, and put the code blow into the file

```python
#!/usr/bin/env python3 
"""
ROS 2 Omnidirectional Kinematic Publisher Node

Converts 3-DoF chassis velocity commands (/cmd_vel) into individual motor speed setpoints published as custom MotorCommand messages (/publish_motor) for the C++ can_drive_c driver node.
""" 

import math
import time
from rclpy.node import Node
from geometry_msgs.msg import Twist 
from custom_messages.msg import MotorCommand 

A_MAX = 15.0
CMD_TIMEOUT_SEC = 0.5
CONTROL_PERIOD_SEC = 0.05

class InverseKinematic(Node): 
	def __init__(self):
		super().__init__('inverse_kinematic') 
		self.cmd_vel_subscriber = self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10) 
		self.kinematic_publisher = self.create_publisher(MotorCommand, '/publish_motor', 10)
		self.l = (66.2 * 0.01)/2.0
		self.r = (127.0 * 0.001)/2.0
		
		self.desired_vx = 0.0
		self.desired_vy = 0.0
		self.desired_wz = 0.0
		
		self.prev_cmd_time = self.get_clock().now()
		self.prev_time = time.perf_counter()
		self.prev_motor_speed = [0.0] * 4
		
		self.control_timer = self.create_timer(CONTROL_PERIOD_SEC, self.control_loop)
		
		self.get_logger().info('Kinematic Publisher Node successfully initialized.')
		
	def cmd_vel_callback(self, msg: Twist):
		self.desired_vx = msg.linear.x
		self.desired_vy = msg.linear.y
		self.desired_wz = msg.angular.z
		
		self.prev_cmd_time = self.get_clock().now()
		
	def control_loop(self):
		current_cmd_time = self.get_clock().now()
		elapsed_time = (current_cmd_time - self.prev_cmd_time).nanoseconds/1e9
	
		if elapsed_time > CMD_TIMEOUT_SEC: 
			vx, vy, wz = 0.0, 0.0, 0.0 
		else: 
			vx, vy, wz = self.desired_vx, self.desired_vy, self.desired_wz 
	
		desired_speeds = self.inverse_kinematic(vx, vy, wz) 
		current_time = time.perf_counter()
		dt = current_time - self.prev_time
		self.prev_time = current_time
	
		if dt <= 0.0: 
			dt = CONTROL_PERIOD_SEC 
	
		for i in range(4):
			limited_speed = self.rate_limit(target_speeds[i], A_MAX, self.prev_motor_speed[i], dt) 
			
			motor_msg = MotorCommand() 
			motor_msg.speedmode = True 
			motor_msg.can_id = i + 1 
			motor_msg.goal = limited_speed 
			
			self.kinematic_publisher.publish(motor_msg) 
			
			self.prev_motor_speed[i] = limited_speed

	def inverse_kinematic(self, vx, vy, wz): 
		k_trans = math.sqrt(2)/(2.0 * self.r)
		k_rot = self.l/self.r 
	
		return [
			(k_trans * (vx - vy)) - (k_rot * wz),
			(k_trans * (vx + vy)) - (k_rot * wz),
			(k_trans * (vx - vy)) + (k_rot * wz),
			(k_trans * (vx + vy)) + (k_rot * wz)
		] 
	
	def rate_limit(self, v, a_max, v_prev, dt): 	
		dv_max = a_max * dt dv = v - v_prev 
	
		if abs(dv) > dv_max: 
			if dv > 0:
				dv = dv_max 
			else:
				dv = -dv_max 
	
		return v_prev + dv
	
def main():
	rclpy.init()
	inverse_kinematic = InverseKinematic() 
	
	try: 
		rclpy.spin(inverse_kinematic)
	except KeyboardInterrupt: 
		pass 
	finally: 
		node.destroy_node() 
		rclpy.shutdown() 
		
if __name__ == '__main__': 
	main()
```

After coding you need to update `setup.py` and `package.xml`, update these lines:

```python
# setup.py
# generatede code 
maintainer = 'your_name'
maintainer_email = 'your_email'
description = 'your description (optional)'
license = 'your license (optional)'
# generated code
entry_points={
        'console_scripts': [
            'inverse_kinematic_node = omni_robot.inverse_kinematic:main'
        ],
    },
# generated code
```

and, these:

```xml
<!-- package.xml -->
<!--generated code-->
<description>your description (optional)</description>
<maintainer email="your email">your name</maintainer>
<license>your license (optional)</license>

<depend>rclpy</depend>
<depend>custom_messages</depend>
<depend>geometry_msgs</depend>
<!--generated code-->
```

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

## References

### **Textbooks & Primary Academic Literature**

1. **Lynch, K. M., & Park, F. C. (2017)**. _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/)_. Cambridge University Press.

   - _Chapter 13: Wheeled Mobile Robots_ (Section 13.2: Omnidirectional Wheeled Mobile Robots, Inverse/Forward Kinematic Models, pp. 514–520; Section 13.4: Odometry Integration, pp. 546–548).

2. **White, E. (2011)**. _[Making Embedded Systems: Design Patterns for Great Software](https://www.oreilly.com/library/view/making-embedded-systems/9781449308889/)_. O'Reilly Media.

   - _Chapter 6: Communicating with Peripherals_ (Interrupt-driven architecture, CAN/Serial bus drivers, non-blocking timing, pp. 169–195).

3. **Di Natale, M. (2008)**. _[Understanding and using the Controller Area Network](https://inst.eecs.berkeley.edu/~ee249/fa08/Lectures/handout_canbus2.pdf)_. Center for Embedded Software Systems.

   - _Chapters 1–3: The CAN 2.0b Standard, Physical Layer Signaling, and Deterministic Arbitration Mechanisms_ (pp. 7–43).

### **CAN Bus Specifications & Technical Application Notes**

1. **Analog Devices. (2010)**. _[AN-1123: Controller Area Network (CAN) Implementation Guide](https://www.analog.com/en/resources/app-notes/an-1123.html)_ (App Note by Dr. Conal Watterson).

   - ISO 11898-1/2 Physical Medium Attachment, differential voltage levels (CANH/CANL), and isolated transceivers (ADM3051/ADM3053).

2. **Robert Bosch GmbH. (1991)**. _[CAN Specification Version 2.0, Part B](https://www2.etown.edu/wunderbot/DOWNLOAD/CAN%20Bus/can2spec_Bosch.pdf)_.

   - Data link layer specifications, bit stuffing, 29-bit extended frame structure, and error confinement rules.

3. **CAN in Automation (CiA)**. _[ISO 11898-1:2015](https://www.iso.org/standard/63648.html) & [ISO 11898-2:2016](https://www.iso.org/standard/67244.html) Standards_.

   - Physical layer, bit timing, sample point configuration, and CANopen application layer profiles.

### **Linux Kernel & Middleware Documentation**

1. **The Linux Kernel Documentation Project**. _[SocketCAN - Controller Area Network Protocol Family (_ _PF_CAN_ _)](https://docs.kernel.org/networking/can.html)_.

   - Berkeley socket interface for CAN, network device registration (`can0`), `can_raw` frame structure, and 1 Mbps SocketCAN configuration utilities (`ip link`).

2. **Open Source Robotics Foundation (OSRF)**. _ROS 2 Documentation ([Humble](https://docs.ros.org/en/humble/)/[Jazzy](https://docs.ros.org/en/jazzy/))_.

   - `rclpy` Node and Timer API specifications, `geometry_msgs/msg/Twist` interface, and multi-threaded executor patterns.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Omnidirectional kinematics teaching source](../source/slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: The course's matrix convention, wheel order, command path, and accompanying explanations.

2. **Soubun Tang (DCLab; `soubun72`)**. _[Legacy Custom ROS 2 Messages](https://github.com/c-lydia/2027_robot/tree/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages)_. Shared DCLab interfaces in the `2027_robot` checkout.

   - _`msg/EncoderFeedback.msg`_: the old `can_id`, `speed`, and `position` definition. The package maintainer is Soubun Tang, identified by `soubungit@gmail.com` (`soubun` / `soubun72`). This is the interface used by the omni-robot lesson.

3. **DCLab**. _[Legacy C++ CAN Driver Integration](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the `2027_robot` repository.

   - _`publish_encoder_feedback()`_: reads little-endian position and speed from the legacy 8-byte payload and publishes `/encoder_feedback`. The source-file commit records Lydia Chheng adding this repository copy; it does not establish original driver authorship. The host project's robot geometry is not adopted by the omni-robot lesson.
