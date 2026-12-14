# Course exports

Run commands from the repository root. Install Pandoc, LibreOffice, Node.js, Graphviz, and the Python packages in [requirements-exports.txt](requirements-exports.txt). Run `npm ci` in `courses/` for MathJax.

```bash
python3 courses/build_exports.py
python3 courses/build_exports.py --course autonomous_navigation
```

The shared builder exports handout PDFs, editable PowerPoint decks, and slide PDFs. `--slides-only` leaves handouts unchanged; `--output /tmp/course-preview` writes a preview elsewhere.

To regenerate a lesson’s figures as well:

```bash
python3 courses/autonomous_navigation/source/build_slides.py
```

Other lessons use the same `courses/<folder>/source/build_slides.py` pattern. Slide content lives in [export_slides.py](export_slides.py) or a lesson’s `source/slides.py`. Reference slides come from the note’s References section.

Handouts use [course_notes.css](course_notes.css). Slides use the shared [DCLab template](../templates/slides/DCLab_Crash_Course_Editable.potx). Mathematics uses `$...$` and `$$...$$` in Markdown; the exporter renders it with MathJax.

The contents PDF is rebuilt separately with `python3 courses/build_course_flow.py`.

[Course materials](README.md)
