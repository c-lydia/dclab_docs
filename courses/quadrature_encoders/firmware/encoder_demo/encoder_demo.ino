#include <Arduino.h>

// Original ESP32 DevKit, Arduino-ESP32 3.x.
// Measure each encoder's X1 counts per wheel turn before setting these.
// Zero leaves RPM and wheel-speed output disabled; counts still work.
const float LEFT_CPR = 0.0f;
const float RIGHT_CPR = 0.0f;
const float WHEEL_RADIUS_M = 0.033f; // Example only: measure your wheel.
const float FILTER_ALPHA_SPEED = 0.20f;
const uint32_t SAMPLE_US = 10000;
const int16_t TEST_DUTY = 96; // 0..255; use with wheels lifted.
const uint8_t PIN_STBY = 5;
const uint8_t PIN_HEARTBEAT_LED = 4;
const uint8_t PIN_BATTERY_ADC = 32;
const float DIVIDER_SCALE = (100000.0f + 22000.0f) / 22000.0f;
const float FILTER_ALPHA_BATTERY = 0.15f;
const float V_BAT_EMPTY = 12.0f;
const float V_BAT_FULL = 16.8f;
// Enable to run the original forward/reverse/turn/stop demonstration.
// Leave false for count calibration and manual commands.
const bool AUTO_SEQUENCE = false;

struct Motor {
  uint8_t pwm, in1, in2, channel;
};
const Motor LEFT_MOTOR = {18, 25, 27, 0};
const Motor RIGHT_MOTOR = {19, 26, 33, 1};

struct Encoder {
  uint8_t a, b;
  volatile uint32_t ticks;
};
Encoder leftEncoder = {34, 35, 0};
// GPIO 16/17 avoid GPIO 36/39's interrupt restriction during ADC use.
// Use an ESP32-WROOM DevKit with these pins free (not a PSRAM module).
Encoder rightEncoder = {16, 17, 0};
// One shared spinlock for ISR updates and main-loop snapshots.
portMUX_TYPE encoderMux = portMUX_INITIALIZER_UNLOCKED;

void ARDUINO_ISR_ATTR onEncoder(void* arg) {
  Encoder* enc = static_cast<Encoder*>(arg);
  const bool positive = digitalRead(enc->b) == LOW;
  portENTER_CRITICAL_ISR(&encoderMux);
  // Unsigned counters wrap predictably, including while reversing.
  if (positive) enc->ticks = enc->ticks + 1u;
  else enc->ticks = enc->ticks - 1u;
  portEXIT_CRITICAL_ISR(&encoderMux);
}

void snapshot(uint32_t& left, uint32_t& right, uint32_t& timeUs) {
  // Copy only; calculate speed and print after releasing the lock.
  portENTER_CRITICAL(&encoderMux);
  left = leftEncoder.ticks;
  right = rightEncoder.ticks;
  timeUs = micros();
  portEXIT_CRITICAL(&encoderMux);
}

// Convert a wrapped difference without signed integer overflow.
// Requires fewer than 2^31 counts between samples.
int32_t tickDelta(uint32_t now, uint32_t previous) {
  const uint32_t difference = now - previous;
  if (difference <= 0x7FFFFFFFu) {
    return static_cast<int32_t>(difference);
  }
  return -static_cast<int32_t>(0xFFFFFFFFu - difference) - 1;
}

bool initMotor(const Motor& motor) {
  pinMode(motor.in1, OUTPUT);
  pinMode(motor.in2, OUTPUT);
  digitalWrite(motor.in1, LOW);
  digitalWrite(motor.in2, LOW);
  const bool ok = ledcAttachChannel(motor.pwm, 20000, 8, motor.channel);
  if (ok) ledcWrite(motor.pwm, 0);
  return ok;
}

void setMotor(const Motor& motor, int16_t duty) {
  ledcWrite(motor.pwm, 0);
  digitalWrite(motor.in1, duty > 0 ? HIGH : LOW);
  digitalWrite(motor.in2, duty < 0 ? HIGH : LOW);
  ledcWrite(motor.pwm, static_cast<uint8_t>(duty < 0 ? -duty : duty));
}

int16_t leftDuty = 0, rightDuty = 0;
void drive(int16_t left, int16_t right) {
  digitalWrite(PIN_STBY, LOW);
  setMotor(LEFT_MOTOR, left);
  setMotor(RIGHT_MOTOR, right);
  leftDuty = left;
  rightDuty = right;
  digitalWrite(PIN_STBY, left == 0 && right == 0 ? LOW : HIGH);
}

uint32_t previousLeft = 0, previousRight = 0, previousSampleUs = 0;
uint32_t lastPrintMs = 0;
uint32_t lastHeartbeatMs = 0, sequenceStartMs = 0;
uint32_t executionUs = 0, maximumExecutionUs = 0;
int32_t jitterUs = 0;
int64_t totalLeft = 0, totalRight = 0;
float rawLeftRPM = 0, rawRightRPM = 0;
float leftRPM = 0, rightRPM = 0;
float rawBatteryVoltage = 0, filteredBatteryVoltage = 0;
float batteryPercentage = 0;
bool lowBattery = false, heartbeat = false, autoStopped = false;

void updateBattery() {
  rawBatteryVoltage = analogReadMilliVolts(PIN_BATTERY_ADC)
                      * 0.001f * DIVIDER_SCALE;
  filteredBatteryVoltage += FILTER_ALPHA_BATTERY
                            * (rawBatteryVoltage - filteredBatteryVoltage);
  batteryPercentage = constrain(
    100.0f * (filteredBatteryVoltage - V_BAT_EMPTY)
    / (V_BAT_FULL - V_BAT_EMPTY), 0.0f, 100.0f);
  lowBattery = filteredBatteryVoltage <= V_BAT_EMPTY;
  if (lowBattery) drive(0, 0);
}

void updateMotion() {
  if (!AUTO_SEQUENCE || autoStopped || lowBattery) return;
  const uint32_t elapsed = millis() - sequenceStartMs;
  // Stop at the start of each phase before changing direction.
  if (elapsed % 2500 < 500) {
    drive(0, 0);
    return;
  }
  switch ((elapsed / 2500) % 4) {
    case 0: drive(TEST_DUTY, TEST_DUTY); break;
    case 1: drive(-TEST_DUTY, -TEST_DUTY); break;
    case 2: drive(-TEST_DUTY, TEST_DUTY); break;
    default: drive(0, 0); break;
  }
}

void sampleEncoders() {
  uint32_t left, right, now;
  snapshot(left, right, now);
  const uint32_t elapsed = now - previousSampleUs;
  if (elapsed == 0) return;
  jitterUs = static_cast<int32_t>(elapsed) - static_cast<int32_t>(SAMPLE_US);
  const int32_t dl = tickDelta(left, previousLeft);
  const int32_t dr = tickDelta(right, previousRight);
  previousLeft = left;
  previousRight = right;
  previousSampleUs = now;
  totalLeft += dl;
  totalRight += dr;

  if (LEFT_CPR > 0 && RIGHT_CPR > 0) {
    const float dt = elapsed * 1e-6f;
    rawLeftRPM = dl * 60.0f / (LEFT_CPR * dt);
    rawRightRPM = dr * 60.0f / (RIGHT_CPR * dt);
    leftRPM += FILTER_ALPHA_SPEED * (rawLeftRPM - leftRPM);
    rightRPM += FILTER_ALPHA_SPEED * (rawRightRPM - rightRPM);
  }
}

void readCommand() {
  if (!Serial.available()) return;
  const char command = Serial.read();
  if (command == 's') {
    autoStopped = true;
    drive(0, 0);
  } else if (command == 'f' || command == 'r') {
    if (AUTO_SEQUENCE && !autoStopped) {
      Serial.println("Send s to leave the automatic sequence first.");
      return;
    }
    if (lowBattery) {
      Serial.println("Motor run blocked: check battery and divider.");
      return;
    }
    if (leftDuty != 0 || rightDuty != 0) {
      Serial.println("Send s and let the wheels stop before a new run.");
      return;
    }
    const int16_t duty = command == 'f' ? TEST_DUTY : -TEST_DUTY;
    drive(duty, duty);
  }
}

void printReadings() {
  Serial.printf("L_Count:%lld,R_Count:%lld,L_Duty:%d,R_Duty:%d",
                static_cast<long long>(totalLeft),
                static_cast<long long>(totalRight), leftDuty, rightDuty);
  if (LEFT_CPR > 0 && RIGHT_CPR > 0) {
    const float rpmToVelocity = 6.2831853f * WHEEL_RADIUS_M / 60.0f;
    Serial.printf(
      ",L_RPM_Raw:%.2f,R_RPM_Raw:%.2f,L_RPM:%.2f,R_RPM:%.2f"
      ",L_m_s:%.3f,R_m_s:%.3f",
      rawLeftRPM, rawRightRPM, leftRPM, rightRPM,
      leftRPM * rpmToVelocity, rightRPM * rpmToVelocity);
  }
  Serial.printf(
    ",V_bat_Raw:%.2f,V_bat_Filt:%.2f,Bat_Pct:%.1f,LowBat:%d"
    ",Exec_us:%lu,MaxExec_us:%lu,Jitter_us:%ld\n",
    rawBatteryVoltage, filteredBatteryVoltage, batteryPercentage, lowBattery,
    static_cast<unsigned long>(executionUs),
    static_cast<unsigned long>(maximumExecutionUs),
    static_cast<long>(jitterUs));
}

void setup() {
  pinMode(PIN_STBY, OUTPUT);
  digitalWrite(PIN_STBY, LOW);
  pinMode(PIN_HEARTBEAT_LED, OUTPUT);
  digitalWrite(PIN_HEARTBEAT_LED, LOW);
  Serial.begin(115200);
  const bool leftOK = initMotor(LEFT_MOTOR);
  const bool rightOK = initMotor(RIGHT_MOTOR);
  if (!leftOK || !rightOK) {
    Serial.println("PWM initialization failed; driver stays disabled.");
    while (true) delay(1000);
  }
  drive(0, 0);
  pinMode(leftEncoder.a, INPUT);
  pinMode(leftEncoder.b, INPUT);
  pinMode(rightEncoder.a, INPUT);
  pinMode(rightEncoder.b, INPUT);
  attachInterruptArg(leftEncoder.a, onEncoder, &leftEncoder, RISING);
  attachInterruptArg(rightEncoder.a, onEncoder, &rightEncoder, RISING);
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_BATTERY_ADC, ADC_11db);
  rawBatteryVoltage = analogReadMilliVolts(PIN_BATTERY_ADC)
                      * 0.001f * DIVIDER_SCALE;
  filteredBatteryVoltage = rawBatteryVoltage;
  updateBattery();
  snapshot(previousLeft, previousRight, previousSampleUs);
  lastPrintMs = millis();
  lastHeartbeatMs = sequenceStartMs = lastPrintMs;
  Serial.println("GA N20 encoder test: f=forward, r=reverse, s=stop.");
  if (LEFT_CPR <= 0 || RIGHT_CPR <= 0) {
    Serial.println("Set measured LEFT_CPR and RIGHT_CPR to enable speed.");
  }
}

void loop() {
  if ((uint32_t)(micros() - previousSampleUs) >= SAMPLE_US) {
    const uint32_t started = micros();
    updateMotion();
    sampleEncoders(); // Uses actual elapsed time; no catch-up samples.
    executionUs = micros() - started;
    if (executionUs > maximumExecutionUs) maximumExecutionUs = executionUs;
  }
  readCommand();
  const uint32_t nowMs = millis();
  if ((uint32_t)(nowMs - lastPrintMs) >= 100) {
    lastPrintMs = nowMs;
    updateBattery();
    printReadings();
  }
  if ((uint32_t)(nowMs - lastHeartbeatMs) >= 1000) {
    lastHeartbeatMs = nowMs;
    heartbeat = !heartbeat;
    digitalWrite(PIN_HEARTBEAT_LED, heartbeat ? HIGH : LOW);
  }
}
