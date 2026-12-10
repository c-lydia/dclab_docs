"""Teaching slides drawn from the existing omnidirectional kinematics handout."""


def slide(title, layout='story', **content):
    return dict(title=title, layout=layout, **content)


def figure(title, name, caption):
    return slide(title, 'figure', image=f'../figures/{name}.png',
                 takeaway=caption, notes=caption)


SPEC = {
    'source': 'notes/Omnidirectional Kinematics, Matrix Transformation, and ROS 2 Implementation.md',
    'handout_dir': 'notes',
    'title': 'Omnidirectional\nKinematics',
    'subtitle': 'Map chassis motion to wheel commands through ROS 2 and CAN.',
    'label': 'OMNI KINEMATICS',
    'focus': 'TRANSFORM\nLIMIT\nCOMMAND',
    'closing': ('Discussion', 'How do wheel direction, acceleration limits, and command timeout affect motion?'),
    'slides': [
        slide('Three commands describe planar motion', 'sequence', steps=[
            ('vx', 'FORWARD', 'Linear motion along the body x-axis, in m/s.'),
            ('vy', 'LATERAL', 'Linear motion along the body y-axis, in m/s.'),
            ('wz', 'YAW', 'Rotation about the body z-axis, in rad/s.')]),
        figure('Read the body-frame axes', 'body_frame',
               'ROS REP-103: +x forward, +y left, +z up; positive yaw is counterclockwise. Schematic top view.'),
        slide('The chassis twist', 'calculation',
              formula=r'V_b = [v_x\;v_y\;\omega_z]^T',
              result=r'V_b \longrightarrow [\omega_1\;\omega_2\;\omega_3\;\omega_4]^T',
              result_label='INVERSE KINEMATICS', bullets=[
                  'The node receives translation and yaw commands in the robot body frame.',
                  'The transformation produces four wheel angular-velocity targets.']),
        slide('Geometry used by this lesson', 'calculation',
              formula=r'r = 127\,\mathrm{mm}/2,\qquad l = 66.2\,\mathrm{cm}/2',
              result=r'r = 0.0635\,\mathrm{m},\qquad l = 0.331\,\mathrm{m}',
              result_label='WHEEL RADIUS AND EFFECTIVE CHASSIS DIMENSION', bullets=[
                  'Use metres in the velocity transformation.',
                  'The handout uses a 45-degree directional projection coefficient.']),
        slide('Transform the first two wheel commands', 'calculation',
              formula=r'k_t = \frac{\sqrt{2}}{2r},\qquad k_r = \frac{l}{r}',
              result=r'\begin{aligned}\omega_1 &= k_t(v_x-v_y)-k_r\omega_z\\\omega_2 &= k_t(v_x+v_y)-k_r\omega_z\end{aligned}',
              result_label='WHEELS 1 AND 2', bullets=[
                  'Forward and lateral components combine with different signs.',
                  'Both wheel commands subtract the yaw contribution in this mapping.']),
        slide('Transform the remaining wheel commands', 'calculation',
              formula=r'k_t = \frac{\sqrt{2}}{2r},\qquad k_r = \frac{l}{r}',
              result=r'\begin{aligned}\omega_3 &= k_t(v_x-v_y)+k_r\omega_z\\\omega_4 &= k_t(v_x+v_y)+k_r\omega_z\end{aligned}',
              result_label='WHEELS 3 AND 4', bullets=[
                  'The translation terms repeat the first pair.',
                  'The yaw contribution changes sign for this pair.']),
        figure('Predict each wheel’s signed target', 'wheel_response',
               'Calculated from the handout equations, before rate limiting. Wheel IDs follow the equations; mounting order is unspecified.'),
        slide('Limit changes in wheel speed', 'calculation',
              formula=r'\Delta v_{\max}=A_{\max}\Delta t',
              result=r'A_{\max}=15.0\,\mathrm{rad/s^2}',
              result_label='PER-WHEEL ACCELERATION LIMIT', bullets=[
                  'Compare each target with the previous wheel command.',
                  'Clamp the change to the allowed increment for the elapsed time.']),
        slide('Apply the bounded increment', 'calculation',
              formula=r'\Delta v = v_{\mathrm{target}}-v_{\mathrm{prev}}',
              result=r'v_{\mathrm{limited}}=v_{\mathrm{prev}}+\mathrm{clamp}(\Delta v,-\Delta v_{\max},\Delta v_{\max})',
              result_label='PUBLISH AND REMEMBER THE LIMITED COMMAND', bullets=[
                  'The previous output becomes the starting point for the next cycle.',
                  'The example uses a nominal control period of 0.05 seconds.']),
        figure('See acceleration limiting and timeout', 'slew_timeout',
               'Illustrative 20 Hz command sequence: timeout zeros the target, then the rate limiter ramps the published command down.'),
        figure('Trace commands and encoder feedback', 'command_flow',
               'Host kinematics generates setpoints; can_drive_c bridges ROS 2 and CAN; the STM32 closes the wheel-velocity loop.'),
        slide('ROS 2 interfaces', 'matrix', headers=['SIGNAL', 'TOPIC', 'INTERFACE'], rows=[
            ('Chassis twist', '/cmd_vel', 'geometry_msgs/msg/Twist'),
            ('Wheel target', '/publish_motor', 'custom_messages/msg/MotorCommand'),
            ('Wheel feedback', '/encoder_feedback', 'custom_messages/msg/EncoderFeedback'),
            ('CAN link', 'can0', 'SocketCAN at 1 Mbps')]),
        slide('Build each motor command', 'matrix', headers=['FIELD', 'TYPE / VALUE', 'PURPOSE'], rows=[
            ('speedmode', 'bool / True', 'Closed-loop velocity mode'),
            ('can_id', 'uint8 / 1 to 4', 'Select the motor driver'),
            ('goal', 'float32 / rad/s', 'Rate-limited wheel angular velocity')]),
        slide('Bring up the CAN interface', 'code', language='bash', code_size=19,
              code='sudo ip link set can0 up type can bitrate 1000000',
              takeaway='The handout configures can0 at 1 Mbps for can_drive_c.'),
        slide('Prepare the ROS 2 package', 'code', language='bash', code_size=16,
              code='mkdir -p ~/omni_robot_ws/src\ncd ~/omni_robot_ws/src\nros2 pkg create --build-type ament_python omni_kinematics \\\n  --dependencies rclpy geometry_msgs custom_messages',
              takeaway='Place the provided custom_messages package inside the workspace src directory.'),
        slide('Register the node entry point', 'code', language='python', code_size=17,
              code="entry_points={\n    'console_scripts': [\n        'inverse_kinematic_node = omni_kinematics.inverse_kinematic:main'\n    ],\n},",
              takeaway='The handout places inverse_kinematic.py inside omni_kinematics/omni_kinematics/.'),
        slide('Build and source the workspace', 'code', language='bash', code_size=20,
              code='cd ~/omni_robot_ws\ncolcon build\nsource install/setup.bash',
              takeaway='Package dependencies include rclpy, geometry_msgs, and custom_messages.'),
        slide('Run the kinematics and CAN nodes', 'code', language='bash', code_size=18,
              code='ros2 run omni_kinematics inverse_kinematic_node\nros2 run can_drive_c can_drive_c_node',
              takeaway='Run each node in a sourced terminal with the wheels lifted clear of the ground.'),
        slide('Send the three test commands', 'code', language='bash', code_size=14,
              code='ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \\\n  "{linear: {x: 0.5, y: 0.0, z: 0.0}}"\n\nros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \\\n  "{linear: {x: 0.0, y: 0.5, z: 0.0}}"\n\nros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist \\\n  "{angular: {z: 1.0}}"',
              takeaway='Test forward translation, lateral translation, and yaw separately.'),
    ],
}
