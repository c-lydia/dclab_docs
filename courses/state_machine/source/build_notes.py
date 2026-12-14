"""Build state-machine figures and handout using the shared course template."""
from pathlib import Path
import sys
from build_diagrams import main as build_diagrams

COURSES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(COURSES))
from build_exports import handout

if __name__ == '__main__':
    build_diagrams()
    notes = COURSES / 'state_machine' / 'notes' / 'State Machines, Lifecycle, and System Execution.md'
    handout(notes, notes.with_suffix('.pdf'))
    print(notes.with_suffix('.pdf'))
