// DCLab course reference, extracted from the lesson credited to Lydia Chheng
// (>_terminal_gremlin / c-lydia). Original example retained for comparison.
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
