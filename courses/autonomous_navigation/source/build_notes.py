"""Export the autonomous-navigation note with the shared course style."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from build_exports import handout

if __name__ == '__main__':
    note = ROOT / 'notes' / 'Autonomous Navigation and Waypoint Following.md'
    handout(note, note.with_suffix('.pdf'))
    print(note.with_suffix('.pdf'))
