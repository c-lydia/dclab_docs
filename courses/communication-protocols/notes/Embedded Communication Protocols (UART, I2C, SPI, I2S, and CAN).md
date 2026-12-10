By: >_ terminal_gremlin (c-lydia ^_^)  
Chheng Lydia

## Microcontroller Communication Interfaces

The ESP32 exchanges commands and measurements with sensors, displays, audio devices, and other controllers. The interface determines how the signals are connected and how the data is transferred.

| Interface | Signals                         | Typical Use                                      |
| --------- | ------------------------------- | ------------------------------------------------ |
| UART      | TX, RX                          | Serial Monitor, commands, and telemetry          |
| I2C       | SDA, SCL                        | Sensors and configuration registers              |
| SPI       | SCK, MOSI, MISO, CS             | Displays, converters, and fast local peripherals |
| I2S       | BCLK, WS, SD; sometimes MCLK    | Digital microphones, DACs, and audio amplifiers  |
| CAN       | CANH, CANL through transceivers | Communication between controllers                |

Use the interface supported by the device. Check its logic voltage, transfer rate, and timing requirements. I2C, SPI, and I2S normally use short local connections. CAN uses a differential bus designed for communication between nodes.

### Logic Levels and Ground Reference

The course uses 3.3 V ESP32 GPIO signals. Check a module's signal levels separately from its power input, and connect the required ground reference. A 5 V supply input does not mean that every signal on the module is suitable for the ESP32.

The diagrams show signal connections. Check the selected module's datasheet for its power supply, enable pins, decoupling, and connector order.

## Asynchronous Serial Communication (UART)

### Transmit and Receive Connections

UART sends data without a separate clock wire. Connect one device's TX output to the other device's RX input. For communication in both directions, connect the second TX-to-RX path and share ground.

![UART transmitter and receiver](../../embedded-software/figures/uart.webp)

Do not join two TX outputs. GPIO-level UART also differs from the RS-232 electrical interface; use suitable interface hardware when the signal levels differ.

### Baud Rate and 8-N-1 Framing

Both devices must use the same baud rate and frame format. This lab uses `115200` baud and **8-N-1**:

- **Start bit:** LOW; marks the beginning of the character.
- **Data:** eight bits, sent least-significant bit first.
- **Parity:** none.
- **Stop bit:** HIGH; the line also stays HIGH when idle.

![UART 8-N-1 frame](../figures/uart_8n1.png)

### Serial Throughput

As in the task-scheduler lesson, each 8-N-1 byte requires ten transmitted bits:

$$R_{\mathrm{bytes}} = \frac{115200}{1+8+1} = 11520\ \mathrm{bytes/s}$$

A 120-byte line sent at 100 Hz requires 12,000 bytes/s, which exceeds this ideal capacity. At 10 Hz, the same line requires 1,200 bytes/s. Keep telemetry short and measure task timing after adding output; serial writes can wait for buffer space.

![UART payload demand versus telemetry update rate](../figures/uart_throughput.png)

The marked points compare 10 Hz and 100 Hz for the same message. Above the dashed capacity line, output accumulates in the buffer and eventually makes the sender wait.

### Message Formatting

UART transfers bytes; the application defines a complete message. Use a delimiter such as a newline, a maximum message length, and a receive timeout. Define units and validate the whole command before changing a motor target. Stop or reject stale commands when communication is lost.

## Inter-Integrated Circuit (I2C)

### Shared Data and Clock Lines

I2C uses **SDA** for data and **SCL** for clock. Connect the devices to the same two nets and share ground. Devices pull a line LOW or release it; pull-up resistors restore HIGH.

![I2C shared bus and pull-ups](../figures/i2c_bus.png)

Pull both lines to 3.3 V for this lab. Check for resistors already fitted to the modules: parallel pull-ups reduce the effective resistance. A 4.7 kΩ resistor can be a starting point on a short 100 kHz bus, but the final value depends on capacitance, rise time, and device sink-current limits.

### Addressing and Acknowledgement

The controller sends START, a seven-bit target address, and a read/write bit. The addressed receiver acknowledges by pulling SDA LOW on the ninth clock. Data bytes also have acknowledgement slots; STOP ends the transaction. START and STOP use SDA transitions while SCL is HIGH.

Use the **seven-bit address** with Arduino `Wire`. For example, address `0x68` appears on the wire as `0xD0` for writing or `0xD1` for reading. Pass `0x68` to the API. Targets with the same fixed address need address selection, separate buses, or a suitable multiplexer.

![I2C START, seven-bit address, write bit, acknowledgement, and STOP](../figures/i2c_address_timing.png)

Read the address bits while SCL is HIGH: `1101000` is `0x68`. The next zero selects writing; the target pulls SDA LOW for ACK on the ninth clock. START and STOP are the marked SDA transitions while SCL is HIGH.

### Reading Sensor Registers

An address scan checks whether a target responds. It does not identify the device or verify its measurements. Read the target's datasheet for register addresses, byte order, scaling, and transaction requirements.

A common register-read sequence is:

1. Write the register address.
2. Send a repeated START and change to reading, when the device requires it.
3. Read the requested bytes, NACK the final byte, and send STOP.

Check the write status and the number of bytes returned. The scanner in this lesson only probes addresses; a sensor driver must implement that sensor's register format.

### Transaction Timing

The example uses a 100 kHz bus and a 10 ms `Wire` timeout. A timeout limits a stalled operation; it does not make the operation non-blocking or guarantee the robot's 10 ms motion-task deadline. Measure transaction time before adding it to the scheduler.

## Serial Peripheral Interface (SPI)

### Clock, Data, and Chip Select

The controller generates **SCK** and selects a peripheral using **CS**. **MOSI** carries data from the controller; **MISO** returns data from the peripheral. Labels may also use COPI/CIPO or SDI/SDO. Interpret input and output relative to the device.

![SPI controller and separate chip-select lines](../figures/spi_bus.png)

Compatible peripherals can share clock and data lines, with a separate CS for each. Only the selected device should drive MISO. This lab uses active-LOW CS. The peripheral defines its commands, register format, and any acknowledgement or error checking.

### Clock Polarity and Phase

Match the peripheral's clock mode, bit order, maximum clock frequency, and CS timing:

| Mode | Idle Clock (CPOL) | Sample Edge (CPHA)   |
| ---- | ----------------- | -------------------- |
| 0    | LOW               | First edge: rising   |
| 1    | LOW               | Second edge: falling |
| 2    | HIGH              | First edge: falling  |
| 3    | HIGH              | Second edge: rising  |

The controller must generate clocks during reads too. Dummy bytes can provide those clocks; follow the device's command and dummy-cycle requirements.

![SPI mode 0 clock and sampling edges](../figures/spi_mode0_timing.png)

The dotted lines mark rising sample edges in mode 0. Read MOSI and MISO at those points: the example sends `0xA5` and receives `0x3C` during the same eight clocks. Data is prepared before the first sample edge and changes on falling edges. This illustrates a peripheral exchange; the loopback sketch returns the byte it sent.

### Transfer Time

At 1 MHz, eight bits take 8 µs. A 16-byte payload takes:

$$t_{\mathrm{payload}} = \frac{16\times8}{1000000} = 128\ \mu\mathrm{s}$$

Commands, dummy clocks, gaps, and software add time. Configure the bus with `beginTransaction()`, hold CS LOW during the transfer, release CS, then call `endTransaction()`.

## Inter-IC Sound (I2S)

### Digital Audio Signals

I2S transfers a continuous sequence of audio samples:

- **BCLK:** clocks the serial bits.
- **WS:** identifies the channel slot; LOW is left and HIGH is right in standard I2S.
- **SD:** carries the sample data.
- **MCLK:** an additional clock required by some codecs.

The device generating clocks can be a transmitter or receiver. Some audio devices also use I2C or SPI for configuration.

![I2S clocks and sample alignment](../figures/i2s_timing.png)

### Sample Alignment and Slot Width

Standard Philips I2S sends the most-significant bit one BCLK after the WS transition. Match the sample rate, channel slots, sample width, and alignment at both ends. Left-justified audio and PDM use different formats.

Slot width is the number of transmitted bits allocated to each channel. It can be larger than the number of meaningful sample bits.

### Bit Clock Calculation

The example uses 16,000 stereo frames per second and two 16-bit slots:

$$f_{\mathrm{BCLK}} = f_s\times N_{\mathrm{slots}}\times W_{\mathrm{slot}}$$

$$f_{\mathrm{BCLK}} = 16000\times2\times16 = 512000\ \mathrm{Hz}$$

WS completes 16,000 cycles per second. With 32-bit slots at the same frame rate, BCLK would be 1.024 MHz.

### Sample Rate and Audio Frequency

![I2S decoded test samples and waveform period](../figures/i2s_pcm_samples.png)

Each point is a decoded sample value, not the voltage on SD. At 16,000 stereo frames per second, the sketch sends eight frames at +1000 and eight at −1000 on both channels. The 16-frame period lasts 1 ms, producing a 1 kHz square wave. The sample rate, 512 kHz bit clock, and 1 kHz audio frequency describe different parts of the transfer.

### Buffering and DMA

The sketch stores 128 stereo frames in 512 bytes. This represents 8 ms of audio at 16 kHz. DMA moves buffered samples to the peripheral, while software supplies the next samples.

An audio write can wait for DMA space. Use a separate audio task with bounded queues when integrating it with motor control. Late refills can produce gaps even when the clock settings are correct.

## Controller Area Network (CAN)

### TWAI Controller and CAN Transceiver

The original ESP32 includes a **TWAI controller** for Classical CAN. It handles frames, arbitration, and frame checks. An external **transceiver** converts its logic signals to the differential CANH/CANL bus. The original ESP32 controller does not support CAN FD.

![Two-node CAN bus and termination](../figures/can_bus.png)

Use transceivers with ESP32-compatible logic levels. Follow their power and enable requirements. Connect CANH to CANH and CANL to CANL along a twisted pair, with a suitable ground reference for this non-isolated lab.

### Differential Signaling

The transceiver responds to the difference between the two bus wires:

$$V_{\mathrm{diff}} = V_{\mathrm{CANH}} - V_{\mathrm{CANL}}$$

![CANH, CANL, and differential voltage through recessive and dominant bits](../figures/can_differential_levels.png)

- **Recessive, logic 1:** the wires are near the same voltage, so the difference is approximately zero.
- **Dominant, logic 0:** CANH rises and CANL falls, producing a positive differential voltage.

The graph uses illustrative nominal high-speed CAN levels: 2.5 V on both wires when recessive, and 3.5 V / 1.5 V when dominant. These are bus levels, not ESP32 GPIO levels or guaranteed values for a particular transceiver. See [TI's CAN signaling explanation](https://www.ti.com/lit/an/sloa101b/sloa101b.pdf).

### Common-Mode Noise Rejection

![Equal noise on CANH and CANL and the unchanged differential voltage](../figures/can_common_mode_noise.png)

If the same disturbance adds 0.6 V to both wires, the dominant-state difference remains:

$$V_{\mathrm{diff}} = (3.5+0.6)-(1.5+0.6) = 2.0\ \mathrm{V}$$

The noise cancels in the subtraction. Twisted-pair wiring helps the wires experience similar interference. Real rejection is limited: unequal noise remains, and both inputs must stay within the transceiver's allowed common-mode range. Differential signaling does not remove the need for a suitable reference and correct termination.

### Bus Termination

Fit 120 Ω across CANH/CANL at each physical end. Intermediate nodes do not each need a terminator. Check whether the modules already include termination.

With power off, the two end resistors ideally measure:

$$R_{\mathrm{bus}} = \frac{120\times120}{120+120} = 60\ \Omega$$

Other circuit paths can affect the measurement. Use it as a wiring check, then verify actual communication.

### Frames and Arbitration

Classical CAN data frames carry up to eight payload bytes. Standard identifiers are 11 bits; extended identifiers are 29 bits. The application assigns message meaning to the identifier; it is not inherently a destination address.

When two standard data frames start together, the lower identifier wins arbitration. Dominant zero overrides recessive one at the first differing identifier bit. For example, `0x100` wins over `0x120`; the other node waits and retries. Do not assign the same identifier to competing messages with different payloads.

### Acknowledgement and Error Handling

A normal-mode transmitter needs another active node to acknowledge its frame. A listen-only monitor does not provide ACKs. An ACK confirms frame reception by another active node; it does not confirm that the intended application acted on the message.

Define payload units, byte order, update rate, and stale-data behavior. Repeated errors can put the controller into bus-off. The example reports this state and stops sending; correct the fault before resetting the test.

### DCLab Sources: From CAN Frame to ROS Topic

The [legacy `can_drive_c` implementation](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp) connects the bus concepts to the later robot lessons:

| Lab signal | Source function | Meaning of the payload |
| --- | --- | --- |
| Wheel feedback | `publish_encoder_feedback()` | Position and speed as two little-endian floats |
| Analog and digital inputs | `publish_digital_analog_feedback()` | Five normalized 12-bit channels and four digital states |
| Controller PWM | `pwm_command_callback()` | Four normalized duty requests encoded for the board |

The [shared message files](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages/msg) define what ROS nodes exchange; the driver defines how those fields are packed on CAN. Keep both sides on the same protocol version.

For a microcontroller-side example, the [DCLab Arduino Controller sketch](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/examples/ControllerBoard/ControllerBoard.ino) sends frames through an MCP2515, while this lesson's [CAN counter](../firmware/can_counter/can_counter.ino) uses the ESP32 TWAI peripheral. Both still require a compatible CAN transceiver and bus configuration. The Arduino library's Controller and Sensor input formats are documented as unchanged from V1; its V2 motor and encoder formats differ from the legacy driver.

## How to Test Communication Hardware

### Pre-Power Checks

- Disconnect power before changing jumpers. Check common ground and accidental shorts.
- Confirm signal levels and the module's power and enable connections.
- Check I2C pull-ups and CAN termination before running their tests.

### Multimeter and Logic Analyzer

Use a multimeter to check supply voltage and idle levels. UART TX normally idles near 3.3 V; I2C SDA and SCL should be HIGH when the bus is idle. A voltage reading cannot decode data or confirm timing.

Use a compatible logic analyzer to inspect UART framing, I2C addresses and ACKs, SPI clock edges, and I2S samples. For CAN, use a suitable bus interface or probe the transceiver's logic side with compatible equipment; do not connect an ordinary GPIO-level analyzer directly to CANH/CANL without checking its limits.

## Implementation: Communication Interfaces

### Board and Pin Configuration

Open Arduino IDE and select **ESP32 Dev Module** for the original ESP32-WROOM DevKit. These sketches were compiled with Arduino-ESP32 **3.3.10**. Open Serial Monitor at `115200` baud.

Use one example at a time. Power down and disconnect the robot's motor-driver and encoder harness before these tests: several pins are reused.

| Example | ESP32 Connections           | Required Hardware                              |
| ------- | --------------------------- | ---------------------------------------------- |
| UART    | TX17 → RX16                 | Jumper for local loopback                      |
| I2C     | SDA21, SCL22                | Compatible target and pull-ups to 3.3 V        |
| SPI     | SCK18, MISO19, MOSI23, CS27 | MOSI23 → MISO19 jumper                         |
| I2S     | BCLK26, WS25, DOUT27        | Logic analyzer or compatible I2S DAC/amplifier |
| CAN     | TX21 → TXD, RX22 ← RXD      | Two boards, two transceivers, terminated bus   |

### UART Loopback Firmware

With power off, connect `GPIO 17` to `GPIO 16` on one board. UART2 sends the test data; the USB serial connection displays the returned bytes. Upload [uart_loopback.ino](../firmware/uart_loopback/uart_loopback.ino).

```cpp
#include <Arduino.h>

// Standalone ESP32-WROOM bench: jumper GPIO17 (TX) to GPIO16 (RX).
HardwareSerial uartPort(2);
uint32_t lastSend = 0;
uint32_t sequence = 0;

void setup() {
  Serial.begin(115200);
  uartPort.begin(115200, SERIAL_8N1, 16, 17);
  Serial.println("UART loopback: TX17 -> RX16");
}

void loop() {
  const uint32_t now = millis();
  if (now - lastSend >= 1000) {
    lastSend = now;
    uartPort.printf("seq:%lu\n", (unsigned long)sequence++);
  }
  // Bounded work per pass; this is a byte echo, not a command parser.
  for (uint8_t n = 0; n < 32 && uartPort.available(); ++n) {
    Serial.write((uint8_t)uartPort.read());
  }
}
```

**Test**

1. Open Serial Monitor at `115200` baud. Expect `seq:0`, `seq:1`, and subsequent lines about once per second.
2. Power off, remove the jumper, and repeat. Returned lines should stop.
3. Restore the jumper. This verifies the local UART path; a second device still needs matching settings and message parsing.

### I2C Address Scanner Firmware

Connect the target to `SDA21`, `SCL22`, compatible power, and ground. Check pull-ups to 3.3 V. Upload [i2c_scan.ino](../firmware/i2c_scan/i2c_scan.ino).

The sketch probes ordinary seven-bit addresses `0x08` through `0x77`, one address per scheduled call. Use a known lab target; an address-only probe is not a universal device-identification command.

```cpp
#include <Arduino.h>
#include <Wire.h>

bool ready = false;
uint8_t address = 0x08;
uint16_t found = 0;
uint32_t lastProbe = 0;

void setup() {
  Serial.begin(115200);
  ready = Wire.begin(21, 22, 100000);  // SDA, SCL, Hz
  Wire.setTimeOut(10);               // Bounds a stalled transaction.
  Serial.println(ready ? "I2C scan 0x08..0x77" : "I2C init failed");
}

void loop() {
  if (!ready) return;
  const uint32_t now = millis();
  if (now - lastProbe < 20) return;
  lastProbe = now;
  Wire.beginTransmission(address);
  const uint8_t status = Wire.endTransmission();
  if (status == 0) {
    Serial.printf("ACK at 0x%02X\n", address);
    ++found;
  } else if (status != 2) {
    Serial.printf("0x%02X error %u\n", address, status);
  }
  if (++address > 0x77) {
    Serial.printf("Scan complete: %u responding addresses\n", found);
    address = 0x08;
    found = 0;
  }
}
```

**Test**

1. Run the scanner at 100 kHz and record the reported address.
2. Compare it with the device's datasheet and address-pin setting.
3. Check that the address responds consistently. An ACK confirms a response, not the accuracy of sensor data.

### SPI Loopback Firmware

With no peripheral attached, connect `MOSI23` to `MISO19`. The example uses `SCK18`, `CS27`, 1 MHz, mode 0, and MSB-first order. Upload [spi_loopback.ino](../firmware/spi_loopback/spi_loopback.ino).

```cpp
#include <Arduino.h>
#include <SPI.h>

// Standalone bench: jumper MOSI23 to MISO19. CS27 has no target attached.
constexpr int CS_PIN = 27;
uint32_t lastTransfer = 0;
uint8_t sent = 0x55;

void setup() {
  Serial.begin(115200);
  pinMode(CS_PIN, OUTPUT);
  digitalWrite(CS_PIN, HIGH);
  SPI.begin(18, 19, 23, CS_PIN);  // SCK, MISO, MOSI, CS
  Serial.println("SPI loopback: MOSI23 -> MISO19");
}

void loop() {
  const uint32_t now = millis();
  if (now - lastTransfer < 500) return;
  lastTransfer = now;
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(CS_PIN, LOW);
  const uint8_t received = SPI.transfer(sent);
  digitalWrite(CS_PIN, HIGH);
  SPI.endTransaction();
  Serial.printf("TX:%02X RX:%02X %s\n", sent, received,
                sent == received ? "PASS" : "FAIL");
  sent = (sent == 0x55) ? 0xAA : 0x55;
}
```

**Test**

1. Expect alternating `0x55` and `0xAA` values with matching TX/RX and `PASS` about every half second.
2. If available, observe CS and the eight clock pulses for each byte.
3. Test a real peripheral separately with its required commands and timing. The loopback jumper bypasses those requirements.

### I2S Sample Generation Firmware

Upload [i2s_tone.ino](../firmware/i2s_tone/i2s_tone.ino). Connect a compatible logic analyzer to `BCLK26`, `WS25`, `DOUT27`, and ground.

For listening, use an I2S DAC/amplifier with suitable power and speaker wiring. Connect the three signals to its BCLK, WS/LRCLK, and digital input. Do not connect a speaker directly to DOUT. This sketch supplies no MCLK, so the audio device must support that configuration.

```cpp
#include <Arduino.h>
#include <ESP_I2S.h>

I2SClass audio;
constexpr uint32_t SAMPLE_RATE = 16000;
constexpr size_t FRAMES = 128;
int16_t pcm[FRAMES * 2];  // Interleaved left, right; 16-bit slots.
bool ready = false;
uint32_t phase = 0;

void setup() {
  Serial.begin(115200);
  audio.setPins(26, 25, 27);  // BCLK, WS, DOUT; no DIN or MCLK.
  ready = audio.begin(I2S_MODE_STD, SAMPLE_RATE,
                      I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
  Serial.println(ready ? "I2S: 16 kHz stereo, 1 kHz test tone"
                       : "I2S init failed");
}

void loop() {
  if (!ready) return;
  for (size_t i = 0; i < FRAMES; ++i) {
    const int16_t value = (phase < 8) ? 1000 : -1000;
    pcm[2 * i] = value;
    pcm[2 * i + 1] = value;
    phase = (phase + 1) % 16;
  }
  // Writes can wait for DMA space. Run audio in its own task in a robot.
  const uint8_t *bytes = reinterpret_cast<const uint8_t *>(pcm);
  size_t offset = 0;
  while (offset < sizeof(pcm)) {
    const size_t written = audio.write(bytes + offset, sizeof(pcm) - offset);
    if (written == 0) {
      Serial.println("I2S write failed; restart after checking configuration");
      ready = false;
      return;
    }
    offset += written;
  }
}
```

**Test**

1. Check BCLK near 512 kHz and WS near 16 kHz.
2. Decode standard I2S with 16-bit stereo slots and the one-bit offset after WS.
3. Expect +1000 for eight frames and −1000 for eight frames on both channels. The 16-frame pattern gives a 1 kHz square wave at the 16 kHz sample rate.

### CAN Counter Firmware

Connect each ESP32 to its transceiver: `TX21` to TXD and `RX22` to RXD. Join the two transceivers through a terminated CANH/CANL bus with a suitable reference. Both nodes use 500 kbit/s in normal mode.

Upload [can_counter.ino](../firmware/can_counter/can_counter.ino) with `CAN_SENDER` set to 1 on the sender and 0 on the receiver. This example uses the classic `driver/twai.h` API available in Arduino-ESP32 3.3.10; keep that API consistent within the example.

The sender uses standard ID `0x123` and a two-byte unsigned counter, high byte first. For example, `0x01 0x02` represents 258. The receiver checks frame type, identifier, and length before decoding.

```cpp
#include <Arduino.h>
#include <driver/twai.h>

// Two ESP32-WROOM boards, each with a 3.3-V-compatible CAN transceiver.
// Build once with true (sender), once with false (receiver).
#ifndef CAN_SENDER
#define CAN_SENDER 1
#endif
constexpr bool SEND_COUNTER = CAN_SENDER != 0;
bool ready = false;
uint32_t lastSend = 0;
uint16_t counter = 0;

void setup() {
  Serial.begin(115200);
  twai_general_config_t general =
      TWAI_GENERAL_CONFIG_DEFAULT(GPIO_NUM_21, GPIO_NUM_22, TWAI_MODE_NORMAL);
  general.alerts_enabled = TWAI_ALERT_TX_SUCCESS | TWAI_ALERT_TX_FAILED |
                          TWAI_ALERT_BUS_OFF | TWAI_ALERT_RX_QUEUE_FULL;
  twai_timing_config_t timing = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t filter = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  esp_err_t error = twai_driver_install(&general, &timing, &filter);
  if (error == ESP_OK) error = twai_start();
  ready = error == ESP_OK;
  Serial.printf("CAN init: %s; role: %s\n", esp_err_to_name(error),
                SEND_COUNTER ? "sender" : "receiver");
}

void loop() {
  if (!ready) return;
  uint32_t alerts = 0;
  if (twai_read_alerts(&alerts, 0) == ESP_OK) {
    if (alerts & TWAI_ALERT_TX_SUCCESS) Serial.println("TX acknowledged");
    if (alerts & TWAI_ALERT_TX_FAILED) Serial.println("TX failed");
    if (alerts & TWAI_ALERT_RX_QUEUE_FULL) Serial.println("RX queue full");
    if (alerts & TWAI_ALERT_BUS_OFF) {
      Serial.println("BUS OFF: inspect wiring/rate/termination, then reset");
      ready = false;  // Explicit bench recovery; no endless retry loop.
      return;
    }
  }
  const uint32_t now = millis();
  if (SEND_COUNTER && now - lastSend >= 1000) {
    lastSend = now;
    twai_message_t message = {};
    message.identifier = 0x123;  // Standard data frame: extd and rtr remain 0.
    message.data_length_code = 2;
    message.data[0] = uint8_t(counter >> 8);
    message.data[1] = uint8_t(counter);
    const esp_err_t result = twai_transmit(&message, 0);
    if (result == ESP_OK) {
      Serial.printf("Queued counter %u\n", counter++);
    } else {
      Serial.printf("Queue error: %s\n", esp_err_to_name(result));
    }
  }
  twai_message_t received = {};
  for (uint8_t n = 0; n < 8 && twai_receive(&received, 0) == ESP_OK; ++n) {
    if (!received.extd && !received.rtr && received.identifier == 0x123 &&
        received.data_length_code == 2) {
      const uint16_t value = (uint16_t(received.data[0]) << 8) | received.data[1];
      Serial.printf("RX ID:123 counter:%u\n", value);
    }
  }
}
```

**Test**

1. Check for the queued-message line and `TX acknowledged` on the sender.
2. Confirm incrementing `RX ID:123 counter:` values on the receiver, about once per second.
3. A successful `twai_transmit()` only confirms acceptance by the driver. Check the TX-success alert and receiver output to verify the transfer.
4. If bus-off occurs, inspect wiring, termination, transceivers, and bit rate. Correct the cause, then reset the lab nodes. Automated recovery needs a separate application policy.

## Integration with the Robot Scheduler

### Pin Conflicts

The robot already uses `GPIO 16/17` for the right encoder, `GPIO 18/19` for motor PWM, `GPIO 25/26/27/33` for motor direction, `GPIO 32` for battery sensing, and `GPIO 4` for heartbeat. Prepare a combined pin map before adding the communication examples. The I2C and CAN examples also share `GPIO 21/22`.

### Communication Task Timing

Keep the complete motor, battery, encoder, and heartbeat firmware as the starting point. Receive into a bounded buffer or queue, validate a complete message, and publish the latest valid command or measurement.

Keep sensor transactions and printing out of the fast motion task where possible. Give continuous audio its own task. Compare execution time and late updates before and after adding each interface, as in the task-scheduler lesson.

## Debugging

### UART Output Garbled or Missing

- Match baud rate and framing at both endpoints.
- Check TX-to-RX wiring, GPIO numbers, ground, and the selected monitor port.
- Reduce output if printing delays other tasks.

### I2C Target Does Not Acknowledge

- Check target power, pull-ups, and idle HIGH levels on SDA/SCL.
- Confirm the seven-bit address. Inspect a short or stalled target if a line stays LOW.
- If ACKs work but readings are wrong, check register format, repeated START, returned byte count, and byte order.

### SPI Returns Incorrect Bytes

- Check CS, power, and MISO drive. An undriven MISO may return `0xFF`; all-zero data also needs investigation.
- Match clock mode and bit order to the device.
- Reduce clock speed and inspect wiring if errors are intermittent.

### I2S Output Has Noise or Gaps

- Check initialization, BCLK, and WS before examining sample values.
- Confirm format, slot width, and channel alignment using the known test pattern.
- Check buffer refills and producer timing when gaps occur.

### CAN Frames Are Not Delivered

- Check that a second active node uses the same bit rate and can provide ACKs.
- Check transceiver supply and enable pins, CANH/CANL wiring, reference, and termination.
- Read error alerts. Correct the fault before restarting a bus-off node.

## References

### **Hardware Specifications & Technical Application Notes**

1. **NXP**. _[I2C-bus Specification and User Manual, UM10204](https://www.nxp.com/docs/en/user-guide/UM10204.pdf)_.

   - _Bus protocol and electrical timing_: SDA/SCL signaling, START/STOP conditions, addressing, ACK/NACK, clock stretching, pull-up selection, and rise-time limits.

2. **Texas Instruments**. _[Introduction to the Controller Area Network (CAN), SLOA101B](https://www.ti.com/lit/an/sloa101b/sloa101b.pdf)_.

   - _CAN fundamentals and physical layer_: frame fields, identifier-based arbitration, differential signaling, transceiver connections, and bus termination.

### **Software & Middleware Documentation**

1. **Espressif Systems**. _[ESP32 Arduino Core Documentation: Serial (UART)](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/serial.html)_.

   - _HardwareSerial API_: baud rate and frame configuration, RX/TX pin assignment, buffered reads and writes, and receive availability for the UART loopback test.

2. **Espressif Systems**. _[ESP32 Arduino Core Documentation: I2C](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2c.html)_.

   - _Wire API_: bus initialization, clock configuration, addressed transfers, repeated-start transactions, and status codes used by the address scanner.

3. **Espressif Systems**. _[ESP32 Arduino Core Documentation: SPI](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/spi.html)_.

   - _SPI API and examples_: bus and pin selection, transaction settings, clock mode, chip-select handling, and byte transfers for the loopback experiment.

4. **Espressif Systems**. _[ESP32 Arduino Core Documentation: I2S](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2s.html)_.

   - _I2SClass API_: clock and data pins, sample rate, data width, slot configuration, and stream reads/writes for digital audio samples.

5. **Espressif Systems**. _[ESP32 TWAI Overview, ESP-IDF 5.5](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32/api-reference/peripherals/twai.html)_.

   - _Controller overview and node-based driver_: external transceiver wiring, bit timing, frame transmission/reception, filtering, and bus-error recovery; background for the CAN hardware discussion.

6. **Espressif Systems**. _[Classic TWAI Driver API, ESP-IDF 5.4](https://docs.espressif.com/projects/esp-idf/en/v5.4/esp32/api-reference/peripherals/twai.html)_.

   - _Classic driver configuration and operation_: `twai_driver_install()`, `twai_start()`, `twai_transmit()`, `twai_receive()`, alerts, and recovery—the API family used in the bench firmware.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Communication protocol firmware](../firmware)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: Standalone UART, I2C, SPI, I2S, and CAN examples supplied with this course.

2. **Soubun Tang (DCLab; `soubun72`)**. _[Legacy Custom ROS 2 Messages](https://github.com/c-lydia/2027_robot/tree/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages)_. Shared DCLab interfaces in the `2027_robot` checkout.

   - _`msg/EncoderFeedback.msg`_: the old `can_id`, `speed`, and `position` definition. The package maintainer is Soubun Tang, identified by `soubungit@gmail.com` (`soubun` / `soubun72`). This is the interface used by the omni-robot lesson.

3. **DCLab**. _[Legacy C++ CAN Driver Integration](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the `2027_robot` repository.

   - _`publish_encoder_feedback()`_: reads little-endian position and speed from the legacy 8-byte payload and publishes `/encoder_feedback`. The source-file commit records Lydia Chheng adding this repository copy; it does not establish original driver authorship. The host project's robot geometry is not adopted by the omni-robot lesson.

4. **Soubun Tang (DCLab; `soubun72`)**. _[DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md)_.

   - _Source and credit_: [`library.properties`](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/library.properties) lists DCLab and `soubungit@gmail.com`; Git commit metadata uses `soubun72`. The linked Controller and Sensor examples connect the library to this lesson. These interfaces are documented as unchanged from V1; the library's motor and encoder protocol is V2.
