// DCLab course reference, extracted from the lesson credited to Lydia Chheng
// (>_terminal_gremlin / c-lydia). Original example retained for comparison.
#include <Arduino.h>

// Hardware pin definitions
const uint8_t PIN_PWM_OUTPUT = 18;       // PWM output or motor-driver input
const uint8_t PIN_HEARTBEAT_LED = 4;     // Dedicated status LED
const uint8_t PIN_BATTERY_ADC = 32;      // ADC1 input for battery divider

// LEDC hardware PWM configuration
const uint32_t PWM_FREQUENCY = 20000;    // 20 kHz PWM carrier
const uint8_t PWM_RESOLUTION = 8;        // 8-bit duty resolution: 0-255
const uint8_t LEDC_CHANNEL = 0;          // Hardware LEDC channel index

// Voltage-divider resistor values.
// The battery connects to R_TOP, and the ADC pin connects between R_TOP
// and R_BOTTOM. R_BOTTOM connects from the ADC pin to ESP32 ground.
const float R_TOP_OHMS = 100000.0f;      // 100 kOhm upper resistor
const float R_BOTTOM_OHMS = 22000.0f;    // 22 kOhm lower resistor

// Inverse divider ratio used to reconstruct battery voltage
const float DIVIDER_SCALE =
  (R_TOP_OHMS + R_BOTTOM_OHMS) / R_BOTTOM_OHMS;

// Exponential moving-average coefficient.
// Higher values respond faster but reject less noise.
const float FILTER_ALPHA = 0.15f;

// Battery safety thresholds for a 4S lithium-ion battery pack
const float V_BAT_EMPTY = 12.0f;         // 3.0 V per cell
const float V_BAT_FULL = 16.8f;          // 4.2 V per cell

// Scheduler timing intervals
const uint32_t INTERVAL_MOTION_US = 10000;   // 10 ms: 100 Hz motion task
const uint32_t INTERVAL_TELEMETRY_MS = 100;  // 100 ms: 10 Hz telemetry
const uint32_t INTERVAL_HEARTBEAT_MS = 1000; // 1 s: 1 Hz heartbeat

// Scheduler epoch timestamps
uint32_t last_motion_time_us = 0;
uint32_t last_telemetry_time_ms = 0;
uint32_t last_heartbeat_time_ms = 0;

// PWM state
uint8_t current_duty_count = 0;          // PWM duty value: 0-255
int8_t ramp_direction = 1;               // +1 accelerates, -1 decelerates

// Performance metrics
uint32_t loop_execution_time_us = 0;
uint32_t max_execution_time_us = 0;
int32_t loop_jitter_us = 0;

// Heartbeat state
bool heartbeat_state = false;

// Battery-sensing state
float raw_battery_voltage = 0.0f;
float filtered_battery_voltage = 0.0f;
float battery_percentage = 0.0f;
bool low_battery_flag = false;

// Initialize the ESP32 LEDC PWM peripheral
bool initHardwarePWM() {
  return ledcAttachChannel(
    PIN_PWM_OUTPUT,
    PWM_FREQUENCY,
    PWM_RESOLUTION,
    LEDC_CHANNEL
  );
}

// Write an 8-bit duty value to the PWM output
void setHardwarePWM(uint8_t duty_count) {
  ledcWrite(PIN_PWM_OUTPUT, duty_count);
}

// Read the battery voltage through the resistor divider.
//
// analogReadMilliVolts() uses the ESP32 ADC calibration data when available.
// This is more accurate than assuming every ADC count equals exactly 3.3 V.
float readBatteryVoltage() {
  const uint32_t pin_voltage_millivolts =
    analogReadMilliVolts(PIN_BATTERY_ADC);

  const float pin_voltage =
    pin_voltage_millivolts / 1000.0f;

  // Reconstruct the original battery voltage from the divider output
  return pin_voltage * DIVIDER_SCALE;
}

// Initialize the ADC and prime the moving-average filter
void initBatterySensing() {
  // Configure the ADC for 12-bit readings: values 0-4095
  analogReadResolution(12);

  // Configure the ADC input attenuation for the battery-divider voltage
  analogSetPinAttenuation(PIN_BATTERY_ADC, ADC_11db);

  // Take an initial sample so the filter does not begin at zero
  raw_battery_voltage = readBatteryVoltage();
  filtered_battery_voltage = raw_battery_voltage;
}

// Read, filter, and evaluate the battery voltage
void updateBatterySensing() {
  // Read the latest battery voltage measurement
  raw_battery_voltage = readBatteryVoltage();

  // Exponential moving-average low-pass filter:
  //
  // y[k] = alpha*x[k] + (1-alpha)*y[k-1]
  //
  // This suppresses fast switching noise and motor-current transients.
  filtered_battery_voltage =
    (FILTER_ALPHA * raw_battery_voltage) +
    ((1.0f - FILTER_ALPHA) * filtered_battery_voltage);

  // Convert the filtered pack voltage to a simple linear percentage.
  // This is an approximate voltage indicator, not a true state-of-charge
  // measurement because lithium-ion voltage depends on load and chemistry.
  if (filtered_battery_voltage <= V_BAT_EMPTY) {
    battery_percentage = 0.0f;
  } else if (filtered_battery_voltage >= V_BAT_FULL) {
    battery_percentage = 100.0f;
  } else {
    battery_percentage =
      ((filtered_battery_voltage - V_BAT_EMPTY) /
       (V_BAT_FULL - V_BAT_EMPTY)) * 100.0f;
  }

  // Assert the low-voltage warning after filtering
  low_battery_flag =
    filtered_battery_voltage < V_BAT_EMPTY;
}

// 100 Hz motion-control task
void taskMotionControl() {
  const uint32_t execution_start_us = micros();

  // Apply the current duty value to the hardware PWM peripheral
  setHardwarePWM(current_duty_count);

  // Reverse direction at the ramp endpoints
  if (current_duty_count == 255) {
    ramp_direction = -1; // Begin deceleration
  } else if (current_duty_count == 0) {
    ramp_direction = 1;  // Begin acceleration
  }

  // Update the duty value safely
  current_duty_count = static_cast<uint8_t>(
    static_cast<int16_t>(current_duty_count) + ramp_direction
  );

  // Measure execution time
  loop_execution_time_us = micros() - execution_start_us;

  // Track the worst observed execution time
  if (loop_execution_time_us > max_execution_time_us) {
    max_execution_time_us = loop_execution_time_us;
  }
}

// 10 Hz telemetry and battery-sensing task
void taskTelemetry() {
  // Update the ADC reading and low-pass filter
  updateBatterySensing();

  // Calculate theoretical PWM information
  const float duty_percent =
    (current_duty_count / 255.0f) * 100.0f;

  // This is the theoretical average voltage at the ESP32 GPIO pin.
  // It is not the motor voltage when an H-bridge driver is connected.
  const float theoretical_voltage =
    (current_duty_count / 255.0f) * 3.3f;

  // Use Serial.printf() for formatted output.
  // Serial.println() does not process printf-style format arguments.
  Serial.printf(
    "PWM_Duty: %u, Duty_pct: %.1f, Theoretical_V: %.3f, "
    "V_bat_Raw: %.2f, V_bat_Filt: %.2f, Bat_Pct: %.1f, "
    "Exec_us: %lu, MaxExec_us: %lu, Jitter_us: %ld\n",
    current_duty_count,
    duty_percent,
    theoretical_voltage,
    raw_battery_voltage,
    filtered_battery_voltage,
    battery_percentage,
    loop_execution_time_us,
    max_execution_time_us,
    loop_jitter_us
  );

  // Report the low-battery condition at the slower telemetry rate
  // instead of repeatedly printing from the fast control task.
  if (low_battery_flag) {
    Serial.println(
      "[ALARM] LOW BATTERY VOLTAGE BELOW 12.0 V"
    );
  }
}

// 1 Hz heartbeat task
void taskHeartbeat() {
  heartbeat_state = !heartbeat_state;

  digitalWrite(
    PIN_HEARTBEAT_LED,
    heartbeat_state ? HIGH : LOW
  );
}

// Arduino initialization function
void setup() {
  // Configure GPIO pins
  pinMode(PIN_PWM_OUTPUT, OUTPUT);
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);
  pinMode(PIN_BATTERY_ADC, INPUT);

  digitalWrite(PIN_PWM_OUTPUT, LOW);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);

  // Initialize the USB serial console
  Serial.begin(115200);
  delay(500); // Allow the serial interface to initialize

  Serial.println("POWER SENSING");

  // Initialize PWM
  if (!initHardwarePWM()) {
    Serial.println("[FATAL ERROR] Failed to initialize LEDC hardware");

    // Stop here if PWM initialization fails
    while (true) {
      delay(1000);
    }
  }

  // Start PWM at zero duty
  setHardwarePWM(0);

  // Initialize the battery ADC and divider measurement
  initBatterySensing();

  Serial.println(
    "[STATUS] Battery voltage divider initialized on GPIO 32"
  );

  // Initialize scheduler epochs
  const uint32_t now_us = micros();
  const uint32_t now_ms = millis();

  last_motion_time_us = now_us;
  last_telemetry_time_ms = now_ms;
  last_heartbeat_time_ms = now_ms;

  Serial.println("[STATUS] Power-monitoring scheduler started");
}

// Main Arduino loop
void loop() {
  const uint32_t current_time_us = micros();
  const uint32_t current_time_ms = millis();

  // 100 Hz motion-control task
  if ((uint32_t)(current_time_us - last_motion_time_us) >=
      INTERVAL_MOTION_US) {

    // Measure actual task-period timing
    const uint32_t actual_period_us =
      current_time_us - last_motion_time_us;

    // Calculate deviation from the nominal 10 ms period
    loop_jitter_us =
      static_cast<int32_t>(actual_period_us) -
      static_cast<int32_t>(INTERVAL_MOTION_US);

    // Preserve the absolute scheduling grid.
    // Unsigned subtraction handles micros() rollover correctly.
    last_motion_time_us += INTERVAL_MOTION_US;

    taskMotionControl();
  }

  // 10 Hz telemetry and battery-sensing task
  if ((uint32_t)(current_time_ms - last_telemetry_time_ms) >=
      INTERVAL_TELEMETRY_MS) {

    // Preserve the absolute scheduling grid
    last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;

    taskTelemetry();
  }

  // 1 Hz heartbeat task
  if ((uint32_t)(current_time_ms - last_heartbeat_time_ms) >=
      INTERVAL_HEARTBEAT_MS) {

    // Preserve the absolute scheduling grid
    last_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;

    taskHeartbeat();
  }
}
