By: `>_terminal_gremlin` (`c-lydia^_^`)
	Chheng Lydia

## State Machine and Deterministic Control

### Finite State Machine (FSM)

A Finite State Machine divides system operation into a finite set of states. Each state defines which actions are permitted, which outputs are produced, and which events can change the current state. Receiving a velocity command does not necessarily mean that motion is permitted: the controller must also be in a state that allows motion.

The next state is determined by the current state, an input event, and the conditions required for the transition:

$$s_{k+1}=\delta(s_k,e_k,g_k)$$

where $s_k$ is the current state, $e_k$ is an event such as a button press or input timeout, and $g_k$ represents guard conditions such as fresh input and centered sticks. If no transition is allowed, the current state is retained.

For the same state, event, and guard values, the controller should make the same decision. This is deterministic decision logic; it does not guarantee that a Linux process executes every callback at an exact time.

### State Space and Output Conditions

The [teleoperation node](../../teleoperation/source/main.py) already contains a simple state machine. Its `self.estop` flag selects between publishing a mapped joystick command and publishing zero. Explicit states make startup, manual operation, and fault recovery distinguishable.

For this lesson, the manual control node uses three application states:

| State | Meaning | Command output |
| --- | --- | --- |
| **IDLE** | The node is running and waiting for an explicit enable request. Input can be received and checked. | Zero body velocity |
| **TELEOP** | Manual control is enabled and input is valid and fresh. | Mapped body velocity from the sticks |
| **ESTOP** | A software stop or input fault is latched until an explicit reset is accepted. | Zero body velocity |

All three states retain the `/pad` subscription, `/cmd_vel` publisher, and control timer. `IDLE` does not mean that ROS communication is unconfigured. The manual control node controls permission to publish a nonzero body command; downstream nodes retain responsibility for kinematics and motor communication.

The commanded planar body velocity is

$$V_{\mathrm{cmd}}=\begin{cases}
V_{\mathrm{pad}}, & s=\mathrm{TELEOP}\ \land\ \mathrm{input\ valid}\ \land\ \mathrm{input\ fresh} \\
\mathbf{0}, & \mathrm{otherwise}
\end{cases}$$

where $V_{\mathrm{pad}}=[v_x,v_y,\omega_z]^T$ is the output of `map_sticks()`. Translation uses m/s and yaw uses rad/s. A zero command requests a stop; it does not measure whether the wheels have stopped.

### Events, Guards, and Transition Actions

A transition has three parts:

1. **Event:** something happened, such as a new X press.
2. **Guard:** a condition must be satisfied, such as centered sticks.
3. **Action:** change the state, clear stored motion if required, and record the reason.

Button events use rising edges rather than held button levels:

$$e_X(k)=X(k)\land\neg X(k-1)$$

Holding X across ten input messages produces one press event. The node maintains its own previous button values rather than relying on the message's `previous_button_*` fields.

In the original teleoperation lesson, each new X press toggles `self.estop`, and A is unused. This exercise separates **reset** from **enable**: X enables from `IDLE` or stops from `TELEOP`; A resets `ESTOP` to `IDLE`. Recovery therefore requires reset followed by a separate enable request.

| Current state | Event | Guard | Next state and action |
| --- | --- | --- | --- |
| Startup | Node constructed | None | `IDLE`; clear target; require button release before accepting a press |
| `IDLE` | New X press | Valid current sample, no input gap, centered sticks, A released | `TELEOP`; retain zero target until the next valid sample |
| `TELEOP` | New X press | None | `ESTOP`; clear target and publish zero immediately |
| Any state | Input timeout after at least one valid sample | Input age is at least `PAD_TIMEOUT` | `ESTOP`; clear target and publish zero |
| Any state | Invalid motion input | Mapping or validation fails | `ESTOP`; clear target and publish zero |
| `ESTOP` | New A press | Valid current sample, no input gap, centered sticks, X released | `IDLE`; retain zero target |
| Any state | No permitted transition | None | Retain the state and apply its output rule |

Before the first input sample, the node stays in `IDLE` and publishes zero. Once valid input has been received, a timeout latches `ESTOP`, including while idle. Reconnection alone does not resume motion.

The neutral guard can use `map_sticks(...) == ZERO`, because the existing mapping produces exact zero inside the translation and yaw deadzones. Evaluate the current sample: the cleared `self.target` cannot prove that the operator has centered the sticks.

![State transitions for the manual-control exercise. IDLE and ESTOP publish zero; TELEOP permits mapped velocity. Reset and enable are separate guarded events.](../figures/state_transitions.svg)

*Figure 1. The course state machine. Input faults override mode requests. Unlisted events leave the current state unchanged; initial startup without input remains IDLE.*

### Stop Priority and Recovery

Process competing events in a defined order:

1. **Input fault:** invalid input or an expired previous sample forces `ESTOP` and blocks reset or enable in that callback.
2. **Stop request:** a new X press in `TELEOP` forces `ESTOP`, regardless of stick position or A.
3. **Reset request:** a new A press can move `ESTOP` to `IDLE` only when its guards pass.
4. **Enable request:** a new X press can move `IDLE` to `TELEOP` only when its guards pass.
5. **Motion update:** store a mapped target only when the resulting state permits it.

Handle at most one transition per callback. Reset must not fall through into enable using the same message. Simultaneous X and A must not reset a stop or enable motion.

On entry to `ESTOP`, set `previous_x` and `previous_a` to `True`. Subsequent valid samples must observe both buttons released before recovery. Do not overwrite this entry action with the fault-causing sample, or repeat it on every timer tick while already stopped.

## ROS 2 Managed Lifecycle Nodes

### Managed Lifecycle Architecture

ROS 2 managed lifecycle nodes provide a standard interface for coordinating configuration, activation, cleanup, and shutdown. Their four primary states are **Unconfigured**, **Inactive**, **Active**, and **Finalized**. Intermediate states perform transition work such as configuration and error handling. A supervisor can use this interface to coordinate system bringup. See the ROS 2 [Managed Nodes design](https://design.ros2.org/articles/node_lifecycle.html).

Application states describe which behavior is permitted while a node runs. A robot can be idle, manually controlled, or stopped independently of how its node resources were created. These states can be implemented in an ordinary ROS node.

### Implementation Boundary

This lesson uses `class Teleop(Node)` and `rclpy.spin(node)` from the teleoperation lesson. Publishers, subscriptions, and the timer remain in `__init__()`. The application transitions belong inside `main.py`. They decide whether motion is permitted while the ordinary node continues receiving input and running its timer.

## Distributed Architecture and System Execution

### Command Ownership

The existing command path remains:

![Command ownership: the receiver supplies pad input; the manual node applies its state and stop gate before publishing body velocity; existing drive nodes command the wheels.](../figures/command_ownership.svg)

*Figure 2. The application state machine lives inside the existing manual node. Only the final permitted command reaches the downstream drive.*

The input type is `custom_messages/msg/BetterGamePad`; the output type is `geometry_msgs/msg/Twist`. The manual control node publishes body velocity, not individual wheel speeds or CAN frames.

One command publisher gives the stop decision a single owner. A second publisher could send a nonzero command after this node publishes zero. Topic delivery alone does not arbitrate between competing controllers. Autonomous navigation and route execution are outside this course exercise.

### Executors and Callback Timing

`rclpy.init()` initializes the ROS context. The constructor creates communication entities, and the executor dispatches ready callbacks while the node spins. In this implementation, `pad_callback()` processes input and `timer_callback()` publishes the permitted command periodically. See the ROS 2 [executor overview](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Executors.rst).

Blocking socket reads, sleeps, or long computations delay later callbacks. An FSM cannot interrupt a callback already running; a software stop takes effect when its callback executes and reaches the stop logic.

The existing control period and nominal publication frequency are

$$T_c=0.05\ \mathrm{s},\qquad f_c=\frac{1}{T_c}=20\ \mathrm{Hz}$$

Publish zero directly from the input callback when a stop is detected, then continue publishing zero from the timer. This avoids waiting for the next timer invocation, but does not guarantee a physical stopping deadline.

### Thread Safety and Mutex Lock

The supplied subscription and timer use the default mutually exclusive callback group. Their callbacks cannot execute concurrently, so the exercise needs no additional mutex for `state`, `target`, button history, or input time. A multithreaded executor alone does not make callbacks in that same group overlap. See [Using Callback Groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst).

The separate UDP receiver sends ROS messages; its input thread does not directly modify this node's Python fields.

If a future version introduces a worker thread or overlapping callback groups, protect the complete state-and-command decision. A timer could copy a nonzero target, another callback could enter `ESTOP` and publish zero, and the timer could then publish its stale target. Locking only the state assignment does not prevent this ordering. Keep one serialized command owner, or synchronize the decision through publication. Keep blocking I/O outside the protected operation.

### Input Watchdog and Fault Containment

Let $t_{\mathrm{last}}$ be the monotonic reception time of the last valid sample. The input age and timeout condition are

$$t_{\mathrm{age}}=t_{\mathrm{now}}-t_{\mathrm{last}}$$

$$t_{\mathrm{age}}\ge T_{\mathrm{timeout}},\qquad T_{\mathrm{timeout}}=0.50\ \mathrm{s}$$

Retain `time.monotonic()` and the steady-clock timer from `main.py`. In the input callback, check the old timestamp before replacing it. Otherwise, the first message after a long gap erases the evidence of the timeout.

With an on-time 0.05-second timer, missing input is detected nominally between 0.50 and 0.55 seconds after the last valid sample. Executor delays can make detection later. For example, a timer callback at age 0.48 seconds retains the state; the next callback at age 0.53 seconds enters `ESTOP`.

`BetterGamePad` has no measurement timestamp or sequence counter. This watchdog measures reception gaps; delayed or repeated old input can still appear fresh when it arrives.

The downstream drive also needs a command timeout because a crashed manual control process cannot publish zero. The software `ESTOP` state does not replace the physical emergency stop. Restarting this node returns to `IDLE` and requires a new enable request; its in-memory fault state does not persist across process restarts.

### State Entry Time and Non-Blocking Delays

A state can remember when it was entered. A later timer callback compares the current monotonic time with that timestamp instead of sleeping inside the transition handler:

$$t_{\mathrm{state}}=t_{\mathrm{now}}-t_{\mathrm{entry}}$$

```text
on a real transition: record state entry time
on each timer callback: evaluate elapsed time and any transition guard
```

The swerve main node uses this pattern to move from its temporary `STOPPED` mobility state to `IDLE` after a short interval. The course's `ESTOP` has different semantics: it stays latched until a valid reset event. Elapsed time must never reset it automatically. Keep the input watchdog's last-reception time separate from the state's entry time.

![Event sequence showing held buttons, manual enable, input timeout, and separate reset and re-enable.](../figures/recovery_sequence.svg)

*Figure 3. A stop clears stored motion. Fresh packets alone do not restore motion; the operator must reset and then enable with neutral input.*

## Implementation

Workspace setup and run commands are in the [source README](../source/README.md).

### Swerve Main Node as a Design Reference

The reference is DCLab's [swerve robot main node](https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py), inspected at commit `76ff150`. It is an ordinary `Main(Node)` containing mobility states and separate behavior objects. The following parts show how the same ideas appear in a larger robot application.

| Reference element                                | What to learn                                              | Course adaptation                                                 |
| ------------------------------------------------ | ---------------------------------------------------------- | ----------------------------------------------------------------- |
| `MobilityState`                                  | Name operating modes explicitly                            | Use only `IDLE`, `TELEOP`, and latched `ESTOP`                    |
| `set_mobility()`                                 | Centralize state entry, logging, timing, and reset actions | Clear the stored target and record the new state once             |
| `update_mobility()`                              | Evaluate events according to the current state             | Write the course transition table as mutually exclusive branches  |
| `mobility_entered_time`                          | Evaluate time guards without blocking                      | Understand the timing pattern; never use a timed ESTOP reset      |
| `awaiting_neutral_gamepad`                       | Require neutral input during recovery                      | Require centered sticks and button release before reset/enable    |
| Final `hard_stop` decision in `timer_callback()` | Apply the stop override before output publication          | Publish zero unless manual motion is permitted and input is fresh |

The production node uses LB for manual mode and X for a separate software-stop flag. It also includes `SEMI_AUTO`, navigation, routes, heading hold, and mechanism state machines. Those behaviors and dependencies are not implementation tasks for this course. Our X/A controls and latched `ESTOP` are a smaller teaching design built on the teleoperation lesson, not a reproduction of the production state graph.


### Explicit State Representation

An enum gives each operating condition a distinct name:

```python
from enum import Enum, auto

class ControlState(Enum):
    IDLE = auto()
    TELEOP = auto()
    ESTOP = auto()
```

Startup now has an explicit state and a separate history for the reset button:

```python
self.state = ControlState.IDLE
self.previous_x = True
self.previous_a = True
self.last_pad_time = None
self.target = ZERO
```

The enum is the single source of truth for the transition table. Keeping a separate writable `estop` flag would permit contradictory combinations, such as `state == TELEOP` while `estop == True`.

### Centralized Transition Actions

A shared `transition_to(new_state, reason)` method keeps entry actions consistent. A real state change records the old and new states, clears the target, and logs the reason once. Re-entering the same state has no new entry actions.

Entering `ESTOP` also marks the button histories as held, requiring release before recovery. Entering `IDLE` or `ESTOP` publishes zero immediately. The timer remains active in every state, so the stopped condition is repeatedly communicated downstream.

This method carries out a transition; the event logic decides whether the transition is allowed. Keeping those roles distinct prevents a reset path from accidentally preserving an old motion command.

### Gamepad Callback

The callback has two kinds of information: the current sample and the age of the previous valid sample. Checking the old timestamp first exposes a gap even when a new packet has just arrived.

Invalid motion axes latch `ESTOP` without refreshing valid-input time. A valid sample arriving after a timeout establishes reception again, but cannot reset the fault. Both cases re-arm button history so recovery needs a release and a new press.

For an ordinary valid sample, the callback computes rising edges and updates history before considering the transition table. Only one branch can change the state. If no transition occurs and the state remains `TELEOP`, the mapped velocity becomes the target; a transition retains zero until a subsequent valid sample.

A failed guard still consumes the press. For example, X pressed with a deflected stick cannot become an enable request merely because the stick is later centered while X remains held. This is the practical difference between responding to an event and responding to a level.

### Timer Callback

`check_timeout(now)` requests `ESTOP` when a previously valid sample expires. Before the first sample, the node remains `IDLE`. Fresh input restores information, but does not itself grant permission to move.

The timer's output rule is:

```python
def timer_callback(self):
    self.check_timeout(time.monotonic())
    command = self.target if self.state == ControlState.TELEOP else ZERO
    self.publish_command(command)
```

This excerpt depends on the timeout and input callbacks enforcing the same state rules. Mixing the new enum with the old X-toggle path would leave two competing descriptions of whether motion is enabled.

### Observing State and Output

A zero command can mean idle, stopped, or centered sticks. The transition log distinguishes those cases. The following sequences make the difference visible.

| Test | Input sequence | Expected result |
| --- | --- | --- |
| Startup | Start with no input | `IDLE`; periodic zero commands |
| Held startup button | Start with X held, then release | Remain `IDLE`; release alone does not enable |
| Enable guard | Press X with a deflected stick; center while holding X | Remain `IDLE`; a new press is required |
| Manual operation | Release both, center sticks, press X, then move a stick | `TELEOP`; subsequent samples produce mapped velocity |
| Stop priority | While moving, newly press X with A also held | `ESTOP`; immediate zero, then periodic zero |
| Latched stop | Release X, move sticks, or press X again | Remain `ESTOP`; zero output |
| Reset guard | Release both, press A with a deflected stick, then center while holding A | Remain `ESTOP`; release and press A again |
| Separate reset and enable | Release both, center, press A; release A, then newly press X | `ESTOP -> IDLE -> TELEOP`; reset itself produces zero |
| Simultaneous buttons | In `IDLE` or `ESTOP`, newly press A and X together | No enable or reset |
| Timeout | Stop the receiver for more than 0.50 s after valid input | `ESTOP` at the next eligible callback; periodic zero |
| Reconnection | Resume input with X or A held | Remain `ESTOP`; require release, reset, and separate enable |
| Invalid input | Supply an out-of-range axis through a local test double | Validation fails; callback latches `ESTOP` and zero |

The actual analog fields are `uint8`, so out-of-range values cannot be sent as normal valid ROS messages. Use a local test double for that defensive validation path. Existing [teleoperation tests](../../teleoperation/tests/test_main.py) demonstrate controlled-time callback testing, but their X-toggle expectations must be adapted to the new reset policy.

Check that input age below 0.50 seconds is accepted and age equal to 0.50 seconds is expired. Also test a returning message after a gap before the timer runs: it must detect the gap before replacing the timestamp. Repeat timeout testing in `IDLE` after at least one valid sample.

After command tests pass, support the robot with its wheels clear of the ground and repeat enable, stop, timeout, and recovery checks with the downstream drive running. Keep the physical emergency stop available. Verify the downstream watchdog separately by terminating the manual control process, which can no longer send zero.

### Bench Check

Reset, a held button, and a timeout can all produce zero output for different reasons. Comparing the state with the command reveals those reasons. It also shows why reset alone does not resume motion and why silence is insufficient when a downstream controller retains its last command.

## References

### **Textbooks and Embedded Software Design**

1. **Miro Samek (2008)**. _[Practical UML Statecharts in C/C++: Event-Driven Programming for Embedded Systems](https://www.state-machine.com/psicc2/)_, 2nd edition. Newnes.

   - _Chapter 2: A Crash Course in Statecharts_: states, events, transitions, and statechart notation. Use this when reading the course transition diagram.
   - _Chapter 3: Standard State Machine Implementations_, especially guards and entry/exit actions: compare these ideas with the transition table and centralized entry method. The course does not require the book's framework or a hierarchical implementation.

2. **Elecia White (2024)**. _[Making Embedded Systems: Design Patterns for Great Software](https://github.com/eleciawhite/making-embedded-systems)_, 2nd edition. O'Reilly Media.

   - _Chapter 6: Managing the Flow of Activity_: main-loop organization, interrupts, scheduling, and state machines. Relate its non-blocking control flow to callback timing and state-entry timestamps. The linked author-maintained companion repository identifies the chapter topics.

### **ROS 2 Architecture and Execution Documentation**

1. **Geoffrey Biggs & Tully Foote** _[Managed Nodes](https://design.ros2.org/articles/node_lifecycle.html)_. ROS 2 Design.

   - _Life cycle and management interface_: primary states, transition states, and application-specific state machines.

2. **Open Source Robotics Foundation (OSRF)**. _[Using Callback Groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst)_. ROS 2 Jazzy documentation.

   - _Basics and controlling execution_: mutually exclusive and reentrant groups, default group behavior, and callback concurrency.

3. **Open Source Robotics Foundation (OSRF)**. _[Executors](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Executors.rst)_. ROS 2 Jazzy documentation.

   - _Overview and scheduling semantics_: callback dispatch and scheduling limits. Detailed examples use `rclcpp`; this exercise retains the supplied `rclpy` node.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Omni-robot teleoperation node](../../teleoperation/source/main.py)_. DCLab course documentation.

   - _Implementation starting point_: `Teleop(Node)`, mapping, deadzones, button-edge detection, monotonic watchdog, and command publication.

2. **DCLab**. _[Teleoperation](../../teleoperation/notes/Teleoperation.md)_ and _[BetterGamePad interface](../../teleoperation/source/BetterGamePad.msg)_.

   - _Prerequisite lesson and interface_: workspace setup, receiver command, original X-toggle behavior, message fields, and downstream command path.

3. **Lydia Chheng (DCLab; `>_terminal_gremlin`, `c-lydia`)**. _[Swerve robot main node](https://github.com/c-lydia/swerve_robot/blob/76ff150c341f6ce7c09856168ab6590d2a24cdee/src/swerve_robot/swerve_robot/main.py)_. Commit `76ff150c341f6ce7c09856168ab6590d2a24cdee`.

   - _Attribution_: The inspected file history records Lydia Chheng and `c-lydia` as the author identities; the author also uses `>_terminal_gremlin`. This credit applies to the selected main-node implementation, not every dependency in the robot repository.
   - _Selected design reference_: `MobilityState`, `set_mobility()`, `update_mobility()`, neutral-input recovery, and final output gating. The course adapts these patterns to manual control only; navigation and mechanism code are excluded.

### **Figure Credits**

1. **DCLab course materials**. _State transitions, command ownership, and recovery sequence_. Original teaching diagrams created for this lesson; editable sources and exports are in [figures/](../figures/) and the generator is [build_diagrams.py](../source/build_diagrams.py).

   - The diagrams illustrate this course's simplified manual-control design. They are not reproduced textbook figures or copies of the production swerve state graph. Textbook concepts are credited to Miro Samek and Elecia White above; the selected robot implementation is credited to Lydia Chheng.
