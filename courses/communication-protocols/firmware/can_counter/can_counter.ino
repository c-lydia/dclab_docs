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
