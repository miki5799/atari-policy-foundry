"""Compatibility import for the maintained jaxatari_harness source.

Existing installed pins retain their original bytes. New development imports the
regular source directly; this historical path is only a transition adapter.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'src'))
from jaxatari_harness import native_archival as _implementation

def __getattr__(name):
    return getattr(_implementation, name)

sys.modules[__name__] = _implementation
