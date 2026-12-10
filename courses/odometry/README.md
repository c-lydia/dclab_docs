# Odometry, IMU, and TF tree

[Lesson notes](Odometry%2C%20IMU%2C%20and%20TF%20Tree.md) develop the four-wheel
omni robot's odometry from coordinate transformations through a complete ROS node.

- [Full handout PDF](Odometry%2C%20IMU%2C%20and%20TF%20Tree.pdf)
- [Slide PDF](slides/Odometry%2C%20IMU%2C%20and%20TF%20Tree%20-%20Slides.pdf)
- [Editable PowerPoint](slides/Odometry%2C%20IMU%2C%20and%20TF%20Tree.pptx)
- [Figures](figures/): coordinate frames, midpoint integration, continuous yaw,
  sensor data flow, TF ownership, and feedback timeout/recovery (SVG, PNG, PDF).
- [odometry_node.py](source/odometry_node.py): one self-contained teaching node
  with explicit statements, wheel feedback, continuous HFI-A9 quaternion yaw relative to startup, midpoint
  integration, a basic feedback timeout, and matching odometry/TF publication.
- [Tests](tests/): numerical checks and an isolated ROS integration test.
- [EncoderFeedback.msg](tests/EncoderFeedback.msg): test fixture showing the shared
  legacy three-field message (`can_id`, `speed`, `position`); use the matching
  old `can_drive_c` message package in the robot workspace.

The target package is `omni_robot`. This is a new implementation for that robot;
The legacy `robot_2027` checkout supplies the shared message-schema reference. Selected feedback and output
patterns come from the lab's `swerve_robot_sim` source. The notes identify the
assumptions, derivations, source references, and installation steps.

From the documentation repository root, after sourcing ROS:

```bash
bash courses/odometry/tests/run_ros_smoke.sh
```

The check builds temporary packages under `/tmp`, uses localhost domain 174 and
remapped test topics, and starts no motor or CAN driver. The node reads `sensor_msgs/msg/Imu` from HFI-A9 on `/imu/data_raw` and
uses its `orientation` quaternion. The first valid yaw sets the zero-heading offset.
Verify the example wheel IDs, signs, speed units, and radius on the omni robot.

Validation on 2026-12-10: all 14 calculation/feedback checks and the isolated
ROS integration check passed on Lyrical with Python 3.14.4. Physical robot
measurements and a Jazzy runtime remain unverified.

Rebuild the figures and all three exports from the repository root:

```bash
python3 courses/odometry/source/build_slides.py
```

Use the dependencies in `courses/requirements-exports.txt`, Pandoc, LibreOffice,
and the shared MathJax installation (`npm ci` in `courses/`). The slide sequence
is in [source/slides.py](source/slides.py), and reference slides are generated from
the handout. The plots are illustrative calculations, not measured robot data.

[All courses](../README.md)
