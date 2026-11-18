# Vendored Codex installer

`install.sh` is the official Codex CLI installer from
[openai/codex](https://github.com/openai/codex) at tag `rust-v0.160.0`
(`scripts/install/install.sh`), unchanged (SHA-256
`150e3cf675682efeaac115aa3747add3f27887896d04ce6d0b56478d8b428bf6`). It is
Apache-2.0 licensed: see [LICENSE](LICENSE) and [NOTICE](NOTICE). It is kept
without the executable bit so that it runs only through the wrapper.

[`scripts/install_codex.sh`](../../scripts/install_codex.sh) checks the
installer's SHA-256 and runs it with `--release 0.160.0` into the installation
root's `.local/codex/`. The installer downloads the release package for the
platform, checks it against the release's published SHA-256 and unpacks it to
`.local/codex/packages/standalone/releases/0.160.0-<platform>/`. Nothing is
linked onto `PATH` and no shell profile changes, so a personal or desktop-app
Codex is unaffected and never used by learners. The harness additionally checks
the unpacked `codex` and `codex-code-mode-host` against pinned SHA-256 values
before every run.

Upgrading means vendoring the installer of the new release, changing the
version and installer SHA-256 in the wrapper and the pinned executable hashes in
the harness, and re-running the wrapper, as a recorded change.
