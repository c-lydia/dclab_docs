"""Rebuild this lesson with the shared DCLab template."""
from pathlib import Path
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent
COURSES = SOURCE.parents[1]

if __name__ == '__main__':
    subprocess.run([sys.executable, str(SOURCE / 'build_uart_diagram.py')], check=True)
    subprocess.run([sys.executable, str(SOURCE / 'build_protocol_diagrams.py')], check=True)
    subprocess.run([sys.executable, str(SOURCE / 'build_signal_graphs.py')], check=True)
    subprocess.run([sys.executable, str(COURSES / 'build_exports.py'),
                    '--course', 'communication-protocols', *sys.argv[1:]], check=True)
