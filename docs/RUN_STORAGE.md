# Runtime sources and shared run storage

Normal new starts use the committed local `main`, regardless of the developer's
current branch or uncommitted edits. Commit a fix or a new game on main, then
start normally. No manual package build, installation, route or profile approval
is involved. An installation executes its own reservations locally, the authors' on
the designated research machine; learning is qualified on macOS only. Evaluation
episodes may also run on a qualified GitHub-hosted macOS or Linux runner;
reservation authority stays local (see
[SETUP.md](SETUP.md#remote-evaluation-github-actions)).

## Sources

`tools/run.py` resolves `refs/heads/main` once (or an explicit Git revision with
`--commit REF`). It exports executable sources and shared capsule resources
directly from Git objects into `.local/jaxatari/runtimes/<commit>/`, checking
each exported file against its committed Git blob at creation and writing a v2
manifest with file hashes. The snapshot is marked read-only as a practical
convention and shared by subsequent runs of the same commit; ordinary starts
check only that the snapshot and its manifest match the commit. A running or
reserved run keeps its source path and commit after `main` changes. Dirty files
never enter the snapshot.

Snapshot contents: `src/jaxatari_harness/`, `configs/games/`,
`configs/learners/`, `configs/scaffolds/templates/`, `tools/run.py`,
`tools/evaluate.py`, `tools/siwc.py`, `pyproject.toml` and `uv.lock`.
Research records, old implementations, study directories, results and development
checkouts are not exported. The Python environment, sprite assets and learner
executables remain installation dependencies; see [SETUP.md](SETUP.md) for what
runs record about them.

For an intentionally separate revision (such as a committed branch or tag):

```sh
python3 tools/run.py --commit COMMIT inspect configs/runs/seaquest-free.json
```

Both `main` and `--commit` use the same cache under `.local/jaxatari/runtimes/`
and enter the same resolver and lifecycle. Old v1 packages/launchers are not
silently adapted to the new contract.

## Installation context

In a Git checkout, the Git common directory identifies the primary installation.
The dispatcher passes its absolute root into a snapshot using the internal
`JAXATARI_INSTALLATION_ROOT` environment variable. This resolves one shared
registry, run store and local dependency root. It is stripped from learner
environments. It is not a research field and does not select a family route.

Development uses the checkout's `.venv`. The launcher selects an environment
from the snapshot's `uv.lock` unless `--python` specifies a matching
interpreter. [Installation details](SETUP.md#install). Learner workspaces and private
homes are created inside each run, separate from framework installation.
Authentication paths are operational launcher options, never capsule inputs.

## Registry and directory

- `.local/jaxatari/run-registry.json`: existing authoritative reservations and
  exclusive seed cursor (namespace >=100000000).
- `.runs/index.json`: common reader/monitoring index, including historical records.
- `.runs/<game>/<run-id>/`: new learning or evaluation owner.
- `.runs/_control/relocations.json`: historical path relocations/tombstones.

Allocation uses the existing `flock`-protected transaction. A missing registry or
index is an error; the launcher never initializes one as empty; only a new installation's
[setup](SETUP.md#run-registry) does. IDs remain
occupied after failure. Search reserves its private A2/V3 starts; final evaluations
reserve independently. Fixed development pools are declared by the recipe.
Fresh learning claims seeds in blocks and records actual issuance in
`private/learning-starts.json`; unused claims remain occupied. See
[the start protocol](framework/README.md#starts-and-frame-accounting).

A normal `start` reserves and executes immediately. `reserve` plus `execute`
is available for deliberate scheduling; it is the same path, not a second run
contract. Re-execution is rejected before modifying an already started owner.
Previously reserved historical executions are not adopted or automatically run.
Existing processes and old installed sources are left untouched.

## Lifecycle and closure

Resolve -> validate -> reserve -> compose -> learn -> freeze -> close. A run
ends there: it writes its metadata and `terminal-report.json`, and removes
copied private Codex/OpenCode authentication after owned writers close.
Evaluation is a separate step (`tools/evaluate.py`).

When a run started with `tools/run.py start|execute|resume` ends completed, two
detached background processes follow it; neither changes the run's state or
result, and their logs are in `.runs/_control/background/`:

- **Evaluation** (`tools/evaluate.py start`): by default
  `configs/evaluations/fresh.json` on a GitHub `ubuntu-24.04` runner;
  `--evaluation CONFIG|none` and `--evaluation-runner RUNNER|local` change that.
- **Maintenance** (`tools/maintain_runs.py <run-dir> --retries 3`): compresses
  the run, then uploads it.

The study queue sets `JAXATARI_AFTER_RUN=off`, starts maintenance itself and
enqueues the evaluation according to the study plan.
`tools/maintain_runs.py --pending [--parallel N] [--compress-only]` catches up
on runs left behind. The `maintenance` field in `terminal-report.json`, also
published to the run catalog, records the stage (`pending`, `compressed`,
`done`, or `not_eligible` with a reason) and every failed step with its error;
a failed step is retried and never changes a run's result or status. Runs that
did not complete keep their raw files for inspection.

Compression gzips JSON/JSONL files and the SQLite histories
(`public-history.sqlite`, `budget-ledger.sqlite`), verifying each before the
original is removed. Configuration, result/status, manifests, frozen policy
sources and learner homes stay uncompressed.

Upload is enabled by `.local/jaxatari/hf-archive.json` (a private Hugging Face
dataset, with a storage ceiling). It sends the gzip files of all runs a call
handles together, in as few commits as the `hf` CLI needs (the Hub caps commits
per repository and hour), except the radix transcript, saves the pinned locator next to each file as
`<file>.gz.manifest.json` and removes the local gzip. `tools/sqlite_runs.py`
queries an uploaded SQLite history by downloading it on demand; other files come
back with `hf download <repo_id> <remote.path> --revision <remote.revision>
--repo-type dataset` and `gunzip`. Without that file, archives stay local.

Uploads go only to a private dataset: they are raw records, which can hold
paths, user names and credentials that reached a learner. The public
[run-histories dataset](https://huggingface.co/datasets/miki5799/jaxatari-run-histories)
is a scrubbed copy made with `tools/export_dataset.py`; runs archived before its
publication point there, newer runs at the private dataset in the configuration.

Optional `.local/jaxatari/operations.json` sets `max_parallel_runs` (learning runs)
and `max_parallel_evaluations` (local evaluations), each default one. Learning and
evaluation hold separate slots, so local evaluations never keep a learner waiting. Storage/cache capacities
are generated centrally from the effective frame budget; they are not recipe
options. Resource-induced experiment failures remain visible for investigation.

## Shared artifacts and retention

| Material | Shared destination | Local or development-specific material |
|---|---|---|
| Scaffold, broker, adapters, prompts, schemas, configuration | Matching implementation branch | Installed environments and exported capsules |
| Frozen policies and final episode results | `results/runs/`, identities and source checksums | Development histories, private events and model transcripts |
| Frozen learner models, memory, learning reports and stop records | `results/learning-notes/`, exact bytes and freeze/source identities | In-progress notes and unbounded conversation/event streams |
| Reports, manuscripts and explanatory figures | `research/`, `docs/`, indexed archives | Build caches and duplicate exports |
| Seed consumption and coordination | Dated read-only registry snapshots; the former consumed-panel ledger remains in Git history | Authoritative `.local/jaxatari/run-registry.json`, locks and process state |
| Evaluation diagnostics | Topic branch, report and essential trace summaries | Replay dumps, cloned-state blobs and large traces |
| Selected explanatory media | Small original clips and images under `results/`, with hashes and source report | Unselected recordings and large render/replay stores |
| Paper-score analyses | Authored scripts, reference metadata, selected tables | Downloaded papers and inspection caches; earlier collections remain in history |

The shared `.runs/` tree is ignored by Git and holds original evidence. Keep
retention ZIPs together with `.retention/manifest.json`. Installed environments,
ROMs, sockets, local credentials and caches stay on the designated machine.
Record external source changes with exact bases, patches and manifests.

## Historical reading

Older autonomous learner snapshots probe the installation root's
`PROJECT_STATE.md` during sandbox preflight. To run one against a checkout
where that document has been retired, create a local compatibility link in the
primary checkout with `ln -s README.md PROJECT_STATE.md`. This supplies an
existing repository file for the same denied-read check. Evaluations of frozen
policies do not use learner preflight.

`storage.resolve_path`, generated overview files and existing dashboards keep
reading old records, relocations and compressed archives. SQLite readers use a
bounded temporary cache and download uploaded histories; uploaded JSON/JSONL
is fetched by hand (see above). Historical methods/results keep their original meaning. Dated
study launch scripts are historical evidence, not supported new start commands.
Family/game routing files in an existing installation are no longer consulted by
the new entry. They are retained on disk for existing processes and historical
inspection; no new starts are dispatched through them.
