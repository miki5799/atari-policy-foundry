#!/usr/bin/env python3
"""Check that this installation can run the simulator; starts no study run.

Usage: .venv/bin/python scripts/check_setup.py [GAME ...]   (default: seaquest)

Checks that the environment matches uv.lock, that both simulators' sprite assets are
installed, and that each named game resets, steps and projects an observation.
Reports whether the learners' pinned Codex is installed.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


def main(games):
    from jaxatari_harness.installation import locked_simulators, require_locked_environment, sprite_directory
    require_locked_environment()
    simulators = locked_simulators()
    print('environment matches uv.lock;', simulators)
    for package in simulators:
        print('sprite assets found in', sprite_directory(package))
    from jaxatari_harness.environments.runtime import Runtime
    for game in games:
        runtime = Runtime(game, max_decisions=8)
        runtime.reset(0)
        for _ in range(4):
            runtime.step(0)
        print(f'{game}: reset, four steps and observation projection ok')
    from jaxatari_harness.codex_install import VERSION, executable
    codex = executable()
    if codex.is_file():
        print(f'pinned Codex {VERSION} found at', codex)
    else:
        print(f'pinned Codex {VERSION} missing (needed for Codex and radix harnesss): run scripts/install_codex.sh')


if __name__ == '__main__':
    main(sys.argv[1:] or ['seaquest'])
