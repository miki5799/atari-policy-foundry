#!/usr/bin/env python3
"""Create the run registry and run index of a new installation.

Does nothing when both exist. Refuses when only one exists or `.runs/` holds
anything: that is an installation that lost its state, and it must be restored,
never recreated as empty. Run it alone, before starting runs: it takes no lock.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.storage import atomic_json, install_root

# A convention, not enforced: above the authors' installation, which counts up from
# 100000000. Every new installation starts here.
FIRST_SEED = 1_000_000_000


def main():
    root = install_root(Path(__file__).resolve().parents[1])
    registry, index = root / '.local/jaxatari/run-registry.json', root / '.runs/index.json'
    if registry.exists() and index.exists():
        print('run registry found at', registry)
        return
    if registry.exists() or (index.parent.exists() and any(index.parent.iterdir())):
        raise SystemExit(f'Incomplete run state in {root}: restore {registry} and {index} from a backup.')
    registry.parent.mkdir(parents=True, exist_ok=True)
    index.parent.mkdir(exist_ok=True)
    atomic_json(index, {'schema': 'foundry-run-index-v1', 'records': []})
    atomic_json(registry, {'next_seed': FIRST_SEED, 'runs': {}})
    print('run registry created at', registry)


if __name__ == '__main__':
    main()
