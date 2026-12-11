By: `>_terminal_gremlin` (`c-lydia^_^`)
	Chheng Lydia

## Electromechanical Encoder and Quadrature Logic

### The Encoder on Your GA N20 Motor

This lab uses your **6 V, 300 RPM GA N20 gearmotors with rear-mounted encoders**. The encoder turns motor-shaft rotation into A/B pulses. The gearbox sits between that shaft and the wheel, so one wheel turn produces many pulses.

The motor rating does not specify the encoder's supply voltage, connector pin order, pulses per revolution, or exact gearbox ratio. Check those separately; do not connect the encoder VCC to 6 V just because the motor uses 6 V.

![GA N20 motor, gearbox, and rear encoder](../figures/n20_encoder_layout.png)

### Direction from Channels A and B

A quadrature encoder has two outputs, A and B, offset by a quarter cycle. Their order tells us the direction. The sketch counts rising edges on A and reads B to choose whether to add or subtract a count. Check which sign corresponds to forward motion on the assembled robot.

![A and B timing for X1 direction counting](../figures/quadrature_signals.png)

### PPR, CPR, and Decoding

In these notes, **PPR** means pulses per encoder-shaft revolution on one channel. **CPR** means the counts used by the program per revolution of the shaft being measured.

- **X1:** count rising edges on A; this is what the sketch uses.
- **X2:** count both edges on A.
- **X4:** count both edges on A and B.

Check the supplier's definitions and configure the count value to match the decoding method.

### Gearbox Multiplication

**Example only:** a 7 PPR encoder with a 50:1 gearbox gives this X1 count:

$$\mathrm{CPR}_{\mathrm{wheel}} = 7\times50 = 350$$

This is not a confirmed specification for your 300 RPM motors. The sketch starts with `LEFT_CPR` and `RIGHT_CPR` set to zero: counts work immediately, but speed output stays disabled until you enter measured values. X4 decoding would multiply the X1 count by four; this sketch uses X1.

## Microcontroller Pulse Capture: GPIO Interrupts

### Interrupt Service Routines (ISRs)

The main loop can miss short pulses while doing other work. A GPIO interrupt runs a small handler when the selected edge arrives.

### ISR Rules

- Read the direction signal, update the count, and return quickly.
- Keep printing, delays, speed calculations, and filtering outside the handler.
- Use the ESP32 interrupt-handler declaration shown in the sketch.

## ESP32 GPIO Interrupt Configuration (`attachInterruptArg` and `volatile` State)

`attachInterruptArg()` connects an input edge to a handler and passes the appropriate encoder's state to it. This lets the left and right encoders share one handler.

The counter is `volatile` because it changes inside an interrupt. This does not make every shared operation thread-safe. The ISR and main loop share an ESP32 critical-section lock when updating or copying counts. Speed calculations and printing happen after releasing it. See the [Espressif critical-section guidance](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/freertos_idf.html#critical-sections).

### Shared Data and Race Conditions

`onEncoder()` writes the counts whenever an A-channel rising edge arrives. Meanwhile, `sampleEncoders()` calls `snapshot()` to read both counts and the time. These two execution paths share `leftEncoder.ticks` and `rightEncoder.ticks`.

A **race condition** occurs when the result depends on how those accesses overlap. Consider this possible order if the reader has no critical section. Initially, the shared counts are `(100, 200)`:

| Step | Main loop | Encoder ISR | Shared counts |
| --- | --- | --- | --- |
| 1 | Copies left count: `left = 100` | — | `(100, 200)` |
| 2 | Paused by interrupt | Left edge: increment left | `(101, 200)` |
| 3 | Still paused | Right edge: increment right | `(101, 201)` |
| 4 | Copies right count: `right = 201` | — | `(101, 201)` |

The local pair is now `(100, 201)`, which was never a pair in the shared counters during this sequence. Each individual number can be valid while the combined reading is inconsistent. This matters because the speed calculation uses these snapshots to find the count changes over a sampling interval.

The reason for locking is **not simply that a 32-bit read takes several CPU cycles**. An individual load can be atomic while a sequence of loads is not. Here, we protect a group of accesses. `volatile` does not make that group indivisible.

### Mutex or ISR Critical Section?

**Mutual exclusion** means that cooperating execution paths cannot access a protected resource at the same time. The mechanism depends on where the code runs:

| Mechanism | Where it fits | Use in this lesson |
| --- | --- | --- |
| Task/thread mutex | Tasks or threads; a task can block while waiting | Do not take a FreeRTOS mutex from an ISR |
| ESP32 critical section using `portMUX_TYPE` | Very short shared accesses from tasks and ISRs | Protect encoder updates and the sampling snapshot |

A FreeRTOS mutex cannot be used in an ISR because an interrupt handler cannot block waiting for another task. See the [FreeRTOS mutex documentation](https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/02-Queues-mutexes-and-semaphores/04-Mutexes). Although its name contains `MUX`, `portMUX_TYPE` is an ESP32 **spinlock**, not a FreeRTOS task mutex.

On the dual-core ESP32, disabling interrupts on one core alone does not stop the other core. The ESP32 critical-section API combines local interrupt masking with a shared spinlock. Keep the protected work short; see [Espressif's restrictions](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/freertos_idf.html#restrictions-and-considerations).

### One Lock for Both the Writer and Reader

The separate reference sketch uses this pattern. Declare **one shared lock**, outside the functions:

```cpp
portMUX_TYPE encoderMux = portMUX_INITIALIZER_UNLOCKED;
```

The ISR takes that lock before changing a count and releases it immediately afterward. Use the `_ISR` forms inside the interrupt handler:

```cpp
portENTER_CRITICAL_ISR(&encoderMux);
if (positive) enc->ticks = enc->ticks + 1u;
else enc->ticks = enc->ticks - 1u;
portEXIT_CRITICAL_ISR(&encoderMux);
```

The main loop takes **the same lock** while copying both counters and a nearby timestamp. These lines are the body of `snapshot()`:

```cpp
portENTER_CRITICAL(&encoderMux);
left = leftEncoder.ticks;
right = rightEncoder.ticks;
timeUs = micros();
portEXIT_CRITICAL(&encoderMux);
```

![Encoder ISR updates and main-loop snapshots use the same lock](../figures/encoder_critical_section.png)

While the snapshot holds the lock, a cooperating ISR cannot modify the counters. After release, `sampleEncoders()` uses its local copies to calculate $\Delta N$, elapsed time, RPM, and filtered speed. Encoder updates can continue during those calculations. The timestamp is taken near the count copies; this is a consistent software snapshot, not simultaneous hardware capture of both wheels.

Locking only the reader, or giving each path a different lock, does not establish mutual exclusion. Every access that must be protected must follow the same locking rule. Keep `Serial.print()`, delays, motor commands, and speed/filter calculations outside the critical section. Long sections delay interrupt handling and can cause pulses to be missed.

### Check Your Understanding

Trace the four steps in the table on paper, then mark where the reader acquires and releases `encoderMux`. Can the two ISR updates still occur between the count copies? Explain why adding only `volatile`, or locking only the ISR, would not protect the whole snapshot. Finally, find `snapshot()` and the RPM calculation in the full sketch: the lock should already be released before the division begins.

## Discrete-Time Velocity Estimation

### Speed from Count Changes

Subtract the previous count from the current count to find $\Delta N$. Divide by counts per wheel revolution and elapsed time to get revolutions per second.

### Sampling at 100 Hz

The sketch targets one measurement every 10 ms and uses the actual elapsed time for $\Delta t$:

$$\omega = \frac{\Delta N}{\mathrm{CPR}\cdot\Delta t}\,2\pi\qquad v = \omega R$$

- $\omega$: wheel speed in rad/s.
- $v$: wheel speed in m/s.
- $R$: wheel radius; the example uses 0.033 m.
- $\mathrm{CPR}$: the measured X1 counts per wheel turn for each motor.

Using elapsed time prevents a delayed sample from being treated as exactly 10 ms. Keep the loop short for regular measurements.

### Revolutions per Minute

$$n_{\mathrm{rpm}} = \frac{\Delta N}{\mathrm{CPR}\cdot\Delta t}\,60$$

For example, 7 counts in 10 ms with 350 counts per revolution corresponds to 120 RPM.

## Signal Conditioning: Quantization Noise and Low-Pass Filtering

### Why Low-Speed Readings Jump

At low speeds, one sample may contain no pulses and the next only one. The calculated speed jumps even if the wheel moves steadily. With 350 counts per revolution and a 10 ms interval, one count represents about 0.059 m/s for a 33 mm wheel radius.

### Smoothing the Reading

The sketch uses the EMA filter introduced in the battery-sensing lesson, with `FILTER_ALPHA_SPEED = 0.20`. Each update combines 20% new speed with 80% previous filtered speed.

A smaller coefficient smooths more but delays the response. Compare the reading with actual wheel motion before changing it.

### DCLab Encoder Feedback Path

The [local encoder firmware](../firmware/encoder_demo/encoder_demo.ino) exposes the count sampling and speed calculation taught here. The larger robot receives that information through the lab's [legacy encoder interface](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg/EncoderFeedback.msg):

1. **Measure locally:** encoder edges become counts, then position and speed after applying the encoder resolution and sample interval.
2. **Transport the measurement:** [`publish_encoder_feedback()` in `can_drive_c`](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) reads position from bytes 0–3 and speed from bytes 4–7 of the legacy 8-byte payload. Both are little-endian floating-point values. This receive path passes speed through; it does not differentiate position on the ROS host.
3. **Check the scale:** the message names alone do not establish motor-shaft versus wheel-shaft units. Apply the configured gearbox factor and direction sign before using speed in the omni-robot calculation.

For an example of encoder supply and signal routing, see the lab's [expansion-board wiring notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt). Its divided 5 V encoder inputs assume push-pull outputs; the notes separately identify pull-up requirements and GPIO startup constraints. Follow the schematic and pins for the board actually being used.

## Implementation

### Schematics

Open the editable [KiCad project](../kicad/course_robot.kicad_pro), [schematic](../kicad/course_robot.kicad_sch), or [full schematic PDF](../kicad/course_robot.pdf). These use native symbols and global labels, and include power, motors, encoders, battery sensing, and the heartbeat LED.

![KiCad: ESP32 and motor-driver connections](../figures/course_control.png)

![KiCad: motor pairs and encoder terminals](../figures/course_motors.png)

![KiCad: power, battery sensing, and heartbeat](../figures/course_power_sensing.png)

| Function | ESP32 GPIO / connection |
| --- | --- |
| Left encoder A / B | 34 / 35 |
| Right encoder A / B | 16 / 17 |
| Left PWM / direction | 18 / 25 / 27 |
| Right PWM / direction | 19 / 26 / 33 |
| Driver STBY | 5 |
| Battery divider | 32 (ADC1) |
| Heartbeat LED | 4 through 330 Ω |
| TB6612 logic / motor supply | 3.3 V VCC / 6 V VM |

Use an **ESP32-WROOM DevKit V1** with GPIO 16/17 free. The right encoder uses these instead of GPIO 36/39 because the integrated firmware also samples the ADC; see the [ESP32 GPIO restrictions](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html).

The encoder terminals in this circuit supply **3.3 V**. Confirm that your encoder board supports that supply and signal level before connecting it. J2/J3 numbers identify the course's terminals, not an assumed factory plug order. Wire by verified motor-harness labels. Optional 10 kΩ pull-ups are marked DNP: fit them only if the encoder outputs require external pull-ups. GPIO 34/35 have no internal pulls.

Two motors share each driver channel, but only **one encoder per side** is read. Do not join front and rear encoder outputs. Check the combined motor stall current against the driver and supply ratings.

### Encoder Sampling Logic

The separate reference is [encoder_demo.ino](../firmware/encoder_demo/encoder_demo.ino). The central logic connects the model above to the measured output.

One encoder per side adds an observation of the motion commanded earlier. The interrupt records edges; the scheduled calculation turns count differences into speed. Keeping those jobs separate makes the interrupt short and gives the speed calculation a coherent pair of counts.

1. On an A rising edge, read B and increment or decrement that encoder's counter using the chosen forward sign.
2. At 100 Hz, copy both counts and a timestamp while holding the same lock used by the ISR. Release the lock before calculating or printing.
3. Compute wrapped count differences and actual elapsed seconds. Convert each side independently using its measured X1 counts per wheel revolution.
4. Filter each speed with an EMA, initially using `alpha = 0.20`. Keep raw counts available during calibration.

```text
delta_count = wrapped_difference(current_count, previous_count)
wheel_rad_s = 2 * pi * delta_count / (measured_CPR * elapsed_seconds)
filtered_rad_s += alpha * (wheel_rad_s - filtered_rad_s)
```

Speed has no useful scale until CPR is calibrated and the sample interval is valid. The first snapshot supplies a baseline rather than a speed estimate. Forward, reverse, and stop make count sign and settling visible alongside the existing battery monitor and heartbeat.


### Calibrate and Test

1. Begin with motor power disconnected and the encoder circuit correctly powered. Open Serial Monitor at `115200` baud; verify that `L_Count` and `R_Count` change when the corresponding wheel turns gently. Do not force a stiff gearbox.
2. Mark the wheel or output shaft. Record the count before and after several complete turns in the same direction. Calculate $\mathrm{CPR}=\frac{|\Delta N|}{N_{\mathrm{turns}}}$. Repeat for each motor and check that repeated measurements agree. If the gearbox cannot be turned gently, use a slow, controlled powered rotation and count complete output turns instead.
3. Enter the results in `LEFT_CPR` and `RIGHT_CPR`, measure `WHEEL_RADIUS_M` if using m/s, then upload again. For example, 3500 counts over ten turns means 350 counts per turn; this is an example, not the expected result.
4. Complete the power and battery-divider checks from the earlier lesson. Check the driver wiring and lift the wheels. Connect motor power, send `f`, and check that both wheels move in the chosen forward direction. Send `s` to stop. Correct motor direction at the driver wiring if necessary, with power disconnected.
5. Check encoder sign: forward motion should increase both counts. Then compare raw and filtered RPM. Send `s`, wait until stopped, and test `r`. The speed sign should reverse. A 300 RPM motor rating is not a guaranteed measured speed at the sketch's partial duty or under load.

## Debugging

### Signal Verification

#### Signal Voltage

- Check that encoder outputs are compatible with 3.3 V ESP32 inputs.
- The sketch uses GPIO 34/35 on the left and 16/17 on the right. GPIO 34/35 have no internal pull resistors. Add external pull-ups to 3.3 V only if the encoder output requires them.
- With the shaft stationary, A and B should each settle near LOW or HIGH. Check wiring and pull-ups if either signal floats.

#### Pulses While Turning

- Turn the wheel gently while watching the reported counts. Counts should change, and reversing the wheel should reverse the count direction.
- A multimeter may show an average while pulses are arriving. Use a logic analyzer or oscilloscope if you need to see individual edges.

### Encoder Direction Sign Calibration

With the wheels lifted, command forward motion. Both encoder counts should increase for the chosen forward convention.

If one decreases, disconnect power and swap its A and B signal wires, or swap those pin assignments in the code. Retest forward and reverse motion.

## References

### **Textbooks & Primary Academic Literature**

1. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O'Reilly%20Making%20Embedded%20Systems%20(2011).pdf)_, O'Reilly Media, 2011.

   - _Chapters 5–6_: interrupt handling, shared-state coordination, timing, motors, and position encoding; background for counting pulses without blocking the main loop.

2. **Kevin M. Lynch and Frank C, Park**. _[Modern Robotics Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/?utm_source)_, Cambridge University Press, 2017.

   - _Chapter 13, Section 13.4_ (pp. 546–548): deriving chassis motion from wheel rotation and integrating odometry; context for calibrated encoder measurements.

3. **Karl Johan Astrom and Richard M. Murray**. _[Feedback Systems: An Introduction for Scientists and Engineers](https://www.cds.caltech.edu/~murray/books/AM05/pdf/am08-complete_22Feb09.pdf)_, Princeton University Press, 2008.

   - _Chapters 5 and 8_: system response and frequency-domain models; background for the noise-versus-delay tradeoff when filtering wheel-speed measurements.

### **Hardware Specifications & Technical Application Notes**

1. **Espressif Systems**. _[ESP32 Technical Reference Manual: Pulse Counter (PCNT) Peripheral](https://documentation.espressif.com/esp32_technical_reference_manual_en.pdf)_, 2023.

   - _PCNT peripheral section_: pulse/control inputs, edge and direction configuration, glitch filtering, counter limits, and interrupts; hardware-counter background alongside the lesson’s GPIO-ISR implementation.

### **Software Documentation & API References**

1. **Espressif Systems**. _[ESP-IDF Programming Guide: FreeRTOS Critical Sections](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/freertos_idf.html#critical-sections)_.

   - _Critical Sections; Restrictions and Considerations_: shared `portMUX_TYPE` spinlocks, task and ISR entry/exit calls, dual-core access, and keeping protected work short.

2. **FreeRTOS**. _[Mutexes](https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/02-Queues-mutexes-and-semaphores/04-Mutexes)_.

   - _Mutexes and interrupt service routines_: why a task mutex is unsuitable inside an ISR; background for choosing an ESP32 critical section in this lesson.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Encoder measurement firmware](../firmware/encoder_demo/encoder_demo.ino)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Complete lab firmware for interrupt counts, speed measurement, and integration with the robot tasks.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: `publish_encoder_feedback()`: reading the legacy position and speed payload without differentiating position again on the ROS host.

3. **DCLab course hardware**. _[ESP32 Expansion Wiring Notes](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/wiring-notes.txt)_ and [schematic](../../../hardware/schematics/tiny_robot/robot/esp32_expansion/esp32_expansion.kicad_sch). [Course repository](https://github.com/c-lydia/dclab_docs).

   - _Hardware source_: Supply distribution, logic-level interfaces, motor connectors, and encoder inputs for the separate expansion-board design. The notes identify proposed pin assignments and remaining hardware checks; this source is not a verified wiring map for every course bench.
