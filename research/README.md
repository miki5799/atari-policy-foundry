# Research records

| Reading goal | Entry point |
|---|---|
| Current work and decisions | [PROJECT_STATE.md](../PROJECT_STATE.md) |
| Selected episode results | [Results](../results/README.md) |
| Records for all central runs | [Run artifacts](../results/runs/README.md) |
| Lessons from the exploratory runs | [EXPLORATORY_LESSONS](EXPLORATORY_LESSONS.md) |
| Ideas for studies, none decided | [OPTIONAL_INVESTIGATIONS](OPTIONAL_INVESTIGATIONS.md) |
| Studies and their contracts | `jaxatari/studies/` |
| Evaluations of frozen policies, including transfer | `jaxatari/evaluations/` |
| Analyses still in use (compute proposals, simulator fidelity, reward alignment) | `jaxatari/analyses/` |
| Qualification records, plans and the crosswalk of historical runs | `jaxatari/coordination/` |
| Paper, human and high-score reference scores, with protocol caveats | [`reference-scores/`](reference-scores/README.md) |

## What each kind of record is

New directories are preferably named `<topic>-<YYYYMMDD>` after the day their
question was fixed; older ones such as the `*-v1` studies keep their names. A
record answers its own question within its recorded scope. Whether runs form a
controlled comparison depends on the design actually executed, its controls,
replication and analysis, not on a contract's stated intent.

- **Current study contracts.** `studies/interactive-access-20261116/` is the
  S1/S2 contract and its scheduler. Running and queued work reads these paths, so
  they stay where they are while the study runs.
- **Exploratory October studies.** `studies/experiment-design-v1/`,
  `fixed-seed0-v1/` and `seedbreadth-access-v1/` hold the contracts and launch
  records of the October 2026 A3.2-era cohorts (one learner per cell). Migrated
  run recipes in `.runs/` cite their `CONTRACT.json` and launcher paths as
  provenance, so these directories keep their paths.
- **Evaluations.** The frozen-policy mod-transfer records: Kangaroo (complete
  on 27 October) and the Frostbite / Ms. Pac-Man campaign of 27 October, whose
  outstanding groups the remote campaign of 17 November completed; cells
  finished in October were retained, not recomputed. The
  [17 November record](jaxatari/evaluations/mod-transfer-remote-20261117/README.md)
  is the entry point to all three.
- **Analyses.** Standing analyses whose question is not yet closed by
  implementation or by a study.
- **Coordination.** Dated qualification records, proposals awaiting a decision,
  and `framework-redesign-20261112/`, the crosswalk and triage of historical
  runs. `tools/migrate_runs.py` reads its `TRIAGE.jsonl` at that path.
- **Reference scores.** External baselines with their sources and hashes. Parts
  are in German; translation is tracked in issue #13.

A proposal or plan may be deleted once its decisions are recorded in the
living documents. A qualification or evidence record is pruned only after its
unique evidentiary value and its active dependencies (documents, tools, run
records) have been assessed; a missing link from `PROJECT_STATE.md` alone is not
enough. Git history keeps what is removed.

Older preparation and coordination records, launch notes and implementation
snapshots were removed on 16 November 2026, the October harness programme's
analyses and development notes, and the Seaquest policy-structure analysis
on 17 November 2026 (their lessons are in
[EXPLORATORY_LESSONS](EXPLORATORY_LESSONS.md)), and the October
study raw analyses and recovery dumps, superseded radix-harness probe logs
and one-off launchers, overtaken proposals (`external-compute-20261028`,
`study-roadmap-20261115`) and raw/workbook-build intermediates under
`atari-paper-scores-20260928/` on 19 November 2026; all remain in Git history.
