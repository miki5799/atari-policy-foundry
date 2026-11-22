# Research-record maintenance

The supported new-start entry is `run.py`; `evaluate.py` handles separate frozen
policy evaluations. Both select committed local main by default, automatically
reusing a small immutable source snapshot. See [the developer workflow](../CONTRIBUTING.md),
[recipes](../docs/framework/02-rezepte.md) and [storage](../docs/RUN_STORAGE.md).
Dated one-off launch/recovery scripts are historical evidence, not new start paths.
Machine setup helpers live in [`scripts/`](../scripts) and vendored third-party code in
[`vendor/`](../vendor); `tools/` holds research operations and maintenance.

`study_queue.py research/jaxatari/studies/<study> [--launchd]` runs a study's
learners from the folder's `plan.json` (re-read while running), at most two at
a time, pauses on the plan's usage limit, evaluates each frozen policy and
uploads each completed run in the background. Progress and
logs go to `.runs/_studies/<study>/`; see its docstring for the plan format. Run
it from the main checkout.

The maintenance tools below operate on retained files and metadata. They do not
launch learners or evaluate policies.

- `prepare_results.py` reads the existing central run records to export compact
  result data, game pages and figures. Run it only on the research checkout with
  its local evidence store available; see its CLI help.
- `export_run_artifacts.py --source-repo <research-checkout> --snapshot-date YYYY-MM-DD`
  exports essential retained run evidence. Frozen source bytes are verified;
  changed records create new snapshots. Existing authored result pages are not
  overwritten. Use it on the local research machine.
- `maintain_runs.py <run-dir>...` or `--pending` compresses finished runs and uploads
  their archives, recording each run's stage and errors in `terminal-report.json`.
  `run.py` and the study queue start it in the background after each completed run;
  `--compress-only` frees disk without uploading.
- `sqlite_runs.py <database> <sql>` queries a run's SQLite history read-only,
  downloading it if it was uploaded.
- `migrate_runs.py plan|apply|reproduce` gives historical runs the current run
  format and replays recorded evaluation episodes to check them.
- `export_learning_notes.py --source-repo <research-checkout>` preserves the
  small reports already present in frozen run artifacts. It verifies recorded
  hashes and keeps their exact bytes; it exports no raw conversations or databases.

`github-review` is the remote in the original checkout; a fresh clone normally
uses `origin`. Run-artifact export and branch synchronization are explicit
maintenance steps. They do not launch or synchronize running experiments.

Source snapshots stay byte-identical to their manifests. Update them only by
selecting and recording another original source revision.
