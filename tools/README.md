# Research-record maintenance

The supported new-start entry is `run.py`; `evaluate.py` handles separate frozen
policy evaluations. Both select committed local main by default, automatically
reusing a small immutable source snapshot. See [the developer workflow](../CONTRIBUTING.md),
[recipes](../docs/framework/02-rezepte.md) and [storage](../docs/RUN_STORAGE.md).
Dated one-off launch/recovery scripts are historical evidence, not new start paths.
Machine setup helpers live in [`scripts/`](../scripts) and vendored third-party code in
[`vendor/`](../vendor); `tools/` holds research operations and maintenance.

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
- `sync_branches.py --remote <remote>` checks the complete local branch/tag set
  against the private repository. Add `--push` to publish the exact checked refs
  atomically. Divergent refs are rejected; there is no force or deletion path.
- `export_learning_notes.py --source-repo <research-checkout>` preserves the
  small reports already present in frozen run artifacts. It verifies recorded
  hashes and keeps their exact bytes; it exports no raw conversations or databases.

`github-review` is the remote in the original checkout; a fresh clone normally
uses `origin`. Run-artifact export and branch synchronization are explicit
maintenance steps. They do not launch or synchronize running experiments.

Source snapshots stay byte-identical to their manifests. Update them only by
selecting and recording another original source revision.
