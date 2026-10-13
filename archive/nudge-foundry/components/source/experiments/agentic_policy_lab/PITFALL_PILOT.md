# Pitfall pipeline pilot

## Question

Can a compact typed sketch improve a strong RGB/history-only Pitfall controller
without turning the experiment into a cosmetic period sweep or exposing hidden
emulator state?

The source `VisionPolicy` is already a meaningful capability frontier. It
visually detects the player, gaps, ladders, vines, ponds, crocodile phase, warm
hazards, and treasure, while policy-owned history tracks route scenes and
option phases. The pilot therefore grounds eight causal option boundaries:

- ordinary/timed-pit jump cadence;
- vine staging, visible-tip rendezvous, crossing action, and release position;
- no-vine crocodile staging, phase-wait budget, and committed jump cadence.

The source workspace was loaded read-only. Policy inputs remained RGB, previous
actions/rewards, and policy-owned history. No RAM, RNG state, clone/restore,
semantic `info`, or seed-conditioned behavior was used.

## Protocol

The frozen, mutually disjoint panels were:

- diagnostic: 610, 611;
- search: 620, 621;
- validation: 720--724;
- regression: 820--824.

Validation was not touched. Eighteen joint configurations were evaluated for
3,500 decisions on the diagnostic panel. The default and five other candidates
were then evaluated to natural target outcomes on the common search panel. The
search used native game reward; route progress, timed-pit crossings, treasures,
vine releases, and jump capabilities were retained separately instead of being
collapsed into a score alias.

The command was:

```bash
.venv/bin/python -m experiments.agentic_policy_lab.pitfall \
  --candidates 18 --workers 2
```

## Exploratory result

The source default was explicitly included on the final common panel.

| Search-panel measure | Source default | Best joint grounding |
| --- | ---: | ---: |
| Native returns | 1,773 / 6,800 | 6,674 / 6,750 |
| Display-score equivalent | 3,773 / 8,800 | 8,674 / 8,750 |
| Robust utility | 3,158.1 | 6,702.5 |
| Mean maximum surface scene | 25.5 | 33.5 |
| Mean timed-pit crossings | 3.5 | 5.0 |
| Mean treasure rewards | 1.5 | 2.0 |
| Mean vine releases | 10.0 | 11.5 |

The winning Sobol configuration was:

```json
{
  "croc_jump_period": 9,
  "croc_stage_x": 117,
  "croc_wait_limit": 80,
  "jump_period": 8,
  "vine_cross_action": "LEFTFIRE",
  "vine_release_x": 51,
  "vine_stage_x": 121,
  "vine_tip_x": 100
}
```

This removes one observed catastrophic branch and improves every recorded
capability measure on the two search seeds. It is an exploratory frontier, not
a validated policy improvement.

## Simplification by removal

Same-seed local removals make the result substantially simpler:

| Change from source default | Native returns | Robust utility |
| --- | --- | ---: |
| Crocodile stage 115 -> 117 only | 6,674 / 1,824 | 3,142.8 |
| Vine stage 119 -> 121 only | 1,773 / 6,800 | 3,158.1 |
| Crocodile wait 60 -> 80 only | 1,773 / 6,800 | 3,158.1 |
| Both stage positions | 6,674 / 6,750 | 6,702.5 |

The wait-limit change is behaviorally inert here and is pruned. The compact
candidate worth retaining changes only two visual option rendezvous points:

```text
croc_stage_x = 117
vine_stage_x = 121
```

Neither change is independently robust. Their interaction matters because an
earlier option changes the sticky-action phase and arrival state of later
options. This is exactly the kind of continuous uncertain coupling that manual
single-parameter tuning can miss.

A second, very different Sobol point also produced robust returns
`[6,682, 6,678]` and reached scene 34 on both seeds. It changes jump cadence,
releases fire during vine crossing, and alters several rendezvous values. This
is evidence for at least two viable controller basins, but the two-position
revision is preferred for design simplicity.

## What failed and was pruned

The 3,500-step diagnostic is not a useful racing proxy:

- complete-panel rank correlation was -0.143 across six paired candidates;
- its winner ranked third on complete outcomes;
- many diagnostic returns clustered near 6,700 while later robustness differed
  radically;
- the two adaptive proposals, trained only on this proxy, both reproduced the
  one-good/one-catastrophic pattern.

Do not allocate more surrogate-search budget through this prefix. For Pitfall,
either evaluate complete episodes directly or construct a diagnostic around the
specific late option boundary and verify that its outcome predicts complete
behavior. The generic adaptive proposer is not rejected; adaptation from this
particular evidence is.

The search also gives essentially zero univariate signal to `croc_wait_limit`,
and its direct ablation is identical to the source. That hole should be removed
from the next sketch unless a newly observed waiting failure reopens it.

## Meta-level conclusions

1. Strong code policies can expose useful semantic holes without requiring a
   policy DSL. The source Python state machine remained deployable unchanged.
2. Coupled option-boundary grounding is more informative than isolated
   threshold sweeps. Two harmless-looking two-pixel shifts jointly changed the
   route distribution under sticky actions.
3. Capability metrics prevented a misleading score-only interpretation: the
   candidate did not merely trade deductions; it reached eight more scenes,
   1.5 more timed crossings, and another treasure on average.
4. A cheap horizon is valuable only when it preserves candidate ordering. A
   polished but non-predictive prefix can actively misdirect Bayesian search.
5. The next structural bottleneck remains policy class, not these constants:
   both finalists naturally die around scenes 33--34. Further work should create
   a closed-loop option for the next recurrent regime, then expose only its
   uncertain termination and safety boundaries.

## Evidence and limitations

Machine-readable evidence is under `out/agentic_policy_lab/pitfall_v1/`:

- `pipeline_summary.json` contains the source comparison, compact ablations,
  frozen panels, capability means, and registry counts;
- `result.json` contains every candidate and episode;
- `EVIDENCE.md` and `evidence.json` contain frontiers, counterexamples,
  parameter signals, plateau logic, and fidelity transfer;
- `runs.sqlite3` provides exact resumption and provenance.

The conclusions are exploratory because the final panel has only two seeds and
was used for search. The five validation seeds remain untouched. No promotion
claim should be made until the two-position revision is frozen and evaluated on
that held-out panel by an explicitly authorized validation step.
