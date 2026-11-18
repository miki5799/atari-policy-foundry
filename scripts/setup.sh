#!/bin/sh
# One-time machine setup: locked environment, sprite assets, the learners' pinned Codex, check.
# Usage: scripts/setup.sh [GAME ...]   (games for the final check; default: seaquest)
set -eu
cd "$(dirname "$0")/.."
uv sync --locked
.venv/bin/install-sprites
scripts/install_codex.sh
.venv/bin/python scripts/check_setup.py "$@"
