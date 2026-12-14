"""Focused implementation and validation slides for existing lessons."""
EXERCISES = {
    'microcontrollers-and-pwm': (
        'Build your PWM ramp',
        ['Configure GPIO 18: 20 kHz hardware PWM, 8-bit duty, initial output zero.',
         'Every 20 ms, update signed duty; clamp at 0 or 255 and reverse direction.',
         'Print duty and theoretical average voltage from a slower telemetry task.'],
        ['Check duty endpoints and compare LED brightness with measured GPIO average.',
         'Change the ramp interval; confirm that carrier frequency remains unchanged.',
         'Keep scheduling non-blocking and verify startup produces zero duty.'],
        'Your ramp changes brightness predictably while the PWM carrier stays at 20 kHz.',
        'firmware/pwm_demo/pwm_demo.ino'),
    'power-architecture-and-adc': (
        'Build your battery monitor',
        ['Convert calibrated ADC millivolts to volts, then undo the verified divider ratio.',
         'Initialize the EMA from the first sample; begin with alpha = 0.15.',
         'Schedule sensing at 10 Hz and report raw voltage, filtered voltage, and warning status.'],
        ['Measure pack and GPIO 32 voltages before trusting the calculated reading.',
         'Compare raw and filtered traces; explain noise reduction and response delay.',
         'Test low-voltage indication and distinguish a warning from a motor cutoff.'],
        'The estimated voltage agrees with the meter within the lab calibration target.',
        'firmware/battery_monitor/battery_monitor.ino'),
    'dc-motor-drive': (
        'Build your signed motor interface',
        ['Clamp each side to −255…255; use the sign for direction and magnitude for PWM.',
         'Write zero PWM before changing direction pins, then apply the new magnitude.',
         'Start disabled; retain your scheduler, battery sensing, telemetry, and heartbeat.'],
        ['With wheels lifted, test each side separately at low duty.',
         'Command zero and let wheels settle before reversing; compare terminal polarity.',
         'Verify both zero commands and disabled standby inhibit the intended output.'],
        'Each side follows its signed command; stop behavior is explicit and observed.',
        'firmware/motor_drive/motor_drive.ino'),
    'embedded-software': (
        'Build your task scheduler',
        ['Give motion, telemetry, and heartbeat independent timestamps and intervals.',
         'Use unsigned elapsed-time checks; run each due task once without blocking.',
         'Measure execution time and signed jitter; print results from the slow task.'],
        ['Confirm 100 Hz motion, 10 Hz telemetry, and a heartbeat toggle each second.',
         'Add load in a temporary experiment and measure its effect on all three tasks.',
         'Explain your missed-deadline policy and verify timer wraparound arithmetic.'],
        'Tasks remain responsive and measured execution time fits the control interval.',
        'firmware/task_scheduler/task_scheduler.ino'),
    'quadrature_encoders': (
        'Build your encoder measurement path',
        ['Count A rising edges; use B to determine sign and keep ISR work short.',
         'Snapshot both counts and time under the shared lock, then release it.',
         'Use measured CPR and actual elapsed time to calculate and filter speed.'],
        ['Turn each wheel by hand in both directions and verify count signs.',
         'Calibrate each side over several revolutions; keep counts visible before CPR is set.',
         'Compare raw and filtered speed at low duty without blocking motor updates.'],
        'Both sides report repeatable, signed speed using measured wheel calibration.',
        'firmware/encoder_demo/encoder_demo.ino'),
    'communication-protocols': (
        'Build each communication experiment',
        ['UART / I2C: service available bytes and probe one address per scheduled call.',
         'SPI / I2S: bound transactions; preserve sample phase and handle partial writes.',
         'CAN: encode the counter; validate frame type, ID, and length before decoding.'],
        ['Check loopback bytes and I2C ACKs against the expected hardware setup.',
         'Measure I2S clocks; decode the ±1000, 16-frame stereo test pattern.',
         'Confirm CAN delivery at the peer and report missing ACKs or malformed frames.'],
        'Each program passes its bench checks before integration into the robot scheduler.',
        'firmware/'),
    'control_system': (
        'Build your wheel-speed controller',
        ['Reuse encoder snapshots and signed motor output; implement one PI controller per side.',
         'Saturate duty and apply conditional integration to prevent windup.',
         'Track each command stream separately; a fault inhibits both motor outputs.'],
        ['Verify speed units and signs before increasing proportional or integral gain.',
         'Stop one command publisher while the other runs; both outputs must time out.',
         'Check battery cutoff, integrator reset, and a fresh baseline after recovery.'],
        'Speed regulation and both independent command-timeout tests pass on the bench.',
        'source/reference/README.md'),
    'omni_kinematic': (
        'Build your four-wheel transformation',
        ['Store the latest body twist and its monotonic reception timestamp.',
         'Apply the wheel matrix, then bound each wheel-speed change using actual dt.',
         'Publish one MotorCommand per wheel with the verified ID and rad/s target.'],
        ['Test forward, lateral, and yaw basis commands separately.',
         'Check wheel signs and maximum speed change over a measured interval.',
         'Stop input and observe the timeout ramp; distinguish it from a hardware stop.'],
        'Wheel outputs match the matrix, rate limit, and documented timeout behavior.',
        'source/inverse_kinematic.py'),
    'teleoperation': (
        'Build your manual control node',
        ['Normalize sticks, apply translation/yaw deadzones, and scale body velocity.',
         'Detect X rising edges; start stopped and clear stored motion on stop.',
         'Check input age before replacing its timestamp; keep the output timer running.'],
        ['Hold X and verify one toggle; test startup with X already held.',
         'Check axial and diagonal commands against the speed limits.',
         'Stop and reconnect the receiver; require release and a new press before motion.'],
        'Mapping, button edges, and the 0.50-second input watchdog match the notes.',
        'source/main.py'),
    'odometry': (
        'Build your odometry node',
        ['Validate wheel feedback and IMU orientation; retain per-input reception times.',
         'Recover body translation, unwrap yaw, and integrate at midpoint heading.',
         'Publish odometry and TF with matching timestamps and one transform owner.'],
        ['Verify wheel order, calibration, and motion directions before integration.',
         'Cross the ±180° yaw boundary and compare the small continuous heading change.',
         'Interrupt feedback; re-establish a baseline instead of integrating the outage.'],
        'Pose and TF agree, and incomplete or stale feedback cannot create a new estimate.',
        'source/odometry_node.py'),
}


# The implementation slides explain the central decision in each program.
EXPLANATIONS = {
    'microcontrollers-and-pwm': ('Two clocks in one PWM example', [
        'Hardware switches GPIO 18 at 20 kHz; the program changes duty every 20 ms.',
        'Signed duty arithmetic reaches 0 and 255 without wrapping around.',
        'The slower telemetry shows duty and theoretical average voltage.']),
    'power-architecture-and-adc': ('From ADC reading to battery voltage', [
        'The divider reduces battery voltage; its measured ratio reconstructs the original.',
        'An EMA trades noise reduction for response delay; the first sample sets its baseline.',
        'A warning reports low voltage. A motor cutoff is a separate control decision.']),
    'dc-motor-drive': ('One signed value, two output decisions', [
        'The sign chooses direction; the magnitude sets PWM duty.',
        'Zero PWM separates direction changes from applying the next magnitude.',
        'Startup has known outputs: standby disabled and both duties zero.']),
    'embedded-software': ('Each task has its own time scale', [
        'Motion, telemetry, and heartbeat remember independent timestamps.',
        'Unsigned elapsed time handles wraparound; a late task runs once.',
        'Execution time measures work; jitter measures variation in the interval.']),
    'quadrature_encoders': ('Counts become a speed measurement', [
        'A rising edge records motion; the B level determines its sign.',
        'A shared snapshot gives the calculation a coherent pair of counts and time.',
        'Measured CPR sets the scale; filtering trades noise for delay.']),
    'communication-protocols': ('What each exchange establishes', [
        'UART returns bytes; an I2C ACK establishes that an address responded.',
        'SPI loopback exposes timing; an I2S pattern exposes sample alignment.',
        'A decoded CAN counter shows what reached the peer, beyond a local send request.']),
    'control_system': ('Closing the wheel-speed loop', [
        'Each wheel compares requested rad/s with its measured speed.',
        'Saturation bounds duty; conditional integration limits windup.',
        'Independent command timestamps prevent one stream from hiding the other’s timeout.']),
    'omni_kinematic': ('Body motion becomes wheel motion', [
        'Each matrix row describes one wheel’s contribution to the requested body twist.',
        'Elapsed time bounds the change from that wheel’s previous command.',
        'A stale input sets a zero target; the existing rate limiter shapes the slowdown.']),
    'teleoperation': ('A request is different from permission', [
        'Normalization, deadzones, and scaling produce the requested body velocity.',
        'Button edges and input age determine whether that request is permitted.',
        'A held button is one event; a timeout clears the stored request.']),
    'odometry': ('Measurements become a pose estimate', [
        'Wheel feedback supplies body translation; continuous IMU yaw supplies heading.',
        'Midpoint heading rotates each valid interval into odom displacement.',
        'After missing feedback, a new baseline avoids integrating unobserved motion.']),
}


def implementation_slides(folder):
    """Return fresh dictionaries so repeated exports cannot accumulate slides."""
    if folder not in EXERCISES:
        return []
    _, _, checks, done, reference = EXERCISES[folder]
    title, logic = EXPLANATIONS[folder]
    return [
        dict(title=title, layout='story', bullets=logic,
             takeaway='The separate source connects these decisions to the complete program.',
             notes=f'Reference: {folder}/{reference}. The handout explains the model and focused logic.'
                   + (' The historical controller draft is unvalidated.' if folder == 'control_system' else '')),
        dict(title='Predictions and observations', layout='lab', bullets=checks, done=done,
             notes='The observed result connects the implementation to its timing, units, and failure behavior.'),
    ]
