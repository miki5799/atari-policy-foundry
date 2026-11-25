#!/bin/sh
# One-time machine setup after `uv sync --locked`, which stays an explicit step: sprite assets,
# the learners' pinned Codex, run registry, check.
# Usage: scripts/setup.sh [GAME ...]   (games for the final check; default: seaquest)
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python -m jaxtari.install_sprites
.venv/bin/python -m jaxatari.install_sprites
scripts/install_codex.sh
.venv/bin/python scripts/init_runs.py
.venv/bin/python scripts/check_setup.py "$@"
