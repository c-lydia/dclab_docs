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
