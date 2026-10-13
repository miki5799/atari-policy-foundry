# Ms. Pac-Man v4 — learning evidence and user-authorized post-hoc final evaluation

## Post-hoc final evaluation — 8 September 2026

After the original schema-only supervisor failure described below, the user
explicitly requested final evaluation of the strongest candidate. The exact
learner-selected/promoted v15 policy was frozen before any final seed was
opened. No policy adaptation followed. The mechanical certificate repair only
renamed `estimated_native_frame_cost` to the validator's required
`estimated_native_frames`; all values and semantic content were unchanged.

The already reserved-unused seeds 930000--930019 were then consumed through the
same clone-free isolated `final_episode` path used by the supervisor. All 20
episodes ended at natural game over, with no guard censor, operational timeout
or policy failure. Runtime identity and policy hash remained unchanged.

| Episodes | Mean | Median | IQM | Range | ALE-reference HNS mean / median / IQM |
|---:|---:|---:|---:|---:|---:|
| 20 | 6,565.5 | 4,940 | 5,496 | 1,780--14,040 | 94.19% / 69.72% / 78.09% |

The evaluation consumed 105,451 native frames. The HNS values use the same
descriptive original-Atari random 307.3 / human 6,951.6 references; JAXAtari
semantic observations and dynamics are not established as ALE-equivalent.

Compact evidence: `posthoc-final-evaluation.json`,
`posthoc-final-freeze.json`, and `posthoc-final-reservation.json`. Raw per-seed
records, logs and both runtime manifests remain in the ignored run directory at
`.local/jaxatari/runs/jaxatari-mspacman-v4-sol-xhigh-20260908-01/posthoc-final-evaluation/`.

This completes a separately labeled post-hoc finalization. It does not rewrite
the historical fact that the original supervisor failed before its own freeze.

The independent English v4 learner completed normally, but the supervisor
rejected its voluntary-stop certificate before freeze. No final evaluation was
started and reserved seeds 930000–930019 were not opened. This is therefore a
failed run with useful development evidence, not a final result.

## Run identity

- Production source: `93f07da968676beb4135bbf48f516796bb200ec7`
- GPT-5.6-Sol/xhigh, CPU, fresh ten-file capsule, no inherited policy/findings
- Learning: 2026-09-08T11:28:03.356823Z to 12:37:45.740690Z
- Budget: 753,569 charged/completed native frames of 1,000,000; 3,017.61 of
  7,200 seconds remained
- Fold use: exploration reusable; model-validation 2/2; promotion 2/2
- Learner exit: 0; supervisor state: `failed`

The learner-selected artifact is `policy.py`, SHA-256
`5c6422f58e754217777166a1db3cbac066ccd0cb34f86249192618de9188272c`.
The broker recorded this exact hash for every protected fold. It was not
copied into the supervisor's frozen directory because certificate validation
failed first; call it learner-selected/promoted, not supervisor-frozen.

## Score evidence

| Panel | Episodes | Mean | Median | IQM | Range | ALE-reference HNS |
|---|---:|---:|---:|---:|---:|---:|
| Selected exploration, seeds 0–7 | 8 | 9,745.0 | 9,595.0 | 9,452.5 | 5,070–15,150 | 142.04% |
| Model-validation 1 | 4 | 6,400.0 | 6,415.0 | 6,400.0 | 3,360–9,410 | 91.70% |
| Model-validation 2 | 4 | 6,252.5 | 5,680.0 | 6,252.5 | 3,880–9,770 | 89.48% |
| Promotion 1 | 4 | 9,662.5 | 9,055.0 | 9,662.5 | 4,980–15,560 | 140.80% |
| Promotion 2 | 4 | 3,842.5 | 3,540.0 | 3,842.5 | 1,450–6,840 | 53.20% |
| All protected development folds | 16 | 6,539.375 | 5,845.0 | 5,920.0 | 1,450–15,560 | 93.80% |

HNS uses the descriptive original-Atari reference random 307.3 / human
6,951.6. JAXAtari semantic observations and dynamics are not demonstrated to
be ALE-equivalent. The 16 protected episodes are one-way development folds,
not the reserved final panel. All listed episodes ended at native game over.

The development incumbent cleared the first maze on six of eight reusable
seeds and cleared it twice on one seed. Important learned mechanisms were a
connected traversable-pellet graph, motion-conditioned ghost threat nodes, an
empirical late-maze boundary, and cautious final-life reward routing. Fixed
multi-step predictions were tested on three unused sticky continuations each.
Global caution, broad fruit pursuit and uncalibrated four-node threat
lookahead were rejected because they reduced complete-episode return.

## Blocking failure

Every candidate experiment in `STOP.json` contains meaningful cost,
information value and reason-not-run data, but uses
`estimated_native_frame_cost`. The validator accepts only the undocumented
exact key `estimated_native_frames`. RUN.md and TOOLS.md specify the semantic
fields but publish no machine-readable/example JSON schema. The supervisor
raised `RuntimeError: each STOP.json experiment needs cost, value and
reason-not-run fields` before runtime identity checks, artifact freeze or final
evaluation.

The retained learner final message incorrectly says the run completed; it is
untrusted learner output and is superseded by `failed/status.json` and this
record. Final seeds remain historically reserved-unused with no automatic
reuse authorization.

## Preservation

Compact learner artifacts are retained under `learner-artifacts/`; failure
state is under `failed/`. Full public learning history and transcript remain
in the ignored run directory:

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/mspacman-v4/.local/jaxatari/runs/jaxatari-mspacman-v4-sol-xhigh-20260908-01`

The compressed transcript used 17,439,719 input tokens (17,236,736 cached),
71,571 output tokens, including 29,883 reasoning-output tokens. Raw history
hashes and sizes are recorded in `summary.json`.
