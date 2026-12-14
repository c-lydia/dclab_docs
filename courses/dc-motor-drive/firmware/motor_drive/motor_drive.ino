// DCLab course reference, extracted from the lesson credited to Lydia Chheng
// (>_terminal_gremlin / c-lydia). Original example retained for comparison.
#include <Arduino.h>

// Motor Driver Channel A (Left Pair: Front Left + Rear Left Parallel)
const uint8_t PIN_PWMA = 18;          // Hardware PWM speed control
const uint8_t PIN_AIN1 = 25;          // Direction control logic 1
const uint8_t PIN_AIN2 = 27;          // Direction control logic 2

// Motor Driver Channel B (Right Pair: Front Right + Rear Right Parallel)
const uint8_t PIN_PWMB = 19;          // Hardware PWM speed control
const uint8_t PIN_BIN1 = 26;          // Direction control logic 1
const uint8_t PIN_BIN2 = 33;          // Direction control logic 2

// Driver Global Controls & Diagnostics
const uint8_t PIN_STBY = 5;           // Active-HIGH driver enable (Standby)
const uint8_t PIN_HEARTBEAT_LED = 4;   // 1 Hz heartbeat status LED
const uint8_t PIN_BATTERY_ADC = 32;    // Analog battery voltage divider input

// Hardware PWM Configuration (LEDC Peripheral)
const uint32_t PWM_FREQUENCY = 20000;  // 20 kHz ultrasonic PWM carrier frequency
const uint8_t PWM_RESOLUTION = 8;      // 8-bit duty resolution (0 - 255 counts)
const uint8_t LEDC_CHANNEL_LEFT = 0;   // Hardware LEDC channel index 0
const uint8_t LEDC_CHANNEL_RIGHT = 1;  // Hardware LEDC channel index 1

// ADC & Battery Sensing Calibration
const float ADC_REF_VOLTAGE = 3.30f;   // ESP32 ADC reference voltage
const float ADC_MAX_COUNTS = 4095.0f;  // 12-bit ADC full-scale counts
const float R1_KOHM = 100.0f;          // Upper divider resistor (100 kΩ)
const float R2_KOHM = 22.0f;           // Lower divider resistor (22 kΩ)
const float VOLTAGE_DIVIDER_RATIO = (R1_KOHM + R2_KOHM) / R2_KOHM; // K_inv = 5.545455

// Scheduler Timing Intervals
const uint32_t INTERVAL_MOTION_US = 10000;   // 10 ms: 100 Hz core control loop
const uint32_t INTERVAL_TELEMETRY_MS = 100;  // 100 ms: 10 Hz telemetry loop
const uint32_t INTERVAL_HEARTBEAT_MS = 1000; // 1 s: 1 Hz heartbeat status loop

uint32_t last_motion_time_us = 0;
uint32_t last_telemetry_time_ms = 0;
uint32_t last_heartbeat_time_ms = 0;

// Motor Duty Cycles & Directions
int16_t left_command_duty = 0;        // Target left duty (-255 to +255)
int16_t right_command_duty = 0;       // Target right duty (-255 to +255)
bool driver_enabled = false;          // Standby status flag

// Battery Telemetry State
float filtered_battery_voltage = 12.0f; // Low-pass filtered voltage

// Heartbeat LED State
bool heartbeat_state = false;

bool initMotorDriver() {
  // Configure Direction & Standby Control Pins as Digital Outputs
  pinMode(PIN_AIN1, OUTPUT);
  pinMode(PIN_AIN2, OUTPUT);
  pinMode(PIN_BIN1, OUTPUT);
  pinMode(PIN_BIN2, OUTPUT);
  pinMode(PIN_STBY, OUTPUT);

  // Assert initial safe state: Driver disabled (Standby LOW)
  digitalWrite(PIN_STBY, LOW);
  digitalWrite(PIN_AIN1, LOW);
  digitalWrite(PIN_AIN2, LOW);
  digitalWrite(PIN_BIN1, LOW);
  digitalWrite(PIN_BIN2, LOW);

  // Attach LEDC PWM channels to output pins
  bool left_pwm_ok = ledcAttachChannel(PIN_PWMA, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_LEFT);
  bool right_pwm_ok = ledcAttachChannel(PIN_PWMB, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_RIGHT);

  if (!left_pwm_ok || !right_pwm_ok) {
    return false;
  }

  // Set initial duty cycles to zero
  ledcWrite(PIN_PWMA, 0);
  ledcWrite(PIN_PWMB, 0);

  // Enable the driver by bringing STBY HIGH
  digitalWrite(PIN_STBY, HIGH);
  driver_enabled = true;

  return true;
}

// Low-level Channel A (Left Motor Pair) Drive Function
void setLeftMotorSpeed(int16_t duty_count) {
  // Constrain duty count to valid [-255, +255] range
  duty_count = constrain(duty_count, -255, 255);

  if (duty_count > 0) {
    // Forward Drive
    digitalWrite(PIN_AIN1, HIGH);
    digitalWrite(PIN_AIN2, LOW);
    ledcWrite(PIN_PWMA, static_cast<uint8_t>(duty_count));
  } else if (duty_count < 0) {
    // Reverse Drive
    digitalWrite(PIN_AIN1, LOW);
    digitalWrite(PIN_AIN2, HIGH);
    ledcWrite(PIN_PWMA, static_cast<uint8_t>(-duty_count));
  } else {
    // Active Brake Mode (Fast Decay)
    digitalWrite(PIN_AIN1, LOW);
    digitalWrite(PIN_AIN2, LOW);
    ledcWrite(PIN_PWMA, 0);
  }
}

// Low-level Channel B (Right Motor Pair) Drive Function
void setRightMotorSpeed(int16_t duty_count) {
  duty_count = constrain(duty_count, -255, 255);

  if (duty_count > 0) {
    // Forward Drive
    digitalWrite(PIN_BIN1, HIGH);
    digitalWrite(PIN_BIN2, LOW);
    ledcWrite(PIN_PWMB, static_cast<uint8_t>(duty_count));
  } else if (duty_count < 0) {
    // Reverse Drive
    digitalWrite(PIN_BIN1, LOW);
    digitalWrite(PIN_BIN2, HIGH);
    ledcWrite(PIN_PWMB, static_cast<uint8_t>(-duty_count));
  } else {
    // Active Brake Mode (Fast Decay)
    digitalWrite(PIN_BIN1, LOW);
    digitalWrite(PIN_BIN2, LOW);
    ledcWrite(PIN_PWMB, 0);
  }
}

// High-Level Open-Loop Chassis Drive Function
void driveRobot(int16_t left_duty, int16_t right_duty) {
  left_command_duty = left_duty;
  right_command_duty = right_duty;
  setLeftMotorSpeed(left_command_duty);
  setRightMotorSpeed(right_command_duty);
}

// Read and Filter Battery Voltage
void updateBatteryVoltage() {
  uint16_t raw_adc = analogRead(PIN_BATTERY_ADC);
  float raw_pin_voltage = (raw_adc / ADC_MAX_COUNTS) * ADC_REF_VOLTAGE;
  float instantaneous_battery_voltage = raw_pin_voltage * VOLTAGE_DIVIDER_RATIO;

  // Exponential Low-Pass Filter (alpha = 0.15)
  const float ALPHA = 0.15f;
  filtered_battery_voltage = (ALPHA * instantaneous_battery_voltage) + ((1.0f - ALPHA) * filtered_battery_voltage);
}

// 100 Hz Core Motion Control Task
void task_motion_control() {
  // Execute open-loop motion ramp sequence based on uptime (8-second total loop)
  uint32_t current_ms = millis();
  uint32_t cycle = (current_ms / 2000) % 4;

  switch (cycle) {
    case 0: // Forward Drive
      driveRobot(180, 180);
      break;
    case 1: // Reverse Drive
      driveRobot(-180, -180);
      break;
    case 2: // Spin Turn Left
      driveRobot(-150, 150);
      break;
    case 3: // Active Stop
      driveRobot(0, 0);
      break;
  }
}

// 10 Hz Telemetry Logging Task
void task_telemetry() {
  updateBatteryVoltage();

  // Output Key-Value formatted stream for Arduino Serial Plotter
	Serial.printf(
	  "L_Duty:%d,R_Duty:%d,V_Bat:%.2f,STBY:%d\n",
	   left_command_duty,
	   right_command_duty,
	   filtered_battery_voltage,
	   driver_enabled ? 1 : 0
	);
}

// 1 Hz Heartbeat LED Task
void task_heartbeat() {
  heartbeat_state = !heartbeat_state;
  digitalWrite(PIN_HEARTBEAT_LED, heartbeat_state ? HIGH : LOW);
}

void setup() {
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);

  Serial.begin(115200);
  delay(500);

  Serial.println("[SYSTEM] Initializing Robot Hardware...");

  if (!initMotorDriver()) {
    Serial.println("[FATAL ERROR] Motor Driver Initialization Failed!");
    while (true) {
      digitalWrite(PIN_HEARTBEAT_LED, HIGH);
      delay(100);
      digitalWrite(PIN_HEARTBEAT_LED, LOW);
      delay(100);
    }
  }

  // Anchor scheduler timebases
  uint32_t start_us = micros();
  uint32_t start_ms = millis();
  last_motion_time_us = start_us;
  last_telemetry_time_ms = start_ms;
  last_heartbeat_time_ms = start_ms;

  Serial.println("[SYSTEM] Motor Driver & Open-Loop Motion Controller Running.");
}

void loop() {
  uint32_t current_us = micros();
  uint32_t current_ms = millis();

  // 100 Hz Motion Control Task
  if ((uint32_t)(current_us - last_motion_time_us) >= INTERVAL_MOTION_US) {
    last_motion_time_us += INTERVAL_MOTION_US;
    task_motion_control();
  }

  // 10 Hz Telemetry Task
  if ((uint32_t)(current_ms - last_telemetry_time_ms) >= INTERVAL_TELEMETRY_MS) {
    last_telemetry_time_ms += INTERVAL_TELEMETRY_MS;
    task_telemetry();
  }

  // 1 Hz Heartbeat Task
  if ((uint32_t)(current_ms - last_heartbeat_time_ms) >= INTERVAL_HEARTBEAT_MS) {
    last_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;
    task_heartbeat();
  }
}
