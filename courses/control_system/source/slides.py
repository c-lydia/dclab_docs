"""Teaching sequence for the control-system lesson."""

MICROROS = 'https://github.com/micro-ROS/micro_ros_arduino/tree/humble'
EXECUTOR = 'https://github.com/micro-ROS/micro-ROS.github.io/blob/master/_docs/tutorials/programming_rcl_rclc/executor/executor.md'
MIGRATION = 'https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html'


def slide(title, layout='story', bullets=(), **kwargs):
    return dict(title=title, layout=layout, bullets=list(bullets), **kwargs)


def graph(title, name, caption, notes=''):
    return slide(title, 'figure', image=f'../figures/{name}.png', takeaway=caption,
                 notes='Synthetic teaching model; not measured robot data. ' + notes)


def code(title, source, caption, notes=''):
    return slide(title, 'code', code=source.strip(), code_size=18,
                 language='bash' if 'ros2 ' in source or 'docker run' in source else 'cpp',
                 takeaway=caption, notes=notes)


SPEC = {
    'source': 'notes/Control System Fundamental and The Problem with Open-Loop.md',
    'slides_dir': 'slides',
    'handout_dir': 'notes',
    'handout': True,
    'cover_notes': 'Control-system fundamentals: motor modelling, PI control, local scheduling, and micro-ROS integration.',
    'title': 'Control System\nFundamentals',
    'subtitle': 'Why open-loop drifts. How feedback controls wheel speed.',
    'label': 'CONTROL SYSTEMS',
    'focus': 'MODEL\nCONTROL\nVERIFY',
    'closing': ('Discussion', 'Which measurement would convince you that the loop works?'),
    'slides': [
        slide('From PWM commands to measured speed', 'sequence', steps=[
            ('01', 'MODEL', 'Measure drift, deadzone, and the motor step response.'),
            ('02', 'CONTROL', 'Use encoder feedback and a discrete PI controller.'),
            ('03', 'VERIFY', 'Connect micro-ROS and test tracking, timing, and timeout.')]),
        slide('Start with a working motor and encoder', 'checklist', bullets=[
            'Verify motor direction, signed encoder counts, and counts per wheel revolution.',
            'Reuse the motor-driver wiring and calibrated speed estimator from earlier lessons.',
            'Start with wheels lifted, a low command, and a reachable motor-power switch.'],
            takeaway='Prerequisites: PWM, H-bridge drive, deterministic tasks, and encoder speed measurement.'),
        slide('Predict: will equal PWM give equal speed?', 'challenge',
            prompt='Both wheels receive PWM = 180.\nWill their measured speeds match?',
            experiment='Compare the two measured speeds before changing either command.',
            answer='Not necessarily. Equal duty commands do not guarantee equal wheel speeds; loads and motor parameters differ.'),
        graph('Equal PWM can produce unequal wheel speeds', 'open_loop_drift',
              'Identical PWM inputs can produce different steady speeds and response times.',
              'Two illustrative first-order wheel-speed responses with different gains and time constants.'),
        slide('A fixed command cannot reject disturbances', bullets=[
            'Open-loop control chooses the input without checking the output.',
            'Gearbox friction, wheel loading, and motor tolerances differ between sides.',
            'Supply sag can change available torque. Measure the motor rail under load.'],
            takeaway='A regulated 6 V buck should hold its output while input headroom and current capacity are adequate.',
            notes='Do not imply that battery discharge from 16.8 V to 12 V must make a functioning 6 V buck output fall.'),
        slide('Close the loop around each wheel', 'control_diagram', diagram='feedback',
            takeaway='One controller per wheel. Verify the feedback sign before increasing gains.'),
        slide('Compare open-loop and closed-loop control', 'comparison', panels=[
            ('OPEN LOOP', 'Fixed PWM', 'Apply a chosen input without checking the resulting wheel speed.'),
            ('CLOSED LOOP', 'Speed feedback', 'Measure wheel speed and adjust PWM to reduce the target error.')],
            takeaway='Feedback lets each wheel respond to its own load and motor characteristics.'),
        slide('Approximate the motor with a first-order model', 'calculation',
            formula='$P(s)=\\frac{\\Delta\\omega(s)}{\\Delta u(s)}$', result='$\\frac{K}{\\tau s+1}$', result_label='LOCAL MOTOR + LOAD MODEL',
            bullets=['K: steady speed change per PWM count. $\\tau$: response time in seconds.',
                     'Use a fixed load and operating range; deadzone and saturation are nonlinear.'],
            notes='The model neglects fast electrical dynamics. Use changes around an operating point when friction makes a start-from-rest model inaccurate.'),
        graph('Read gain and time constant from a step', 'step_response',
              'Measure $\\tau$ from the step onset to 63.2% of the final speed change.',
              'The ideal response is Δ$\\omega$(t) = K Δu [1 − exp(−(t − t0)/$\\tau$)]. Here t0 = 0.10 s and $\\tau$ = 0.25 s.'),
        slide('Worked example: estimate the steady gain', 'calculation',
            formula='$K=\\frac{\\Delta\\omega_{\\mathrm{ss}}}{\\Delta u}=\\frac{12.0\\,\\mathrm{rad/s}}{180\\,\\mathrm{counts}}$', result='0.0667',
            result_label='(RAD/S) PER PWM COUNT — ILLUSTRATIVE',
            bullets=['A 180-count input step gives a 12 rad/s speed change in this model.',
                     'Gain units change if duty is represented as a fraction instead of counts.']),
        slide('Measure both wheels before tuning', 'lab', bullets=[
            'Log timestamp, applied PWM, and each measured speed at 10 ms intervals.',
            'Apply a modest step above the measured deadzone; wait for steady speed.',
            'Estimate K and $\\tau$ separately for left/right wheels and both directions.'],
            done='You can plot each response and explain its gain, delay, and time constant.'),
        graph('Deadzone and saturation bound the controller', 'deadzone_saturation',
              'Measure the starting threshold; ±45 counts is an example, not a motor specification.'),
        slide('Give every signal a unit and a sign', 'matrix', headers=['SIGNAL', 'MEANING', 'CONVENTION'], rows=[
            ('$\\omega^{*}$', 'Target wheel speed', 'rad/s; positive means robot-forward'),
            ('$\\hat{\\omega}$', 'Estimated wheel speed', 'rad/s; same sign as the target'),
            ('e', 'Speed error', '$\\omega^{*}-\\hat{\\omega}$, in rad/s'),
            ('u', 'Signed PWM command', 'Integer counts from −255 to +255'),
            ('$\\Delta t$', 'Measurement interval', 'Seconds; nominally 0.010 s')],
            takeaway='A reversed encoder sign creates positive feedback and can drive the output into saturation.'),
        slide('Convert encoder counts to angular speed', 'calculation',
            formula='$\\omega=\\frac{2\\pi\\,\\Delta N}{\\mathrm{CPR}\\,\\Delta t}$', result='$\\approx10.77\\,\\mathrm{rad/s}$',
            result_label='$\\frac{6}{350\\times0.010}\\times2\\pi$ — COUNTS TO ANGULAR SPEED',
            bullets=['CPR means decoded counts per wheel revolution, including the gearbox.',
                     '350 is illustrative; calibrate each wheel using the chosen x1/x2/x4 decoding.']),
        graph('Filtering trades noise for delay', 'encoder_quantization',
              'One count per 10 ms is 1.80 rad/s at $\\mathrm{CPR}=350$. More filtering adds feedback lag.',
              'The estimate starts at zero. Exponential smoothing: filtered[k] = $\\alpha$ raw[k] + (1 − $\\alpha$) filtered[k−1].'),
        slide('Build control effort from P, I, and D', 'sequence', steps=[
            ('P', 'PRESENT ERROR', '$K_p e$ reacts immediately to a speed mismatch.'),
            ('I', 'ACCUMULATED ERROR', '$I[k+1]=I[k]+K_i e[k]\\Delta t$ removes a persistent offset.'),
            ('D', 'ERROR CHANGE', '$K_d\\frac{\\Delta e}{\\Delta t}$ reacts to change and amplifies noise.')],
            takeaway='Start with PI for this wheel-speed lesson: $K_d=0$.'),
        slide('Update the PI controller every 10 ms', 'calculation',
            formula='$e[k]=\\omega^{*}[k]-\\hat{\\omega}[k]$', result='$u_{\\mathrm{raw}}[k]=K_p e[k]+I[k]$',
            result_label='$I[k+1]=I[k]+K_i e[k]\\Delta t$ WHEN INTEGRATION IS ALLOWED',
            bullets=['$K_p$ units: PWM counts / (rad/s). $K_i$ units: PWM counts / rad.',
                     'Clamp applied effort to ±255; use $\\Delta t$ in seconds, not milliseconds.']),
        graph('PI removes offset when enough effort is available', 'pi_load_response',
              'A load disturbance starts at 3 s. PI restores the target in this simplified model.',
              '$K_p$=25 and $K_i$=100 are simulation parameters, not gains to copy to hardware. P-only needs nonzero error to supply steady effort.'),
        slide('Predict: what if the target is unreachable?', 'challenge',
            prompt='The motor is at maximum PWM,\nbut speed stays below target.\nWhat happens to the integral?',
            experiment='Use the simulation; do not hold a powered wheel stalled.',
            answer='Unrestricted integration keeps accumulating positive error. It can delay recovery after the target becomes reachable.'),
        graph('Anti-windup prevents stored error from growing', 'anti_windup',
              'The target falls from 30 to 10 rad/s at 3 s; the model can reach only 20.4 rad/s.',
              'Both curves use $K_p$=25, $K_i$=100, dt=0.01 s. Direction-aware conditional integration permits unwinding.'),
        code('Allow integration that helps leave saturation', '''
float error = target - measured;
float raw = Kp * error + integral;
bool within = (raw >= -255.0f && raw <= 255.0f);
bool unwind = (raw > 255.0f && error < 0.0f) ||
              (raw < -255.0f && error > 0.0f);
if (within || unwind) integral += Ki * error * dt;
raw = Kp * error + integral;
float limited = constrain(raw, -255.0f, 255.0f);
int16_t duty = (int16_t)lroundf(limited);
''', 'PI update • clamp the floating-point result before converting to an integer.',
             'Assumes positive $K_i$, finite inputs, and positive dt. During saturation, opposite-sign error must be allowed to unwind it.'),
        slide('Tune one effect at a time', 'sequence', steps=[
            ('01', 'P FIRST', 'Set $K_i=K_d=0$. Raise $K_p$ slowly; back off if oscillation appears.'),
            ('02', 'ADD I', 'Increase $K_i$ gradually until steady error falls without slow hunting.'),
            ('03', 'RETEST', 'Check both directions, several targets, and realistic loads.')],
            takeaway='Record tracking error, overshoot, settling time, and saturation; keep $K_d=0$ initially.'),
        slide('Let the ESP32 own the fast feedback loop', 'control_diagram', diagram='architecture',
            takeaway='Communication updates targets; the local task closes the loop even between messages.',
            notes='Design recommendation: publish telemetry in a lower-priority communication task. Do not perform potentially blocking transport operations in the 100 Hz control task.'),
        graph('Separate control, command, and telemetry rates', 'loop_timing',
              '100 Hz is the chosen local rate; verify actual execution time and jitter on the target MCU.'),
        slide('A nominal period is not a timing guarantee', bullets=[
            'Use a periodic task or timer-driven schedule and measure the real interval.',
            'Keep transport waits, logging, and allocation outside the control deadline.',
            'Use elapsed time in speed estimates; detect missed deadlines instead of hiding them.'],
            takeaway='100 Hz control is separate from the 20 kHz PWM carrier.',
            notes='A loop with rclc_executor_spin_some followed by a millis/micros check is cooperative; callback duration and transport can delay control. Avoid rapid catch-up updates with no new encoder interval.'),
        slide('Stop locally when commands become stale', 'control_diagram', diagram='watchdog',
            takeaway='Timeout disables effort and clears PI state; mechanical stopping time depends on the drive mode.',
            notes='Maintain independent timestamps for two independently commanded wheels.'),
        code('Check freshness independently for each wheel', '''
bool stale_left = !have_left ||
    (uint32_t)(now_ms - last_left_ms) > 500;
bool stale_right = !have_right ||
    (uint32_t)(now_ms - last_right_ms) > 500;
if (stale_left || stale_right || low_battery) {
  disable_motor_outputs();
  reset_both_integrators();
  return;
}
''', 'Watchdog logic • one active topic must not keep an old command on the other wheel alive.',
             'Initialize have_left and have_right false. Validate finite bounded values before updating timestamps. Check at 100 Hz: threshold detection is within one control period plus scheduling jitter after age exceeds 500 ms.'),
        slide('micro-ROS connects the MCU to ROS 2', 'story', bullets=[
            'The MCU runs the client; the host Agent bridges it to the ROS 2 network.',
            'The transport carries target speeds and telemetry across serial or UDP.',
            'The control task remains on the MCU; a network connection is not its clock.'],
            notes='Architecture source: ' + MICROROS),
        slide('Why the embedded build has more constraints', 'sequence', steps=[
            ('CPU', 'TOOLCHAIN', 'Compile for the MCU architecture, not the host processor.'),
            ('TYPE', 'MESSAGES', 'Generated type support must be included in the client build.'),
            ('RAM', 'CAPACITY', 'Size middleware pools and message storage before operation.')],
            notes='micro-ROS uses configurable static middleware pools; this does not mean every client allocation is static. Source: ' + MICROROS),
        slide('Pin the software combination before the lab', 'comparison', panels=[
            ('ROS SIDE', 'Humble example', 'Match the Agent and client distribution; record exact versions.'),
            ('ESP32 SIDE', 'Check the core', 'The source uses core 3.x LEDC calls. Verify the micro-ROS build matches.')],
            takeaway='Compile a minimal publisher/subscriber before adding motors or the controller.',
            notes='The Humble micro_ros_arduino supported-board table lists ESP32 core 2.0.2; do not assume its binary matches 3.x. LEDC 3.x changed from channel-based writes to pin-based calls. Sources: ' + MICROROS + '\n' + MIGRATION),
        code('Run the serial Agent on the host', '''
# Host terminal; example ROS 2 distribution: Humble
docker run -it --rm --net=host \\
  --device=/dev/ttyUSB0:/dev/ttyUSB0 \\
  microros/micro-ros-agent:humble \\
  serial --dev /dev/ttyUSB0 -b 115200
''', 'Match the actual device path and firmware baud rate; close other serial monitors.',
             'The device-specific mapping limits exposure to the selected USB serial device. Restart the container after a device re-enumeration if necessary. Agent invocation adapted from ' + MICROROS),
        code('Alternatively, build the host Agent', '''
# In a ROS 2 Humble shell with micro_ros_setup built
source ~/microros_ws/install/local_setup.bash
ros2 run micro_ros_setup create_agent_ws.sh
ros2 run micro_ros_setup build_agent.sh
source ~/microros_ws/install/local_setup.bash
ros2 run micro_ros_agent micro_ros_agent serial \\
  --dev /dev/ttyUSB0 -b 115200
''', 'Host setup • install dependencies and build micro_ros_setup before running these commands.',
             'Source: https://github.com/micro-ROS/micro_ros_setup ; these commands are instructions, not commands executed during slide creation.'),
        slide('Choose one client build route', 'matrix', headers=['ROUTE', 'USE WHEN', 'CHECK FIRST'], rows=[
            ('Arduino ZIP', 'Standard messages', 'Supported board/core and ROS distribution'),
            ('Custom library', 'Extra messages or capacity', 'Rebuild types and middleware pools'),
            ('ESP-IDF', 'Native ESP32 project', 'Component branch and IDF compatibility')],
            takeaway='Custom Arduino packages belong in extras/library_generation/extra_packages/.',
            notes='Arduino routes: ' + MICROROS + '\nESP-IDF route in source notes: https://github.com/micro-ROS/micro_ros_espidf_component'),
        slide('Define the command and telemetry contract', 'matrix', headers=['DIRECTION', 'TOPIC', 'PAYLOAD / RATE'], rows=[
            ('Host → MCU', '/left_wheel_cmd', 'Float32 rad/s; nominally 20 Hz'),
            ('Host → MCU', '/right_wheel_cmd', 'Float32 rad/s; nominally 20 Hz'),
            ('MCU → Host', '/left_wheel_vel', 'Float32 measured rad/s; 20 Hz'),
            ('MCU → Host', '/right_wheel_vel', 'Float32 measured rad/s; 20 Hz')],
            takeaway='Independent topics need independent freshness checks. A paired message can carry both targets.'),
        code('Callbacks validate and store a new target', '''
void left_command(const void *msg_in) {
  const auto *msg =
      (const std_msgs__msg__Float32 *)msg_in;
  if (!isfinite(msg->data)) return;
  if (fabsf(msg->data) > MAX_SPEED_RAD_S) return;
  left_target = msg->data;
  last_left_ms = millis();
  have_left = true;
}
''', 'Command callback • bound targets from measured capability; apply the same checks to the right wheel.',
             'If callbacks and control run in different tasks, exchange command and timestamp together using a critical section or queue. Do not refresh freshness for rejected messages.'),
        code('Size the executor for callback handles', '''
// Two subscriptions; no timer in this executor.
rcl_ret_t rc = rclc_executor_init(
    &executor, &support.context, 2, &allocator);
if (rc != RCL_RET_OK) {
  disable_motor_outputs();
  return;
}
// Add both subscriptions and check every return code.
''', 'Executor setup • subscriptions and timers consume handles; publishers alone do not.',
             'Add one handle if adding a telemetry timer to this executor. Source: ' + EXECUTOR),
        slide('Walk through one local control update', 'sequence', steps=[
            ('READ', 'SNAPSHOT', 'Copy both signed encoder counters consistently; calculate elapsed time.'),
            ('SOLVE', 'ESTIMATE + PI', 'Update measured speed, error, integral, and limited effort.'),
            ('WRITE', 'DRIVE + STORE', 'Apply motor commands; save telemetry for the communication task.')],
            takeaway='Check command age and faults before applying any motor effort.'),
        code('Discover topics and observe measured speed', '''
# Host terminal, with Agent and MCU connected
ros2 topic list
ros2 topic info /left_wheel_cmd
ros2 topic echo /left_wheel_vel

# In a separate terminal
ros2 topic hz /left_wheel_vel
''', 'Expected: both command topics, both velocity topics, and telemetry near the chosen publication rate.',
             'ROS CLI topic testing follows the source notes. Topic arrival rate does not prove a 100 Hz control deadline.'),
        code('Command both wheels at a modest speed', '''
# Terminal A
ros2 topic pub -r 20 /left_wheel_cmd \\
  std_msgs/msg/Float32 "{data: 5.0}"

# Terminal B
ros2 topic pub -r 20 /right_wheel_cmd \\
  std_msgs/msg/Float32 "{data: 5.0}"
''', 'Bench example • use a measured, reachable speed and keep both streams fresh.',
             'The command topic is /left_wheel_cmd. 5 rad/s is an example, not a guaranteed safe or reachable speed for every robot.'),
        slide('Lab: demonstrate closed-loop tracking', 'lab', bullets=[
            'Record target, measured speed, PWM, and sample time for both wheels.',
            'Compare P-only and PI at the same modest setpoint and repeatable load.',
            'Repeat in reverse and compare steady error, overshoot, and settling.'],
            done='Your measured plots show the improvement and identify any sustained saturation.'),
        slide('Lab: prove the timeout works independently', 'lab', bullets=[
            'Run both command streams with wheels lifted and record output state.',
            'Stop only the left stream; leave the right stream running.',
            'Repeat for the right stream, then disconnect the Agent.'],
            done='Either stale stream inhibits both outputs and clears the integrators.',
            notes='For a strict >500 ms age comparison checked at 100 Hz, output inhibition should occur by about 510 ms plus measured scheduling jitter. Distinguish output inhibition from the later mechanical stop.'),
        slide('Diagnose the control loop from measurements', 'diagnostic', rows=[
            ('Runs away', 'Encoder and motor sign', 'Positive drive must report positive wheel speed.'),
            ('Oscillates', 'Gains, delay, and $\\Delta t$', 'Reduce gains; inspect filtering and task jitter.'),
            ('Slow at full PWM', 'Rail voltage and load', 'The target may exceed available motor effort.')]),
        slide('Diagnose the micro-ROS connection', 'diagnostic', rows=[
            ('No serial access', 'Device path / permissions', 'Check host access and the Docker device mapping.'),
            ('No topics', 'Agent, baud, client build', 'Use matching settings and a minimal known-good example.'),
            ('Executor error', 'Handles + return codes', 'Check capacity for the callbacks you add.')],
            notes='Handle accounting source: ' + EXECUTOR),
        slide('Keep the evidence with the experiment', 'checklist', bullets=[
            'Record wheel CPR, deadzone, K, $\\tau$, gains, and software versions.',
            'Save timestamped tracking plots with target, speed, PWM, and load changes.',
            'Document timeout latency, control jitter, and the limits still untested.'],
            takeaway='Model → controller → measurement → revised model.'),
        slide('References', 'story', bullets=[
            'Åström & Murray — Feedback Systems: An Introduction for Scientists and Engineers.',
            'micro-ROS — Arduino client, host setup, and rclc Executor documentation.',
            'Espressif — ESP32 technical reference and Arduino core migration guide.'],
            notes='Primary software sources checked 2026-11-24:\n' + MICROROS + '\n' + EXECUTOR + '\n' + MIGRATION + '\nhttps://github.com/micro-ROS/micro_ros_setup\nControl theory references are retained in the original lesson notes. All graphs are illustrative simulations.')
    ]
}
