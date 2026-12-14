"""Regenerate odometry figures, full handout, editable PPTX, and slide PDF."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
if __name__ == '__main__':
    subprocess.run([sys.executable, str(ROOT / 'build_figures.py')], check=True)
    subprocess.run([sys.executable, str(ROOT.parents[1] / 'build_exports.py'),
                    '--course', 'odometry'], check=True)
