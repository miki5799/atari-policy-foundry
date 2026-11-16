#!/usr/bin/env python3
"""Check that this installation can run the simulator; starts no study run.

Usage: .venv/bin/python tools/check_setup.py [GAME ...]   (default: seaquest)

Checks that the environment matches uv.lock, that JAXAtari's sprite assets are
installed, and that each named game resets, steps and projects an observation.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


def main(games):
    from jaxatari_harness.installation import locked_simulator_commit, require_locked_environment
    require_locked_environment()
    print('environment matches uv.lock; jaxatari', locked_simulator_commit())
    import jaxatari
    jaxatari.check_ownership()  # Raises with installation instructions when sprites are missing.
    print('sprite assets found in', jaxatari.DATA_DIR)
    from jaxatari_harness.environments.runtime import Runtime
    for game in games:
        runtime = Runtime(game, max_decisions=8)
        runtime.reset(0)
        for _ in range(4):
            runtime.step(0)
        print(f'{game}: reset, four steps and observation projection ok')


if __name__ == '__main__':
    main(sys.argv[1:] or ['seaquest'])
