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
JAX runs on CPU (`JAX_PLATFORMS=cpu`). Evaluation episodes can also run on a
GitHub-hosted macOS runner (next section); learners run only locally.

## Remote evaluation (GitHub Actions)

```
tools/evaluate.py start CONFIG --run RUN --remote macos-15
tools/evaluate.py reserve ...            # then:
tools/evaluate.py execute DIR --remote macos-15
```

Requirements: `gh` authenticated with the `repo` and `workflow` scopes, the
reserved source commit pushed to GitHub, and `.github/workflows/evaluate.yml` on
the default branch.

**Local:** reservation, seeds from the local registry, consumption, status,
result and run record. A remote execute holds no local run slot.
**Remote:** the recipe, frozen policy source, seeds and a sprite digest, sent as
one gzip+base64 `workflow_dispatch` input. GitHub limits all inputs together to
65,535 characters; current policies of about 28 KB fit.

The runner checks out the reserved commit, runs `uv sync --locked` and installs
the sprites under the operator's ROM-ownership declaration (repository variable
`JAXATARI_CONFIRM_OWNERSHIP`, set to 1 by the operator on 16 November 2026). It
refuses to play unless its sprite digest equals the reserving installation's.
It then plays the seeds with the unchanged `SubprocessFinalEvaluator` and
Seatbelt policy worker and uploads `out/` as artifact `evaluation`.

Recorded: `private/remote.json` (runner, ref, run URL; written right after
dispatch) and `result['host']` (image, platform, machine, CPUs, Python build,
lock and sprite digests, run URL). The runner interpreter is uv-managed CPython
3.12.10; the local one is Homebrew 3.12.14.

Recovery limit: if the local process is interrupted, the evaluation stays
`evaluating`. The run URL in `private/remote.json` locates the remote job.
There is no automatic resume or retry; consumed seeds are never replayed.

Qualification (16 November 2026): a development evaluation of policy
`frostbite-foundation-20261115-01`, seed 0, 4,000 frames (horizon_return), gave
identical episodes locally (`remote-probe-20261116-local`) and on `macos-15`
(`remote-probe-20261116-remote`, image macos15 20261104.0514.1, arm64, 3 CPUs):
return 5080, 1000 decisions, 4029 native frames, outcome `frame_horizon`. Remote
end to end took 78 s (setup about 50 s including about 29 s sprite download;
episode 13.9 s versus 15.3 s locally). Limits: one episode on one game; peak
memory not measured; macOS minutes on private repositories are billed at a
multiple of Linux minutes.

Only macOS is qualified. Linux needs a non-Seatbelt policy isolation and is a
follow-up.

## Troubleshooting

| Message | Cause and fix |
|---|---|
| `Python environment differs from uv.lock` | The environment is out of date or was changed by hand. Run `uv sync --locked`. Extra packages also fail the check. |
| `SPRITES NOT INSTALLED` | Run `.venv/bin/install-sprites` once. |
| `locked simulator commit differs from the parent run` | The parent learned on another JAXAtari commit. Evaluate it in an environment synced from a lock that pins that commit. |
