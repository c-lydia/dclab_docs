# Research and References

Research notes and supporting references for robotics and localization.

## Folder layout

| Directory | Contents |
|---|---|
| [localization/notes](localization/notes/) | Lab research notes and their matching PDF exports |
| [localization/papers](localization/papers/) | Published papers and preprints used by the localization notes |
| [references/robotics](references/robotics/) | General robotics and autonomy books |
| [references/embedded-systems](references/embedded-systems/) | General embedded-software books |

## Localization

| Topic | Materials |
|---|---|
| FAST-LIO2 | [Notes](localization/notes/Fast%20LIO%202.md) · [PDF](localization/notes/Fast%20LIO%202.pdf) · [Paper](localization/papers/fast-lio2.pdf) |
| Livox MID-360 localization | [Notes](localization/notes/Localization%20with%20Livox%20MID-360%203D%20LiDAR.md) · [PDF](localization/notes/Localization%20with%20Livox%20MID-360%203D%20LiDAR.pdf) |
| Monte Carlo localization | [Paper](localization/papers/monte-carlo-localization.pdf) |

The [localization index](localization/README.md) also lists the LOAM-Livox and
LIO-SAM papers, with authors and version identifiers.

## General references

These sources support the [course sequence](../courses/README.md) and research
notes. Each lesson's References section gives the relevant chapters, API sections,
and implementation details; its PDF and slides carry the same citations.

### Robotics, control, and numerical methods

- **Daniele Gammelli, Joseph Lorenzetti, Katie Luo, Gioele Zardini, and Marco Pavone**.
  _[Principles of Robot Autonomy](references/robotics/principles-of-robot-autonomy.pdf)_.
  Local pre-publication edition dated October 23, 2026.
- **Kevin M. Lynch and Frank C. Park (2017)**.
  _[Modern Robotics: Mechanics, Planning, and Control](https://modernrobotics.northwestern.edu/nu-gm-book-resource/)_.
  Rigid-body transformations, mobile-robot kinematics, odometry, and motion control.
- **Karl Johan Åström and Richard M. Murray (2008)**.
  _[Feedback Systems: An Introduction for Scientists and Engineers](https://www.cds.caltech.edu/~murray/books/AM05/pdf/am08-complete_22Feb09.pdf)_.
  Feedback, dynamic models, and controller design.
- **Tobin A. Driscoll and Richard J. Braun**.
  _[Fundamentals of Numerical Computation](https://fncbook.com/)_.
  Euler and Runge–Kutta methods; background for the odometry lesson's midpoint integration.
- **Sebastian Thrun, Wolfram Burgard, and Dieter Fox (2005)**.
  _[Probabilistic Robotics](https://mitpress.mit.edu/9780262303804/probabilistic-robotics/)_.
  Robot motion models, uncertainty, and localization.

### Electronics and embedded systems

- **Elecia White (2011)**.
  _[Making Embedded Systems: Design Patterns for Great Software](references/embedded-systems/making-embedded-systems-2011.pdf)_.
  Embedded software structure, timing, and hardware interaction.
- **Thomas C. Hayes and Paul Horowitz (1989)**.
  _[The Art of Electronics: Student Manual](https://physics.bu.edu/adlab_and_elab/wp-content/uploads/2023/03/Thomas-C.-Hayes-Paul-Horowitz-The-Art-of-Electronics-Student-Manual-Cambridge-University-Press-1989.pdf)_.
  Circuit fundamentals and laboratory measurement techniques.
- **Espressif Systems**.
  _[Arduino Core for the ESP32](https://docs.espressif.com/projects/arduino-esp32/en/latest/index.html)_.
  GPIO, PWM, and serial-interface APIs. Use the version and API family specified
  by each lesson; the communication lesson distinguishes the classic TWAI driver
  from the newer driver.
- **NXP**.
  _[I2C-bus Specification and User Manual, UM10204](https://www.nxp.com/docs/en/user-guide/UM10204.pdf)_.
  Bus signaling, addressing, and electrical timing.
- **Texas Instruments**.
  _[Introduction to the Controller Area Network (CAN), SLOA101B](https://www.ti.com/lit/an/sloa101b/sloa101b.pdf)_.
  CAN frames, arbitration, differential signaling, and termination.

### ROS 2 and communication middleware

- **Tully Foote and Mike Purvis (2010)**.
  _[REP-103: Standard Units of Measure and Coordinate Conventions](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)_.
  SI units, body axes, and rotation conventions.
- **Wim Meeussen (2010)**.
  _[REP-105: Coordinate Frames for Mobile Platforms](https://github.com/ros-infrastructure/rep/blob/master/rep-0105.rst)_.
  The roles and ownership of `map`, `odom`, and `base_link`.
- **Open Source Robotics Foundation**.
  ROS 2 Jazzy documentation on
  [callback groups](https://github.com/ros2/ros2_documentation/blob/jazzy/source/How-To-Guides/Using-callback-groups.rst),
  [QoS](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst),
  and [static transforms](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Tf2/Writing-A-Tf2-Static-Broadcaster-Py.html).
- **Object Management Group**.
  _[DDS 1.4](https://www.omg.org/spec/DDS/1.4/)_ and
  _[DDSI-RTPS 2.5](https://www.omg.org/spec/DDSI-RTPS/2.5/PDF)_.
  Publish–subscribe communication, QoS, discovery, and wire-protocol behavior.

### DCLab repositories and attribution

- **Lydia Chheng (DCLab; `>_ terminal_gremlin`, `c-lydia`)**.
  [Course materials and teaching implementations](../courses/README.md) and
  [swerve robot repository](https://github.com/c-lydia/swerve_robot).
  The omni-robot lessons distinguish their new teaching code from reused lab interfaces.
- **Soubun Tang (DCLab; `soubun`, `soubun72`)**.
  [Legacy custom ROS 2 messages](https://github.com/c-lydia/2027_robot/tree/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/custom_messages)
  and [DCLab Arduino / STM32 Library, version 2.1.1](https://github.com/DCLab-ITC/DCLab-Arduino/blob/9095559a21b1e5cee1897c21b330f30bf47b3019/README.md).
  Shared interfaces used by the embedded and robot lessons.
- **Chanketta Kun (DCLab; `superevilgremlin`, `kitkat`)**.
  [Legacy UDP gamepad receiver](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/dc_controller_legacy/dc_controller_legacy/gamepad_default.py).
  The [teleoperation references](../courses/teleoperation/Teleoperation.md#dclab-repositories-and-course-sources)
  also identify the related local Gamepad v3.3 distribution.
- **DCLab**.
  [Legacy CAN driver integration](https://github.com/c-lydia/2027_robot/blob/2fde01fe9efd8b04f4e22ddf80fefc45a59d74f9/src/can_drive_c/src/can_drive_c_node.cpp)
  and [HFI-A9 driver integration](https://github.com/c-lydia/swerve_robot/blob/f5d05c8da94f78b5b7ca3426be9ccd9d59c65783/src/hfi_a9/hfi_a9/hfi_a9_node.py).
  These links identify lab integration copies; repository ownership or a commit
  adding a copy does not establish original driver authorship.

## Adding research notes

### Selected portfolio studies

- [FAST-LIO2 — Understanding LiDAR–Inertial Odometry](portfolio/FAST-LIO2%20Study.md)
- [Localization with Livox MID-360 — A Study of the Options](portfolio/Livox%20MID-360%20Localization%20Study.md)

These focused editions appear in the portfolio with the **Research & Study Notes** tag. They explain the reading and its limitations without robot-specific implementation code. Edit these editions to update their portfolio articles; the original localization notes remain outside the feed.

Research Markdown must explicitly set `publish: true` in frontmatter to enter the feed. Setting `draft: true`, setting `publish: false`, or removing the opt-in excludes it on the next run. Reference folders (`reference/` and `references/`), PDFs, and README/index files are always excluded. Unfinished studies should stay without the opt-in.

Commit and push changes to `main`; the **Publish portfolio articles** workflow refreshes the feed automatically. No portfolio deployment is needed. Check changes locally with:

```sh
python3 -m unittest discover -s .github/scripts -p 'test_*.py'
python3 .github/scripts/export_portfolio_articles.py /tmp/portfolio-articles.json
```

### Working notes

Record the source, research question, assumptions, method, and findings.
Distinguish published results from observations made during lab experiments.

Keep Markdown notes and their PDF exports together in the topic's `notes/`
directory, and source papers in `papers/`. Use descriptive paper filenames and
retain version identifiers when available. General books belong under
`references/<topic>/`. Update the topic index and this guide when adding material.

Use the [research note template](../templates/notes/Research.md) for new
entries.

[Back to the repository guide](../README.md)
