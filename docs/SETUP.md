# Setup

The simulators are ordinary Python dependencies. `pyproject.toml` declares each
with an exact upstream commit, and `uv.lock` pins them together with every other
package. One command creates the environment.

After `uv sync --locked`, `scripts/setup.sh [GAME ...]` runs the remaining steps
below in order (sprite assets, the learners' Codex, run registry, check); the sections explain
each step.

## Install

Requirements: Git, [uv](https://docs.astral.sh/uv/) and Python 3.12.

```sh
git clone https://github.com/miki5799/atari-policy-foundry.git
cd atari-policy-foundry
uv sync --locked
```

`uv sync` creates `.venv/` in the checkout for development and scripts. Runs and
evaluations start from a snapshot of a commit and, unless `--python` selects an
interpreter, use the environment of that commit's `uv.lock`:
`.local/jaxatari/environments/<lock hash>/` in the primary checkout (the one that
owns `.local/jaxatari/`), which the launcher creates with `uv sync --locked` on
first use, with the interpreter `.venv` uses. Moving a pin on main
therefore never changes the environment of a running or reserved run. The exact
interpreter build is not pinned.

## Sprite assets

The simulators render and, for some games, define level geometry from sprite files
that they do not ship. Install both packs once per machine:

```sh
.venv/bin/python -m jaxtari.install_sprites
.venv/bin/python -m jaxatari.install_sprites
```

The installer asks whether you own the original Atari ROMs. Confirming
downloads sprites extracted from the original games; declining downloads
replacement sprites. This is the operator's decision and is never answered by
the framework.

The assets live in each simulator's user data directory, outside every checkout:
`~/Library/Application Support/{jaxtari,jaxatari}` on macOS and
`~/.local/share/{jaxtari,jaxatari}` on Linux. All checkouts and environments on the machine share them. Runs
neither hash nor record them. A sprite pack changes only when it is reinstalled,
so installing an update is a deliberate act. It can change observations: the
Donkey Kong and King Kong sensors read level geometry from sprite files.

JAXtari v1.0.0 needs sprite pack version 2; older jaxtari pins used version 1.
Files present in both packs are byte-identical; version 2 adds files. A remote
runner installs the pack of the evaluated commit, so with version 2 installed locally,
jaxtari-v1 remote evaluations on commits before `610236ac` stop with `runner sprite assets differ`;
evaluate those locally. To update, move the old `jaxtari` directory aside first: the
installer adds to an existing directory and leaves files behind that a fresh runner lacks.

## Learner Codex

Codex learners use one pinned Codex CLI, installed into the installation root's
`.local/codex/`:

```sh
scripts/install_codex.sh
```

It runs the official installer of the pinned release (`vendor/codex/install.sh`,
vendored unchanged and not executable on its own) with that release's version.
The installer downloads the package for the platform, checks it against the
release's published SHA-256 and unpacks it to
`.local/codex/packages/standalone/releases/<version>-<platform>/`. Nothing is
linked onto `PATH` and no shell profile changes, so a personal Codex or the
desktop app's Codex is unaffected and never used: those update independently.
`tools/run.py` defaults Codex learners to this installation, and runs check its
version before starting. Upgrading
means vendoring the new release's installer, changing the version and pinned
hashes, and re-running the script.

Sign in with the pinned binary (credentials live in `CODEX_HOME`, default
`~/.codex`):

```sh
.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/codex login
```

Native Codex learners use this login directly, and `tools/study_queue.py`
queries the same binary's `account/rateLimits/read` for Plus usage-window
gating (for gated Radix queues, sign both Codex and
[SIWC](framework/07-radix-learner.md#access-on-the-host-machine) into the same
account).

## Run registry

```sh
.venv/bin/python scripts/init_runs.py
```

Creates the registry and run index of a new installation, which conducts its own
runs. It leaves existing state unchanged and refuses when run state is incomplete:
lost state is restored, never recreated. Run it once, alone, before starting runs;
it is not safe against concurrent setup or starts.

IDs and seeds are exclusive only within an installation. New installations all
start at seed 1000000000, by convention above the authors' range, so independent
installations can use the same run IDs and seeds. To pool runs across
installations, coordinate seed ranges and run identity and check the seeds
actually used.

## Check

```sh
.venv/bin/python scripts/check_setup.py seaquest mspacman
```

The check confirms that the environment matches `uv.lock`, that the sprite
assets are installed, and that each named game resets, steps and projects an
observation, and reports whether the learners' pinned Codex is installed. It
reserves nothing and starts no learner.

## What runs record

- The **source commit** of the runtime snapshot. Snapshots contain
  `pyproject.toml` and `uv.lock`, so the commit fixes all dependencies.
- The **lock hash** (`lock_sha256`) in `private/runtime-before.json`, together
  with `source_commit` and the Python version.
- The **simulator** as the contract field `simulator`. Its upstream commit is in
  the lock of the source commit.

Every reservation and run start checks that the running environment matches the
lock exactly, including the installed simulator commits, and refuses otherwise.

## Evaluation environment

Two simulators are installed in one environment, and a run names the one it uses:

| Simulator | Package | Version | Used for |
|---|---|---|---|
| `jaxtari-v1` | `jaxtari` | JAXtari v1.0.0 | every new learner; all runs of Kangaroo, Pong, Montezuma's Revenge and the games added with it (Asteroids, Bank Heist, Breakout, Enduro, Gravitar, Phoenix, Skiing, Venture) |
| `jaxatari` | `jaxatari` | JAXtari commit `c805a3db` | other runs that learned on it |

Before the release, `jaxtari-v1` was pinned to commits on the way to v1.0.0. They
differ from it only in game fixes that v1.0.0 contains, so we refer to all of them as
v1.0.0. A few runs predate a fix to their game and stay on the old game: King Kong
`apf-ab-kingkong-*-20261127`, Gravitar `apf6t-gravitar-*-20261203` and
`apf6t-gravitar-{l0,l1}-20261204`, Phoenix `apf6t-phoenix-*-20261204`, and Asteroids
`apf6t-asteroids-*-20261204` and `apf6t-asteroids-*-20261205`.

`uv.lock` pins the upstream commit behind each name. An evaluation uses the
simulator its policy learned with; `"simulator"` in the evaluation config plays
it on the other one, and the result's `starts.simulator` records what was
played. `task.simulator` selects a learner's. Runs on different simulators are
different conditions.

## Changing dependencies

`pyproject.toml` lists the direct dependencies, readable at a glance; `uv.lock`
pins them and everything they pull in. Add or remove one with uv, which edits
both files and keeps every existing pin:

```sh
uv add --no-sync "package==version"
uv sync --locked
```

Then commit both files. Never run `uv lock --upgrade` or `uv add --upgrade`:
existing pins change only by an explicit, stated decision. After an edit,
check that only the intended package changed in `uv.lock`.

Moving a simulator's pin keeps its name. Give a simulator a new name when a game
that has runs changes in a way that makes them incomparable.

Changing the lock never invalidates finished runs: evaluation needs only their
simulator's name. It does affect a run or evaluation that is reserved but not
yet executed with this installation's `.venv`: execution checks that the lock
hash and the environment are the same as at reservation, so execute those
before syncing, or reserve again.

## Local macOS and other hosts

The install steps and the check are the same on any host with uv. Runs need
more: the policy worker needs an operating-system sandbox and learners need
their executable and authentication. JAX runs on CPU (`JAX_PLATFORMS=cpu`).
Evaluation episodes can also run on a GitHub-hosted macOS or Linux runner (next
section); learners run only locally.

### Policy isolation

Submitted policy source runs in a worker process that is sealed after trusted
startup and before any submitted source is read.

- **macOS:** Seatbelt (`sandbox-exec`).
- **x86-64 Linux:** Landlock plus a seccomp filter. Landlock grants read-only
  access to the Python runtime without its site-packages, the worker file, system
  libraries under `/usr/lib`, `/lib` and `/lib64`, and `/dev/null`, `/dev/urandom`
  and `/dev/random`; it grants no writes and no program execution. The seccomp
  filter admits x86-64 system calls only and denies `socket` and `io_uring_setup`.
- **Other hosts** are refused. There is no unsandboxed fallback, except on Colab
  (below): its kernel has no Landlock, and evaluation there plays the frozen policy
  unconfined (`APF_UNSANDBOXED_POLICY=1`, set only by the Colab bootstrap). The
  sandbox guards learning; a frozen policy under evaluation is not confined there,
  and `result['host']['policy_sandbox']` records `none`.

The worker also checks its own peak resident memory against 512 MiB: `ru_maxrss`
on macOS, `VmHWM` on Linux, where `ru_maxrss` would include the peak of the process
that started the worker.

Limits: the two mechanisms are not equivalent. On Linux the existence of files
can still be probed with `stat`, and fork and signals within the worker's own
session are allowed (exec is not).

`scripts/check_isolation.py` runs a probe policy through the policy worker. The
control (reading the standard library) must succeed and every escape must fail:
reading the repository, reading the parent's environment, writing a file,
importing an installed package, executing a program, connecting over TCP,
sending over UDP and connecting to the Docker socket. The evaluate workflow runs
it on every remote job before the episodes. It passes locally under Seatbelt and
on `ubuntu-24.04` (kernel 7.0 azure, Landlock ABI 8), and it reports escapes
when run unsandboxed. It tests these eight escapes only, not the sandbox in
general.

## Remote evaluation (GitHub Actions)

```
tools/evaluate.py start CONFIG --run RUN --remote ubuntu-24.04   # Linux, x86-64
tools/evaluate.py start CONFIG --run RUN --remote macos-15        # macOS, arm64
tools/evaluate.py reserve ...            # then:
tools/evaluate.py execute DIR --remote ubuntu-24.04 [--detach] [--rerun]
tools/evaluate.py enqueue DIR ...
tools/evaluate.py pull [--remote RUNNER] [--local-window 02:00-08:00] [--batch]
tools/evaluate.py queue [DIR ...] --remote ubuntu-24.04 --max-parallel 5 --local-window 02:00-08:00
```

Linux standard runners for private repositories have 2 CPUs and are billed far
below macOS minutes.

Requirements: `gh` authenticated with the `repo` and `workflow` scopes, the
reserved source commit pushed to GitHub, and `.github/workflows/evaluate.yml` on
the default branch.

**Local:** reservation, seeds from the local registry (`starts: {"fresh": N}`,
`{"development": N}`, or a pre-allocated study panel `{"panel": [seed, ...]}`),
optional evaluation-only game modifications (`"mods": ["..."]`), attempt
history (`private/attempts.json` and `attempts/attempt-XX/`), status, result and
run record. A remote execute holds no local run slot.
**Remote:** the recipe, frozen policy source, seeds and a sprite digest, sent as
one gzip+base64 `workflow_dispatch` input. GitHub limits all inputs together to
65,535 characters; current policies of about 28 KB fit.

The runner checks out the reserved commit, runs `uv sync --locked` and installs
the sprites under the operator's ROM-ownership declaration (repository variable
`JAXATARI_CONFIRM_OWNERSHIP`, set to 1 by the operator on 16 November 2026). It
refuses to play unless its sprite digest equals the reserving installation's.
It runs `scripts/check_isolation.py`, then plays the seeds with the unchanged
`SubprocessFinalEvaluator` and the sandboxed policy worker and uploads `out/` as artifact `evaluation`.

Recorded: `private/remote.json` (runner, ref, `database_id`, `run_url`; written
right after dispatch), `private/attempts.json` (explicit attempt provenance) and
`result['host']` (image, platform, machine, CPUs, Python build, lock and sprite
digests, `peak_episode_rss_mib`, `database_id`, `run_url`). `peak_episode_rss_mib`
is the maximum resident memory of the episode subprocesses. The macOS runner
interpreter is uv-managed CPython 3.12.10 and the local one is Homebrew 3.12.14;
the Linux runner uses its system Python 3.12.3, chosen by uv.

**Panel and attempt semantics:** reserving an evaluation allocates its immutable
panel once. Executing Locally or remotely records an explicit numbered attempt in
`private/attempts.json` without advancing `next_seed`. If a local process is
interrupted after a remote job was dispatched (`--detach` or disconnect), the
next `execute DIR --remote RUNNER` reattaches to `private/remote.json` and
imports the finished artifact without re-dispatching. If an attempt fails
technically or leaves an incomplete panel, running `execute DIR` archives the
failed attempt under `attempts/attempt-XX/` and retries on the same panel. Once
a panel completes, accidental re-execution is rejected; `--rerun` records a
reproducibility attempt under `attempts/` without overwriting the declared
reported result.

**Executing revision:** `execute DIR` runs with the reserving snapshot by default.
`tools/evaluate.py --commit REF execute DIR [--remote RUNNER]` executes the same
reservation with another committed revision, for example one that can use a remote runner.
That is allowed when the frozen policy, parent recipe, evaluation config and seeds
are unchanged (the executing revision plays with its own locked interpreter) and
knows the evaluation's simulator. Scoring
equivalence between revisions is not checked; the revision that played is recorded,
and a change to scoring or episode play is a changed condition to compare or
report. The reservation is not edited; each attempt in `private/attempts.json` carries
`executed_with` (source commit, snapshot path, manifest digest, interpreter;
`unknown` for a remote job dispatched before this was recorded). The interpreter
is the local controller's; for a remote run the runner's interpreter is in the
result's `host`. A remote runner plays the executing revision's commit.

**Dynamic local + remote scheduling:** `tools/evaluate.py enqueue` adds reserved
evaluations to a lock-protected persistent queue (`.runs/_control/evaluation-queue.json`
or `--status-file`). Both `tools/evaluate.py queue` and on-demand workers
(`tools/evaluate.py pull`) claim remaining evaluations dynamically from that list
under `flock`, preventing duplicate execution across local, GitHub Actions
(`ubuntu-24.04` / `macos-15`) and Google Colab (`colab`) workers. When
`--local-window HH:MM-HH:MM` (e.g. `02:00-08:00`) is set alongside `--remote`,
idle local capacity runs evaluations in a `caffeinate`-protected child process
in parallel with remote jobs and stops claiming new local work at window end.

A remote panel adds about a minute of setup; macOS minutes on private repositories
are billed at a multiple of Linux minutes.

## Remote evaluation (Google Colab)

```sh
tools/evaluate.py start CONFIG --run RUN --remote colab [--detach]
tools/evaluate.py execute DIR --remote colab
```

`ColabEvaluator` (`src/jaxatari_harness/remote.py`) uses the `colab` CLI with
`--auth=oauth2` and its own session file `~/.local/state/colab-cli/apf.sessions.json`;
authenticate once by hand with `colab --auth=oauth2 whoami`. Per evaluation it creates
a named CPU session (`apf-<hash>-<time>`), writes `private/remote.json` (provider,
session, commit), uploads `git archive` of the executing commit and the same job
bundle as GitHub Actions, and runs `colab_bootstrap.py` there: `uv sync --locked`,
sprite installation, then `jaxatari_harness.remote` in the background with
`JAXATARI_INSTALL_ROOT` set (the archive has no `.git`). The controller polls every
2 minutes, downloads `out/`, imports it like a GitHub artifact and stops the session.
Evaluations enforce a 2-hour wall-clock timeout (`final_timeout_seconds = 7200`, with a 15-minute
outer guard for Colab setup and packaging); on a timeout, available per-seed checkpoints are
preserved and downloaded alongside `result['timeout']` and `episodes/timeout-note.md` (recording
which seeds timed out and at what state), and the queue marks `completed_with_limitations` finished
without retrying.
An interrupted controller reattaches to a live session from `private/remote.json`.
It uses no GitHub Actions minutes; Colab's free CPU runtime is limited by Colab's own
quotas and idle timeouts. The account ran at most 3 sessions at once (7 December 2026);
a refused session is retried every 2 minutes for up to 3 hours. Each CLI call is bounded, so a
connection lost while the Mac sleeps counts as a missed poll.

Colab is the default evaluation route of `tools/study_queue.py` (a plan's `evaluation.runner` can
name a GitHub runner instead). The study queue only reserves and enqueues (`reserve … --enqueue`);
one long-running queue shares the account's sessions among all studies:

```sh
tools/evaluate.py queue --remote colab --max-parallel 3 --open
```

It runs one Colab session per evaluation, at most `--max-parallel` at once; a second queue process
on the same queue file exits at once. A failed evaluation returns to the queue until it has had 3
attempts. While Colab is unreachable (no CLI or network for three polls in a row, or two evaluations
failing in setup within an hour) the queue evaluates locally for 30 minutes at a time: games with the shortest recent
evaluations first, one at a time, adding one more after 10 minutes below critical memory pressure
(`kern.memorystatus_vm_pressure_level`) up to `--max-local` (4), and lowering the limit at critical
pressure. Local evaluations also share the run slots with learners. Colab evaluations run from
committed `main` when its `uv.lock` matches the reserving commit, so fixes to remote handling
reach older reservations.

**Held games.** Evaluations of games in `HELD_GAMES` (`configuration.py`; currently Venture) are
refused by `tools/evaluate.py reserve|start|execute` and skipped by the queue (state `held`). An
explicit request passes `--allow-held` with an evaluation config written for the game
(`"game": "venture"`); older configs, which lack that key, are not accepted for new reservations.
Executing a reservation that already exists needs only `--allow-held`. The check runs in the
working tree, so it also covers evaluations pinned to older commits.

A 20-seed panel takes about 3.5 min end to end (session, upload and setup about
1.5 min); its episodes run about twice as long as on a GitHub `ubuntu-24.04` runner.

## Troubleshooting

| Message | Cause and fix |
|---|---|
| `Python environment differs from uv.lock` | The environment is out of date or was changed by hand. Run `uv sync --locked`. Extra packages also fail the check. |
| `SPRITES NOT INSTALLED` | Run the command the message names once. |
| `unsupported simulator for GAME` | The game does not run on the named simulator; see [Evaluation environment](#evaluation-environment). |
| `runner sprite assets differ from the reserving installation` (remote job log) | The sprite pack the runner downloaded is not the local one. No episode was played, but the evaluation's seeds are consumed; reserve a new evaluation after resolving the difference. |
| `policy isolation check failed` (remote job log) | The runner's sandbox let a probe escape. Do not evaluate on that runner; see `scripts/check_isolation.py` output. |
| `refusing to allow an OAuth App to create or update workflow` | `gh` lacks the `workflow` scope: `gh auth refresh -h github.com -s workflow`. |
| Remote checkout fails for the reserved commit | Push the commit (normally `main`) to GitHub before `--remote`. |
