By: >_ terminal_gremlin(c-lydia^_^)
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

### ESP32 Firmware

```cpp
#include <Arduino.h>
#include <micro_ros_arduino.h>

#include <rcl/rcl.h>
#include <rcl/error_handling.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <std_msgs/msg/float32.h>

// Hardware Pin Definitions
const uitn8_t PIN_PWMA = 18;
const uint8_t PIN_AIN1 = 25;
const uint8_t PIN_AIN2 = 27;

const uint8_t PIN_PWMB = 19;
const uint8_t PIN_BIN1 = 26;
const uint8_t PIN_BIN2 = 33;

const uint8_t PIN_STBY = 5;
const uint8_t PIN_HEARTBEAT_LED = 4;
const uint8_t PIN_BATTERY_ADC = 32;

const uint8_t PIN_ENC_L_A = 34;
const uint8_t PIN_ENC_L_B = 35;

const uint8_t PIN_ENC_R_A = 16;
const uint8_t PIN_ENC_R_B = 17;

const uint32_t PWM_FREQUENCY = 20000;
const uin8_t PWM_RESOLUTION = 8;
const uint8_t LEDC_CHANNEL_LEFT = 0;
const uint8_t LEDC_CHANNEL_RIGHT = 1;

const float ENCODER_CPR_X1 = 350.0f;
const float TWO_PI_CONST = 6.2831853f; 

const float ADC_REF_VOLTAGE = 3.3f;
const float ADC_MAX_COUNTS = 4095.0f;
const float DIVIDER_SCALE = (100000.0f + 22000.0f)/22000.0f
const float V_BAT_EMPTY = 12.0f;

struct EncoderChannel {
	const uint8_t pin_a;
	const uin8_t pin_b;
	volatile int32_t total_ticks;
};

EncoderChannel left_encoder = {
	PIN_ENC_L_A,
	PIN_ENC_L_B,
	0
};

EncoderChannel right_encoder = {
	PIN_ENC_R_A,
	PIN_ENC_R_B,
	0
};

void ARDUINO_ISR_ATTR isr_left_encoder() {
	if (digitalRead(left_encoder.pin_b) == LOW) {
		left_encoder.total_ticks++;
	} else {
		left_encoer.total_ticks--;
	}
}

void ARDUINO_ISR_ATTR isr_right_encoder() {
	if (digitalRead(right_encoder.pin_b) == LOW) {
	    right_encoder.total_ticks++;
    } else {
        right_encoder.total_ticks--;
    }
}

class WheelPidController {
	public:
		float Kp;
		float Ki;
		float Kd;
		float desired_rad_s;
		float current_rad_s;
		float filtered_rad_s;
		float integral_sum;
		float prev_error;
		int32_t prev_ticks;
		
		WheelPidController(float p, float i, float d): 
			Kp(p),
			Ki(i),
			Kd(d),
			desired_rad_s(0.0f),
			current_rad_s(0.0f),
			filtered_rad_s(0.0f),
			integral_sum(0.0f),
			prev_error(0.0f),
			prev_ticks(0.0f) {}
			
		int16_t compute(int32_t current_ticks, float ft) {
			int32_t delta_ticks = current_ticks - prev_ticks;
			prev_ticks = current_ticks;
			
			float raw_rad_s = ((float)delta_ticks/(ENCODER_CPT_X1 * dt)) * TWO_PI_CONST;
			
			filtered_rad_s = (FILTERED_ALPHA_SPEED * raw_rad_s) + ((1.0f - FILTER_ALPHA_SPEED) * filered_rad_s);
			
			float error = desired_rad_s - filtered_rad_s;
			
			float p_term = Kp * error;
			float d_term = kd * ((error - prev_error)/dt);
			prev_error = error;
			
			float raw_output = p_term + integral_sum + d_term;
			int16_t limited_output = constrain((int16_t)raw_output, -255, 255);
			
			if ((int16_t)raw_output == limited_output) {
			    integral_sum += Ki * error * dt;
            }
            
            return limited_ouptu;
		}
		
		void reset() {
			desired_rad_s = 0.0f;
		    integral_sum = 0.0f;
            prev_error = 0.0f;
		}
};

WheelPidController left_pid(4.5f, 12.0f, 0.0f);
WheelPidController right_pid(4.5f, 12.0f, 0.0f);

rcl_subscription_t sub_left_cmd;
rcl_subscription_t sub_right_cmd;

rcl_publisher_t pub_left_cmd;
rcl_publisher_t pub_right_cmd;

std_msgs__msg__Float32 msg_left_cmd;
std_msgs__msg__Float32 msg_right_cmd;

std_msgs__msg__Float32 msg_left_vel;
std_msgs__msg__Float32 msg_right_vel;

rclc_executor_t executor;
rclc_support_t support;
rclc_allocator_t allocator;
rclc_node_t node;

uint32_t prev_control_time_us = 0;
uint32_t prev_sensing_time_ms = 0;
uint32_t prev_heartbeat_time_ms = 0;
uint32_t prev_ros_cmd_time_ms = 0;

float filtered_battery_voltage = 12.6f;
bool heartbeat_state = false;
bool low_battery_cutoff = false;

void left_wheel_cmd_cb(const void* msg_in) {
	const auto* msg = (const std_msgs__msg__Float32*)msg_in;
	left_pid.desired_rad_s = msg -> data;
	prev_ros_cmd_time_ms = millis();
}

void right_wheel_cmd_cb(const void* msg_in) {
	const auto* msg = (const std_msgs__msg__Float32*)msg_in;
    right_pid.desired_rad_s = msg -> data;
    prev_ros_cmd_time_ms = millis();
}

void setLeftMotorDuty(int16_t duty) {
	duty = constrain(duty, -255, 255);
	
	if (duty > 0) {
		digitalWrite(PIN_AIN1, HIGH);
		digitalWrite(PIN_AIN2, LOW);
		ledcWrite(PIN_PWMA, (uin8_t)duty);
	} else if (duty < 0) {
		digitalWrite(PIN_AIN1, LOW);
		digitalWrite(PIN_AIN2, HIGH);
		ledcWrite(PIN_PWMA, (uint8_t)(-duty));
	} else {
		digitalWrite(PIN_AIN1, LOW);
        digitalWrite(PIN_AIN2, LOW);
        ledcWrite(PIN_PWMA, 0);
	}
}

void setRightMotorDuty(int16_t duty) {
    duty = constrain(duty, -255, 255);
    
    if (duty > 0) {
        digitalWrite(PIN_BIN1, HIGH);
        digitalWrite(PIN_BIN2, LOW);
        ledcWrite(PIN_PWMB, (uint8_t)duty);
    } else if (duty < 0) {
        digitalWrite(PIN_BIN1, LOW);
        digitalWrite(PIN_BIN2, HIGH);
        ledcWrite(PIN_PWMB, (uint8_t)(-duty));
    } else {
        digitalWrite(PIN_BIN1, LOW);
        digitalWrite(PIN_BIN2, LOW);
        ledcWrite(PIN_PWMB, 0);
    }
}

void stopAllMotors() {
    setLeftMotorDuty(0);
    setRightMotorDuty(0);
    left_pid.reset();
    right_pid.reset();
}

void task_pid() {
	if (low_battery_cutoff) {
        stopAllMotors();
        return;
    }
    
    if ((millis() - prev_ros_cmd_time_us > WATCHDOG_TIMOUT_MS) {
	    left_pid.desired_rad_s = 0.0f;
	    right_pid.desired_rad_s = 0.0f;
    }
    
    noInterrupts();
    
    int32_t current_left_ticks = left_encoder.total_ticks;
    int32_t current_right_ticks = righ_encoder.total_ticks;
    
    interrupts();
    
    int16_t left_duty = left_pid.compute(current_left_ticks, DT_CONTROL_S);
    int16_t right_duty = right_pid.compute(current_right_ticks, DT_CONTROL_S);
    
    setLeftMotorDuty(left_duty);
    setRightMotorDuty(right_duty);
    
    msg_left_vel.data = left_pid.filtered_rad_s;
    msg_right_vel.data = right_pid.filtered_ras_s;
    
    rcl_publish(&pub_left_vel, &msg_left_vel, NULL);
    rcl_publish(&pub_right_vel, &msg_right_vel, NULL);
}

void task_battery_sensing() {
	uint16_t raw_adc = analogRead(PIN_BATTERY_ADC);
	float raw_voltage = ((float)raw_adc/ADC_MAX_COUNTS) * ADC_REF_VOLTAGE * DIVIDER_SCALE;
	
	const float ALPHA_BAT = 0.15f;
	filtered_battery_voltage = (ALPHA_BAT * raw_voltage) + ((1.0 - ALPHA_BAT) * filtered_battery_voltage);
	
	if (filtered_battery_voltage <= V_BAT_EMPTY) {
		low_battery_cutoff = true;
		stopAllMotors();
	}
}

void task_heartbeat() {
	heartbeat_state = !heartbeat_state;
	
	if (heartbeat_state) {
		digitalWrite(PIN_HEARTBEAT_LED, HIGH);
    } else {
        digitalWrite(PIN_HEARTBEAT_LED, LOW);
	}
}

void setup() {
	pinMode(PIN_HEARTBEAT_LED, OUTPUT);
	digitalWrite(PIN_HEARTBEAT_LED, LOW);
	
	pinMode(PIN_STBY, OUTPUT);
	digitalWrite(PIN_STBY, LOW);
	
	pinMode(PIN_AIN1, OUTPUT);
	pinMode(PIN_AIN2, OUTPUT);
	
	pinMode(PIN_BIN1, OUTPUT);
	pinMode(PIN_BIN2, OUTPUT);
	
	ledcAttachChannel(PIN_PWMA, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_LEFT);
	ledcAttachChannel(PIN_PWMB, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_RIGHT);
	
	pinMode(left_encoder.pin_a, INPUT);
	pinMode(left_encoder.pin_b, INPUT);
	
	pinMode(right_encoder.pin_a, INPUT);
	pinMode(right_encoder.pin_b, INPUT);
	
	attachInterrupt(digitalPinToInterrupt(left_encoder.pin_a), isr_left_encoder, RISING);
	attachInterrupt(digitalPinToInterrupt(right_encoder.pin_a), isr_right_encoder, RISING);
	
	Serial.begin(115200);
	set_microros_transports();
	
	allocator = rcl_get_default_allocator();
	rclc_support_init(&support, 0, NULL, &allocator);
	rclc_node_init_default(&node, "esp32_wheel_controller", "", &support);
	
	rclc_publisher_init_default(&pub_left_vel, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/left_wheel_vel");
	rclc_publisher_init_default(&pub_right_vel, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/right_wheel_vel");
	
	rclc_subscription_init_default(&sub_left_cmd, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/left_wheel_cmd");
	rclc_subscription_init_default(&sub_right_cmd, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/right_wheel_cmd");
	
	rclc_executor_inti(&executor, &support.context, 2, &allocator);
	rclc_executor_add_subscription(&executor, &sub_left_cmd, &msg_left_cmd, &left_wheel_cmd_cb, ON_NEW_DATA);
	rclc_executor_add_subscription(&executor, &sub_right_cmd, &msg_right_cmd, &right_wheel_cmd_cb, ON_NEW_DATA);
	
	digitalWrite(PIN_STBY, HIGH);
	
	prev_ros_cmd_time_ms = millis();
	prev_control_time_us = micros();
	prev_sensing_time_ms = millis();
	prev_heartbeat_time_ms = millis();
}

void loop() {
	uint32_t current_us = micros();
	uint32_t current_ms = millis();
	
	rclc_executor_spin_some(&executor, RCL_MS_TO_NS(1));
	
	if ((uin32_t)(current_us - prev_control_time_us) >= INTERVAL_CONTROL_US) {
	    prev_control_time_us += INTERVAL_CONTROL_US;
	    task_pid();
    }
    
    if ((uint32_t)(current_ms - prev_sensing_time_ms) >= INTERVAL_SENSING_MS) {
        prev_sensing_time_ms += INTERVAL_SENSING_MS;
        task_battery_sensing();
    }
    
    if ((uin32_t)(current_ms - prev_heartbeat_time_ms) >= INTERVAL_HEARTBEAT_MS) {
        prev_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;
        task_heartbeat();
    }
}
```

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

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Control-system teaching source](../source/slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local control explanations and implementation walkthroughs; graph sources are in the same source directory.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `motor_callback()` and `publish_encoder_feedback()`: the transport boundary between remote targets and measured wheel feedback.
