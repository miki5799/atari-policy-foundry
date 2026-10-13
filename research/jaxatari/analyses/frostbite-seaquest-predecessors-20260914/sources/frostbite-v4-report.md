# Frostbite v4 — learning evidence and user-authorized post-hoc final evaluation

## Post-hoc final evaluation — 8 September 2026

After the original schema-only supervisor failure described below, the user
explicitly requested final evaluation of the strongest candidate. The exact
learner-selected/promoted policy was frozen before any final seed was opened.
No policy adaptation followed. The mechanical certificate repair only renamed
`name` to `experiment` and `estimated_native_frame_cost` to
`estimated_native_frames`; all values and semantic content were unchanged.

The already reserved-unused seeds 940000--940019 were then consumed through the
same clone-free isolated `final_episode` path used by the supervisor. Nineteen
episodes ended at natural game over. Seed 940016 entered a nonterminating policy
loop after scoring 5,670 and hit the predeclared 200,000-decision guard. There
were no operational timeouts or policy failures. Runtime identity and policy
hash remained unchanged.

| Completed records | Natural endings | Guard censors | Mean | Median | IQM | Range | ALE-reference HNS mean / median / IQM |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 19 | 1 | 3,801.5 | 3,060 | 3,332 | 2,500--8,480 | 87.51% / 70.14% / 76.51% |

As in the supervisor, aggregates include every completed record. The 5,670
guard-censored return is a lower bound, not a natural episode return. Total
evaluation cost was 869,896 native frames, of which 800,000 came from that
loop. HNS uses the descriptive original-Atari random 65.2 / human 4,334.7
references; JAXAtari semantic observations and dynamics are not established as
ALE-equivalent.

Compact evidence: `posthoc-final-evaluation.json`,
`posthoc-final-freeze.json`, and `posthoc-final-reservation.json`. Raw per-seed
records, logs and both runtime manifests remain in the ignored run directory at
`.local/jaxatari/runs/jaxatari-frostbite-v4-sol-high-20260908-01/posthoc-final-evaluation/`.
The retained first post-hoc attempt stopped at zero frames because it expected
an optional `LEARNING_REPORT.md`; no final seed was opened in that attempt.

This completes a separately labeled post-hoc finalization. It does not rewrite
the historical fact that the original supervisor failed before its own freeze.

The independent English v4 learner completed normally, but the supervisor
rejected its voluntary-stop certificate before freeze. No final evaluation was
started and reserved seeds 940000–940019 were not opened. This is therefore a
failed run with useful development evidence, not a final result.

## Run identity

- Production source: `ccd77a01f0a66fc8ce41d2420d1d7e16cacd1290`
- GPT-5.6-Sol/high, CPU, fresh ten-file capsule, no inherited policy/findings
- Learning: 2026-09-08T11:28:17.548359Z to 12:25:51.848728Z
- Budget: 593,785 charged/completed native frames of 1,000,000; 3,745.70 of
  7,200 seconds remained
- Fold use: exploration reusable; model-validation 1/2; promotion 1/2
- Learner exit: 0; supervisor state: `failed`

The learner-selected artifact is `policy.py`, SHA-256
`c6da011e3e57ab87154e85813eec0c34b317a5bc4d5402f6ee8c941da23dc5ed`.
The broker recorded this exact hash for both protected folds. It was not copied
into the supervisor's frozen directory because certificate validation failed
first; call it learner-selected/promoted, not supervisor-frozen.

## Score evidence

| Panel | Episodes | Mean | Median | IQM | Range | ALE-reference HNS |
|---|---:|---:|---:|---:|---:|---:|
| Selected exploration, seeds 0–7 | 8 | 4,906.25 | 5,085.0 | 4,862.5 | 2,920–8,140 | 113.39% |
| Model-validation 1 | 4 | 4,175.0 | 4,020.0 | 4,175.0 | 3,210–5,450 | 96.26% |
| Promotion 1 | 4 | 3,402.5 | 2,995.0 | 3,402.5 | 2,660–4,960 | 78.17% |
| All protected development folds | 8 | 3,788.75 | 3,210.0 | 3,580.0 | 2,660–5,450 | 87.21% |

HNS uses the descriptive conventional original-Atari reference random 65.2 /
human 4,334.7. JAXAtari semantic observations and dynamics are not
demonstrated to be ALE-equivalent. The protected episodes are one-way
development folds, not the reserved final panel. All selected exploration and
protected episodes ended at native game over.

Important learned mechanisms were a history-dependent jump/landing phase,
tracked moving-floe targets, nominal hazard projection, reliable igloo
construction/door entry and a bounded level-4 bear fallback. Correcting the
false jump-apex-as-landing model and then adding within-floe control produced
the largest gains. The bear model remains weak: one continuation supported the
FIRE behavior while ten nearby sticky resamples did not. A broader hazard
window reduced the exploration mean to 3,530 and was rejected.

## Blocking failure

Every candidate experiment in `STOP.json` contains meaningful cost,
information value and reason-not-run data, but uses fields including `name`
and `estimated_native_frame_cost`. The validator accepts only the undocumented
exact keys `experiment` and `estimated_native_frames`. RUN.md and TOOLS.md
specify the semantic fields but publish no machine-readable/example JSON
schema. The supervisor raised `RuntimeError: each STOP.json experiment needs
cost, value and reason-not-run fields` before runtime identity checks, artifact
freeze or final evaluation.

The retained learner final message incorrectly says the policy and stop
certificate were validated; it is untrusted learner output and is superseded
by `failed/status.json` and this record. Final seeds remain historically
reserved-unused with no automatic reuse authorization.

## Preservation

Compact learner artifacts are retained under `learner-artifacts/`; failure
state is under `failed/`. Full public learning history and transcript remain
in the ignored run directory:

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/frostbite-v4/.local/jaxatari/runs/jaxatari-frostbite-v4-sol-high-20260908-01`

The compressed transcript used 16,193,963 input tokens (15,812,864 cached),
76,703 output tokens, including 30,539 reasoning-output tokens. Raw history
hashes and sizes are recorded in `summary.json`.
