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
