By: >_ terminal_gremlin (c-lydia^-^)  
Chheng Lydiya

## Introduction to Control System and Open-Loop Motion Framework

### The Architecture of Control System

The robot turns a command into motion through four parts:

1. **Command:** the requested direction and drive level.
2. **Controller:** the ESP32 runs the program and sends control signals.
3. **Driver:** the H-bridge switches motor power.
4. **Plant:** the motors, wheels, and chassis being controlled.

![control system block.excalidraw](../figures/control_system_block.excalidraw.png)

### Open-Loop Control

In this lab, the program sets direction and PWM duty without measuring actual speed. This is **open-loop control**. The same duty can produce different speeds as battery voltage, load, or surface conditions change.

### Open-Loop and Closed-Loop Control

Closed-loop control uses measured motion to adjust the output. The encoder lesson introduces that measurement; here, the goal is to make the motors run in both directions and respond to duty changes.

## DC Motors and Inductive Loads

### Logic and Motor Power

As covered in the PWM lesson, GPIO pins send control signals; they do not power motors. Use the motor driver and the separate motor rail. Check motor stall current when choosing the driver and supply, especially when two motors share a channel.

### Speed, Load, and Current

Increasing PWM duty generally increases motor speed. Adding load slows the motor and increases current. A stalled motor can draw high current and overheat, so stop the test if the wheels cannot turn.

![dc motor speed torque curve](../figures/dc_motor_speed_torque_curve.png)

### Flyback Protection

Motor windings store energy. When switching interrupts their current, that energy needs a safe path. Use a suitable motor driver with the required current-recirculation protection and follow its wiring requirements.

## Solid-State H-Bridge Architecture and Switching Mechanics

### H-Bridge Direction Control

An H-bridge reverses the voltage across a motor to change direction. The driver handles the power switching; the ESP32 sets its direction and PWM inputs.

![h brdige](../figures/h_brdige.webp)

### Drive, Brake, and Coast

- **Forward/reverse:** apply motor power in either direction.
- **Brake:** the driver connects the motor terminals together to slow it.
- **Coast:** the driver stops driving and allows the motor to slow naturally.

The input combinations depend on the driver. Follow the module's truth table and the sketch's pin assignments.

### Shoot-Through and Dead Time

Turning on both switches in one bridge leg can short the supply. Integrated drivers handle switching timing according to their specifications. For this lab, use the driver's control inputs; transistor-level timing calculations are not needed.

### DCLab Motor Command Path

The lab's [legacy `MotorCommand` interface](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/MotorCommand.msg) connects the H-bridge discussion to the CAN-controlled robot:

- **This bench:** the ESP32 produces PWM and direction signals for the driver. Its duty command does not measure or regulate wheel speed.
- **Legacy lab driver:** [`motor_callback()`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) packages a CAN ID, a floating-point goal, and mode flags. The message exposes `voltagemode`, `speedmode`, and `positionmode`, with separate `stop` and `reset` fields. Select the mode expected by the board; the goal's meaning follows that mode.
- **Control location:** a ROS message carrying a speed target does not itself close the speed loop. The receiving controller must measure speed and adjust motor drive. The control-system lesson develops that local feedback calculation.

Use this lesson's [motor schematic](../figures/schematic.png) for the paired-motor bench wiring below. The lab's [expansion-board wiring notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt) describe a different arrangement with two TB6612 modules and a separate output channel for each motor. The two arrangements have different pin assignments and channel current requirements.

## Implementation: Motor Drive

### GA N20 Gearmotor and Driver Wiring

The robot uses four GA N20 gearmotors with two control channels:

- **Left pair:** wired in parallel to Channel A (`OUT1`, `OUT2`).
- **Right pair:** wired in parallel to Channel B (`OUT3`, `OUT4`).

Verify the actual motors' voltage and current ratings against the 6 V motor rail and driver. Keep the wheels clear of the bench for the first powered test.

![schematic](../figures/schematic.png)

### Firmware

```cpp
#include <Arduino.h>

// Motor Driver Channel A (Left Pair: Front Left + Rear Left Parallel)
const uint8_t PIN_PWMA = 18;          // Hardware PWM speed control
const uint8_t PIN_AIN1 = 25;          // Direction control logic 1
const uint8_t PIN_AIN2 = 27;          // Direction control logic 2

// Motor Driver Channel B (Right Pair: Front Right + Rear Right Parallel)
const uint8_t PIN_PWMB = 19;          // Hardware PWM speed control
const uint8_t PIN_BIN1 = 26;          // Direction control logic 1
const uint8_t PIN_BIN2 = 33;          // Direction control logic 2

// Driver Global Controls & Diagnostics
const uint8_t PIN_STBY = 5;           // Active-HIGH driver enable (Standby)
const uint8_t PIN_HEARTBEAT_LED = 4;   // 1 Hz heartbeat status LED
const uint8_t PIN_BATTERY_ADC = 32;    // Analog battery voltage divider input

// Hardware PWM Configuration (LEDC Peripheral)
const uint32_t PWM_FREQUENCY = 20000;  // 20 kHz ultrasonic PWM carrier frequency
const uint8_t PWM_RESOLUTION = 8;      // 8-bit duty resolution (0 - 255 counts)
const uint8_t LEDC_CHANNEL_LEFT = 0;   // Hardware LEDC channel index 0
const uint8_t LEDC_CHANNEL_RIGHT = 1;  // Hardware LEDC channel index 1

// ADC & Battery Sensing Calibration
const float ADC_REF_VOLTAGE = 3.30f;   // ESP32 ADC reference voltage
const float ADC_MAX_COUNTS = 4095.0f;  // 12-bit ADC full-scale counts
const float R1_KOHM = 100.0f;          // Upper divider resistor (100 kΩ)
const float R2_KOHM = 22.0f;           // Lower divider resistor (22 kΩ)
const float VOLTAGE_DIVIDER_RATIO = (R1_KOHM + R2_KOHM) / R2_KOHM; // K_inv = 5.545455

// Scheduler Timing Intervals
const uint32_t INTERVAL_MOTION_US = 10000;   // 10 ms: 100 Hz core control loop
const uint32_t INTERVAL_TELEMETRY_MS = 100;  // 100 ms: 10 Hz telemetry loop
const uint32_t INTERVAL_HEARTBEAT_MS = 1000; // 1 s: 1 Hz heartbeat status loop

uint32_t last_motion_time_us = 0;
uint32_t last_telemetry_time_ms = 0;
uint32_t last_heartbeat_time_ms = 0;

// Motor Duty Cycles & Directions
int16_t left_command_duty = 0;        // Target left duty (-255 to +255)
int16_t right_command_duty = 0;       // Target right duty (-255 to +255)
bool driver_enabled = false;          // Standby status flag

// Battery Telemetry State
float filtered_battery_voltage = 12.0f; // Low-pass filtered voltage

// Heartbeat LED State
bool heartbeat_state = false;

bool initMotorDriver() {
  // Configure Direction & Standby Control Pins as Digital Outputs
  pinMode(PIN_AIN1, OUTPUT);
  pinMode(PIN_AIN2, OUTPUT);
  pinMode(PIN_BIN1, OUTPUT);
  pinMode(PIN_BIN2, OUTPUT);
  pinMode(PIN_STBY, OUTPUT);

  // Assert initial safe state: Driver disabled (Standby LOW)
  digitalWrite(PIN_STBY, LOW);
  digitalWrite(PIN_AIN1, LOW);
  digitalWrite(PIN_AIN2, LOW);
  digitalWrite(PIN_BIN1, LOW);
  digitalWrite(PIN_BIN2, LOW);

  // Attach LEDC PWM channels to output pins
  bool left_pwm_ok = ledcAttachChannel(PIN_PWMA, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_LEFT);
  bool right_pwm_ok = ledcAttachChannel(PIN_PWMB, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_RIGHT);

  if (!left_pwm_ok || !right_pwm_ok) {
    return false;
  }

  // Set initial duty cycles to zero
  ledcWrite(PIN_PWMA, 0);
  ledcWrite(PIN_PWMB, 0);

  // Enable the driver by bringing STBY HIGH
  digitalWrite(PIN_STBY, HIGH);
  driver_enabled = true;

  return true;
}

// Low-level Channel A (Left Motor Pair) Drive Function
void setLeftMotorSpeed(int16_t duty_count) {
  // Constrain duty count to valid [-255, +255] range
  duty_count = constrain(duty_count, -255, 255);

  if (duty_count > 0) {
    // Forward Drive
    digitalWrite(PIN_AIN1, HIGH);
    digitalWrite(PIN_AIN2, LOW);
    ledcWrite(PIN_PWMA, static_cast<uint8_t>(duty_count));
  } else if (duty_count < 0) {
    // Reverse Drive
    digitalWrite(PIN_AIN1, LOW);
    digitalWrite(PIN_AIN2, HIGH);
    ledcWrite(PIN_PWMA, static_cast<uint8_t>(-duty_count));
  } else {
    // Active Brake Mode (Fast Decay)
    digitalWrite(PIN_AIN1, LOW);
    digitalWrite(PIN_AIN2, LOW);
    ledcWrite(PIN_PWMA, 0);
  }
}

// Low-level Channel B (Right Motor Pair) Drive Function
void setRightMotorSpeed(int16_t duty_count) {
  duty_count = constrain(duty_count, -255, 255);

  if (duty_count > 0) {
    // Forward Drive
    digitalWrite(PIN_BIN1, HIGH);
    digitalWrite(PIN_BIN2, LOW);
    ledcWrite(PIN_PWMB, static_cast<uint8_t>(duty_count));
  } else if (duty_count < 0) {
    // Reverse Drive
    digitalWrite(PIN_BIN1, LOW);
    digitalWrite(PIN_BIN2, HIGH);
    ledcWrite(PIN_PWMB, static_cast<uint8_t>(-duty_count));
  } else {
    // Active Brake Mode (Fast Decay)
    digitalWrite(PIN_BIN1, LOW);
    digitalWrite(PIN_BIN2, LOW);
    ledcWrite(PIN_PWMB, 0);
  }
}

// High-Level Open-Loop Chassis Drive Function
void driveRobot(int16_t left_duty, int16_t right_duty) {
  left_command_duty = left_duty;
  right_command_duty = right_duty;
  setLeftMotorSpeed(left_command_duty);
  setRightMotorSpeed(right_command_duty);
}

// Read and Filter Battery Voltage
void updateBatteryVoltage() {
  uint16_t raw_adc = analogRead(PIN_BATTERY_ADC);
  float raw_pin_voltage = (raw_adc / ADC_MAX_COUNTS) * ADC_REF_VOLTAGE;
  float instantaneous_battery_voltage = raw_pin_voltage * VOLTAGE_DIVIDER_RATIO;

  // Exponential Low-Pass Filter (alpha = 0.15)
  const float ALPHA = 0.15f;
  filtered_battery_voltage = (ALPHA * instantaneous_battery_voltage) + ((1.0f - ALPHA) * filtered_battery_voltage);
}

// 100 Hz Core Motion Control Task
void task_motion_control() {
  // Execute open-loop motion ramp sequence based on uptime (8-second total loop)
  uint32_t current_ms = millis();
  uint32_t cycle = (current_ms / 2000) % 4;

  switch (cycle) {
    case 0: // Forward Drive
      driveRobot(180, 180);
      break;
    case 1: // Reverse Drive
      driveRobot(-180, -180);
      break;
    case 2: // Spin Turn Left
      driveRobot(-150, 150);
      break;
    case 3: // Active Stop
      driveRobot(0, 0);
      break;
  }
}

// 10 Hz Telemetry Logging Task
void task_telemetry() {
  updateBatteryVoltage();

  // Output Key-Value formatted stream for Arduino Serial Plotter
	Serial.printf(
	  "L_Duty:%d,R_Duty:%d,V_Bat:%.2f,STBY:%d\n",
	   left_command_duty,
	   right_command_duty,
	   filtered_battery_voltage,
	   driver_enabled ? 1 : 0
	);
}

// 1 Hz Heartbeat LED Task
void task_heartbeat() {
  heartbeat_state = !heartbeat_state;
  digitalWrite(PIN_HEARTBEAT_LED, heartbeat_state ? HIGH : LOW);
}

void setup() {
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);

  Serial.begin(115200);
  delay(500);

  Serial.println("[SYSTEM] Initializing Robot Hardware...");

  if (!initMotorDriver()) {
    Serial.println("[FATAL ERROR] Motor Driver Initialization Failed!");
    while (true) {
      digitalWrite(PIN_HEARTBEAT_LED, HIGH);
      delay(100);
      digitalWrite(PIN_HEARTBEAT_LED, LOW);
      delay(100);
    }
  }

  // Anchor scheduler timebases
  uint32_t start_us = micros();
  uint32_t start_ms = millis();
  last_motion_time_us = start_us;
  last_telemetry_time_ms = start_ms;
  last_heartbeat_time_ms = start_ms;

  Serial.println("[SYSTEM] Motor Driver & Open-Loop Motion Controller Running.");
}

void loop() {
  uint32_t current_us = micros();
  uint32_t current_ms = millis();

  // 100 Hz Motion Control Task
  if ((uint32_t)(current_us - last_motion_time_us) >= INTERVAL_MOTION_US) {
    last_motion_time_us += INTERVAL_MOTION_US;
    task_motion_control();
  }

  // 10 Hz Telemetry Task
  if ((uint32_t)(current_ms - last_telemetry_time_ms) >= INTERVAL_TELEMETRY_MS) {
    last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;
    task_telemetry();
  }

  // 1 Hz Heartbeat Task
  if ((uint32_t)(current_ms - last_heartbeat_time_ms) >= INTERVAL_HEARTBEAT_MS) {
    last_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;
    task_heartbeat();
  }
}
```

### Calibration

#### Pre-power Check

- With all power disconnected, verify common ground between the ESP32, driver logic, and motor supply.
- Check for shorts and confirm that the wheels can turn freely.

#### Logic and Motor Rails

- Confirm Buck 1 is set to 5 V and Buck 2 to 6 V before connecting the loads.
- After connection, measure at the ESP32 `VIN` and driver `VM` to check that the rails remain near those values.

#### Open-Loop Motor Terminal Probing

- Measure across `OUT1` and `OUT2`, keeping the probes in the same positions.
- The voltage polarity should reverse when the commanded direction reverses. The average magnitude should generally increase with duty; it depends on the driver mode and load.

### Debugging

#### Probe STBY Pin Voltage

- For this sketch, `STBY` must be HIGH to enable the driver. If it reads 0 V, check `GPIO 5`, wiring, and initialization.

#### Probe Driver VM and GND Terminals

- If motor power is missing, check the inline fuse, Buck 2, and wiring.

#### Probe AIN1, AIN2, and PWMA Pins

- Check the pin assignments and direction signals. Check that the PWM average changes with the command.
- If inputs and supplies look correct but the motor does not run, disconnect power and inspect output wiring and motor connections before replacing parts.

## References

### **Textbooks & Primary Academic Literature**

1. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O'Reilly%20Making%20Embedded%20Systems%20(2011).pdf)_, O'Reilly Media, 2011.

   - _Chapters 4 and 6_: digital outputs, PWM, actuators, motors, and feedback; background for separating motor commands from driver hardware.

2. **Kevin M. Lynch and Frank C. Park**. _[Modern Robotics: Mechanics, Planning, and Control](https://hades.mech.northwestern.edu/images/7/7f/MR.pdf)_, Cambridge University Press, 2017.

   - _Chapter 11, especially Section 11.8_: motor torque generation and low-level actuator control; background for relating drive commands to mechanical response.

### **Hardware Specifications & Technical Application Notes**

1. **Espressif Systems**. _[ESP32 Technical Reference Manual: LED Control (LEDC) Peripheral](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/ledc.html)_, 2023.

   - _LEDC API in the linked page_: PWM attachment, frequency/resolution selection, and duty updates with `ledcAttach()` and `ledcWrite()` for motor-speed commands.

2. **Texas Instruments**. _[Motor Drivers Architecture and H-Bridge Applications](https://www.ti.com/product-category/motor-drivers/overview.html)_, Application Report SLVA130, 2021.

   - _Brushed-DC driver overview and linked design resources_: driver architectures, voltage/current selection, integrated protection, and current sensing for the H-bridge stage.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Motor-drive circuit diagram](../figures/schematic.png)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local hardware illustration used alongside the lesson's H-bridge and motor-control code.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `motor_callback()`: packing the goal and voltage, speed, position, stop, and reset flags for the legacy board interface.

3. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
