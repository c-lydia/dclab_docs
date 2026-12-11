// DCLab course reference, extracted from the lesson credited to Lydia Chheng
// (>_terminal_gremlin / c-lydia). Original example retained for comparison.
#include <Arduino.h>

// Hardware pin and LEDC configuration constants
const uint8_t PWM_OUTPUT_PIN = 18;       // GPIO connected to the LED or driver input
const uint32_t PWM_FREQUENCY = 20000;    // 20 kHz ultrasonic PWM carrier
const uint8_t PWM_RESOLUTION = 8;        // 8-bit duty resolution: 0-255 counts
const uint8_t LEDC_CHANNEL = 0;           // Hardware LEDC channel index

// Non-blocking acceleration ramp timing
const uint32_t RAMP_INTERVAL_MS = 20;    // Update duty every 20 ms: 50 Hz ramp loop

// PWM state variables
uint8_t current_duty_count = 0;           // Current PWM duty value: 0-255
int8_t ramp_direction = 1;                // +1 accelerates, -1 decelerates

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

// Arduino initialization function
void setup() {
  // Start the USB serial console for diagnostics
  Serial.begin(115200);
  delay(500); // Allow the serial interface to initialize

  // Configure the PWM output pin
  pinMode(PWM_OUTPUT_PIN, OUTPUT);
  digitalWrite(PWM_OUTPUT_PIN, LOW);

  Serial.println("PWM DRIVER");

  // Initialize the hardware LEDC PWM peripheral
  if (!initHardwarePWM()) {
    Serial.println("[FATAL ERROR] Failed to initialize LEDC hardware");

    // Stop here if PWM initialization fails
    while (true) {
      delay(1000);
    }
  }

  // Start with the output disabled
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

  Serial.println("[STATUS] Starting non-blocking acceleration ramp");
}

// Main Arduino loop
void loop() {
  // This timestamp allows the loop to remain non-blocking
  static uint32_t previous_ramp_time_ms = 0;

  const uint32_t current_time_ms = millis();

  // Unsigned subtraction remains correct when millis() rolls over
  if ((uint32_t)(current_time_ms - previous_ramp_time_ms) >=
      RAMP_INTERVAL_MS) {

    // Advance on the intended timing grid instead of resetting to current time
    previous_ramp_time_ms += RAMP_INTERVAL_MS;

    // Apply the current duty value to the hardware PWM peripheral
    setHardwarePWM(current_duty_count);

    // Reverse direction at the endpoints of the ramp
    if (current_duty_count == 255) {
      ramp_direction = -1; // Begin deceleration
    } else if (current_duty_count == 0) {
      ramp_direction = 1;  // Begin acceleration
    }

    // Update the duty count without allowing unsigned underflow
    current_duty_count = static_cast<uint8_t>(
      static_cast<int16_t>(current_duty_count) + ramp_direction
    );

    // Print occasional diagnostic information
    if ((current_duty_count % 50) == 0) {
      const float duty_percent =
        (current_duty_count / 255.0f) * 100.0f;

      // This is the theoretical average voltage at the GPIO pin.
      // It is not the motor voltage when a motor driver is used.
      const float average_gpio_voltage =
        (current_duty_count / 255.0f) * 3.3f;

      Serial.printf(
        "[DRIVER] Duty: %3u / 255 (%5.1f%%) | "
        "Theoretical GPIO average: %5.3f V\n",
        current_duty_count,
        duty_percent,
        average_gpio_voltage
      );
    }
  }
}
