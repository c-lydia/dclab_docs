By: `>_terminal_gremlin` (`c-lydia^_^`)
Chheng Lydia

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

### Power Paths and Measurement Point

![core](../figures/core.PNG)
![buck](../figures/buck.PNG)
![divider](../figures/divider.PNG)
### Battery Measurement Logic

The separate reference is [battery_monitor.ino](../firmware/battery_monitor/battery_monitor.ino). The central logic connects the model above to the measured output.

The battery-sensing task adds a measurement to the existing scheduler. GPIO 32 sees the divided voltage; multiplying its calibrated reading by approximately 5.545 reconstructs pack voltage for the 100 kΩ / 22 kΩ divider. Actual resistor values explain why the calculated result can differ from a meter.

```cpp
float pin_v = analogReadMilliVolts(PIN_BATTERY_ADC) / 1000.0f;
float battery_v = pin_v * DIVIDER_SCALE;
filtered_v += FILTER_ALPHA * (battery_v - filtered_v);
```

Starting `filtered_v` at the first valid reading avoids an artificial climb from zero. With `FILTER_ALPHA = 0.15`, each 10 Hz sample contributes 15% of the correction. The raw and filtered traces expose the tradeoff between noise and delay. A percentage scaled between 12.0 V and 16.8 V describes voltage within that range; it is only an estimate of charge.

A low-voltage indication is only as useful as its measurement. Agreement with a multimeter establishes the basis for using this value in a later motor-permission decision.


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

1. **Thomas C. Hayes and Paul Horowitz**. _[The Art of Electronics — companion manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.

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

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Power-system circuit drawing](../figures/power_system_circuit.pdf)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Lab circuit material accompanying the regulator and battery-sensing implementation.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `publish_digital_analog_feedback()`: unpacking five 12-bit analog readings into normalized ROS fields alongside four digital inputs.

3. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.

4. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
