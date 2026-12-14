By: `>_terminal_gremlin` (`c-lydia^_^`)
Chheng Lydia

## Closed-Loop Speed Control and Motor Dynamics

### Open-Loop Drift

Identical PWM commands do not guarantee identical wheel speeds. Gearbox friction, manufacturing tolerances, tire loading, and surface conditions can differ between the two sides. Open-loop control sets the input without measuring the output, so it cannot correct those differences.

A regulated motor supply should hold its nominal voltage while input headroom and current capacity are adequate. Battery discharge does not automatically make a regulated $6\,\mathrm{V}$ rail fall; measure the rail under load to identify current limiting or supply sag.

![Illustrative unequal wheel speeds under identical PWM commands](../figures/open_loop_drift.png)

*Figure 1. Synthetic wheel-speed responses to the same PWM input. Different motor gains and time constants produce different steady speeds and response times.*

### Close the Feedback Loop

Each wheel controller compares a target speed with its measured speed, then adjusts PWM effort to reduce the error. Check motor and encoder signs before raising gains: positive drive must produce positive measured speed in the chosen robot-forward convention.

![Wheel-speed feedback loop with encoder measurement](../figures/feedback_loop.png)

*Figure 2. One local speed loop per wheel. Load and friction disturb the plant; encoder feedback allows the controller to respond.*

### Step Response: Gain and Time Constant

Approximate the motor and load near a fixed operating point with a first-order model:

$$P(s)=\frac{\Delta\omega(s)}{\Delta u(s)}=\frac{K}{\tau s+1}.$$

Here $u$ is a PWM command in counts, $\omega$ is wheel speed in $\mathrm{rad/s}$, $K$ is the steady speed gain in $(\mathrm{rad/s})/\mathrm{count}$, and $\tau$ is the time constant in seconds. The ideal response to a step at $t_0$ is

$$\Delta\omega(t)=K\Delta u\left(1-e^{-(t-t_0)/\tau}\right),\qquad t\geq t_0.$$

Estimate the gain from the final speed change:

$$K=\frac{\Delta\omega_{\mathrm{ss}}}{\Delta u}.$$

The response reaches $1-e^{-1}\approx63.2\%$ of its final change at $t=t_0+\tau$. Measure the elapsed time from the step onset, not from the start of the recording.

![First-order motor step response and the 63.2 percent time-constant marker](../figures/step_response.png)

*Figure 3. Illustrative input step from 0 to 180 counts, final speed change $12\,\mathrm{rad/s}$, and $\tau=0.25\,\mathrm{s}$. This ideal model omits deadzone. Its gain is $K=12/180\approx0.0667\,(\mathrm{rad/s})/\mathrm{count}$.*

Log timestamp, applied PWM, and both measured speeds at the control sampling rate. Identify each wheel and direction separately under a repeatable load. If friction dominates a start-from-rest test, use small steps around an already moving operating point.

### Deadzone and Saturation

Static friction can prevent rotation below a starting threshold $u_{\mathrm{dead}}$. The threshold is wheel-, direction-, and load-dependent. A value of 45 counts is only an illustrative example; do not confuse a count command $u$ with the normalized duty fraction $D=u/255$.

The applied effort is also limited:

$$u=\operatorname{clip}(u_{\mathrm{raw}},-255,255).$$

![Illustrative static deadzone and actuator saturation](../figures/deadzone_saturation.png)

*Figure 4. A synthetic deadzone of $\pm45$ counts and output saturation at $\pm255$ counts. Real gearmotors can have different starting and stopping thresholds.*

## Discrete PI and PID Control

### Estimate Wheel Speed

For a signed count difference $\Delta N$ over elapsed time $\Delta t$,

$$\omega=\frac{2\pi\Delta N}{\mathrm{CPR}\,\Delta t}.$$

Use decoded counts per **wheel** revolution, including the gearbox and the selected x1/x2/x4 decoding method. With the illustrative $\mathrm{CPR}=350$ and $\Delta t=0.010\,\mathrm{s}$, one additional count changes the estimate by about $1.80\,\mathrm{rad/s}$.

A first-order smoothing filter is

$$\hat{\omega}[k]=\alpha\omega_{\mathrm{raw}}[k]+(1-\alpha)\hat{\omega}[k-1].$$

![Encoder speed quantization, filtering, and differentiated noise](../figures/encoder_quantization.png)

*Figure 5. Synthetic constant speed with a 10 ms count window and $\alpha=0.25$. Filtering reduces ripple but adds delay. Differentiation magnifies count-to-count changes.*

### The Controller Equations

Define the error using a consistent sign and unit:

$$e[k]=\omega^{*}[k]-\hat{\omega}[k].$$

The discrete parallel PID controller is

$$u_{\mathrm{raw}}[k]=K_p e[k]+I[k]+K_d\frac{e[k]-e[k-1]}{\Delta t}.$$

- **Proportional action:** $K_p e[k]$ reacts to the current error.
- **Integral action:** $I[k+1]=I[k]+K_i e[k]\Delta t$ accumulates error when integration is allowed.
- **Derivative action:** $K_d(e[k]-e[k-1])/\Delta t$ reacts to error changes and amplifies measurement noise.

Start with PI control, setting $K_d=0$. With PWM effort in counts and speed in $\mathrm{rad/s}$, $K_p$ has units $\mathrm{count}/(\mathrm{rad/s})$ and $K_i$ has units $\mathrm{count}/\mathrm{rad}$.

![Simulated P-only and PI response to an added load](../figures/pi_load_response.png)

*Figure 6. Illustrative plant $K=0.08$ and $\tau=0.25\,\mathrm{s}$, sampled every 10 ms. A disturbance subtracting $3\,\mathrm{rad/s}$ from the plant equilibrium starts at 3 s. The example gains $K_p=25$ and $K_i=100$ belong to this simulation; they are not recommended hardware settings.*

### Sampling at 100 Hz

The design target is $f_s=100\,\mathrm{Hz}$, so the nominal period is

$$\Delta t=\frac{1}{f_s}=0.010\,\mathrm{s}.$$

Use the actual elapsed interval in the speed estimate. Measure task execution time and jitter; a nominal scheduler interval alone does not guarantee a deadline. Keep serial waits and telemetry publication outside the fast control task.

### Anti-Windup

At a saturated actuator, additional integral growth cannot produce additional motor effort. Stored error can delay recovery after a target or load change. A direction-aware conditional rule permits integration when the output is within bounds or when the error helps leave saturation:

$$I[k+1]=\begin{cases}
I[k]+K_i e[k]\Delta t,&\text{if } |u_{\mathrm{raw}}[k]|\leq255,\\
I[k]+K_i e[k]\Delta t,&\text{if } u_{\mathrm{raw}}[k]>255\text{ and }e[k]<0,\\
I[k]+K_i e[k]\Delta t,&\text{if } u_{\mathrm{raw}}[k]<-255\text{ and }e[k]>0,\\
I[k],&\text{otherwise}.
\end{cases}$$

Recompute the effort after updating the integral, clamp the floating-point value, then convert it to an integer. Reset the integral when output is inhibited by a timeout or fault.

![Simulated recovery with and without conditional anti-windup](../figures/anti_windup.png)

*Figure 7. The synthetic motor can reach at most $20.4\,\mathrm{rad/s}$ at 255 counts. The target is initially unreachable at $30\,\mathrm{rad/s}$, then drops to $10\,\mathrm{rad/s}$ at 3 s. Conditional integration prevents the large stored error seen without anti-windup.*

### Manual PI Tuning

1. Set $K_i=K_d=0$. Increase $K_p$ gradually, then reduce it if oscillation appears.
2. Add $K_i$ slowly to reduce steady error without producing slow hunting.
3. Keep $K_d=0$ initially because derivative action magnifies encoder quantization noise.
4. Test both directions, several reachable targets, and repeatable loads. Record error, overshoot, settling time, and saturation.

## System Architecture

### Local Feedback and Remote ROS 2 Commands

The ESP32 closes the wheel-speed loops locally at the chosen 100 Hz rate. The host sends targets at a nominal 20 Hz and consumes measured telemetry. Network jitter and buffering should not set the timing of the inner loop.

![ROS 2 host, Agent, micro-ROS client, and local motor control](../figures/system_architecture.png)

*Figure 8. Commands flow from the ROS 2 host through the Agent to the MCU; measured wheel speeds return as telemetry. Control continues locally between messages.*

![Separate control, command, and telemetry timing](../figures/loop_timing.png)

*Figure 9. Design schedule with five local updates per nominal 50 ms host interval. Real message arrivals can jitter; the MCU holds the latest valid target until a new command or timeout.*

### DCLab Source: Targets and Measured Feedback

The [legacy lab driver](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) provides a concrete comparison with this lesson's micro-ROS implementation:

- **Target:** [`MotorCommand.msg`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/MotorCommand.msg) carries `goal` and mode flags. `motor_callback()` encodes that request and sends it to the configured board ID.
- **Measurement:** [`EncoderFeedback.msg`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/EncoderFeedback.msg) returns `position` and `speed` identified by `can_id`. `publish_encoder_feedback()` reads the two values from the received frame.
- **Local control:** the CAN bridge handles transport. It does not contain the PI loop derived here. In this lesson the ESP32 firmware owns that loop; a DCLab motor board may own its own loop when configured for speed control.
- **Timing:** a target update rate and a feedback arrival rate do not establish the internal controller's sample period. Use the actual board configuration when moving the controller off the bench MCU, and retain a command-timeout policy at the output controller.

### Command Timeout Watchdog

Maintain separate freshness timestamps for independently commanded wheels. Reject non-finite and out-of-range commands without refreshing those timestamps. If either command is older than $500\,\mathrm{ms}$, or another stop condition is active, inhibit both motor outputs and clear controller integrators.

![Command watchdog states and fault-stop transitions](../figures/command_watchdog.png)

*Figure 10. Intended watchdog behavior. With checks every 10 ms and a strict age comparison $>500\,\mathrm{ms}$, detection occurs by about 510 ms plus scheduling jitter. Output inhibition and mechanical stopping are different events.*

One active topic must not keep a stale command on the other wheel alive. Test by stopping each command stream independently, then disconnecting the Agent. Require fresh commands before re-enabling the drive.

## Micro-ROS

### Why Micro-ROS is Complicated

Micro-ROS bridges the resource-constrained of microcontrollers and the rich distributed computing environment of ROS 2. Behind its API, there's a multi-layered architecture

![micro-ROS middleware architecture](../figures/microros.png)
#### Challenges

1. **Cross-Compilation Toolchains:** building ROS 2 code for host Linux targets `x86_64` using `gcc` or `g++`. Building for the ESP32 requires the `xtensa-esp32-elf-gcc` cross-compiler targeting the LX6 architecture.
2. **Type Support Generation:** standard ROS 2 uses Python scripts during `colcon build` to compile IDL files (`.msg`, `.srv`) into C code. Micro-ROS must pre-compile these static type-supports into target binary headers.
3. **Memory Allocation:** ROS 2 dynamically allocates memory on PCs. Micro-ROS requires bounded, deliberately configured memory allocation in embedded microcontrollers.

### Building Micro-ROS Agent (Host PC Side)

The Micro-ROS Agent acts as a bridge between the micro XRCE-DDS client on the ESP32 and the full ROS 2 DDS network on your computer.

#### Method 1: Docker Execution

Using the official pre-built Docker container avoids building ROS 2 dependencies on your host machine

```bash
# Run micro-ROS agent over USB serial
docker run -it --rm -v /dev:/dev --privileged --net=host microros/micro-ros-agent:humble serial --dev /dev/ttyUSB0 -b 115200
```

#### Method 2: Build From Source (`colcon` and `micro_ros_setup`)

Building from source allows native integration into your host ROS 2 workspcae

##### Create a ROS 2 Workspace 

```bash
mkdir -p ~/microros_ws/src
cd ~/microros_ws/src
```

##### Clone the `micro_ros_setup` Package

```bash
git clone -b humble https://github.com/micro-ROS/micro_ros_setup.git
```

##### Install Dependencies and Build the Setup Package

```bash
cd ~/microros_ws
sudo apt update
rosdep update
rosdep install --from-paths src --ignore-src -y
colcon build
source install/local_setup.bash
```

##### Create and Build the Agent Workspace

```bash
# Create the agent environment
ros2 run micro_ros_setup create_agent_ws.sh

# Build the agent binaries
ros2 run micro_ros_setup build_agent.sh

# Source the completed workspace
source install/local_setup.bash
```

##### Run the Native Agent

```bash
ros2 run micro_ros_agent micro_ros_agent serial --dev /dev/ttyUSB0 -b 115200
```

### Build Micro-ROS for ESP32

#### Method 1: Precompiles `micro_ros_arduino` Library

For standard message (`std_msgs`, `geometry_msgs`, `sensor_msgs`), use the precompiled library:

1. Download the latets release `.zip` from [micro_ros_arduino](https://github.com/micro-ROS/micro_ros_arduino/releases)
2. Open Arduino IDE -> Sketch -> Include Library -> Add .ZIP Library...
3. Select your ESP32 board in Tools -> Board -> ESp32 Dev Module

#### Medthod 2: Generating Custom Static Libraries for Arduino (`docker`)

If yoru project requires custom `.msg` or `.srv` files, build a custom precompiled `libmicroros.a` using Docker

```bash
# create a workspace folder for custom build
mkdir -p ~/microros_arduino_builder
cd ~/microros_arduino_builder

# clone the micro_ros_arduino respository
git clone -b humble https://github.com/micro-ROS/micro_ros_arduino.git

# Add your custom ROS 2 message packages into extra_packages/
cp -r /path/to/your_custom_msgs micro_ros_arduino/extra_packages/

# Run the Docker builder container for ESP32
docker run -it --rm -v $(pwd)/micro_ros_arduino:/project microros/micro_ros_arduino_builder:humble -p esp32

# The build outputs an updated libmicroros.a library inside micro_ros_arduino/src/esp32/
```

#### Method 3: ESp-IDF Integration (`micro_ros_esidf_component`)

For projects using native Espressif ESP-IDF instead of Arduino

```bash
# clone the component into your ESP-IDF project components directory
cd ~/esp/idf_projects/components
git clone -b humble https://github.com/micro-ROS/micro_ros_espidf_component.git

# Configure target and build
idf.py set-target esp32
idf.py menuconfig # Select Micro-ROS transport (UART, WiFi UDP)
idf.py build
```

### Debugging

#### `Permission denied: '/dev/ttyUSB0'

- **Cause:** Linux user is not in the `dialout` group for serial hardware access
- **Solution:**

```bash
sudo usermod -aG dialout $USER
# reboot
```

#### Agent Fails to Connect or Transport Timeout

- **Cause:** baud rate mismatch between ESp32 `Serial.begin(115200)` and agent command line `-b 115200`, or hardware serial pin conflict
- **Solution:** ensure baud rates match exactly and no other process is holding the `/dev/ttyUSB0` port open

#### `RCL_RET_INSUFFICIENT_CAPACITY` or Executor Crash

- **Cause:** the micro-ROS executor was initialized with fewer handles than the subscriptions and timers added
- **Solution:** ensure `rclc_executor_init` handle count matches your total subscriptions and timers

```cpp
// if you have 2 subscribers and 1 timer, total handles = 3
rclc_executor_init(&executor, &support.context, 3, &allocator);
```

## Implementation

### Wheel Control Logic

The separate reference is [wheel_controller_draft.cpp](../source/reference/wheel_controller_draft.cpp). The central logic connects the model above to the measured output.

The feedback loop joins two earlier pieces: an encoder estimates speed, and signed duty drives the motor. Each wheel has its own error and controller history. The existing scheduler, coherent count snapshot, and battery cutoff remain part of the path from measurement to output.

Each wheel command has its own reception time. Both must have arrived and be no older than 500 ms for motion to remain permitted. A shared timestamp would let one active publisher hide the other wheel's missing command. A fault therefore inhibits both outputs and clears both integrators.

```text
if battery fault OR either wheel command missing or expired:
    force both motor outputs to zero
    clear integrators and refresh count/time baselines
else:
    snapshot encoder counts and elapsed time
    estimate and filter each wheel speed
    calculate each controller output
    apply signed, saturated motor duty
```

With PI control (`Kd = 0`), `error = desired_rad_s - measured_rad_s` contributes both an immediate correction and an accumulated correction. Duty saturates at `[-255, 255]`. Conditional integration allows the accumulator to grow only while unsaturated or while the error pulls output back toward the allowed range. Clearing history after a stop prevents an old accumulated error from becoming a restart surge.

Publish measured speed on `/left_wheel_vel` and `/right_wheel_vel` at a slower telemetry rate. Register the two command subscriptions with the micro-ROS executor, check initialization results, and keep executor polling bounded so it does not starve the control task. A zero setpoint alone is not the watchdog action: explicitly inhibit the motor output.

The separately retained historical controller draft contains incomplete declarations and known defects, including a shared command timestamp. It records the previous example and is not a validated uploadable solution. The behavior described here is the basis for comparison.


### Testing

Once the micro-ROS agent is active on the Host PC (`/dev/ttyUSB0` at `115200` baud), verify system integration using standard ROS 2 CLI tools

#### Verify Active Topics

```bash
ros2 topic list
```

Expected Output:

```bash
/left_wheel_cmd
/left_wheel_vel
/right_wheel_cmd
/right_wheel_vel
```

#### Send Wheel Speed Commands

```bash
# Command left wheel to spin at 10.0 rad/s
ros2 topic pub -r 10 /left_wheel_cmd std_msgs/msg/Float32 "data: 10.0"
```
#### Echo Wheel Telemetry

```bash
ros2 topic echo /left_wheel_vel
```

#### Verify Safety Watchdog Timeout

Stop one command publisher with `Ctrl + C` while the other continues. Verify that the implemented watchdog inhibits both outputs after command age exceeds $500\,\mathrm{ms}$, within one control period plus measured jitter. Repeat for the other wheel and for an Agent disconnect. Measure mechanical stopping separately; verify each check on the integrated controller.

## References

### **Textbooks & Primary Academic Literature**

1. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O%27Reilly%20Making%20Embedded%20Systems%20(2011).pdf)_, O'Reilly Media, 2011.

   - _Chapters 5–6_: interrupt scheduling, watchdogs, motor interfaces, position sensing, and PID control; background for local feedback and command handling.

2. **Karl Johan Astrom and Richard M. Murray**. _[Feedback Systems: An Introduction for Scientists and Engineers](https://www.cds.caltech.edu/~murray/books/AM05/pdf/am08-complete_22Feb09.pdf)_, Princeton University Press, 2008.

   - _Chapter 10, Sections 10.1–10.5_ (pp. 293–312): PI/PID structure, tuning, actuator saturation, integrator windup, and discrete implementation.

### **Hardware Specifications & Technical Application Notes**

1. **Espressif Systems**. _[ESP32 Technical Reference Manual: General Purpose Timers & GPIO Interrupts](https://documentation.espressif.com/esp32_technical_reference_manual_en.pdf)_, 2023.

   - _Timer Group and GPIO peripheral sections_: counter configuration, alarms, interrupt routing, and GPIO edge detection for periodic control and encoder capture.

### **Software & Middleware Documentation**

1. **eProsima & Open Source Robotics Foundation**. _[micro-ROS XRCE-DDS Middleware Architecture Specification](https://github.com/micro-ROS/micro-ros.github.io/blob/master/_docs/concepts/middleware/Micro_XRCE-DDS/index.md)_, 2022.

   - _Middleware architecture_: the MCU client and host agent, DDS connectivity, transport choices, and resource constraints on embedded devices.

2. _[eProsima Micro XRCE-DDS Documentation: Client/Agent protocol specifications and memory management guidelines](https://github.com/eProsima/Micro-XRCE-DDS-Client)_.

   - _Client implementation and configuration_: sessions, reliable/best-effort streams, transport profiles, and buffer sizing for constrained-memory communication.

3. _[Espressif Documentation Platform: ESP32 GPIO, UART, and FreetRTOS task scheduling](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html)_.

   - _GPIO API in the linked page_: pin capabilities, input/output configuration, pull resistors, and interrupt service registration for encoder inputs.

4. _[micro-ROS Official Setup Manuals: `micro_ros_setup` and `micro_ros_arduino` build scripts (`github.com/micro-ROS`)](https://github.com/micro-ROS/micro_ros_arduino)_.

   - _Arduino library setup and static-library builds_: supported boards, example sketches, transport configuration, and rebuilding with custom message packages.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Control-system teaching source](../source/slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local control explanations and implementation walkthroughs; graph sources are in the same source directory.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `motor_callback()` and `publish_encoder_feedback()`: the transport boundary between remote targets and measured wheel feedback.
