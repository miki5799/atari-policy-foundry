"""The learners' pinned Codex CLI.

`scripts/install_codex.sh` installs the official release with its own vendored installer into
the installation root's `.local/codex/`. Learners use only this installation, never the desktop
app's Codex or a personal one on PATH; those update independently.
"""
VERSION = '0.160.0'
RELEASE = f'.local/codex/packages/standalone/releases/{VERSION}-aarch64-apple-darwin/bin/codex'


def executable():
    from .storage import install_root
    return install_root() / RELEASE
