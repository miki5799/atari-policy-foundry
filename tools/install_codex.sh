#!/bin/sh
# Install the pinned Codex CLI for learners into <installation root>/.local/codex with the
# official installer of that release (tools/codex/install.sh, unchanged). The installation is
# separate from any personal Codex: nothing is linked onto PATH and no shell profile changes.
set -eu
VERSION=0.160.0
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${JAXATARI_INSTALLATION_ROOT:-$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir | sed 's#/\.git$##')}"
DEST="$ROOT/.local/codex"
SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT
# BIN_DIR on PATH makes the installer skip its profile edit; the scratch HOME catches any other.
env HOME="$SCRATCH" PATH="$DEST/bin:$PATH" CODEX_HOME="$DEST" CODEX_INSTALL_DIR="$DEST/bin" \
    CODEX_NON_INTERACTIVE=1 sh "$HERE/codex/install.sh" --release "$VERSION"
echo "Installed: $DEST/packages/standalone/releases/$VERSION-<platform>/bin/codex"
