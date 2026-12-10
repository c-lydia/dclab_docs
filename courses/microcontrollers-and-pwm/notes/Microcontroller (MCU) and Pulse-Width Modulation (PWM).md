By: >_ terminal gremlin (c-lydia ^-^)  
Chheng Lydiya

## Why Control System needs Electronics

The ESP32 reads sensors and sends control signals. Motors need a separate power supply and driver because GPIO pins cannot supply motor current.

### The Current and Voltage Gap

Use GPIO pins for signals and small loads such as an LED with a resistor. Never connect a motor directly to a GPIO: motor current and switching voltage spikes can damage the board.

![i and v.excalidraw](../figures/i_and_v.excalidraw.png)

### Logic Level Domains and Signal Translation

The robot uses several supply voltages:

- **3.3 V:** ESP32 GPIO signals. Do not feed a 5 V signal directly into an ESP32 input; use a suitable divider or level shifter.
- **5 V:** the DevKit supply input and some sensors. Check sensor signal levels separately from their supply voltage.
- **6 V:** the motor supply, connected through the motor driver.
- **14.8 V nominal, 16.8 V fully charged:** the 4S battery pack, connected to the buck regulators.

### Grounding, Return Paths, and Decoupling

Connect the ESP32, sensors, and motor drivers to a common ground so their signals share the same reference. Route motor power and return wires through the power terminals, not through breadboard tracks. Keep them short and use wire sized for the motor current. Place supply capacitors close to the devices they support.

## Microcontroller Architecture and Peripheral Hardware

A microcontroller combines a processor, memory, and hardware peripherals in one chip. In these lessons, the ESP32 uses GPIO to read or write signals, PWM to control outputs, ADC to measure voltage, and UART to send readings to the computer.

![esp architecture.excalidraw](../figures/esp_architecture.excalidraw.png)

### GPIO Matrix and Pin Constraints

Use the pin assignments in the lab and check the pinout for your board. These notes use the original ESP32 DevKit:

- `GPIO 34–39` are input-only and have no internal pull-up or pull-down resistors; not all are exposed on every board.
- Boot pins affect startup. Avoid changing their wiring without checking the board documentation.
- Pins used for flash or other board functions may be unavailable for general use.

### Floating Inputs and Pull-up or Pull-down Selection

An unconnected input can change unpredictably. A pull resistor gives it a default state:

- `INPUT_PULLUP`: normally HIGH; a switch to ground makes it LOW.
- `INPUT_PULLDOWN`: normally LOW; a switch to 3.3 V makes it HIGH.

Use an external resistor on pins without internal pulls.

## Pulse-Width Modulation and LEDC

PWM switches an output on and off repeatedly. Changing the fraction of time it stays on changes LED brightness or the drive applied through a motor driver.

### PWM waveform

- **Frequency:** how many cycles occur each second. This lab uses 20 kHz.
- **Duty cycle:** the fraction of each cycle spent HIGH: $D=\frac{T_{\mathrm{ON}}}{T}$. A 50% duty cycle is on for half the cycle.
- **Average voltage:** for an ideal signal switching between 0 V and $V_{\mathrm{HIGH}}$, $V_{\mathrm{avg}} = D \cdot V_{\mathrm{HIGH}}$. At 50% duty and 3.3 V HIGH, the average is about 1.65 V.

![pwm waveform](../figures/pwm_waveform.png)

### ESP32 LEDC (LED Control) Hardware Peripheral

LEDC generates PWM in hardware while your program does other work. Configure the output pin, frequency, and resolution, then write the duty value. The sketch uses 8-bit resolution: values from 0 to 255, with larger values producing a higher duty cycle.

### DCLab PWM and GPIO Sources

The same duty-cycle idea appears in the lab's [legacy PWM interface](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/PwmCommand.msg) and [Controller board example](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/examples/ControllerBoard/ControllerBoard.ino):

- **Local PWM:** this lesson writes an 8-bit LEDC duty, from 0 to 255, directly on the ESP32.
- **DCLab Controller board:** four requested duty values use the range 0 to 1. In the [legacy driver's `pwm_command_callback()`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp), each value is clamped and encoded on a 0–16383 scale. A duty of 0.5 means 50% in either interface; the transmitted count and physical PWM frequency are different settings.
- **GPIO wiring:** the lab's [ESP32 expansion wiring notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt) show 3.3 V logic, separate load supplies, and divided 5 V inputs. This is a separate board design with its own pin map; the bench firmware below uses this lesson's assignments.

The linked Arduino library is version 2.1.1. Its documentation identifies Controller PWM frames as unchanged from V1; its newer motor and encoder examples use a different protocol from the legacy driver used later in this course.

## How to test hardware

### How to use Multimeter

- **Continuity, power off:** check ground connections and look for shorts between supply and ground.
- **Resistance, power off:** check resistor values; measure components separately when other circuit paths could affect the reading.
- **DC voltage, power on:** check the supply rails and observe the PWM output's average voltage.

### Measuring PWM

A multimeter in DC voltage mode usually shows an approximate average of PWM. It cannot show the pulse shape or confirm the frequency; those need an oscilloscope. The reading may lag while duty changes.

## Implementation: PWM Generation

### How to wire components

1. Insert the ESP32 DevKit into the breadboard, straddling the center divider so pins on opposite sides do not short together
2. Locate `GPIO 18` and `GND` on the ESP32 pinout diagram
3. Connect the $330 \Omega$ current-limiting resistor from `GPIO 18` to an unused breadboard row
4. Insert the LED: connect the longer lead (Anode, $+$) to the resistor row, and connect the short lead with the flat edge (Cathode, $-$) to the `GND` rail
5. Connect a black jumper wire from the breadboard `GND` rail to the ESP32 `GND` pin

![led circuit](../figures/led_circuit.png)

### Pre-Power Test (for Safety)

Keep USB and other power disconnected during these checks:

1. Check continuity between the ESP32 `GND` pin and the breadboard ground rail.
2. Check that the LED has its 330 Ω series resistor and the correct polarity.
3. Check for accidental shorts between `3V3` and `GND`. Investigate a persistent near-zero resistance before applying power; board resistance readings can change as capacitors charge.

### Firmware

Open Arduino IDE, select **Tools > Board > esp32 > ESP32 Dev Module**, and upload the following firmware sketch:

```cpp
#include <Arduino.h>

// Hardware pin and LEDC configuration constants
const uint8_t PWM_OUTPUT_PIN = 18;       // GPIO connected to the LED or driver input
const uint32_t PWM_FREQUENCY = 20000;    // 20 kHz ultrasonic PWM carrier
const uint8_t PWM_RESOLUTION = 8;        // 8-bit duty resolution: 0-255 counts
const uint8_t LEDC_CHANNEL = 0;           // Hardware LEDC channel index

// Non-blocking acceleration ramp timing
const uint32_t RAMP_INTERVAL_MS = 20;    // Update duty every 20 ms: 50 Hz ramp loop

// PWM state variables
uint8_t current_duty_count = 0;           // Current PWM duty value: 0-255
int8_t ramp_direction = 1;                // +1 accelerates, -1 decelerates

// Initialize the ESP32 LEDC hardware PWM peripheral
bool initHardwarePWM() {
  return ledcAttachChannel(
    PWM_OUTPUT_PIN,
    PWM_FREQUENCY,
    PWM_RESOLUTION,
    LEDC_CHANNEL
  );
}

// Write an 8-bit duty value to the PWM output
void setHardwarePWM(uint8_t duty_count) {
  ledcWrite(PWM_OUTPUT_PIN, duty_count);
}

// Arduino initialization function
void setup() {
  // Start the USB serial console for diagnostics
  Serial.begin(115200);
  delay(500); // Allow the serial interface to initialize

  // Configure the PWM output pin
  pinMode(PWM_OUTPUT_PIN, OUTPUT);
  digitalWrite(PWM_OUTPUT_PIN, LOW);

  Serial.println("PWM DRIVER");

  // Initialize the hardware LEDC PWM peripheral
  if (!initHardwarePWM()) {
    Serial.println("[FATAL ERROR] Failed to initialize LEDC hardware");

    // Stop here if PWM initialization fails
    while (true) {
      delay(1000);
    }
  }

  // Start with the output disabled
  setHardwarePWM(0);

  Serial.printf(
    "[STATUS] Hardware LEDC Peripheral Initialized\n"
    "GPIO Pin: %u\n"
    "Frequency: %lu Hz\n"
    "Resolution: %u-bit\n",
    PWM_OUTPUT_PIN,
    PWM_FREQUENCY,
    PWM_RESOLUTION
  );

  Serial.println("[STATUS] Starting non-blocking acceleration ramp");
}

// Main Arduino loop
void loop() {
  // This timestamp allows the loop to remain non-blocking
  static uint32_t previous_ramp_time_ms = 0;

  const uint32_t current_time_ms = millis();

  // Unsigned subtraction remains correct when millis() rolls over
  if ((uint32_t)(current_time_ms - previous_ramp_time_ms) >=
      RAMP_INTERVAL_MS) {

    // Advance on the intended timing grid instead of resetting to current time
    previous_ramp_time_ms += RAMP_INTERVAL_MS;

    // Apply the current duty value to the hardware PWM peripheral
    setHardwarePWM(current_duty_count);

    // Reverse direction at the endpoints of the ramp
    if (current_duty_count == 255) {
      ramp_direction = -1; // Begin deceleration
    } else if (current_duty_count == 0) {
      ramp_direction = 1;  // Begin acceleration
    }

    // Update the duty count without allowing unsigned underflow
    current_duty_count = static_cast<uint8_t>(
      static_cast<int16_t>(current_duty_count) + ramp_direction
    );

    // Print occasional diagnostic information
    if ((current_duty_count % 50) == 0) {
      const float duty_percent =
        (current_duty_count / 255.0f) * 100.0f;

      // This is the theoretical average voltage at the GPIO pin.
      // It is not the motor voltage when a motor driver is used.
      const float average_gpio_voltage =
        (current_duty_count / 255.0f) * 3.3f;

      Serial.printf(
        "[DRIVER] Duty: %3u / 255 (%5.1f%%) | "
        "Theoretical GPIO average: %5.3f V\n",
        current_duty_count,
        duty_percent,
        average_gpio_voltage
      );
    }
  }
}
```

### Verify data

1. Connect USB and open the Serial Monitor at `115200` baud.
2. Confirm that the LED brightens and dims as the duty value changes.
3. Set the multimeter to DC voltage. Connect black to `GND` and red to `GPIO 18`, before the resistor.
4. The reading should rise and fall roughly between 0 V and 3.3 V. Compare the trend with `Theoretical GPIO average` in the Serial Monitor. Allow for meter lag and measurement error.

## Debugging

When hardware outputs do not match expectations, follow these instructions:

### LED Remains Dark Across All Steps

- Disconnect power and check LED polarity: anode toward the resistor, cathode toward ground.
- Check the resistor, breadboard connections, and common ground.
- Power the board again and measure `GPIO 18` relative to `GND`. If its average voltage changes but the LED stays dark, inspect the LED circuit.

### Serial Monitor Output Garbled or Blank

- Verify baud rate setting in the bottom right corner of the Serial Monitor window matches `115200`
- Press the physical `EN` (RST) button on the ESP32 board to restart the processor

### IDE Reports "A fatal error occurred: Failed to connect to ESP32: No serial data received"

- Hold down the physical `BOOT` button (GPIO 0) on the ESP32 board during the "Connecting...." upload phase until writing begins, then release

## Component Safety

- **18650 Li-ion Cells:** inspect battery plastic wraps for tears or punctures. Store cells inside plastic cases. Never place loose cells in pockets or toolboxes with loose metal screws where battery terminals can short circuit.
- **N20 Gearmotors:** do not manually backdrive the gearboxes at high speed by hand. Forcing the shaft can damage the gears.

## References

### **Textbooks & Primary Academic Literature**

1. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O%27Reilly%20Making%20Embedded%20Systems%20(2011).pdf#start-of-content)_.

   - _Chapters 3–4_: board bring-up, datasheets, GPIO, timers, and PWM; background for connecting firmware to hardware and checking LED outputs.

2. **Thomas C. Hayes and Paul Horowitz**. _[The Art of Electronics: Student Manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.

   - _Basic-circuit and laboratory material_: voltage, current, resistor networks, diodes, and measurement techniques; background for LED wiring and bench checks.

3. **Karl Johan Åström and Richard M. Murray**. _[Feedback Systems: An Introduction for Scientists and Engineers](https://www.cds.caltech.edu/~murray/books/AM05/pdf/am08-complete_22Feb09.pdf)_.

   - _Chapter 1, Sections 1.1–1.5_ (pp. 1–25): feedback concepts, control objectives, and simple controllers; context for the electronics in a control loop.

4. **Kevin M. Lynch and Frank C. Park**. _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/?utm_source)_.

   - _Chapter 11_: motion-control inputs, feedback, and actuator control; context for how low-level outputs support robot motion.

### **Hardware Specifications & Technical Application Notes**

1. **Texas Instruments**. _[Motor Drivers Architecture and Overview](https://www.ti.com/product-category/motor-drivers/overview.html)_.

   - _Motor-driver families and selection resources_: voltage/current capabilities, control interfaces, and protection features; context for the power stage between MCU and motor.

### **Software & Middleware Documentation**

1. **Espressif Systems**. _[ESP32 Arduino Core Documentation: LED Control (LEDC)](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/ledc.html)_.

   - _LEDC API_: channel/pin attachment, PWM frequency and resolution, duty-cycle updates, and output control for the LED brightness experiment.

2. **Espressif Systems**. _[ESP32 Arduino Core Documentation: GPIO](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/gpio.html?utm_source=)_.

   - _Digital I/O API_: `pinMode()`, `digitalRead()`, `digitalWrite()`, pull-up/pull-down modes, and interrupt attachment for configuring pins.

3. **Espressif Systems**. _[Arduino Core for the ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/index.html)_.

   - _Getting Started and Troubleshooting_: board-package installation, board selection, example sketches, and upload/debugging guidance for the ESP32 development workflow.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Microcontroller and PWM course source](../source/build_slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local teaching sequence and the linked circuit figures for the MCU/PWM lesson.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `pwm_command_callback()`: four normalized duty inputs, clamping, and conversion to the Controller board payload.

3. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.

4. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
