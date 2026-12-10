By: >_ terminal_gremlin (c-lydia^_^)
	Chheng Lydia

## Odometry and Coordinate Frame Kinematics

### Frame Definition

Robot localization relies on tracking spatial relationship between 2 coordinate frames:

- **Base Link ${b}$:** a body-frame rigidly attached to the center of rotation of the robot. The x-axis points forward in the direction of linear translation, the y-axis points to the physical left, and the z-axis points vertically upward out of the top chassis plate
- **Odometry Frame ${o}$:** a fixed, world-centered reference frame anchored to the robot's initial estimator pose $(x = 0, y = 0, \psi = 0)$. The odometry frame provides a continuous, drift-accumulating local spatial origin for local motion tracking

The instantaneous velocity of the robot measured in its local body frame ${b}$ is expressed as

$$V_{b} = \begin{bmatrix}v_{x}^{b} \\ v_{y}^{b} \\ \omega_{z}^{b}\end{bmatrix}$$

where $v_{x}^{b}$ represents forward velocity, $v_{y}^{b}$ represents lateral velocity, and $\omega_{z}^{b}$ represents angular yaw velocity about the vertical chassis axis

![Body and odom coordinate frames. The body axes rotate with the robot. The odom origin stays fixed; rotate velocity vectors, and add translation only when transforming points.](figures/coordinate_frames.svg)

### Rotation and Transformation

To map body-frame velocities $V_{b}$ into global velocities $[\dot{x}^{o}, \dot{y}^{o}, \dot{\psi}^{o}]^{T}$ in the odometry frame ${o}$, we apply a 2D rotation matrix $R(\psi)$, where $\psi$ represents the heading angle of the robot relative to the world x-axis

$$R(\psi) = \begin{bmatrix}\cos{\psi} & -\sin{\psi} \\ \sin{\psi} & \cos{\psi}\end{bmatrix}$$

The complete kinematic velocity transformation equation mapping local body twist to global frame velocity is

$$\begin{bmatrix}\dot{x}^{o} \\ \dot{y}^{o} \\ \dot{\psi}^{o}\end{bmatrix} = \begin{bmatrix}\cos{\psi} & -\sin{\psi} & 0 \\ \sin{\psi} & \cos{\psi} & 0 \\ 0 & 0 & 1\end{bmatrix}\begin{bmatrix}v_{x}^{b} \\ v_{y}^{b} \\ \omega_{z}^{b}\end{bmatrix}$$

Expanding the matrix multiplication yields the instantaneous differential equation mapping local body twist to global frame velocity

$$\dot{x}^{o} = v_{x}^{b} \cos{\psi} - v_{y}^{b} \sin{\psi}$$



$$\dot{y}^{o} = v_{x}^{b} \sin{\psi} + v_{y}^{b} \cos{\psi}$$



$$\dot{\psi}^{o} = \omega_{z}^{b}$$

For homogeneous rigid-body coordinate transformations, the pose of body frame relative to world frame is represented by

$$T_{b}^{o} = \begin{bmatrix} \cos{\psi} & -\sin{\psi} & x^{o} \\ \sin{\psi} & \cos{\psi} & y^{o} \\ 0 & 0 & 1 \end{bmatrix}$$

The homogeneous matrix transforms a point expressed in the body frame into odom coordinates by applying both rotation and translation. A velocity vector at the chassis origin uses the rotation part only; adding the pose translation to a velocity would mix quantities with different units. The pose origin in this lesson is the same chassis point used by the wheel kinematic model.

### Discrete Euler and Midpoint Integration

In a ROS 2 node, continuous velocity differential equations are evaluated discretely across finite time intervals $\Delta t = t_{k} - t_{k - 1}$ 

Forward Euler evaluates the rotation at the beginning of the interval:

$$x_k^o=x_{k-1}^o+\left(v_x^b\cos\psi_{k-1}-v_y^b\sin\psi_{k-1}\right)\Delta t$$

$$y_k^o=y_{k-1}^o+\left(v_x^b\sin\psi_{k-1}+v_y^b\cos\psi_{k-1}\right)\Delta t$$

For straight motion at constant heading this is sufficient. During a turn, the robot's heading changes within the interval, so using only its initial heading introduces an error in the displacement direction. The midpoint rule instead evaluates the rotation halfway through the heading change.

Using second-order midpoint integration (which reduces discretization error during simultaneous translation and rotation; see the midpoint rule for Riemann sums in Calculus 1), the intermediate heading is computed as

$$\psi_{k - 1/2} = \psi_{k - 1} + \frac{\Delta t}{2} \omega_{z}^{b}$$

The global position update for step $k$ is calculated by integrating local displacement through $\psi_{k - 1/2}$

$$\Delta x^o = \big(v_x^b \cos\psi_{k - 1/2} - v_y^b \sin\psi_{k - 1/2}\big) \Delta t$$



$$\Delta y^o = \big(v_x^b \sin\psi_{k - 1/2} + v_y^b \cos\psi_{k - 1/2}\big) \Delta t$$



$$\Delta \psi = \omega_z^b \Delta t$$

The accumulated 2D robot pose $[x_k, y_k, \psi_k]^T$ is updated iteratively

$$x_k = x_{k-1} + \Delta x^o$$



$$y_k = y_{k-1} + \Delta y^o$$



$$\psi_k = \psi_{k-1} + \Delta \psi$$

The estimator retains continuous yaw. For a bounded display only, use $\operatorname{atan2}(\sin\psi_k, \cos\psi_k)$ to map it into $[-\pi,\pi]$. The IMU callback below unwraps incoming orientation before pose integration. 

### Worked Integration Example

Suppose the robot is pointing along positive odom x, with $\psi_0 = 0$, and the measured body twist remains $v_x^b = 0.5\ \mathrm{m/s}$, $v_y^b = 0$, and $\omega_z^b = 1.0\ \mathrm{rad/s}$ for $\Delta t = 0.02\ \mathrm{s}$. The midpoint heading is

$$\psi_{1/2}=0+\frac{0.02}{2}(1.0)=0.01\ \mathrm{rad}$$

The position increments are therefore

$$\Delta x^o=0.5\cos(0.01)(0.02)\approx0.0099995\ \mathrm{m}$$



$$\Delta y^o=0.5\sin(0.01)(0.02)\approx0.0001000\ \mathrm{m}$$

and the new heading is $\psi_1=0.02\ \mathrm{rad}$. Forward Euler would use the initial heading for the entire interval and produce $\Delta y^o=0$. The midpoint rule captures the sideways component caused by turning during the interval.

The midpoint result is still an approximation. For constant forward velocity and yaw rate, the exact circular path has radius $R=v_x^b/\omega_z^b=0.5\ \mathrm{m}$. Reducing the integration period improves the numerical approximation, but it does not correct wheel slip, an incorrect wheel radius, or IMU heading error. The latest measured velocity is treated as constant over each short integration step; rapidly changing motion and delayed samples violate that assumption.

![Euler and midpoint integration compared with an exact arc. Synthetic constant-twist example with an exaggerated 0.20 s integration step to expose numerical error. The node uses a 0.02 s nominal step. Neither method corrects wheel slip.](figures/midpoint_path.svg)

## Forward Kinematics and IMU Integration

### Wheel Speed Integration to Body Velocities

For an omnidirectional robot with wheel radius $r = 0.0635 m$ and geometric chassis dimension $l = 0.331 m$, individual wheel speeds $[u_{1}, u_{2}, u_{3}, u_{4}]^{T}$ measured by encoders over CAN are mapped back to body velocities $V_{b}$ using forward kinematics

$$\begin{bmatrix} v_x^b \\ v_y^b \\ \omega_z^b \end{bmatrix} = \begin{bmatrix} \frac{r}{2\sqrt{2}} & \frac{r}{2\sqrt{2}} & \frac{r}{2\sqrt{2}} & \frac{r}{2\sqrt{2}} \\ -\frac{r}{2\sqrt{2}} & \frac{r}{2\sqrt{2}} & -\frac{r}{2\sqrt{2}} & \frac{r}{2\sqrt{2}} \\ -\frac{r}{4l} & -\frac{r}{4l} & \frac{r}{4l} & \frac{r}{4l} \end{bmatrix} \begin{bmatrix} u_1 \\ u_2 \\ u_3 \\ u_4 \end{bmatrix}$$

Substituting $r = 0.0635 m$ and $l = 0.331 m$ gives

$$\frac{r}{2\sqrt{2}} \approx 0.02245\text{ m/rad}, \qquad \frac{r}{4l} = \frac{0.0635}{1.324} \approx 0.04796$$


### Wheel Order, Signs, and Measurement Units

The forward matrix above is the left inverse of the matrix in the preceding omnidirectional kinematics lesson. Its columns refer to the same $u_1,u_2,u_3,u_4$ order. A positive speed is the signed wheel rotation defined by that model, not necessarily the positive direction reported by every physical motor driver.

| Motion               | Signed wheel pattern | Expected body result                          |
| -------------------- | -------------------- | --------------------------------------------- |
| Forward              | $[a,a,a,a]$          | $v_x^b=\sqrt{2}ra$, $v_y^b=0$, $\omega_z^b=0$ |
| Left                 | $[-a,a,-a,a]$        | $v_x^b=0$, $v_y^b=\sqrt{2}ra$, $\omega_z^b=0$ |
| Counterclockwise yaw | $[-a,-a,a,a]$        | $v_x^b=0$, $v_y^b=0$, $\omega_z^b=ra/l$       |

For $a=1\ \mathrm{rad/s}$, the first two cases give approximately $0.08980\ \mathrm{m/s}$, and the yaw case gives approximately $0.19184\ \mathrm{rad/s}$. These are calculated checks, not measurements of the robot.

The coefficient $r/(4l)$ is dimensionless because both $r$ and $l$ are lengths. Multiplying it by a wheel angular velocity yields a chassis angular velocity. The translation coefficient converts wheel rad/s to m/s. If the driver reports RPM, multiply by $2\pi/60$ before applying the matrix. If it reports motor-shaft rad/s, divide by the motor-to-wheel reduction ratio. An encoder position measured in turns produces turns/s when differentiated; that rate needs a factor of $2\pi$.

The implementation exposes one `WHEEL_SCALES` value per wheel to apply the unit conversion and sign correction. It assumes the resulting values are wheel rad/s. A scale of `1.0` is appropriate only after checking the driver configuration and physical direction. Feedback CAN IDs are also not necessarily the same as motor-command CAN IDs.

### IMU Integration

Omnidirectional wheel rollers experience mechanical micro-slippage during sharp maneuvers. Relying solely on wheel encoders for chassis rotation $\omega_z^b$ causes severe heading drift over extended paths.

The HFI-A9 driver supplies its orientation quaternion in `sensor_msgs/msg/Imu` on `/imu/data_raw`. We extract yaw from that quaternion and use it as the heading measurement, while wheel feedback supplies body-frame translation. The first valid IMU yaw becomes the heading offset, so the local odometry reference begins at zero yaw. The orientation estimate can still drift or reset; subtracting an initial offset does not correct those errors. 

### Quaternion to Yaw and Initial Offset

Use `/imu/data_raw` from `hfi_a9`, with type `sensor_msgs/msg/Imu`. The quaternion is in `message.orientation`, with fields $q_x,q_y,q_z,q_w$. The checked driver publishes `header.frame_id = "base_link"`. The old CAN driver supplies wheel feedback separately.

1. **Normalize the input:** check that all four components are finite and that the quaternion has nonzero norm. Divide each component by

   $$\lVert q\rVert=\sqrt{q_x^2+q_y^2+q_z^2+q_w^2}$$

2. **Extract yaw:** for the normalized quaternion, compute

   $$\psi_{\mathrm{IMU}}=\operatorname{atan2}\left(2(q_wq_z+q_xq_y),\ 1-2(q_y^2+q_z^2)\right)$$

3. **Save the initial offset:** the first valid measurement defines $\psi_0$. Keep this value for the estimator's lifetime; do not replace it on every callback.
4. **Keep heading continuous relative to startup:** start at zero and accumulate the shortest difference between consecutive valid IMU headings:

   $$\delta\psi_k=\operatorname{atan2}\left(\sin(\psi_{\mathrm{IMU},k}-\psi_{\mathrm{IMU},k-1}),\ \cos(\psi_{\mathrm{IMU},k}-\psi_{\mathrm{IMU},k-1})\right)$$

   $$\psi_k=\psi_{k-1}+\delta\psi_k$$

   The stored heading can exceed $\pm\pi$ and retain multiple turns. For example, a positive turn from $179^\circ$ to the reported $-179^\circ$ continues to $181^\circ$ relative to a zero-degree startup heading. Invalid samples do not replace the last valid heading. Unwrapping assumes less than $180^\circ$ of rotation between valid IMU samples; turns during a longer sensor outage cannot be recovered unambiguously.

For example, if the first measurement is $90^\circ$, the local yaw is $0^\circ$. When the measured heading becomes $100^\circ$, the local yaw is $10^\circ$. The quaternion already represents orientation; it is not a yaw-rate value to integrate again.

![Wrapped and continuous yaw across two full turns. The raw angle jumps at the branch cut. Accumulated shortest differences preserve a continuous heading; +179° to −179° is a +2° change.](figures/yaw_unwrap.svg)

### Midpoint Heading from Consecutive Quaternion Measurements

The earlier integration derivation starts with angular velocity. With measured orientation available, use the heading change directly:

$$\Delta\psi_k=\psi_k-\psi_{k-1}$$

$$\psi_{k-1/2}=\psi_{k-1}+\frac{\Delta\psi_k}{2}$$

- Substitute this midpoint heading into the same x/y update equations derived above. Set the new pose heading to the measured, offset-corrected $\psi_k$.
- The IMU callback has already unwrapped these headings, so their difference stays continuous across $\pm\pi$. The midpoint calculation uses the continuous headings directly.
- For `Odometry.twist.twist.angular.z`, estimate $\omega_z=\Delta\psi_k/\Delta t$. This is a finite-difference estimate from received orientations, not a direct gyro measurement. It can be noisy when the IMU and timer update at different rates.
- At startup or after a feedback gap, use the current corrected heading as the new integration baseline and publish zero estimated yaw rate for that first update. Keep the original startup offset. Translation during the gap is not reconstructed.

### IMU Mounting Assumption

- The node assumes the IMU axes are aligned with the chassis axes and that its quaternion follows the ROS rotation convention. A positive turn is counterclockwise viewed from above.
- The checked HFI-A9 node labels its output as `base_link`. Confirm that the physical mounting and driver conventions actually match the chassis; a frame label alone does not rotate a sensor measurement.
- A tilted mounting requires an orientation transform before yaw extraction. If the IMU restarts and changes its heading reference, restart or deliberately reinitialize the odometry reference as well.

### Quaternion Conversion for ROS 2 TF Trees

ROS 2 spatial transformation frames (`tf2_ros`) and navigation messages (`nav_msgs/msg/Odometry`) require 3D rotations to be formatted as 4-element unit quaternions $q = [q_x, q_y, q_z, q_w]^T$.

For 2D planar motion where roll ($\phi = 0$) and pitch ($\theta = 0$) are zero, the conversion from 2D yaw angle $\psi$ to 3D quaternion components simplifies strictly to:

$$q_x = 0.0$$



$$q_y = 0.0$$



$$q_z = \sin\left(\frac{\psi}{2}\right)$$



$$q_w = \cos\left(\frac{\psi}{2}\right)$$

## ROS 2 Transform Tree and Coordinate Standards

### Standard Coordinate Frames: map, odom, base_link, and base_footprint

ROS 2 specifies rigid body coordinate transformation standards in **REP 105 (Coordinate Frames for Mobile Platforms)** to ensure seamless interoperability between navigation, SLAM, sensor processing, and motor control nodes:

1. **`map` (World Fixed Frame):** an environment-fixed reference frame used for global localization. It need not be georeferenced to Earth. A localization system may correct the estimated pose discontinuously when new observations arrive, so continuity in this frame is not guaranteed.
2. **`odom` (Odometry Frame):** a world-fixed reference frame where the robot's pose is continuous and smooth over time. Pose in `odom` never experiences discrete coordinate jumps, making it ideal for high-rate local motion control and obstacle avoidance. However, `odom` drifts over long distances due to integrated wheel slip.
3. **`base_link` (Chassis Body Frame):** a robot-fixed coordinate frame rigidly attached to the mobile chassis. Its origin typically resides at the geometric center or center of mass, moving and rotating as the physical robot navigates.
4. **`base_footprint` (Ground Projection Frame):** the 2D projection of `base_link` directly onto the floor plane ($z = 0$), ignoring roll and pitch oscillations caused by suspension flex or uneven ground.
5. **Sensor Frame (`imu_link`, `laser_frame`, `camera_link`):** rigidly attached coordinate frames representing the physical mounting position and optical or inertial axes of individual sensor payloads.

The TF tree enforces structural rules:

- **Single-Parent Rule:** every non-root frame must have **exactly one parent frame**. `base_link` can be a child of `odom`, but `base_link` cannot simultaneously be a direct child of `map`.
- **No Closed Loops:** closed kinematics loops are illegal in the TF tree structure. To query the transformation between two arbitrary frames (`laser_frame` to `map`), `tf2` traverses up to their common ancestor and computes the chain product of spatial matrices

$$T_{map, laser} = T_{map, odom} \cdot T_{odom, base-link} \cdot T_{base-link, laser}$$

- **Time Buffering:** the `tf2` library maintains a time cache storing past dynamic transforms (10 seconds by default). This allows sensor data acquired at time $t_{sensor}$ to be transformed into any frame at that historical timestamp when the required transform history is available.


| Transform | Publisher / transport | Purpose |
| --- | --- | --- |
| `map` → `odom` | SLAM or AMCL / dynamic TF | Correct accumulated drift using global localization. |
| `odom` → `base_link` | `odometry_node` / dynamic TF | Local dead reckoning; nominally 50 Hz while feedback is fresh. |
| `base_link` → `imu_link` | `robot_state_publisher` / static TF | Fixed IMU mounting pose relative to the chassis. |
| `base_link` → `laser_frame` | `robot_state_publisher` / static TF | Fixed LiDAR mounting pose relative to the chassis. |

Global localization updates at an algorithm-dependent rate. Static transforms use transient-local delivery so late subscribers can receive the fixed mounting information.

![TF tree and publisher ownership. Each child frame has one parent. The odometry node owns only odom → base_link; external localization and sensor-mount publishers own the other transforms.](figures/tf_tree.svg)

### Dynamic and Static Transform Broadcasters

ROS 2 provides API interfaces for broadcasting coordinate transforms:

1. **Dynamic Transform Broadcaster (`tf2_ros.TransformBroadcaster`):** used for time-varying relative poses (`odom -> base_link`). Broadcasts `geometry_msgs/msg/TransformStamped` messages continuously over the `/tf` topic at high frequency (50 Hz)
2. **Static Transform Broadcaster (`tf2_ros.StaticTransformBroadcaster`):** used for fixed physical connections (`base_link -> imu_link`). Broadcasts `geometry_msgs/msg/TransformStamped` messages over the `/tf_static` topic. `/tf_static` uses transient-local durability, allowing late-joining compatible subscribers to receive the retained transform while its publisher remains available


The example uses the chain `odom -> base_link -> imu_link`. It does not publish `map -> odom`; that transform belongs to the global localization system. If the robot already has an EKF publishing `odom -> base_link`, set `PUBLISH_TF = False` in the node and supply its odometry to the filter through a separate topic. Two nodes must not compete to publish the same transform.

`base_footprint` is an optional frame convention. For a planar robot, a fixed height offset may be sufficient between `base_footprint` and `base_link`. For a body that rolls and pitches, the ground projection requires a time-varying transform. Do not add `base_footprint` while also leaving an alternative parent connection to `base_link`.

## Thread Safety and Data Synchronization (`threading.Lock`)

Encoder feedback and IMU messages arrive independently of the odometry timer. A lock protects shared state while a callback updates it or the timer reads it.

- **Encoder callback:** updates one wheel's measured speed and receipt time. Four messages are needed to obtain a complete set of wheel measurements.
- **IMU callback:** updates the offset-corrected quaternion yaw and its receipt time.
- **Timer callback:** reads the measurements under the same lock, computes body velocity, and integrates the pose. It releases the lock before publishing.
- **Execution:** the supplied node uses `rclpy.spin()` and the default mutually exclusive callback group, so its callbacks execute sequentially. The lock makes access to shared state explicit. Adding a multi-threaded executor alone does not make callbacks in that same group concurrent.
- **Synchronization:** a lock does not make measurements simultaneous. The custom encoder message has no timestamp; this example uses the most recently received values. Accurate time-aligned fusion requires timestamped measurements and a separate synchronization policy.

### Feedback Timeout

The node checks that all four wheel measurements and the IMU orientation were received within `FEEDBACK_TIMEOUT = 0.20` seconds.

1. **Startup:** wait until every required sensor has supplied a valid measurement. Publish no odometry or dynamic TF before that point.
2. **Normal operation:** integrate the measured body velocity over the elapsed timer interval.
3. **Missing feedback:** hold the internal pose and stop publishing when any required measurement becomes stale. A held pose is not evidence that the physical robot has stopped.
4. **Recovery:** use the first fresh update as a new baseline. Resume integration on the following update without integrating the missing interval. Any physical motion during that gap remains unknown.
5. **Timing:** use ROS time for integration and message stamps, and `time.monotonic()` for receipt age. Skip non-positive or unusually large integration intervals. With simulation time enabled, the timer requires an advancing `/clock`.

This is a receipt-time timeout, not a measurement-time estimator. A delayed packet can arrive with an old measurement and still look newly received. Keep the sensor path responsive; the 0.20 s value is a teaching setting, not a measured latency guarantee. A downstream controller also needs its own stale-odometry check.

![Feedback timeout and recovery timeline. Illustrative 50 Hz sequence. The last IMU receipt ages past the 0.20 s timeout, publication pauses, and the first recovered update uses dt = 0. Unobserved motion remains unknown.](figures/feedback_timeline.svg)

## Implementation

![Odometry sensor and output data flow. Wheel feedback supplies translation, the IMU supplies continuous heading, and the timer publishes matching odometry and TF after the freshness checks.](figures/sensor_flow.svg)

### Target Robot and Source

- **Target:** the four-wheel omni robot from the preceding kinematics lesson, using the `omni_robot` package. Its complete odometry source did not already exist; the file below implements the model developed in this lesson.
- **Reusable interface:** the lab's `custom_messages/msg/EncoderFeedback`. The checked legacy definition is in `robot_2027/src/custom_messages`; the target geometry comes from the omni-robot lesson.
- **Selected pattern:** the feedback timeout, recovery baseline, and paired odometry/TF output are informed by `projects/dclab/swerve_robot_sim/swerve_robot/src/swerve_robot/swerve_robot/odometry.py`. That source uses two tracking wheels and orientation-derived yaw; its wheel geometry and calibration are not copied here.
- **Teaching source:** [odometry_node.py](source/odometry_node.py) is the complete file. It contains the sensor callbacks, forward calculation, midpoint integration, and ROS publication in one node.

### ROS 2 Interfaces

| Signal              | Topic               | Message                               | Purpose                                                  |
| ------------------- | ------------------- | ------------------------------------- | -------------------------------------------------------- |
| Encoder feedback    | `/encoder_feedback` | `custom_messages/msg/EncoderFeedback` | One measured wheel speed per message                     |
| IMU orientation     | `/imu/data_raw`     | `sensor_msgs/msg/Imu`                 | HFI-A9 orientation quaternion in `message.orientation`   |
| Odometry            | `/odom`             | `nav_msgs/msg/Odometry`               | Pose in `odom`, twist in `base_link`                     |
| Dynamic transform   | `/tf`               | `tf2_msgs/msg/TFMessage`              | `odom -> base_link`                                      |
| Static sensor mount | `/tf_static`        | `tf2_msgs/msg/TFMessage`              | Supplied separately by URDF or a static broadcaster      |

- **Input QoS:** `qos_profile_sensor_data` uses best-effort reliability and a short history. It can receive from both reliable and best-effort publishers.
- **Output QoS:** the odometry publisher uses reliable delivery with depth 10.
- **Network path:** encoder frames arrive through CAN and the driver publishes their ROS messages. DDS/RTPS carries the ROS topics when using a DDS-based middleware. CAN arbitration and ROS queueing are separate sources of delay; reliability does not guarantee that a measurement is recent. See the networking references below.

### Custom Message: `EncoderFeedback.msg`

The old `can_drive_c` version used for this omni robot publishes this definition:

```text
uint16 can_id
float32 speed
float32 position
```

| Field      | Meaning                                                                                                   |
| ---------- | --------------------------------------------------------------------------------------------------------- |
| `can_id`   | Feedback ID identifying the encoder or board                                                              |
| `speed`    | Speed read directly from the board feedback; convert to signed wheel rad/s before the forward calculation |
| `position` | Position in the driver's configured units; not used by this velocity integrator                           |

- Use this legacy definition on both the CAN-driver and odometry sides. The newer slot-aware interface is not the interface used by this lesson.
- Keep the complete lab `custom_messages` package; other nodes need its other interfaces. The small message file under `tests/` is only an isolated test fixture.
- Check the installed type and actual stream before assigning the wheel IDs:

```bash
ros2 interface show custom_messages/msg/EncoderFeedback
ros2 topic type /encoder_feedback
ros2 topic echo /encoder_feedback --once
```

### Legacy CAN Feedback Layout

The checked `can_drive_c` source handles an 8-byte encoder frame as follows:

| CAN payload    | Representation          | ROS field  |
| -------------- | ----------------------- | ---------- |
| Bytes 0–3      | Little-endian `float32` | `position` |
| Bytes 4–7      | Little-endian `float32` | `speed`    |
| Arbitration ID | Frame identifier        | `can_id`   |

- The driver passes the received speed through; it does not calculate speed from successive position samples in this path.
- The checked legacy Smart Driver path accepts IDs 100–199 with an 8-byte payload. The example IDs 101–104 must still match the actual board configuration and wheel order.
- The source is `projects/dclab/robot_2027/src/can_drive_c/src/can_drive_c_node.cpp`, particularly `process_smart_driver()` and `publish_encoder_feedback()`. Its message package is shared lab infrastructure; the teaching node remains for `omni_robot`.

### Standard Message Fields

1. **`sensor_msgs/msg/Imu`:** the input from HFI-A9 contains a header, orientation quaternion, angular velocity, acceleration, and covariance arrays. This node uses `header.frame_id`, `orientation`, and `orientation_covariance[0]`. A first orientation-covariance entry of `-1` marks orientation unavailable; an all-zero quaternion is also rejected.
2. **Heading:** normalize `message.orientation`, extract yaw, and accumulate wrapped differences from the first valid yaw. The node does not integrate the quaternion or apply a second sign inversion. The checked HFI-A9 source already converts its angle convention when building the quaternion.
3. **Timing:** the legacy wheel message is headerless. For a simple common policy, this node checks arrival times for both streams. The HFI-A9 header is available, but measurement-time synchronization is not implemented here. A delayed or repeated old measurement can therefore look newly received.
4. **`nav_msgs/msg/Odometry`:** `header.frame_id` is the pose frame (`odom`), while `child_frame_id` is the twist frame (`base_link`). Forward driving at $90^\circ$ changes odom y, but the forward body velocity still belongs in `twist.twist.linear.x`.
5. **Output orientation and yaw rate:** convert continuous yaw back into a unit quaternion for both `/odom` and TF. Quaternions encode orientation, not accumulated turns; a viewer converting them back to Euler yaw may still show values wrapped to $[-\pi,\pi]$. The output yaw rate is estimated from consecutive continuous headings; `Imu.angular_velocity` is not used in this lesson.
6. **Covariance:** the 36-entry arrays are row-major $6\times6$ matrices. Diagonal indices 0, 7, 14, 21, 28, and 35 correspond to x, y, z, roll, pitch, and yaw. The code uses illustrative planar variances and large values for unestimated axes; these are not calibrated or propagated uncertainty estimates.

### Preparation

1. **Source the workspace** used in the kinematics and teleoperation lessons. Confirm that the shared message package resolves:

   ```bash
   ros2 pkg prefix custom_messages
   ros2 interface show custom_messages/msg/EncoderFeedback
   ```

2. **Prepare `omni_robot`.** If it already exists, keep it and add the missing dependencies. For a new workspace, first add the lab's real `custom_messages` package or source a compatible underlay, then create the Python package:

   ```bash
   mkdir -p ~/omni_robot_ws/src
   cd ~/omni_robot_ws/src
   ros2 pkg create --build-type ament_python omni_robot \
     --dependencies rclpy geometry_msgs nav_msgs sensor_msgs tf2_ros custom_messages
   ```

   An existing `package.xml` needs these dependencies, each declared once:

   ```xml
   <depend>rclpy</depend>
   <depend>geometry_msgs</depend>
   <depend>nav_msgs</depend>
   <depend>sensor_msgs</depend>
   <depend>tf2_ros</depend>
   <depend>custom_messages</depend>
   ```

3. **Copy the node** from this lesson's `source/odometry_node.py` into `~/omni_robot_ws/src/omni_robot/omni_robot/`. Keep the existing `__init__.py` and other nodes.
4. **Register the executable** by adding this line to the existing `console_scripts` list in `setup.py`:

   ```python
   'odometry_node = omni_robot.odometry_node:main',
   ```

   The Python module belongs in the inner `omni_robot/` directory. The entry exposes `ros2 run omni_robot odometry_node`.

### Complete Odometry Node

The settings at the beginning are deliberately visible. Replace the example feedback IDs, scales, and wheel radius with the values for the omni robot. The code uses explicit assignments and ordinary control-flow blocks so each calculation can be followed directly.

```python
#!/usr/bin/env python3
"""
Odometry for the course's four-wheel omni robot.

New teaching implementation using the lesson's forward-kinematics matrix.
DCLab supplies the legacy can_drive_c EncoderFeedback interface. Feedback timeout and
odom/TF publication patterns are informed by the lab's swerve_robot_sim code.
"""

import math
import time
from threading import Lock

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from custom_messages.msg import EncoderFeedback
from geometry_msgs.msg import TransformStamped
from sensor_msgs.msg import Imu
from nav_msgs.msg import Odometry
from tf2_ros import TransformBroadcaster

# Example settings: verify the order, units and signs on the omni robot.
WHEEL_RADIUS = 0.0635
WHEEL_IDS = [101, 102, 103, 104]
WHEEL_SCALES = [1.0, 1.0, 1.0, 1.0]
FEEDBACK_TIMEOUT = 0.20
UPDATE_PERIOD = 0.02
ODOM_FRAME = 'odom'
BASE_FRAME = 'base_link'
PUBLISH_TF = True

class OdometryNode(Node):
    def __init__(self):
        super().__init__('odometry_node')
        self.state_lock = Lock()
        self.wheel_speeds = [0.0, 0.0, 0.0, 0.0]
        self.wheel_times = [None, None, None, None]
        self.imu_yaw = 0.0
        self.yaw_offset = None
        self.previous_imu_yaw = None
        self.imu_time = None
        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0
        self.previous_time = self.get_clock().now()
        self.feedback_was_fresh = False

        self.odom_publisher = self.create_publisher(Odometry, '/odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.encoder_subscription = self.create_subscription(EncoderFeedback, '/encoder_feedback', self.encoder_callback, qos_profile_sensor_data)
        self.imu_subscription = self.create_subscription(Imu, '/imu/data_raw', self.imu_callback, qos_profile_sensor_data)
        self.timer = self.create_timer(UPDATE_PERIOD, self.update_odometry)

    def encoder_callback(self, message):
        for index in range(4):
            if message.can_id != WHEEL_IDS[index]:
                continue

            speed = message.speed * WHEEL_SCALES[index]
            
            with self.state_lock:
                if not math.isfinite(speed):
                    self.wheel_times[index] = None
                    return
                self.wheel_speeds[index] = speed
                self.wheel_times[index] = time.monotonic()
            return

    def imu_callback(self, message):
        # HFI-A9 publishes orientation in sensor_msgs/Imu on /imu/data_raw.
        with self.state_lock:
            if message.header.frame_id != BASE_FRAME:
                self.imu_time = None
                return
                
            if message.orientation_covariance[0] == -1.0:
                self.imu_time = None
                return
                
            quaternion = message.orientation
            components = [quaternion.x, quaternion.y, quaternion.z, quaternion.w]
            
            for component in components:
                if not math.isfinite(component):
                    self.imu_time = None
                    return

            quaternion_norm = math.sqrt(
                quaternion.x * quaternion.x + quaternion.y * quaternion.y
                + quaternion.z * quaternion.z + quaternion.w * quaternion.w
            )
            
            if quaternion_norm < 0.000001:
                self.imu_time = None
                return

            quaternion_x = quaternion.x / quaternion_norm
            quaternion_y = quaternion.y / quaternion_norm
            quaternion_z = quaternion.z / quaternion_norm
            quaternion_w = quaternion.w / quaternion_norm
            
            sine_term = 2.0 * (quaternion_w * quaternion_z + quaternion_x * quaternion_y)
            cosine_term = 1.0 - 2.0 * (quaternion_y * quaternion_y + quaternion_z * quaternion_z)
            measured_yaw = math.atan2(sine_term, cosine_term)

            if self.yaw_offset is None:
                self.yaw_offset = measured_yaw
                self.imu_yaw = 0.0
            else:
                yaw_difference = measured_yaw - self.previous_imu_yaw
                yaw_change = math.atan2(math.sin(yaw_difference), math.cos(yaw_difference))
                self.imu_yaw = self.imu_yaw + yaw_change
                
            self.previous_imu_yaw = measured_yaw
            self.imu_time = time.monotonic()

    def feedback_is_fresh(self, now):
        for sample_time in self.wheel_times:
            if sample_time is None:
                return False
                
            if now - sample_time > FEEDBACK_TIMEOUT:
                return False

        if self.imu_time is None:
            return False
            
        if now - self.imu_time > FEEDBACK_TIMEOUT:
            return False
        return True

    def calculate_body_velocity(self):
        first_speed = self.wheel_speeds[0]
        second_speed = self.wheel_speeds[1]
        third_speed = self.wheel_speeds[2]
        fourth_speed = self.wheel_speeds[3]
        translation_factor = WHEEL_RADIUS / (2.0 * math.sqrt(2.0))

        forward_velocity = translation_factor * (first_speed + second_speed + third_speed + fourth_speed)
        lateral_velocity = translation_factor * (-first_speed + second_speed - third_speed + fourth_speed)
        return forward_velocity, lateral_velocity

    def integrate_pose(self, forward_velocity, lateral_velocity, current_yaw, dt):
        # Both headings are continuous (unwrapped) relative to startup.
        yaw_change = current_yaw - self.yaw
        midpoint_heading = self.yaw + 0.5 * yaw_change
        odom_velocity_x = (forward_velocity * math.cos(midpoint_heading) - lateral_velocity * math.sin(midpoint_heading))
        odom_velocity_y = (forward_velocity * math.sin(midpoint_heading) + lateral_velocity * math.cos(midpoint_heading))

        self.x = self.x + odom_velocity_x * dt
        self.y = self.y + odom_velocity_y * dt
        self.yaw = current_yaw
        yaw_rate = 0.0
        
        if dt > 0.0:
            yaw_rate = yaw_change / dt
        return yaw_rate

    def update_odometry(self):
        current_time = self.get_clock().now()
        elapsed_time = current_time - self.previous_time
        dt = elapsed_time.nanoseconds / 1000000000.0
        self.previous_time = current_time

        with self.state_lock:
            if not self.feedback_is_fresh(time.monotonic()):
                self.feedback_was_fresh = False
                return
                
            if dt <= 0.0 or dt > FEEDBACK_TIMEOUT:
                self.feedback_was_fresh = False
                return
                
            if not self.feedback_was_fresh:
                dt = 0.0
                self.yaw = self.imu_yaw

            body_velocity = self.calculate_body_velocity()
            forward_velocity = body_velocity[0]
            lateral_velocity = body_velocity[1]
            yaw_rate = self.integrate_pose(forward_velocity, lateral_velocity, self.imu_yaw, dt)
            self.feedback_was_fresh = True

        self.publish_odometry(
            current_time.to_msg(), forward_velocity, lateral_velocity, yaw_rate)

    def publish_odometry(self, stamp, forward_velocity, lateral_velocity, yaw_rate):
        message = Odometry()
        message.header.stamp = stamp
        message.header.frame_id = ODOM_FRAME
        message.child_frame_id = BASE_FRAME
        message.pose.pose.position.x = self.x
        message.pose.pose.position.y = self.y
        message.pose.pose.orientation.z = math.sin(self.yaw / 2.0)
        message.pose.pose.orientation.w = math.cos(self.yaw / 2.0)
        message.twist.twist.linear.x = forward_velocity
        message.twist.twist.linear.y = lateral_velocity
        message.twist.twist.angular.z = yaw_rate

        # Illustrative variances only; these are not calibrated or propagated.
        pose_variances = [0.05, 0.05, 1000000.0, 1000000.0, 1000000.0, 0.1]
        twist_variances = [0.02, 0.02, 1000000.0, 1000000.0, 1000000.0, 0.03]
        
        for index in range(6):
            diagonal_index = index * 7
            message.pose.covariance[diagonal_index] = pose_variances[index]
            message.twist.covariance[diagonal_index] = twist_variances[index]
            
        self.odom_publisher.publish(message)

        if PUBLISH_TF:
            transform = TransformStamped()
            transform.header = message.header
            transform.child_frame_id = BASE_FRAME
            transform.transform.translation.x = self.x
            transform.transform.translation.y = self.y
            transform.transform.rotation = message.pose.pose.orientation
            self.tf_broadcaster.sendTransform(transform)

def main(args=None):
    rclpy.init(args=args)
    node = OdometryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### Following the Code

1. **Initialize the state:** create four wheel-speed entries, four receipt times, the IMU heading, its initial offset, and the pose $(x,y,\psi)$. The initial pose is the estimator's local origin.
2. **Receive a wheel:** match `can_id` to a matrix column, multiply its speed by `WHEEL_SCALES[index]`, and save the value with its receipt time. Unknown IDs are ignored; a non-finite speed invalidates that wheel's freshness.
3. **Receive the IMU:** validate and normalize its quaternion, extract yaw, and accumulate the shortest change from the previous valid measurement. The first measurement defines zero. Store that continuous heading and the receipt time.
4. **Check the inputs:** every wheel and the IMU must be recent. The timer does not publish a newly stamped estimate from an incomplete or stale set.
5. **Calculate body velocity:** apply the first two rows of the forward matrix to obtain forward and lateral velocity. Heading comes from the IMU quaternion, so the node does not calculate a second wheel-based yaw estimate.
6. **Integrate:** subtract consecutive continuous headings, calculate their midpoint, and rotate body velocity into odom x/y increments. Set pose yaw to the current continuous heading; estimate output yaw rate from the heading change over the valid interval.
7. **Publish:** put the pose and body-frame twist into `Odometry`. Use the same timestamp and quaternion for the TF transform. Set `PUBLISH_TF = False` if another estimator owns `odom -> base_link`.

### Settings

| Setting                    | Example                | Meaning                                                       |
| -------------------------- | ---------------------- | ------------------------------------------------------------- |
| `WHEEL_RADIUS`             | `0.0635`               | Wheel radius in metres                                        |
| `WHEEL_IDS`                | `[101, 102, 103, 104]` | Feedback IDs in matrix order $u_1,u_2,u_3,u_4$                |
| `WHEEL_SCALES`             | `[1.0, 1.0, 1.0, 1.0]` | Conversion from reported speed to signed wheel rad/s          |
| `FEEDBACK_TIMEOUT`         | `0.20`                 | Maximum allowed arrival age in seconds                        |
| `UPDATE_PERIOD`            | `0.02`                 | Nominal 50 Hz timer period                                    |
| `ODOM_FRAME`, `BASE_FRAME` | `odom`, `base_link`    | Parent pose frame and child body frame                        |
| `PUBLISH_TF`               | `True`                 | Whether this node publishes the moving body transform         |

- Use four distinct feedback CAN IDs in the correct matrix order. This legacy message identifies one encoder per ID.
- A scale of `1.0` assumes the speed is already signed wheel rad/s. Convert RPM, encoder turns/s, or motor-shaft speed as explained above.
- These are source constants rather than a runtime parameter system. Edit them, rebuild the package, and restart the node after configuration changes.

### HFI-A9 Package and Serial Input

Use the lab's `hfi_a9` package from `projects/dclab/swerve_robot_sim/swerve_robot/src/hfi_a9`. Its [driver source](https://github.com/c-lydia/swerve_robot/blob/f5d05c8da94f78b5b7ca3426be9ccd9d59c65783/src/hfi_a9/hfi_a9/hfi_a9_node.py) supplies the IMU input used throughout this lesson.

1. **Make the package available.** Source the workspace that already contains `hfi_a9`, or copy that package into `~/omni_robot_ws/src/`. The rest of the swerve robot packages are not needed for this input.
2. **Check dependencies.** The driver imports `sensor_msgs` and PySerial (`import serial`). The checked package metadata omits these runtime dependencies. Add them to `hfi_a9/package.xml` if they are missing:

   ```xml
   <exec_depend>sensor_msgs</exec_depend>
   <exec_depend>python3-serial</exec_depend>
   ```

   When building the copied package:

   ```bash
   cd ~/omni_robot_ws
   rosdep install --from-paths src/hfi_a9 --ignore-src -r -y
   colcon build --symlink-install --packages-select hfi_a9
   source install/setup.bash
   ros2 pkg executables hfi_a9
   ```

3. **Check the serial device.** `setup_serial_port()` opens `/dev/imu` at 921600 baud. Confirm that the lab's device alias points to the connected IMU and that your account has read/write access. This checked source hardcodes the port and baud rate; it does not expose them as ROS parameters.
4. **Inspect the input after starting `hfi_a9_node`.** In another sourced terminal:

   ```bash
   ros2 topic type /imu/data_raw
   ros2 topic echo /imu/data_raw --once
   ros2 topic hz /imu/data_raw
   ```

   Expect `sensor_msgs/msg/Imu`, `header.frame_id: base_link`, and a nonzero orientation quaternion. Despite the topic's `data_raw` name, this driver fills `orientation`. Its 0.01 s polling timer is not proof of a 100 Hz sensor measurement rate; measure the actual stream.
5. **Check yaw direction and startup.** With the sensor initialized and chassis stationary, start odometry to capture the initial heading. A counterclockwise chassis turn should increase corrected yaw. The HFI-A9 source already adjusts its angle signs before building the quaternion, so the odometry callback must not add another sign inversion. Only yaw is retained for this planar robot; output roll and pitch are zero.

### Build and Run

1. **Build and source the package:**

   ```bash
   cd ~/omni_robot_ws
   colcon build --symlink-install --packages-up-to omni_robot
   source install/setup.bash
   ros2 pkg executables omni_robot
   ```

2. **Start the legacy CAN driver** after bringing up the existing `can0` interface with the robot's configured bitrate:

   ```bash
   ros2 run can_drive_c can_drive_c_node
   ```

   Start the HFI-A9 driver in a separate sourced terminal:

   ```bash
   ros2 run hfi_a9 hfi_a9_node
   ```

   The checked driver opens `/dev/imu` at 921600 baud. Use the configured device path from the lab setup. Verify wheel feedback and `/imu/data_raw` before starting odometry.
3. **Start odometry** with `/encoder_feedback` from the old CAN driver and `/imu/data_raw` from HFI-A9:

   ```bash
   ros2 run omni_robot odometry_node
   ```

   The first valid quaternion sets the yaw offset. Keep the robot stationary while the sensor initializes. The subscription reads `message.orientation` from the `Imu` message; it does not subscribe to the CAN driver's `/imu/quaternion` topic.

4. **Check the frame convention.** The HFI-A9 output is already labeled `base_link`, which this node expects. Confirm that its orientation describes the chassis axes. A physical `imu_link` may still appear in the robot URDF, but publishing a static transform does not automatically transform data that a driver has labeled `base_link`.

### Basic Run Checks

Run these in separate terminals:

```bash
ros2 topic echo /odom --once
ros2 topic hz /odom
ros2 run tf2_ros tf2_echo odom base_link
ros2 run tf2_tools view_frames
```

- **Frames:** `/odom` should use parent `odom` and child `base_link`; its pose should agree with TF for the same timestamp.
- **Rate:** output is nominally 50 Hz while all required measurements are fresh. Actual executor scheduling may vary.
- **RViz:** use `odom` as the Fixed Frame and add TF and Odometry displays. `map` is introduced by global localization, so it need not exist yet.
- **Restart:** the node initializes its pose to zero. Coordinate an estimator restart with consumers that retain old odometry; a reset begins a new local estimate.
- **Software checks:** after sourcing ROS, run `bash courses/odometry/tests/run_ros_smoke.sh` from the documentation repository root. It builds a temporary message fixture and node under `/tmp`, uses localhost domain 174 and remapped test topics, and starts no motor driver.

## Debugging

### No Odometry Output

- Check every configured `can_id`. A high total encoder message rate can hide one missing wheel.
- Check that `/imu/data_raw` has type `sensor_msgs/msg/Imu`, its frame is `base_link`, and its `orientation` contains a valid quaternion.
- Use `ros2 topic info TOPIC --verbose` to inspect QoS compatibility.
- If `use_sim_time` is enabled, confirm that `/clock` advances.
- Inspect feedback age before increasing the timeout. The node deliberately withholds output when feedback is incomplete.

### Wrong Distance or Direction

- Check wheel radius versus diameter, RPM versus rad/s, and motor-shaft versus wheel-shaft speed.
- Verify the sign and matrix order of all four wheels. Incorrect ordering can turn forward motion into apparent lateral motion or cancellation.
- Check gearbox ratio in the speed conversion rather than hiding it in the wheel radius.
- Wheel slip changes over time; one scale correction cannot remove it from every trajectory.

### Heading Drifts While Stationary

- Observe the raw quaternion-derived yaw, sensor alignment, and vibration. The initial offset sets the origin; it does not remove drift from the sensor's orientation estimate.
- This node uses the sensor's orientation relative to its startup heading, not global map localization. It does not include an EKF, magnetometer correction, or map matching.

### TF Errors or Pose Jumps

- Check for competing publishers of `odom -> base_link`, an estimator restart, or inconsistent ROS clocks.
- Confirm that the TF tree connects the sensor frame to the chassis through one parent chain.
- A transform cache stores history; it cannot recover missing measurements or synchronize unrelated clocks.

### Encoder Message Fields Differ

- Run `ros2 interface show custom_messages/msg/EncoderFeedback` in the terminal that launches the node.
- Rebuild and source the intended message package if an old overlay is selected.
- Match the three-field legacy definition shown above. Do not substitute the newer message package without updating both the driver and its consumers.

### Validation Record

- **Checked on 2026-12-10:** 14 calculation and feedback checks passed, including the analytic arc comparison, quaternion normalization, initial-yaw offset, wraparound in both directions, multiple turns and reversal, invalid-sample recovery, sensor freshness, and recovery baseline.
- **ROS integration:** the isolated test passed with ROS 2 Lyrical and Python 3.14.4, including matching odometry/TF messages, each sensor dropout, invalid IMU data, quaternion heading and startup offset, and clean shutdown.
- **Remaining verification:** physical omni-robot measurements and a Jazzy runtime have not been tested for this lesson. The source uses Jazzy-compatible interfaces.

## References

### **Mathematics and Robotics Literature**

1. **Lynch, K. M., & Park, F. C. (2017)**. _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/)_. Cambridge University Press.

   - _Chapter 3, Rigid-Body Motions; Sections 13.2 and 13.4_: rotation and homogeneous transformations, omnidirectional wheel kinematics, and odometry. The lesson uses planar twist order $[v_x,v_y,\omega_z]^T$; account for the book's angular-first ordering when comparing matrices.

2. **Driscoll, T. A., & Braun, R. J.**. _[Fundamentals of Numerical Computation](https://fncbook.com/)_. SIAM; authors' online edition.

   - _Sections 6.2 and 6.4, Euler's Method and Runge–Kutta Methods_: discrete integration, approximation error, and second-order time stepping. Background for comparing Euler with the midpoint heading update under the lesson's constant-twist-per-step assumption.

3. **Thrun, S., Burgard, W., & Fox, D. (2005)**. _[Probabilistic Robotics](https://mitpress.mit.edu/9780262303804/probabilistic-robotics/)_. MIT Press.

   - _Chapter 5, Robot Motion_: velocity and odometry motion models and their uncertainty. Further reading for understanding accumulated error; the teaching node is a deterministic integrator, not a probabilistic filter.

### **Networking and Real-Time Communication Literature**

1. **Davis, R. I., Burns, A., Bril, R. J., & Lukkien, J. J. (2007)**. _[Controller Area Network (CAN) Schedulability Analysis: Refuted, Revisited and Revised](https://doi.org/10.1007/s11241-007-9012-7)_. Real-Time Systems, 35, 239–272.

   - _CAN arbitration and response-time analysis_: how message priorities and bus load affect delivery timing. Relevant to encoder feedback age; the lesson's timeout is not a worst-case network timing proof.

2. **Object Management Group (2015)**. _[Data Distribution Service (DDS), Version 1.4](https://www.omg.org/spec/DDS/1.4/)_. OMG specification.

   - _Data-centric publish–subscribe model and QoS policies_: reliability, history, and durability underlying the topic behavior discussed in this lesson.

3. **Object Management Group (2022)**. _[DDS Interoperability Wire Protocol (DDSI-RTPS), Version 2.5](https://www.omg.org/spec/DDSI-RTPS/2.5/PDF)_. OMG specification.

   - _Discovery, reliable reader/writer behavior, and UDP/IP mapping_: communication below a DDS-based ROS middleware. Protocol delivery and sensor measurement freshness are distinct concerns.

### **ROS Coordinate Conventions and Interfaces**

1. **Foote, T., & Purvis, M. (2010)**. _[REP-103: Standard Units of Measure and Coordinate Conventions](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)_. ROS Enhancement Proposals.

   - _Units, Axis Orientation, and Rotation Representation_: SI units, body axes, right-hand yaw, and rotation conventions used throughout the lesson.

2. **Meeussen, W. (2010)**. _[REP-105: Coordinate Frames for Mobile Platforms](https://github.com/ros-infrastructure/rep/blob/master/rep-0105.rst)_. ROS Enhancement Proposals.

   - _Coordinate Frames and Frame Authorities_: the different roles of `map`, `odom`, and `base_link`, continuity, and ownership of their transforms.

3. **Open Source Robotics Foundation**. _[nav_msgs/msg/Odometry](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/Odometry.msg)_. ROS 2 common interfaces, Jazzy source.

   - _Pose and twist frame fields_: pose is expressed in `header.frame_id`; twist is expressed in `child_frame_id`.

4. **Open Source Robotics Foundation**. _[sensor_msgs/msg/Imu](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/Imu.msg)_. ROS 2 common interfaces, Jazzy source.

   - _Orientation, header, and covariance fields_: `orientation` contains x, y, z, w; a first orientation-covariance entry of `-1` marks unavailable orientation.

### **ROS Execution, Timing, and Transforms**

1. **Open Source Robotics Foundation**. _[Using Callback Groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst)_. ROS 2 Jazzy documentation.

   - _Mutually exclusive and reentrant groups_: when callbacks may run concurrently and why adding executor threads alone does not change group semantics.

2. **Foote, T.**. _[Clock and Time](https://design.ros2.org/articles/clock_and_time.html)_. ROS 2 Design.

   - _ROS Time and Steady Time_: simulation time, pauses and backward jumps, and the distinction between timestamps and elapsed-time measurements.

3. **Open Source Robotics Foundation**. _[Quality of Service Settings](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst)_. ROS 2 Jazzy documentation.

   - _Reliability, Durability, and Compatibility_: sensor subscription profiles and retained static-transform delivery.

4. **Open Source Robotics Foundation**. _[Writing a Static Broadcaster (Python)](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Tf2/Writing-A-Tf2-Static-Broadcaster-Py.html)_. ROS 2 Jazzy tutorial.

   - _Static transform publisher_: publishing the fixed relationship between chassis and sensor frames.

### **DCLab Repositories and Course Sources**

1. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Omni-robot odometry node](source/odometry_node.py)_. [DCLab course documentation repository](https://github.com/c-lydia/dclab_docs).

   - _Course source_: New course implementation for the four-wheel omni robot, using its lesson matrix and the shared encoder interface.

2. **Soubun Tang (DCLab; `soubun72`)**. _[Legacy Custom ROS 2 Messages](https://github.com/c-lydia/2027_robot/tree/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages)_. Shared DCLab interfaces in the `2027_robot` checkout.

   - _`msg/EncoderFeedback.msg`_: the old `can_id`, `speed`, and `position` definition. The package maintainer is Soubun Tang, identified by `soubungit@gmail.com` (`soubun` / `soubun72`). This is the interface used by the omni-robot lesson.

3. **DCLab**. _[Legacy C++ CAN Driver Integration](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)_. `can_drive_c` in the `2027_robot` repository.

   - _`publish_encoder_feedback()`_: reads little-endian position and speed from the legacy 8-byte payload and publishes `/encoder_feedback`. The source-file commit records Lydia Chheng adding this repository copy; it does not establish original driver authorship. The host project's robot geometry is not adopted by the omni-robot lesson.

4. **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**. _[Swerve Robot Source Repository](https://github.com/c-lydia/swerve_robot)_. Local `swerve_robot_sim` checkout.

   - _`src/swerve_robot/swerve_robot/odometry.py`_: reference for feedback timeout, recovery, and matching odometry/TF publication. Its tracking-wheel model is different from this lesson's four-wheel omni model.

5. **DCLab**. _[HFI-A9 ROS Driver Integration](https://github.com/c-lydia/swerve_robot/blob/f5d05c8da94f78b5b7ca3426be9ccd9d59c65783/src/hfi_a9/hfi_a9/hfi_a9_node.py)_. Lab `hfi_a9` source.

   - _`ImuPublisher` and `quaternion_from_euler()`_: publishes `sensor_msgs/msg/Imu` on `imu/data_raw`, fills `orientation`, and labels the output `base_link`. The source-file commit records Lydia Chheng adding this repository copy. The placeholder package fields do not establish the original driver author.
