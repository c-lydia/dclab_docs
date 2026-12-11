By: `>_terminal_gremlin` (`c-lydia^_^`)
Chheng Lydia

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

### Scheduling Logic

The separate reference is [task_scheduler.ino](../firmware/task_scheduler/task_scheduler.ino). The central logic connects the model above to the measured output.

Three tasks make the timing differences visible: a 100 Hz PWM update on GPIO 18, 10 Hz telemetry, and a heartbeat toggle on GPIO 4 every second. Each remembers its own last-run time, so a slower task does not set the pace for the others.

```cpp
uint32_t now_us = micros();
if ((uint32_t)(now_us - previous_us) >= period_us) {
    uint32_t elapsed_us = now_us - previous_us;
    previous_us = now_us;
    task_motion_control();
}
```

A late task runs once and begins a new interval. That policy avoids a burst of old updates. Unsigned subtraction keeps the elapsed-time comparison valid across timer wraparound. Blocking inside any task would still delay every other task sharing the loop.

Execution time measures how long the task's work takes. Jitter compares the actual interval with the intended 10,000 µs. Reporting both from the slower telemetry task helps distinguish expensive work from irregular scheduling without making printing part of every motion update.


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

3. **Thomas C. Hayes and Paul Horowitz**. _[The Art of Electronics — companion manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.

   - _Digital-circuit and laboratory material_: logic signals, timing measurements, and instrument use; background for checking UART voltage levels and signal activity.

### **Software & Middleware Documentation**

1. **Espressif System**. _[ESP32 Arduino Core Documentation: Serial (UART)](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/serial.html)_.

   - _HardwareSerial API_: baud and framing setup, transmit/receive buffers, available data, and write behavior; relevant to telemetry throughput and loop delays.

2. **Espressif Systems**. _[General Purpose Timer (GPTimer) - ESP32 Programming Guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/peripherals/gptimer.html)_.

   - _Timer setup and alarm callbacks_: counter resolution, periodic/one-shot alarms, callback registration, and interrupt-context constraints for timed tasks.

3. **Espressif Systems**. _[Arduino Core for the ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/index.html)_.

   - _Getting Started, Libraries, and Troubleshooting_: core setup, peripheral API navigation, example programs, and debugging the development environment used for the scheduler.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Embedded-software course source](../source/build_slides.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Local teaching sequence accompanying the focused scheduler logic in these notes; the complete reference is in `firmware/task_scheduler/`.

2. **DCLab**. _[Legacy CAN Driver Source](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the lab's `2027_robot` checkout.

   - _Course connection_: CAN receive handling, command callbacks, and frame-processing functions: host-side examples of separating I/O from message interpretation.

3. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.
