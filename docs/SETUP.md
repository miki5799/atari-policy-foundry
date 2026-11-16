# Setup

The simulator, JAXAtari, is an ordinary Python dependency. `pyproject.toml`
declares it with an exact upstream commit, and `uv.lock` pins it together with
every other package. One command creates the environment.

## Install

Requirements: Git, [uv](https://docs.astral.sh/uv/) and Python 3.12.

```sh
git clone https://github.com/miki5799/atari-policy-foundry.git
cd atari-policy-foundry
uv sync --locked
```

`uv sync` creates `.venv/` in the checkout. Runs use the environment of the
primary checkout (the one that owns `.local/jaxatari/`); worktrees resolve to it.
The launcher's default interpreter is `.venv/bin/python` there; `--python`
selects another one explicitly. uv uses any available Python 3.12; the exact
interpreter build is not pinned.

## Sprite assets

JAXAtari renders and, for some games, defines level geometry from sprite files
that it does not ship. Install them once per machine:

```sh
.venv/bin/install-sprites
```

The installer asks whether you own the original Atari ROMs. Confirming
downloads sprites extracted from the original games; declining downloads
replacement sprites. This is the operator's decision and is never answered by
the framework.

The assets live in JAXAtari's user data directory, outside every checkout:
`~/Library/Application Support/jaxatari` on macOS and `~/.local/share/jaxatari`
on Linux. All checkouts and environments on the machine share them. Runs
neither hash nor record them. A sprite pack changes only when it is reinstalled,
so installing an update is a deliberate act. It can change observations: the
Donkey Kong and King Kong sensors read level geometry from sprite files.

## Check

```sh
.venv/bin/python tools/check_setup.py seaquest mspacman
```

The check confirms that the environment matches `uv.lock`, that the sprite
assets are installed, and that each named game resets, steps and projects an
observation. It reserves nothing and starts no learner.

## What runs record

- The **source commit** of the runtime snapshot. Snapshots contain
  `pyproject.toml` and `uv.lock`, so the commit fixes all dependencies.
- The **lock hash** (`lock_sha256`) in `private/runtime-before.json`, together
  with source-file hashes and the Python version.
- The **simulator commit** as the contract field `upstream_commit`. Its single
  source is the JAXAtari pin in `uv.lock`; it is a run condition, so runs on
  different simulator versions are never paired.

Every reservation and run start checks that the running environment matches the
lock exactly, including the installed JAXAtari commit, and refuses otherwise.

## Evaluation environment

A frozen policy is evaluated only on the simulator it learned with: the parent's
contract field `upstream_commit` must equal the JAXAtari commit pinned in the
current `uv.lock`, and the evaluator environment must match that lock. Other
dependency changes do not block an evaluation. This also covers runs recorded
before the locked setup, since their contracts carry the same field. The
evaluator interpreter is the one that performed the check.

## Changing dependencies

Edit `pyproject.toml`, run `uv lock` and commit both files. A different JAXAtari
commit changes the simulator itself and is a change of experimental condition,
to be stated with the runs that use it; policies frozen on the old commit are
evaluable only in an environment synced from a lock that pins it.

## Local macOS and other hosts

The install steps and the check are the same on any host with uv. Runs need
more: the policy worker requires macOS Seatbelt (`sandbox-exec`) and has no
unsandboxed fallback, and learners need their executable and authentication.
JAX runs on CPU (`JAX_PLATFORMS=cpu`).

## Troubleshooting

| Message | Cause and fix |
|---|---|
| `Python environment differs from uv.lock` | The environment is out of date or was changed by hand. Run `uv sync --locked`. Extra packages also fail the check. |
| `SPRITES NOT INSTALLED` | Run `.venv/bin/install-sprites` once. |
| `locked simulator commit differs from the parent run` | The parent learned on another JAXAtari commit. Evaluate it in an environment synced from a lock that pins that commit. |
