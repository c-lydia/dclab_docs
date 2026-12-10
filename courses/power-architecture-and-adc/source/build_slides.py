"""Rebuild the power lesson using the shared course exporter."""
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
sys.argv = [str(root / 'build_exports.py'), '--course', 'power-architecture-and-adc', *sys.argv[1:]]
runpy.run_path(str(root / 'build_exports.py'), run_name='__main__')
