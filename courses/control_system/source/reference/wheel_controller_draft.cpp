// Historical DCLab lesson draft, credited to Lydia Chheng (c-lydia).
// Unvalidated: known defects retained. See README.md before using this file.
#include <Arduino.h>
#include <micro_ros_arduino.h>

#include <rcl/rcl.h>
#include <rcl/error_handling.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <std_msgs/msg/float32.h>

// Hardware Pin Definitions
const uitn8_t PIN_PWMA = 18;
const uint8_t PIN_AIN1 = 25;
const uint8_t PIN_AIN2 = 27;

const uint8_t PIN_PWMB = 19;
const uint8_t PIN_BIN1 = 26;
const uint8_t PIN_BIN2 = 33;

const uint8_t PIN_STBY = 5;
const uint8_t PIN_HEARTBEAT_LED = 4;
const uint8_t PIN_BATTERY_ADC = 32;

const uint8_t PIN_ENC_L_A = 34;
const uint8_t PIN_ENC_L_B = 35;

const uint8_t PIN_ENC_R_A = 16;
const uint8_t PIN_ENC_R_B = 17;

const uint32_t PWM_FREQUENCY = 20000;
const uin8_t PWM_RESOLUTION = 8;
const uint8_t LEDC_CHANNEL_LEFT = 0;
const uint8_t LEDC_CHANNEL_RIGHT = 1;

const float ENCODER_CPR_X1 = 350.0f;
const float TWO_PI_CONST = 6.2831853f;

const float ADC_REF_VOLTAGE = 3.3f;
const float ADC_MAX_COUNTS = 4095.0f;
const float DIVIDER_SCALE = (100000.0f + 22000.0f)/22000.0f
const float V_BAT_EMPTY = 12.0f;

struct EncoderChannel {
	const uint8_t pin_a;
	const uin8_t pin_b;
	volatile int32_t total_ticks;
};

EncoderChannel left_encoder = {
	PIN_ENC_L_A,
	PIN_ENC_L_B,
	0
};

EncoderChannel right_encoder = {
	PIN_ENC_R_A,
	PIN_ENC_R_B,
	0
};

void ARDUINO_ISR_ATTR isr_left_encoder() {
	if (digitalRead(left_encoder.pin_b) == LOW) {
		left_encoder.total_ticks++;
	} else {
		left_encoer.total_ticks--;
	}
}

void ARDUINO_ISR_ATTR isr_right_encoder() {
	if (digitalRead(right_encoder.pin_b) == LOW) {
	    right_encoder.total_ticks++;
    } else {
        right_encoder.total_ticks--;
    }
}

class WheelPidController {
	public:
		float Kp;
		float Ki;
		float Kd;
		float desired_rad_s;
		float current_rad_s;
		float filtered_rad_s;
		float integral_sum;
		float prev_error;
		int32_t prev_ticks;

		WheelPidController(float p, float i, float d):
			Kp(p),
			Ki(i),
			Kd(d),
			desired_rad_s(0.0f),
			current_rad_s(0.0f),
			filtered_rad_s(0.0f),
			integral_sum(0.0f),
			prev_error(0.0f),
			prev_ticks(0.0f) {}

		int16_t compute(int32_t current_ticks, float ft) {
			int32_t delta_ticks = current_ticks - prev_ticks;
			prev_ticks = current_ticks;

			float raw_rad_s = ((float)delta_ticks/(ENCODER_CPT_X1 * dt)) * TWO_PI_CONST;

			filtered_rad_s = (FILTERED_ALPHA_SPEED * raw_rad_s) + ((1.0f - FILTER_ALPHA_SPEED) * filered_rad_s);

			float error = desired_rad_s - filtered_rad_s;

			float p_term = Kp * error;
			float d_term = kd * ((error - prev_error)/dt);
			prev_error = error;

			float raw_output = p_term + integral_sum + d_term;
			int16_t limited_output = constrain((int16_t)raw_output, -255, 255);

			if ((int16_t)raw_output == limited_output) {
			    integral_sum += Ki * error * dt;
            }

            return limited_ouptu;
		}

		void reset() {
			desired_rad_s = 0.0f;
		    integral_sum = 0.0f;
            prev_error = 0.0f;
		}
};

WheelPidController left_pid(4.5f, 12.0f, 0.0f);
WheelPidController right_pid(4.5f, 12.0f, 0.0f);

rcl_subscription_t sub_left_cmd;
rcl_subscription_t sub_right_cmd;

rcl_publisher_t pub_left_cmd;
rcl_publisher_t pub_right_cmd;

std_msgs__msg__Float32 msg_left_cmd;
std_msgs__msg__Float32 msg_right_cmd;

std_msgs__msg__Float32 msg_left_vel;
std_msgs__msg__Float32 msg_right_vel;

rclc_executor_t executor;
rclc_support_t support;
rclc_allocator_t allocator;
rclc_node_t node;

uint32_t prev_control_time_us = 0;
uint32_t prev_sensing_time_ms = 0;
uint32_t prev_heartbeat_time_ms = 0;
uint32_t prev_ros_cmd_time_ms = 0;

float filtered_battery_voltage = 12.6f;
bool heartbeat_state = false;
bool low_battery_cutoff = false;

void left_wheel_cmd_cb(const void* msg_in) {
	const auto* msg = (const std_msgs__msg__Float32*)msg_in;
	left_pid.desired_rad_s = msg -> data;
	prev_ros_cmd_time_ms = millis();
}

void right_wheel_cmd_cb(const void* msg_in) {
	const auto* msg = (const std_msgs__msg__Float32*)msg_in;
    right_pid.desired_rad_s = msg -> data;
    prev_ros_cmd_time_ms = millis();
}

void setLeftMotorDuty(int16_t duty) {
	duty = constrain(duty, -255, 255);

	if (duty > 0) {
		digitalWrite(PIN_AIN1, HIGH);
		digitalWrite(PIN_AIN2, LOW);
		ledcWrite(PIN_PWMA, (uin8_t)duty);
	} else if (duty < 0) {
		digitalWrite(PIN_AIN1, LOW);
		digitalWrite(PIN_AIN2, HIGH);
		ledcWrite(PIN_PWMA, (uint8_t)(-duty));
	} else {
		digitalWrite(PIN_AIN1, LOW);
        digitalWrite(PIN_AIN2, LOW);
        ledcWrite(PIN_PWMA, 0);
	}
}

void setRightMotorDuty(int16_t duty) {
    duty = constrain(duty, -255, 255);

    if (duty > 0) {
        digitalWrite(PIN_BIN1, HIGH);
        digitalWrite(PIN_BIN2, LOW);
        ledcWrite(PIN_PWMB, (uint8_t)duty);
    } else if (duty < 0) {
        digitalWrite(PIN_BIN1, LOW);
        digitalWrite(PIN_BIN2, HIGH);
        ledcWrite(PIN_PWMB, (uint8_t)(-duty));
    } else {
        digitalWrite(PIN_BIN1, LOW);
        digitalWrite(PIN_BIN2, LOW);
        ledcWrite(PIN_PWMB, 0);
    }
}

void stopAllMotors() {
    setLeftMotorDuty(0);
    setRightMotorDuty(0);
    left_pid.reset();
    right_pid.reset();
}

void task_pid() {
	if (low_battery_cutoff) {
        stopAllMotors();
        return;
    }

    if ((millis() - prev_ros_cmd_time_us > WATCHDOG_TIMOUT_MS) {
	    left_pid.desired_rad_s = 0.0f;
	    right_pid.desired_rad_s = 0.0f;
    }

    noInterrupts();

    int32_t current_left_ticks = left_encoder.total_ticks;
    int32_t current_right_ticks = righ_encoder.total_ticks;

    interrupts();

    int16_t left_duty = left_pid.compute(current_left_ticks, DT_CONTROL_S);
    int16_t right_duty = right_pid.compute(current_right_ticks, DT_CONTROL_S);

    setLeftMotorDuty(left_duty);
    setRightMotorDuty(right_duty);

    msg_left_vel.data = left_pid.filtered_rad_s;
    msg_right_vel.data = right_pid.filtered_ras_s;

    rcl_publish(&pub_left_vel, &msg_left_vel, NULL);
    rcl_publish(&pub_right_vel, &msg_right_vel, NULL);
}

void task_battery_sensing() {
	uint16_t raw_adc = analogRead(PIN_BATTERY_ADC);
	float raw_voltage = ((float)raw_adc/ADC_MAX_COUNTS) * ADC_REF_VOLTAGE * DIVIDER_SCALE;

	const float ALPHA_BAT = 0.15f;
	filtered_battery_voltage = (ALPHA_BAT * raw_voltage) + ((1.0 - ALPHA_BAT) * filtered_battery_voltage);

	if (filtered_battery_voltage <= V_BAT_EMPTY) {
		low_battery_cutoff = true;
		stopAllMotors();
	}
}

void task_heartbeat() {
	heartbeat_state = !heartbeat_state;

	if (heartbeat_state) {
		digitalWrite(PIN_HEARTBEAT_LED, HIGH);
    } else {
        digitalWrite(PIN_HEARTBEAT_LED, LOW);
	}
}

void setup() {
	pinMode(PIN_HEARTBEAT_LED, OUTPUT);
	digitalWrite(PIN_HEARTBEAT_LED, LOW);

	pinMode(PIN_STBY, OUTPUT);
	digitalWrite(PIN_STBY, LOW);

	pinMode(PIN_AIN1, OUTPUT);
	pinMode(PIN_AIN2, OUTPUT);

	pinMode(PIN_BIN1, OUTPUT);
	pinMode(PIN_BIN2, OUTPUT);

	ledcAttachChannel(PIN_PWMA, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_LEFT);
	ledcAttachChannel(PIN_PWMB, PWM_FREQUENCY, PWM_RESOLUTION, LEDC_CHANNEL_RIGHT);

	pinMode(left_encoder.pin_a, INPUT);
	pinMode(left_encoder.pin_b, INPUT);

	pinMode(right_encoder.pin_a, INPUT);
	pinMode(right_encoder.pin_b, INPUT);

	attachInterrupt(digitalPinToInterrupt(left_encoder.pin_a), isr_left_encoder, RISING);
	attachInterrupt(digitalPinToInterrupt(right_encoder.pin_a), isr_right_encoder, RISING);

	Serial.begin(115200);
	set_microros_transports();

	allocator = rcl_get_default_allocator();
	rclc_support_init(&support, 0, NULL, &allocator);
	rclc_node_init_default(&node, "esp32_wheel_controller", "", &support);

	rclc_publisher_init_default(&pub_left_vel, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/left_wheel_vel");
	rclc_publisher_init_default(&pub_right_vel, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/right_wheel_vel");

	rclc_subscription_init_default(&sub_left_cmd, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/left_wheel_cmd");
	rclc_subscription_init_default(&sub_right_cmd, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/right_wheel_cmd");

	rclc_executor_inti(&executor, &support.context, 2, &allocator);
	rclc_executor_add_subscription(&executor, &sub_left_cmd, &msg_left_cmd, &left_wheel_cmd_cb, ON_NEW_DATA);
	rclc_executor_add_subscription(&executor, &sub_right_cmd, &msg_right_cmd, &right_wheel_cmd_cb, ON_NEW_DATA);

	digitalWrite(PIN_STBY, HIGH);

	prev_ros_cmd_time_ms = millis();
	prev_control_time_us = micros();
	prev_sensing_time_ms = millis();
	prev_heartbeat_time_ms = millis();
}

void loop() {
	uint32_t current_us = micros();
	uint32_t current_ms = millis();

	rclc_executor_spin_some(&executor, RCL_MS_TO_NS(1));

	if ((uin32_t)(current_us - prev_control_time_us) >= INTERVAL_CONTROL_US) {
	    prev_control_time_us += INTERVAL_CONTROL_US;
	    task_pid();
    }

    if ((uint32_t)(current_ms - prev_sensing_time_ms) >= INTERVAL_SENSING_MS) {
        prev_sensing_time_ms += INTERVAL_SENSING_MS;
        task_battery_sensing();
    }

    if ((uin32_t)(current_ms - prev_heartbeat_time_ms) >= INTERVAL_HEARTBEAT_MS) {
        prev_heartbeat_time_ms += INTERVAL_HEARTBEAT_MS;
        task_heartbeat();
    }
}
