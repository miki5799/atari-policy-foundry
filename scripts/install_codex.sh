#!/bin/sh
# Install the learners' pinned Codex CLI into <installation root>/.local/codex with the official
# installer of that release (vendor/codex/install.sh, unchanged and not executable on its own).
# The installation is separate from any personal or desktop-app Codex: nothing is linked onto
# PATH and no shell profile changes.
set -eu
VERSION=0.160.0
INSTALLER_SHA256=150e3cf675682efeaac115aa3747add3f27887896d04ce6d0b56478d8b428bf6
REPO="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="${JAXATARI_INSTALLATION_ROOT:-$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir | sed 's#/\.git$##')}"
INSTALLER="$REPO/vendor/codex/install.sh"
if [ "$(shasum -a 256 "$INSTALLER" | cut -d' ' -f1)" != "$INSTALLER_SHA256" ]; then
    echo "vendor/codex/install.sh differs from the vendored rust-v$VERSION installer" >&2
    exit 1
fi
DEST="$ROOT/.local/codex"
SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT
# BIN_DIR on PATH makes the installer skip its profile edit; the scratch HOME catches any other.
env HOME="$SCRATCH" PATH="$DEST/bin:$PATH" CODEX_HOME="$DEST" CODEX_INSTALL_DIR="$DEST/bin" \
    CODEX_NON_INTERACTIVE=1 sh "$INSTALLER" --release "$VERSION"
echo "Installed: $DEST/packages/standalone/releases/$VERSION-<platform>/bin/codex"
