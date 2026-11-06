"""The tools/run.py command is the single supported research entry point."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parents[2] / 'tools/run.py'), run_name='__main__')
