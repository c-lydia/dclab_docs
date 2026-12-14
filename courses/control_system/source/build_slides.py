"""Rebuild the control-system graphs, editable PPTX, and slide PDF.

Install courses/requirements-exports.txt, Node.js/MathJax, Pandoc and LibreOffice:
    cd courses && npm ci
Then run from the repository root:
    python3 courses/control_system/source/build_slides.py

Uses the same template and renderer as the other courses. Graphs and diagrams are included in the Markdown handout and its PDF export.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

if __name__ == '__main__':
    subprocess.run([sys.executable, str(ROOT / 'build_graphs.py')], check=True)
    subprocess.run([sys.executable, str(ROOT.parents[1] / 'build_exports.py'),
                    '--course', 'control_system'], check=True)
