"""Rebuild waypoint diagrams, handout, PowerPoint, and slide PDF."""
from pathlib import Path
import subprocess
import sys
from build_diagrams import main as build_diagrams

if __name__ == '__main__':
    build_diagrams()
    subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2] / 'build_exports.py'),
                    '--course', 'autonomous_navigation'], check=True)
