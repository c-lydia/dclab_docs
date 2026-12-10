# Control-system fundamentals

Motor dynamics, encoder feedback, PI control, and micro-ROS integration.

| Material | Files |
| --- | --- |
| Handout | [Markdown](notes/Control%20System%20Fundamental%20and%20The%20Problem%20with%20Open-Loop.md) · [PDF](notes/Control%20System%20Fundamental%20and%20The%20Problem%20with%20Open-Loop.pdf) |
| Slides | [PowerPoint](slides/Control%20System%20Fundamental%20and%20The%20Problem%20with%20Open-Loop.pptx) · [PDF](slides/Control%20System%20Fundamental%20and%20The%20Problem%20with%20Open-Loop%20-%20Slides.pdf) |
| Figures | [Graphs and diagrams](figures/) in PNG, SVG, and PDF formats |

## Folder layout

- `notes/` — Markdown handout and its PDF export.
- `slides/` — PowerPoint deck and slide PDF.
- `figures/` — artwork shared by the handout and slides.
- `source/` — slide content, graph generators, and build scripts.

## Rebuild

Install the dependencies described in the [course guide](../README.md), then
run from the repository root:

```bash
python3 courses/control_system/source/build_slides.py
```

This regenerates the figures, PowerPoint, slide PDF, and handout PDF in their
respective folders. To reuse the existing graphs:

```bash
python3 courses/build_exports.py --course control_system
```

[All courses](../README.md)
