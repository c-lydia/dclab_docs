"""State-machine teaching sequence; ordinary manual node, focused implementation logic."""

def slide(title, layout='story', **kw):
    return dict(title=title, layout=layout, **kw)

SPEC = {
    'source': 'notes/State Machines, Lifecycle, and System Execution.md',
    'handout_dir': 'notes',
    'title': 'State Machines\nand System Execution',
    'subtitle': 'Define permitted behavior. Make transitions explicit. Verify recovery.',
    'label': 'STATE MACHINES',
    'focus': 'STATE\nTRANSITION\nEXECUTE',
    'cover_notes': 'Course author: Lydia Chheng (>_terminal_gremlin / c-lydia). '
                   'Manual-control exercise based on the teleoperation node. '
                   'Selected patterns from the swerve main node; no autonomous-control implementation.',
    'closing': ('Discussion', 'How can you prove that reconnecting input cannot restart motion by itself?'),
    'slides': [
        slide('A command is not permission to move', bullets=[
            'The same joystick input can mean motion or zero, depending on the active state.',
            'A state defines permitted behavior and output.',
            'Events and guards determine which transitions are allowed.']),
        slide('Describe the transition rule', 'calculation',
              formula=r's_{k+1}=\delta(s_k,e_k,g_k)',
              result=r'\text{state} + \text{event} + \text{guard} \longrightarrow \text{next state}',
              result_label='DETERMINISTIC DECISIONS', bullets=[
                  'The same inputs to the transition rule produce the same decision.',
                  'This does not guarantee exact callback execution times on Linux.']),
        slide('Three states for this exercise', 'sequence', steps=[
            ('IDLE','WAIT FOR ENABLE','The node runs and receives input. Its output remains zero.'),
            ('TELEOP','MANUAL MOTION','Valid, fresh input can produce mapped body velocity.'),
            ('ESTOP','LATCHED STOP','Output remains zero until an explicit reset is accepted.')]),
        slide('Separate events, guards, and actions', 'sequence', steps=[
            ('EVENT','WHAT HAPPENED?','A new X press, a new A press, or an input fault.'),
            ('GUARD','IS IT ALLOWED?','Fresh valid input, centered sticks, and the other button released.'),
            ('ACTION','WHAT CHANGES?','Update the state, clear the target, and log the reason.')]),
        slide('Read the course transition graph', 'figure',
              image='../figures/slide_transitions.svg',
              takeaway='Original DCLab diagram. Guarded reset returns to IDLE; a separate enable enters TELEOP.',
              notes='Author: Lydia Chheng (>_terminal_gremlin / c-lydia), course design. '
                    'Startup without input stays IDLE; a reception timeout applies after the first valid sample.'),
        slide('A held button is not a new press', 'code', language='python', code_size=22,
              code='pressed = bool(msg.button_x) and not previous_x\nprevious_x = bool(msg.button_x)',
              takeaway='Focused logic: initialize history to True so startup requires release before a press.'),
        slide('One callback, one transition', bullets=[
            'Use mutually exclusive branches based on the current state.',
            'An A reset must not fall through into an X enable in the same callback.',
            'Simultaneous X and A must not reset a stop or enable motion.']),
        slide('Evaluate stop conditions first', 'sequence', steps=[
            ('01','FAULT / STOP','Invalid input, timeout, or an X stop request overrides motion.'),
            ('02','RESET / ENABLE','Accept a new button edge only when its guards pass.'),
            ('03','OUTPUT','Publish the permitted command; otherwise publish zero.')]),
        slide('The neutral guard uses current input', bullets=[
            'Evaluate the current mapped sticks against ZERO.',
            'A cleared stored target does not prove that the operator centered the sticks.',
            'A failed guard consumes the press; centering while holding X must not enable.']),
        slide('Keep one owner of the velocity command', 'figure',
              image='../figures/slide_command_path.svg',
              takeaway='Original DCLab diagram. The manual node gates /cmd_vel; existing drive nodes handle wheels and CAN.',
              notes='The input callback can publish an immediate zero on a stop; the timer continues zero output.'),
        slide('Lifecycle and application state differ', 'comparison', panels=[
            ('NODE LIFECYCLE','Resource management','Configure, activate, clean up, and shut down components.'),
            ('APPLICATION FSM','Permitted behavior','Choose idle, manual motion, or a latched stop while the node runs.')],
              takeaway='This exercise retains Teleop(Node); no LifecycleNode or lifecycle services are required.'),
        slide('Borrow selected swerve-node patterns', 'matrix',
              headers=['REFERENCE','DESIGN PATTERN','COURSE USE'], rows=[
                  ('MobilityState','Explicit operating modes','Use the smaller three-state course model.'),
                  ('set_mobility','Central entry actions','Clear target; record time and reason.'),
                  ('update_mobility','State-dependent events','Implement the transition table.'),
                  ('hard_stop','Final output override','Force zero when motion is not permitted.')],
              takeaway='Reference: Lydia Chheng / >_terminal_gremlin / c-lydia; swerve main.py at commit 76ff150.',
              notes='https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py'),
        slide('Keep the exercise scope small', bullets=[
            'Extend the main.py you wrote for teleoperation.',
            'Use X for enable/stop and A for guarded reset in this course adaptation.',
            'Navigation, routes, heading hold, and mechanism control are outside the exercise.']),
        slide('State-entry time is not a blocking delay', 'calculation',
              formula=r't_{\mathrm{state}}=t_{\mathrm{now}}-t_{\mathrm{entry}}',
              result=r'\text{record on entry}\ \longrightarrow\ \text{check on later ticks}',
              result_label='KEEP CALLBACKS RESPONSIVE', bullets=[
                  'Swerve uses this pattern for a temporary STOPPED mobility state.',
                  'The course ESTOP is latched; elapsed time must never reset it.']),
        slide('Callbacks run when the executor dispatches them', bullets=[
            'A state machine cannot interrupt a callback that is already running.',
            'Keep socket waits, sleeps, and long computations out of control callbacks.',
            'Publish zero directly when a stop is detected; continue zero on the timer.']),
        slide('The supplied callback group serializes access', bullets=[
            'The subscription and timer share the default mutually exclusive group.',
            'Their state and target accesses do not require another mutex in this exercise.',
            'If callbacks later overlap, protect the decision through publication, not only assignment.']),
        slide('Measure input age with a monotonic clock', 'calculation',
              formula=r't_{\mathrm{age}}=t_{\mathrm{now}}-t_{\mathrm{last\ valid}}',
              result=r't_{\mathrm{age}}\ge0.50\,\mathrm{s}\ \Rightarrow\ \mathrm{ESTOP}',
              result_label='CHECK IN THE INPUT CALLBACK AND THE TIMER', bullets=[
                  'Check the previous timestamp before replacing it on reception.',
                  'A newly received sample after a gap cannot reset the fault.']),
        slide('Work through the timeout boundary', 'matrix',
              headers=['INPUT AGE','DECISION','OUTPUT'], rows=[
                  ('No sample yet','Remain IDLE','Zero'),
                  ('0.48 s','Fresh if otherwise valid','Mapped only in TELEOP'),
                  ('0.50 s','Expired','Latch ESTOP; zero'),
                  ('0.53 s','Expired at this tick','Zero; scheduling may delay detection')],
              takeaway='The 20 Hz timer is nominal; physical stopping time must be measured separately.'),
        slide('Reset and enable are separate steps', 'sequence', steps=[
            ('STOP','CLEAR MOTION','Latch ESTOP; returning packets alone keep output zero.'),
            ('RESET','RETURN TO IDLE','Release buttons, center sticks, then newly press A.'),
            ('ENABLE','ALLOW MANUAL','Release A; newly press X with neutral input. Motion needs a later sample.')]),
        slide('Entry actions belong to the transition', 'checklist', bullets=[
            'On a real transition: update state, clear target, record entry time and reason.',
            'On entry to ESTOP: require button release before accepting recovery edges.',
            'Publish zero for stopped states; avoid repeated entry actions on every timer tick.']),
        slide('Refactor the input callback', 'sequence', steps=[
            ('VALIDATE','INPUT + OLD AGE','Map the current sticks and detect a reception gap.'),
            ('TRANSITION','EDGES + GUARDS','Apply the table once. A fault callback cannot also reset.'),
            ('STORE','PERMITTED TARGET','After a transition keep zero; accept motion on a subsequent sample.')]),
        slide('The timer applies the final output rule', 'code', language='text', code_size=21,
              code='check input timeout\nif state is TELEOP and input is valid and fresh:\n    command = stored target\nelse:\n    command = ZERO\npublish command',
              takeaway='The transition table determines which event can change the output.'),
        slide('Validate transitions before running motors', 'lab', bullets=[
            'Inspect /cmd_vel and transition logs with motor drivers stopped.',
            'Test held buttons, rejected neutral guards, and simultaneous X/A.',
            'Stop and reconnect input; prove that reset and enable remain separate.'],
              done='Every transition and zero-output condition matches the table.'),
        slide('Test the boundaries, not just normal motion', 'challenge',
              prompt='Input returns after a gap.\nA is already held.\nCan the robot reset?',
              experiment='Trace old input age, button history, and the one-transition rule.',
              answer='No. The gap latches the stop and rearms button history. Require release, a new guarded reset, then a separate enable.'),
        slide('A stopped process cannot send zero', bullets=[
            'The downstream motor controller needs its own command timeout.',
            'Software ESTOP does not replace the physical emergency stop.',
            'Verify downstream timeout separately by terminating the manual node.']),
        slide('Check the behavior together', 'checklist', bullets=[
            'Run the modified main.py and check each transition on the bench.',
            'Observe state and output during startup, stop, timeout, and recovery.',
            'Discuss button edges, neutral guards, and command ownership as we test.'],
              takeaway='Textbook concepts: Miro Samek and Elecia White. Detailed credits follow.'),
    ],
}
