#!/usr/bin/env python3
"""Check that this installation can run the simulator; starts no study run.

Usage: .venv/bin/python scripts/check_setup.py [GAME ...]   (default: seaquest)

Checks that the environment matches uv.lock, that both simulators' sprite assets are
installed, and that each named game resets, takes every action and projects an
observation on each simulator that supports it.
Reports whether the learners' pinned Codex is installed.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


def main(games):
    from jaxatari_harness.installation import (
        SIMULATORS, locked_simulators, require_locked_environment, simulator, sprite_directory)
    require_locked_environment()
    print('environment matches uv.lock;', locked_simulators())
    for package in SIMULATORS.values():
        print('sprite assets found in', sprite_directory(package))
    from jaxatari_harness.environments.runtime import Runtime
    for game in games:
        for name in SIMULATORS:
            try:
                simulator({'game': game, 'simulator': name})
            except ValueError as error:
                print(error)
                continue
            runtime = Runtime(game, max_decisions=100, simulator=name)
            runtime.reset(0)
            for action in range(18):
                runtime.step(action)
            print(f'{game} on {name}: reset, every action and observation projection ok')
    from jaxatari_harness.codex_install import VERSION, executable
    codex = executable()
    if codex.is_file():
        print(f'pinned Codex {VERSION} found at', codex)
    else:
        print(f'pinned Codex {VERSION} missing (needed for Codex and radix harnesss): run scripts/install_codex.sh')


if __name__ == '__main__':
    main(sys.argv[1:] or ['seaquest'])
