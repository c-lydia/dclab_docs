By: >_ terminal gremlin (c-lydia ^-^)  
Chheng Lydiya

## Blocking and Non-Blocking Execution

### The Problem with Blocking Delay (`delay()`)

The robot must update outputs, read inputs, and report measurements without long pauses. Calling `delay(500)` pauses the task running `loop()`, so other work in that loop must wait. On ESP32, interrupts and other operating-system tasks can still run; see the [Arduino-ESP32 implementation](https://github.com/espressif/arduino-esp32/blob/master/cores/esp32/esp32-hal-misc.c).

![monolithic.excalidraw](../figures/monolithic.excalidraw.png)

### Timestamp Delta Subtraction

Use `millis()` for milliseconds or `micros()` for microseconds. Each pass through `loop()`, check whether enough time has elapsed. If the task is not due, continue to other work.

```cpp
if ((uint32_t)(current_time - previous_time) >= INTERVAL) {
    previous_time += INTERVAL;
    execute_task();
}
```

### Keeping a Regular Schedule

`previous_time = current_time` schedules from when the task actually ran. `previous_time += INTERVAL` keeps the original schedule: a 10 ms task that runs late at 12 ms still targets 20 ms next.

This works when tasks finish quickly. If the program falls far behind, it can run repeated catch-up calls; keeping a schedule does not guarantee deadlines.

### Timer Rollover

Store timestamps as `uint32_t` and compare elapsed time using subtraction, as above. This handles the counter wrapping to zero, provided less than one full counter cycle has elapsed between the timestamps. Avoid a simple comparison against `previous_time + INTERVAL`.

### Execution Time and Jitter

At 100 Hz, a task runs every 10 ms, or 10,000 µs. Its work should take much less than that, leaving time for the rest of the loop. **Jitter** is variation in the time between runs. The sketch reports execution time and jitter so you can observe slow tasks.

## Cooperative Multitasking and Task Scheduling Architecture

### Cooperative Multitasking

Each task does a small amount of work and returns. The main loop checks tasks in turn. A slow task delays the others, so avoid long delays, waiting loops, or large amounts of printing inside them.

![non blocking loop.excalidraw](../figures/non_blocking_loop.excalidraw.png)

### Tasks at Different Rates

The sketch gives each task its own timestamp:

- **100 Hz:** update the PWM ramp.
- **10 Hz:** print telemetry.
- **Once per second:** toggle the heartbeat LED.

### Compute and I/O

Keep motion updates short. Put slower work, such as formatting and printing measurements, in the lower-rate task. Check the measured timing after adding new work.

## Serial Communication (UART) and Bus Throughput

### Baud Rate and Framing

UART carries serial data between the ESP32 and the computer's USB-to-serial interface. Set the Serial Monitor to the same baud rate as the sketch: `115200`. The usual 8-N-1 format sends a start bit, eight data bits, and a stop bit for each byte.

![uart graph](../figures/uart_graph.webp)

### Why Too Much Printing Slows the Loop

At 115200 baud with 8-N-1 framing, the link carries at most $\frac{115200}{10}=11520$ bytes per second. A 120-byte message printed 100 times per second needs 12,000 bytes per second—more than the link can carry.

Serial writes can block while waiting for transmission. Keep messages short and print at 10 Hz in this lab, then observe how logging affects task timing.

### Serial Plotter Formatting

Print one line per sample, using labels and numeric values:

```text
PWM_Duty:128,Theoretical_V:1.66,ExecTime_us:12,Jitter_us:8
```

End each sample with a newline. The Serial Plotter uses the labels to identify the traces.

## How to test UART with Multimeter

### Check Connections and Voltage

- **Power off:** check TX-to-RX continuity where an external UART connection is used, common ground, and the absence of a short from TX to ground.
- **Power on, idle:** an enabled ESP32 UART TX output is normally near 3.3 V.
- **During transmission:** the meter may show a lower average voltage. The value depends on the data and how often it is sent.

A multimeter cannot verify baud rate or decode data. Use the Serial Monitor for readable output, or a logic analyzer to inspect the signal.

### Check the Power Rail

Measure `3V3` relative to `GND` while the sketch runs. It should stay near 3.3 V. If the board resets, check the supply and connections; a multimeter may miss brief voltage dips.

### DCLab Source: Separate Calculation from I/O

The [DCLab Arduino library](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md) separates its hardware-independent frame functions from the CAN transport. This gives a practical example of the scheduling boundaries discussed above:

1. **Prepare a message:** functions in [`src/dclab_can.c`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/src/dclab_can.c) build or decode frame data. They do not open a CAN peripheral or wait for a bus transaction.
2. **Perform I/O:** the [Controller board sketch](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/examples/ControllerBoard/ControllerBoard.ino) sends those frames through an MCP2515. Its `delay(20)` makes it a small interface example; a combined application can schedule message transmission using the timestamp checks developed in this lesson.
3. **Keep feedback reception responsive:** the [legacy Linux driver](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) receives CAN frames separately from ROS command callbacks. This is a host-side design example, not a reason to put blocking socket operations into the MCU's control task.

The library is version 2.1.1. Its Controller PWM interface is documented as unchanged from V1. Its V2 motor and encoder formats must not be substituted for the course's legacy message path.

## Implementation: Task Scheduler

![led](../figures/led.PNG)

### Pre-Test (Safety)

With power disconnected, check common ground, LED polarity and series resistors, and accidental shorts between supply rails and ground. Use `GPIO 18` for PWM and `GPIO 4` for the heartbeat LED, matching the sketch.

### Firmware

Open Arduino IDE, configure the board as **ESP32 Dev Module**, and upload this firmware

```cpp
#include <Arduino.h>

// Hardware pin and LEDC configuration constants
const uint8_t PWM_OUTPUT_PIN = 18;       // PWM output pin
const uint8_t PIN_HEARTBEAT_LED = 4;     // Dedicated status LED pin

const uint32_t PWM_FREQUENCY = 20000;    // 20 kHz ultrasonic PWM carrier
const uint8_t PWM_RESOLUTION = 8;        // 8-bit duty resolution: 0-255
const uint8_t LEDC_CHANNEL = 0;          // Hardware LEDC channel index

// Scheduler timing intervals
const uint32_t INTERVAL_CORE_LOOP_US = 10000; // 10 ms: 100 Hz motion task
const uint32_t INTERVAL_TELEMETRY_MS = 100;   // 100 ms: 10 Hz telemetry task
const uint32_t INTERVAL_HEARTBEAT_MS = 1000;  // 1 s: 1 Hz heartbeat task

// Scheduling epochs
uint32_t last_core_loop_time_us = 0;
uint32_t last_telemetry_time_ms = 0;
uint32_t last_heartbeat_time_ms = 0;

// Performance metrics
uint32_t loop_execution_time_us = 0;     // Most recent motion-task duration
uint32_t max_execution_time_us = 0;      // Worst observed motion-task duration
int32_t loop_jitter_us = 0;              // Deviation from the nominal 10 ms period

// PWM state variables
uint8_t current_duty_count = 0;          // Current duty value: 0-255
int8_t ramp_direction = 1;               // +1 accelerates, -1 decelerates

// Heartbeat LED state
bool heartbeat_state = false;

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

// Core motion-control task.
// This task is called at 100 Hz and must remain short and non-blocking.
void task_motion_control() {
  const uint32_t execution_start_us = micros();

  // Apply the current PWM value to the hardware peripheral
  setHardwarePWM(current_duty_count);

  // Reverse the ramp at the upper and lower limits
  if (current_duty_count == 255) {
    ramp_direction = -1; // Begin deceleration
  } else if (current_duty_count == 0) {
    ramp_direction = 1;  // Begin acceleration
  }

  // Update the duty value safely
  current_duty_count = static_cast<uint8_t>(
    static_cast<int16_t>(current_duty_count) + ramp_direction
  );

  // Measure the execution time of this task
  loop_execution_time_us = micros() - execution_start_us;

  // Track the worst observed execution time
  if (loop_execution_time_us > max_execution_time_us) {
    max_execution_time_us = loop_execution_time_us;
  }
}

// Telemetry task.
// This task is intentionally slower than the motion task so serial output
// does not interfere with high-frequency control work.
void task_telemetry() {
  const float duty_percent =
    (current_duty_count / 255.0f) * 100.0f;

  // This is the theoretical average voltage on the GPIO pin.
  // It is not the actual motor voltage after an H-bridge driver.
  const float theoretical_voltage =
    (current_duty_count / 255.0f) * 3.3f;

  // Serial.printf() is required because Serial.println() does not
  // interpret printf-style format arguments.
  Serial.printf(
    "PWM_Duty: %u, Duty_pct: %.1f, Theoretical_V: %.3f, "
    "ExecTime_us: %lu, MaxExec_us: %lu, Jitter_us: %ld\n",
    current_duty_count,
    duty_percent,
    theoretical_voltage,
    loop_execution_time_us,
    max_execution_time_us,
    loop_jitter_us
  );
}

// Heartbeat task.
// This task runs once per second and toggles a dedicated LED.
void task_heartbeat() {
  heartbeat_state = !heartbeat_state;

  digitalWrite(
    PIN_HEARTBEAT_LED,
    heartbeat_state ? HIGH : LOW
  );
}

// Arduino initialization function
void setup() {
  // Configure GPIO pins
  pinMode(PWM_OUTPUT_PIN, OUTPUT);
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);

  digitalWrite(PWM_OUTPUT_PIN, LOW);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);

  // Initialize the USB serial console
  Serial.begin(115200);
  delay(500); // Allow the serial interface to initialize

  Serial.println("SCHEDULER");

  // Initialize the hardware PWM peripheral
  if (!initHardwarePWM()) {
    Serial.println("[FATAL ERROR] Failed to initialize LEDC hardware");

    // Stop here if PWM initialization fails
    while (true) {
      delay(1000);
    }
  }

  // Ensure the PWM output starts at zero duty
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

  // Initialize all scheduler epochs from the same time reference
  const uint32_t start_time_us = micros();
  const uint32_t start_time_ms = millis();

  last_core_loop_time_us = start_time_us;
  last_telemetry_time_ms = start_time_ms;
  last_heartbeat_time_ms = start_time_ms;

  Serial.println("[STATUS] Non-blocking scheduler started");
}

// Main Arduino loop.
// Each task is checked independently and returns quickly.
void loop() {
  const uint32_t current_time_us = micros();
  const uint32_t current_time_ms = millis();

  // 100 Hz motion-control task
  if ((uint32_t)(current_time_us - last_core_loop_time_us) >=
      INTERVAL_CORE_LOOP_US) {

    // Measure the actual time since the previous scheduled slot
    const uint32_t actual_period_us =
      current_time_us - last_core_loop_time_us;

    // Jitter is the difference from the nominal 10 ms period
    loop_jitter_us =
      static_cast<int32_t>(actual_period_us) -
      static_cast<int32_t>(INTERVAL_CORE_LOOP_US);

    // Preserve the absolute scheduling grid.
    // Unsigned arithmetic also handles micros() rollover correctly.
    last_core_loop_time_us += INTERVAL_CORE_LOOP_US;

    task_motion_control();
  }

  // 10 Hz telemetry task
  if ((uint32_t)(current_time_ms - last_telemetry_time_ms) >=
      INTERVAL_TELEMETRY_MS) {

    // Preserve the absolute scheduling grid
    last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;

    task_telemetry();
  }

  // 1 Hz heartbeat task
  if ((uint32_t)(current_time_ms - last_heartbeat_time_ms) >=
      INTERVAL_HEARTBEAT_MS) {

    // Preserve the absolute scheduling grid
    last_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;

    task_heartbeat();
  }
}
```

### Test

1. Upload the sketch and open the Serial Monitor at `115200` baud. Expect about ten telemetry lines per second.
2. Open the Serial Plotter. `PWM_Duty` should ramp between 0 and 255; `Theoretical_V` should follow between about 0 and 3.3 V.
3. Observe `ExecTime_us` and `Jitter_us`. Execution time should remain well below the 10,000 µs task period. Investigate large or repeated timing spikes.
4. Check that the heartbeat LED on `GPIO 4` changes state once per second. A complete on/off cycle takes two seconds.
5. Measure `GPIO 18` relative to ground in DC voltage mode. Its average voltage should rise and fall with duty. Allow for meter lag.

### Debugging

#### Serial Monitor Shows Garbled Symbols

- Match the monitor baud rate to `Serial.begin(115200)`.

#### Heartbeat LED Freezes or Becomes Irregular

- Look for blocking delays or waiting loops in periodic tasks.
- Reduce serial output and check whether timing improves.

#### Execution Time Spikes

- Move printing and other slow work out of the fast task.
- Compare timing before and after each change to identify the cause.

## References

### **Textbooks & Primary Academic Literature**

1. **Elecia White**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/VaheDanielyan/UsefulBooks/blob/master/Elecia%20White%20-%20O%27Reilly%20Making%20Embedded%20Systems%20(2011).pdf#start-of-content)_.

   - _Chapters 5–6_: cooperative scheduling, interrupts, system ticks, watchdogs, serial communication, and buffering; background for tasks with different execution rates.

2. **Randal E. Bryant and David R. O'Hallaron**. _[Computer Systems: A Programmer's Perspective](https://raw.githubusercontent.com/Sorosliu1029/CSAPP-Labs/master/Computer%20Systems%20A%20Programmers%20Perspective%20%283rd%29.pdf)_.

   - _Chapters 8, 10, and 12_: exceptional control flow, system I/O, and concurrency; conceptual background for interrupt handling, blocking calls, and shared-state coordination.

3. **Thomas C. Hayes and paul Horowitz**. _[The Art of Electronics: Student Manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.

   - _Digital-circuit and laboratory material_: logic signals, timing measurements, and instrument use; background for checking UART voltage levels and signal activity.

### **Software & Middleware Documentation**

1. **Espressif System**. _[ESP32 Arduino Core Documentation: Serial (UART)](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/serial.html)_.

   - _HardwareSerial API_: baud and framing setup, transmit/receive buffers, available data, and write behavior; relevant to telemetry throughput and loop delays.

2. **Espressif Systems**. _[General Purpose Timer (GPTimer) - ESP32 Programming Guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/peripherals/gptimer.html)_.

   - _Timer setup and alarm callbacks_: counter resolution, periodic/one-shot alarms, callback registration, and interrupt-context constraints for timed tasks.

3. **Espressif Systems**. _[Arduino Core for the ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/index.html)_.

   - _Getting Started, Libraries, and Troubleshooting_: core setup, peripheral API navigation, example programs, and debugging the development environment used for the scheduler.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Embedded-software course source](../source/build_slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local teaching sequence accompanying the complete scheduling and multitasking code in these notes.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: CAN receive handling, command callbacks, and frame-processing functions: host-side examples of separating I/O from message interpretation.

3. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.
