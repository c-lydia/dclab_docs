By: >_ terminal gremlin (c-lydia^-^)  
Chheng Lydiya

## Power Architecture and Dual-Rail Isolation

![power system.excalidraw](../figures/power_system.excalidraw.png)

The robot uses separate regulated outputs for logic and motors. They share ground; they are not electrically isolated supplies.

### Why Use Two Buck Regulators

Motors draw more current when starting or stalled and can disturb the supply. Separate buck regulators help keep those disturbances away from the ESP32:

- **Buck 1, 5 V:** supplies the DevKit input and 5 V sensors.
- **Buck 2, 6 V:** supplies the motor driver's `VM` input.

Both regulators, wiring, and drivers must be rated for their loads. Separate regulators do not eliminate all motor noise.

### Li-Ion Battery Pack and Regulator Headroom

The 4S pack has four cells in series: 14.8 V nominal and 16.8 V fully charged. The example firmware uses 12 V as its low-battery threshold. Pack voltage monitoring does not replace protection for individual cells.

A buck regulator needs an input above its output voltage. Check that the selected module accepts the full battery voltage and can supply the required current.

### Overcurrent Protection and Star Grounding

- Keep the specified inline fuse near the battery positive terminal. Confirm its rating suits the wiring and expected load.
- Connect motor return wires directly to the main ground terminal. Do not carry motor current through a breadboard or thin signal jumpers.
- Keep logic and motor grounds connected, while keeping their high-current paths separate.

## Analog Signals, Voltage Dividers and ADC Mechanics

The ESP32 measures a reduced version of the battery voltage through a resistor divider. Never connect battery voltage directly to a GPIO.

### Resistive Voltage Divider

![voltage divider](../figures/voltage_divider.png)

Connect $R_1=100\,\mathrm{k}\Omega$ from battery positive to the measurement node, and $R_2=22\,\mathrm{k}\Omega$ from that node to ground:

$$V_{\mathrm{pin}} = V_{\mathrm{bat}}\frac{R_2}{R_1+R_2}$$

At 16.8 V, the expected pin voltage is about 3.03 V. At 12 V, it is about 2.16 V. Measure the divider output before connecting it to the ESP32.

### ADC Pin Selection (GPIO 32 or GPIO 34)

The sketch uses `GPIO 32`, an ADC1 pin on the original ESP32. `GPIO 34` is another ADC1 option if you change the wiring and code; it is input-only. Use ADC1 for this lab to avoid ADC2's Wi-Fi sharing restrictions.

### ESP32 ADC

A 12-bit ADC reading has 4096 possible values, from 0 to 4095. For this lab, the sketch uses `analogReadMilliVolts()` to obtain a calibrated pin-voltage reading and sets attenuation for the divider's voltage range. See the [Espressif ADC API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html).

### Recovering Battery Voltage

Convert millivolts to volts, then undo the divider ratio:

$$V_{\mathrm{bat}} = \frac{V_{\mathrm{pin,mV}}}{1000}\frac{100+22}{22} \approx \frac{V_{\mathrm{pin,mV}}}{1000}\times5.545$$

Compare the result with a multimeter; resistor tolerance and ADC error affect accuracy.

## Signal Conditioning and Exponential Low-Pass Filtering

Battery readings may jump because of electrical noise and changing motor load. The sketch smooths them with an exponential moving average (EMA):

$$y[k] = \alpha x[k] + (1-\alpha)y[k-1]$$

Here, $x$ is the new reading and $y$ is the filtered result. The sketch uses $\alpha = 0.15$: 15% new reading and 85% previous result. A larger value responds faster; a smaller value looks smoother but reacts more slowly.

### DCLab Power and Analog-Input Sources

Two lab sources connect the circuit calculations to the larger robot system:

1. **Supply distribution:** the [course power circuit](../figures/power_system_circuit.pdf) accompanies this lesson's 5 V logic and 6 V motor setup. The separate [ESP32 expansion wiring notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt) show battery input, fused distribution, and external buck connectors, but specify a 12 V motor rail for that design. Its connector assignments and rail voltage are not the values for this bench circuit.
2. **Analog feedback over CAN:** the [legacy driver's `publish_digital_analog_feedback()`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) unpacks five 12-bit channels and divides each count by 4095. The resulting `analog1_value` through `analog5_value` are normalized fractions, not battery volts. The [message definition](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/DigitalAndAnalogFeedback.msg) also carries four digital inputs and a CAN ID.
3. **Conversion back to volts:** the Sensor board's input calibration and external divider must be known before converting a normalized reading into battery voltage. The ESP32 sketch below instead starts from `analogReadMilliVolts()` and its own 100 kΩ/22 kΩ divider. Those are different measurement paths.

The [DCLab Sensor board example](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/examples/SensorBoard_Inputs/SensorBoard_Inputs.ino) is a compact reference for displaying the normalized channels. The library documents this digital/analog frame as unchanged from V1.

## Buck Calibration

Keep the ESP32 `VIN` and motor driver power inputs disconnected until the regulator outputs have been checked.

### Pre-Power Continuity and Fuse Check

- Disconnect the battery. Check the inline fuse and common-ground connections.
- Check for accidental shorts between each supply rail and ground.

### Primary Battery Voltage Check

- Check cell orientation, then connect the pack and measure its voltage in DC voltage mode.
- Compare the battery display with the multimeter. Do not continue with a pack at or below the lab's 12 V low-battery threshold.

### Calibrate Buck Regulator 1 (Logic Rail: 5 V)

- Measure Buck 1's output and adjust its potentiometer slowly to 5.0 V.
- Confirm the output polarity and compare the logic-rail display with the meter.

### Calibrate Buck Regulator 2 (Motor Rail: 6 V)

- Measure Buck 2's output and adjust its potentiometer slowly to 6.0 V.
- Confirm the output polarity and compare the motor-rail display with the meter.

### Cross-Rail Wiring Check

- Disconnect the battery before changing wiring.
- Confirm that the 5 V and 6 V positive rails are not directly joined and that grounds are connected.
- Check the wiring against the schematic before attaching the loads. A resistance reading alone does not prove supply isolation.

## Implementation: Power System

### How to Wire Power System

![core](../figures/core.PNG)
![buck](../figures/buck.PNG)
![divider](../figures/divider.PNG)
### Firmware

```cpp
#include <Arduino.h>

// Hardware pin definitions
const uint8_t PIN_PWM_OUTPUT = 18;       // PWM output or motor-driver input
const uint8_t PIN_HEARTBEAT_LED = 4;     // Dedicated status LED
const uint8_t PIN_BATTERY_ADC = 32;      // ADC1 input for battery divider

// LEDC hardware PWM configuration
const uint32_t PWM_FREQUENCY = 20000;    // 20 kHz PWM carrier
const uint8_t PWM_RESOLUTION = 8;        // 8-bit duty resolution: 0-255
const uint8_t LEDC_CHANNEL = 0;          // Hardware LEDC channel index

// Voltage-divider resistor values.
// The battery connects to R_TOP, and the ADC pin connects between R_TOP
// and R_BOTTOM. R_BOTTOM connects from the ADC pin to ESP32 ground.
const float R_TOP_OHMS = 100000.0f;      // 100 kOhm upper resistor
const float R_BOTTOM_OHMS = 22000.0f;    // 22 kOhm lower resistor

// Inverse divider ratio used to reconstruct battery voltage
const float DIVIDER_SCALE =
  (R_TOP_OHMS + R_BOTTOM_OHMS) / R_BOTTOM_OHMS;

// Exponential moving-average coefficient.
// Higher values respond faster but reject less noise.
const float FILTER_ALPHA = 0.15f;

// Battery safety thresholds for a 4S lithium-ion battery pack
const float V_BAT_EMPTY = 12.0f;         // 3.0 V per cell
const float V_BAT_FULL = 16.8f;          // 4.2 V per cell

// Scheduler timing intervals
const uint32_t INTERVAL_MOTION_US = 10000;   // 10 ms: 100 Hz motion task
const uint32_t INTERVAL_TELEMETRY_MS = 100;  // 100 ms: 10 Hz telemetry
const uint32_t INTERVAL_HEARTBEAT_MS = 1000; // 1 s: 1 Hz heartbeat

// Scheduler epoch timestamps
uint32_t last_motion_time_us = 0;
uint32_t last_telemetry_time_ms = 0;
uint32_t last_heartbeat_time_ms = 0;

// PWM state
uint8_t current_duty_count = 0;          // PWM duty value: 0-255
int8_t ramp_direction = 1;               // +1 accelerates, -1 decelerates

// Performance metrics
uint32_t loop_execution_time_us = 0;
uint32_t max_execution_time_us = 0;
int32_t loop_jitter_us = 0;

// Heartbeat state
bool heartbeat_state = false;

// Battery-sensing state
float raw_battery_voltage = 0.0f;
float filtered_battery_voltage = 0.0f;
float battery_percentage = 0.0f;
bool low_battery_flag = false;

// Initialize the ESP32 LEDC PWM peripheral
bool initHardwarePWM() {
  return ledcAttachChannel(
    PIN_PWM_OUTPUT,
    PWM_FREQUENCY,
    PWM_RESOLUTION,
    LEDC_CHANNEL
  );
}

// Write an 8-bit duty value to the PWM output
void setHardwarePWM(uint8_t duty_count) {
  ledcWrite(PIN_PWM_OUTPUT, duty_count);
}

// Read the battery voltage through the resistor divider.
//
// analogReadMilliVolts() uses the ESP32 ADC calibration data when available.
// This is more accurate than assuming every ADC count equals exactly 3.3 V.
float readBatteryVoltage() {
  const uint32_t pin_voltage_millivolts =
    analogReadMilliVolts(PIN_BATTERY_ADC);

  const float pin_voltage =
    pin_voltage_millivolts / 1000.0f;

  // Reconstruct the original battery voltage from the divider output
  return pin_voltage * DIVIDER_SCALE;
}

// Initialize the ADC and prime the moving-average filter
void initBatterySensing() {
  // Configure the ADC for 12-bit readings: values 0-4095
  analogReadResolution(12);

  // Configure the ADC input attenuation for the battery-divider voltage
  analogSetPinAttenuation(PIN_BATTERY_ADC, ADC_11db);

  // Take an initial sample so the filter does not begin at zero
  raw_battery_voltage = readBatteryVoltage();
  filtered_battery_voltage = raw_battery_voltage;
}

// Read, filter, and evaluate the battery voltage
void updateBatterySensing() {
  // Read the latest battery voltage measurement
  raw_battery_voltage = readBatteryVoltage();

  // Exponential moving-average low-pass filter:
  //
  // y[k] = alpha*x[k] + (1-alpha)*y[k-1]
  //
  // This suppresses fast switching noise and motor-current transients.
  filtered_battery_voltage =
    (FILTER_ALPHA * raw_battery_voltage) +
    ((1.0f - FILTER_ALPHA) * filtered_battery_voltage);

  // Convert the filtered pack voltage to a simple linear percentage.
  // This is an approximate voltage indicator, not a true state-of-charge
  // measurement because lithium-ion voltage depends on load and chemistry.
  if (filtered_battery_voltage <= V_BAT_EMPTY) {
    battery_percentage = 0.0f;
  } else if (filtered_battery_voltage >= V_BAT_FULL) {
    battery_percentage = 100.0f;
  } else {
    battery_percentage =
      ((filtered_battery_voltage - V_BAT_EMPTY) /
       (V_BAT_FULL - V_BAT_EMPTY)) * 100.0f;
  }

  // Assert the low-voltage warning after filtering
  low_battery_flag =
    filtered_battery_voltage < V_BAT_EMPTY;
}

// 100 Hz motion-control task
void taskMotionControl() {
  const uint32_t execution_start_us = micros();

  // Apply the current duty value to the hardware PWM peripheral
  setHardwarePWM(current_duty_count);

  // Reverse direction at the ramp endpoints
  if (current_duty_count == 255) {
    ramp_direction = -1; // Begin deceleration
  } else if (current_duty_count == 0) {
    ramp_direction = 1;  // Begin acceleration
  }

  // Update the duty value safely
  current_duty_count = static_cast<uint8_t>(
    static_cast<int16_t>(current_duty_count) + ramp_direction
  );

  // Measure execution time
  loop_execution_time_us = micros() - execution_start_us;

  // Track the worst observed execution time
  if (loop_execution_time_us > max_execution_time_us) {
    max_execution_time_us = loop_execution_time_us;
  }
}

// 10 Hz telemetry and battery-sensing task
void taskTelemetry() {
  // Update the ADC reading and low-pass filter
  updateBatterySensing();

  // Calculate theoretical PWM information
  const float duty_percent =
    (current_duty_count / 255.0f) * 100.0f;

  // This is the theoretical average voltage at the ESP32 GPIO pin.
  // It is not the motor voltage when an H-bridge driver is connected.
  const float theoretical_voltage =
    (current_duty_count / 255.0f) * 3.3f;

  // Use Serial.printf() for formatted output.
  // Serial.println() does not process printf-style format arguments.
  Serial.printf(
    "PWM_Duty: %u, Duty_pct: %.1f, Theoretical_V: %.3f, "
    "V_bat_Raw: %.2f, V_bat_Filt: %.2f, Bat_Pct: %.1f, "
    "Exec_us: %lu, MaxExec_us: %lu, Jitter_us: %ld\n",
    current_duty_count,
    duty_percent,
    theoretical_voltage,
    raw_battery_voltage,
    filtered_battery_voltage,
    battery_percentage,
    loop_execution_time_us,
    max_execution_time_us,
    loop_jitter_us
  );

  // Report the low-battery condition at the slower telemetry rate
  // instead of repeatedly printing from the fast control task.
  if (low_battery_flag) {
    Serial.println(
      "[ALARM] LOW BATTERY VOLTAGE BELOW 12.0 V"
    );
  }
}

// 1 Hz heartbeat task
void taskHeartbeat() {
  heartbeat_state = !heartbeat_state;

  digitalWrite(
    PIN_HEARTBEAT_LED,
    heartbeat_state ? HIGH : LOW
  );
}

// Arduino initialization function
void setup() {
  // Configure GPIO pins
  pinMode(PIN_PWM_OUTPUT, OUTPUT);
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);
  pinMode(PIN_BATTERY_ADC, INPUT);

  digitalWrite(PIN_PWM_OUTPUT, LOW);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);

  // Initialize the USB serial console
  Serial.begin(115200);
  delay(500); // Allow the serial interface to initialize

  Serial.println("POWER SENSING");

  // Initialize PWM
  if (!initHardwarePWM()) {
    Serial.println("[FATAL ERROR] Failed to initialize LEDC hardware");

    // Stop here if PWM initialization fails
    while (true) {
      delay(1000);
    }
  }

  // Start PWM at zero duty
  setHardwarePWM(0);

  // Initialize the battery ADC and divider measurement
  initBatterySensing();

  Serial.println(
    "[STATUS] Battery voltage divider initialized on GPIO 32"
  );

  // Initialize scheduler epochs
  const uint32_t now_us = micros();
  const uint32_t now_ms = millis();

  last_motion_time_us = now_us;
  last_telemetry_time_ms = now_ms;
  last_heartbeat_time_ms = now_ms;

  Serial.println("[STATUS] Power-monitoring scheduler started");
}

// Main Arduino loop
void loop() {
  const uint32_t current_time_us = micros();
  const uint32_t current_time_ms = millis();

  // 100 Hz motion-control task
  if ((uint32_t)(current_time_us - last_motion_time_us) >=
      INTERVAL_MOTION_US) {

    // Measure actual task-period timing
    const uint32_t actual_period_us =
      current_time_us - last_motion_time_us;

    // Calculate deviation from the nominal 10 ms period
    loop_jitter_us =
      static_cast<int32_t>(actual_period_us) -
      static_cast<int32_t>(INTERVAL_MOTION_US);

    // Preserve the absolute scheduling grid.
    // Unsigned subtraction handles micros() rollover correctly.
    last_motion_time_us += INTERVAL_MOTION_US;

    taskMotionControl();
  }

  // 10 Hz telemetry and battery-sensing task
  if ((uint32_t)(current_time_ms - last_telemetry_time_ms) >=
      INTERVAL_TELEMETRY_MS) {

    // Preserve the absolute scheduling grid
    last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;

    taskTelemetry();
  }

  // 1 Hz heartbeat task
  if ((uint32_t)(current_time_ms - last_heartbeat_time_ms) >=
      INTERVAL_HEARTBEAT_MS) {

    // Preserve the absolute scheduling grid
    last_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;

    taskHeartbeat();
  }
}
```

### Test

1. Complete the regulator and divider checks before powering the ESP32. If using USB for telemetry while external power is connected, follow the DevKit's power-input requirements to avoid backfeeding supplies.
2. Open the Serial Monitor or Serial Plotter at `115200` baud.
3. Compare `V_bat_Raw` and `V_bat_Filt`: the filtered trace should be smoother. `Bat_Pct` is a rough voltage-based estimate, not an accurate charge measurement.
4. Measure the battery and `GPIO 32` voltages. The pin should read approximately $V_{\mathrm{bat}}/5.545$.
5. Compare `V_bat_Filt` with the battery measurement. Investigate a persistent difference greater than the lab's 0.10 V target.

### Debugging

#### Battery Voltage Reads Zero or Too Low

- Check the divider resistor values, ground connection, and wire to `GPIO 32`.
- Confirm the sketch uses `analogReadMilliVolts()`, converts millivolts to volts, and multiplies by `DIVIDER_SCALE`.
- Check the ADC attenuation setting in `initBatterySensing()`.

#### Filtered Voltage Is Noisy

- Check loose connections and ensure motor current returns through the power terminals.
- Reduce `FILTER_ALPHA` if needed; begin with the sketch's value of `0.15`.

#### Filtered Voltage Responds Too Slowly

- Increase `FILTER_ALPHA` gradually and compare the raw and filtered traces.

#### Low-Battery Alarm Triggers During Acceleration

- Check for a real voltage drop under motor load and inspect battery and power connections.
- Confirm the alarm uses filtered voltage. Do not hide a sustained low voltage by adding more filtering.

## References

### **Textbooks & Primary Academic Literature**

1. **Thomas C. Hayes and Paul Horowitz**. _[The Art of Electronics: Student manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.

   - _Analog-circuit and laboratory material_: resistive dividers, RC circuits, power supplies, and voltage measurements; background for battery sensing and regulator checks.

2. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O'Reilly%20Making%20Embedded%20Systems%20(2011).pdf)_.

   - _Chapters 3 and 6_: board measurements, datasheet interpretation, analog sensors, and peripheral interfaces; background for integrating battery sensing with firmware.

3. **Karl Johan Astrom and Richard M. Murray**. _[Feedback systems: An Introduction for Scientists and Engineers](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-complete_22Feb09.pdf)_.

   - _Chapters 5 and 8_: dynamic response and frequency-domain models; background for understanding smoothing, response lag, and filter behavior in voltage measurements.

### **Software & Middleware Documentation**

1. **Espressif Systems**. _[ADC Peripheral API Documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html)_.

   - _ADC API_: `analogRead()`, `analogReadMilliVolts()`, resolution, and per-pin attenuation; relevant to converting divider output into a battery-voltage estimate.

2. **Espressif Systems**. _[GPIO Peripheral API Documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/gpio.html)_.

   - _Pin configuration API_: input/output modes, pull resistors, and digital writes for the sensing inputs and status indicators.

3. **Espressif Systems**. _[Espressif Centralized Documentation Platform (CDP)](https://documentation.espressif.com/en/documentList?eol=false)_.

   - _Device datasheets and technical manuals_: locate ESP32 electrical limits, pin functions, and ADC characteristics when checking the divider and power-rail design.

4. **Espressif Systems**. _[Arduino Core for ESP32 Documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/index.html)_.

   - _Libraries, Guides, and Troubleshooting_: navigation to peripheral documentation, configuration guidance, and examples used to build and debug the voltage-monitoring firmware.

5. **Arduino**. _[Arduino Language Reference](https://docs.arduino.cc/language-reference/)_.

   - _Analog I/O, timing, arithmetic, and data types_: ADC reads, `millis()` scheduling, floating-point calculations, and numeric conversions used in the battery monitor.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Power-system circuit drawing](../figures/power_system_circuit.pdf)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Lab circuit material accompanying the regulator and battery-sensing implementation.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `publish_digital_analog_feedback()`: unpacking five 12-bit analog readings into normalized ROS fields alongside four digital inputs.

3. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.

4. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
