# Embedded Control and Mobile Robotics

By: `>_terminal_gremlin` (`c-lydia^_^`) — Chheng Lydia

## Contents

The course follows the path from an electrical signal to controlled robot motion: generating an output, measuring its effect, closing the feedback loop, and using that loop to reach a target pose.

## Part I — Signals, Motion, and Timing

Start with an LED, apply PWM to a motor, and then organize motion and telemetry into responsive tasks. A guided power setup supports the first motor experiment.

### 1. [Microcontrollers and Pulse-Width Modulation](microcontrollers-and-pwm/notes/Microcontroller%20%28MCU%29%20and%20Pulse-Width%20Modulation%20%28PWM%29.md)

- 1.1 Voltage, current, and logic levels
- 1.2 Ground references, return paths, and decoupling
- 1.3 GPIO, pin constraints, and floating inputs
- 1.4 PWM frequency, duty cycle, and ESP32 LEDC
- 1.5 The LED ramp: brightness and measured average voltage

### 2. [DC Motor Drive and Open-Loop Control](dc-motor-drive/notes/DC%20Motor%20Drive%2C%20Dual%20H-Bridge%20Mechanics%2C%20and%20Open%20Loop%20Control.md)

Before the first motor experiment, use a guided bench setup to verify the supply voltage, driver wiring, common ground, and current limit. Regulator selection and battery sensing are developed in Chapter 4.

- 2.1 Commands, physical response, and open-loop control
- 2.2 Motor speed, load, current, and inductive effects
- 2.3 H-bridge direction control and switching
- 2.4 Drive, brake, coast, and standby
- 2.5 Signed duty commands and observed motor behavior

### 3. [Embedded Software and Deterministic Multitasking](embedded-software/notes/Embedded%20Software%20and%20Deterministic%20Multitasking.md)

- 3.1 Blocking delays and responsive execution
- 3.2 Elapsed-time scheduling and timer rollover
- 3.3 Motion, telemetry, and heartbeat at different rates
- 3.4 Execution time, jitter, and missed updates
- 3.5 Serial throughput and the cost of printing

## Part II — Power, Measurement, and Communication

With outputs and task timing established, examine the power system and build a periodic battery monitor. Then measure wheel motion and exchange information without delaying the control loop.

### 4. [Power Architecture and Analog Battery Sensing](power-architecture-and-adc/notes/Power%20Architecture%2C%20Dual%20Buck%20Calibration%2C%20and%20Analog%20Battery%20Sensing.md)

- 4.1 Battery packs and regulator headroom
- 4.2 Separate logic and motor rails
- 4.3 Protection, grounding, and buck calibration
- 4.4 Voltage dividers, ADC readings, and battery-voltage reconstruction
- 4.5 Filtering: noise, response delay, and measurement accuracy
- 4.6 Scheduled battery monitoring using the timing techniques from Chapter 3

### 5. [Quadrature Encoders and Speed Measurement](quadrature_encoders/notes/Quadrature%20Encoders%2C%20Interrupts%2C%20and%20Speed%20Measurement.md)

- 5.1 Quadrature channels and direction
- 5.2 PPR, CPR, gearbox ratio, and calibration
- 5.3 GPIO interrupts and short interrupt handlers
- 5.4 Shared counts, critical sections, and coherent snapshots
- 5.5 Count differences, elapsed time, and signed wheel speed
- 5.6 Quantization noise and low-pass filtering

### 6. [Embedded Communication: UART, I2C, SPI, I2S, and CAN](communication-protocols/notes/Embedded%20Communication%20Protocols%20%28UART%2C%20I2C%2C%20SPI%2C%20I2S%2C%20and%20CAN%29.md)

- 6.1 UART framing, throughput, and loopback
- 6.2 I2C addressing, acknowledgements, and register transactions
- 6.3 SPI clock modes, chip select, and byte exchange
- 6.4 I2S sample timing, slots, and buffering
- 6.5 CAN differential signaling, termination, arbitration, and errors
- 6.6 From a received frame to a validated robot command

## Part III — Feedback and Robot Commands

Measured speed closes the motor loop. Kinematics then connects individual wheel motion to a body-velocity command, giving manual control a consistent interface.

### 7. [Control-System Fundamentals and Closed-Loop Speed Control](control_system/notes/Control%20System%20Fundamental%20and%20The%20Problem%20with%20Open-Loop.md)

- 7.1 Open-loop drift and the purpose of feedback
- 7.2 Motor step response, gain, and time constant
- 7.3 Discrete PI/PID control and sampling
- 7.4 Deadzone, saturation, and anti-windup
- 7.5 Gain tuning and measured response
- 7.6 Local wheel control, micro-ROS commands, and independent watchdogs

### 8. [Omnidirectional Kinematics and ROS 2](omni_kinematic/notes/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.md)

- 8.1 Forward, lateral, and rotational body motion
- 8.2 Wheel geometry and the inverse-kinematics matrix
- 8.3 Wheel order, command signs, and speed units
- 8.4 Acceleration limits and command timeouts
- 8.5 The ROS 2 and CAN path from body velocity to wheel commands

### 9. [Teleoperation and Software Stop](teleoperation/notes/Teleoperation.md)

- 9.1 Gamepad bytes and normalized stick positions
- 9.2 Radial deadzones, yaw filtering, and velocity scaling
- 9.3 Body-frame commands and diagonal speed limits
- 9.4 Button edges, stop behavior, and input timeout
- 9.5 UDP input, ROS callbacks, and periodic command publication

## Part IV — Pose, State, and Waypoint Following

Pose feedback tells us where the robot is. Application states decide when motion is permitted. Together, they allow a target pose to replace the joystick as the source of a velocity command.

### 10. [Odometry, IMU, and the TF Tree](odometry/notes/Odometry%2C%20IMU%2C%20and%20TF%20Tree.md)

- 10.1 Body and odometry frames
- 10.2 Wheel measurements and body-velocity estimation
- 10.3 IMU orientation, quaternion-to-yaw conversion, and continuous heading
- 10.4 Euler and midpoint pose integration
- 10.5 `map`, `odom`, `base_link`, and static sensor transforms
- 10.6 Feedback freshness and matching odometry/TF publication

### 11. [State Machines and System Execution](state_machine/notes/State%20Machines%2C%20Lifecycle%2C%20and%20System%20Execution.md)

- 11.1 States, events, guards, and transition actions
- 11.2 Manual-control states: `IDLE`, `TELEOP`, and `ESTOP`
- 11.3 Stop priority, neutral-input guards, and deliberate recovery
- 11.4 Application states and the ROS lifecycle distinction
- 11.5 Command ownership, callback timing, and watchdogs
- 11.6 State logic inside the ordinary manual-control node

### 12. [Autonomous Navigation and Waypoint Following](autonomous_navigation/notes/Autonomous%20Navigation%20and%20Waypoint%20Following.md)

- 12.1 Waypoint poses and terminal route entry
- 12.2 Gamepad selection of manual, auto, and E-stop modes
- 12.3 Pose feedback from the existing odometry-wheel encoder and IMU estimator
- 12.4 Position error, wrapped heading error, and proportional control
- 12.5 World-to-body transformation, velocity limits, and braking
- 12.6 Arrival, measured settling, and waypoint confirmation
- 12.7 Pause, resume, feedback faults, and route completion

## Reading and Reference Material

Each chapter connects the underlying model to focused implementation logic and observable behavior. Diagrams and worked examples accompany the relevant concepts; textbook, documentation, and code references are credited within the chapter.

Complete programs and package setup accompany the notes in `source/` or `firmware/`. The [course materials index](README.md) links the available handouts, slide decks, and reference files.
