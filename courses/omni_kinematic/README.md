# Omnidirectional kinematics and ROS 2

Chassis-to-wheel velocity transformations, acceleration limits, command timeout,
and the ROS 2 / SocketCAN command path from the existing lesson.

| Material | Files |
| --- | --- |
| Handout | [Markdown](notes/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.md) · [PDF](notes/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.pdf) |
| Slides | [PowerPoint](slides/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation.pptx) · [PDF](slides/Omnidirectional%20Kinematics%2C%20Matrix%20Transformation%2C%20and%20ROS%202%20Implementation%20-%20Slides.pdf) |
| Figures | [PNG, SVG, and PDF artwork](figures/) · [Generator](source/build_figures.py) |
| Slide source | [Teaching sequence](source/slides.py) |

The Markdown and handout PDF are in `notes/`. Slides use the shared
DCLab template, with linked reference slides generated from the handout.

Install the dependencies in the [course guide](../README.md), then run from the
repository root:

```bash
python3 courses/omni_kinematic/source/build_slides.py
```

This rebuilds the four figures and all exports. The 28-slide deck illustrates
body-frame axes, signed wheel targets, acceleration limiting with command timeout,
and ROS 2/CAN command and feedback paths. Numerical plots are calculated examples;
wheel IDs are not assigned to undocumented mounting positions.

To reuse the existing artwork, run
`python3 courses/build_exports.py --course omni_kinematic`.

[All courses](../README.md)
