By: `>_terminal_gremlin` (`c-lydia^_^`)
Chheng Lydia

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

### Signed Motor Command Logic

The separate reference is [motor_drive.ino](../firmware/motor_drive/motor_drive.ino). The central logic connects the model above to the measured output.

A signed duty combines two decisions in one value: sign chooses direction, and magnitude chooses PWM duty. Each side has its own command. In the circuit, left PWM/direction use 18/25/27, right use 19/26/33, and standby uses 5. Starting with standby disabled and both duties zero gives the output a defined initial condition.

| Signed command | Direction inputs | PWM magnitude |
| --- | --- | --- |
| Positive | IN1 HIGH, IN2 LOW | Absolute duty |
| Negative | IN1 LOW, IN2 HIGH | Absolute duty |
| Zero | Both LOW | Zero |

Clamp each command to `[-255, 255]`. Before changing the direction pins, write zero duty; then set direction and apply the new magnitude. For bench reversals, first command zero and let the wheels settle. Enable standby only after both channels have known outputs.

```text
bounded = clamp(requested_duty, -255, 255)
write PWM = 0
set direction from sign(bounded)
write PWM = abs(bounded)
```

The same output helper works for either side. Equal signs produce translation; opposite signs produce turning. Battery sensing, telemetry, and heartbeat still run independently. Duty is the quantity being controlled here; wheel speed remains a consequence of voltage, load, and friction until feedback is added.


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

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Motor-drive circuit diagram](../figures/schematic.png)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local hardware illustration used alongside the lesson's H-bridge and motor-control code.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `motor_callback()`: packing the goal and voltage, speed, position, stop, and reset flags for the legacy board interface.

3. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
