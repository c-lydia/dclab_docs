"""Build teleop figures, complete handout PDF, PPTX, and slide PDF."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

if __name__ == '__main__':
    for script in ('build_diagrams.py', 'build_slide_figures.py'):
        subprocess.run([sys.executable, str(ROOT / script)], check=True)
    subprocess.run([sys.executable, str(ROOT.parents[1] / 'build_exports.py'),
                    '--course', 'teleoperation'], check=True)
