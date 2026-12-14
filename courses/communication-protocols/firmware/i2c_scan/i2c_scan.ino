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
