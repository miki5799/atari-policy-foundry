# Seaquest counterexample-guided distillation result

The strongest final clone-free artifact is `policies/diagnostic_repair.py`.
It passes the static capability audit and is evaluated on all held-out seeds
100--119. `out/final_report.json` contains every episode, regime label, return,
reward-rate diagnostic, goal count, life loss, outcome, and retention result.

## Held-out results

All rows use frameskip 4, sticky-action probability 0.25, the
`ocatari-seaquest-ram-objects-v1` grounding contract, 20 complete episodes, and
seeds 100--119. All outcomes were natural termination. Only clone-free rows
are artifact eligible.

| Policy | Clone mode | Return median | IQM | q10 | Survival-rate IQM | Deliveries | Catastrophe | Exceptions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Snapshot baseline | none | 110 | 104 | 80 | 61.0 | 1 | 0.95 | 2 |
| Temporal baseline | none | 120 | 130 | 100 | 77.9 | 2 | 0.90 | 3 |
| Clone teacher | online_teacher | 460 | 450 | 338 | 380.1 | 3 | 0.85 | n/a |
| Diagnostic repair | none | 240 | 643 | 140 | 303.4 | 8 | 0.60 | 5 |
| Distilled tree | none | 260 | 256 | 218 | 177.8 | 0 | 1.00 | 247 |

The supplied temporal layer improved snapshot IQM by 26 and produced one
additional delivery. Its main complete-trace counterexample was repeated
pickup without conversion: the search baseline collected 7--10 divers in most
failed episodes, yet 9/10 episodes had no delivery.

Diagnostic clone probes favored short combat/survival windows but the first
teacher delivered no groups on the search panel. The explicit repair therefore
combined that local threat-screening evidence with a structural goal repair:
earlier cargo-aware ascent and unconditional ascent at six divers. On the same
search seeds it raised IQM 136.7 to 733.3 and deliveries 1 to 5 before promotion.

The online teacher used opaque root-restored branches with horizon 7 over nine
fire/movement actions. DAgger round 0 labelled temporal-student states on seeds
10--14; round 1 labelled states induced by the evolving tree on 15--19. The
7,096 labels produced a 247-leaf clone-free tree. This transferred local score
but not the long-horizon goal: zero held-out deliveries.

## Teacher-to-artifact retention

Using held-out return IQM (raw baseline 130, teacher 450):

| Artifact | Artifact IQM | Teacher-artifact loss | Gain over baseline | Retained fraction |
|---|---:|---:|---:|---:|
| Diagnostic repair | 643 | -193 | 513 | 1.603 |
| Distilled tree | 256 | 194 | 126 | 0.394 |

Median retention is 0.353 for diagnostic repair and 0.412 for distillation;
the raw median values are baseline 120, teacher 460, repair 240, distilled 260.
The negative IQM loss for direct repair is legitimate: the explicit structural
repair outperformed the short-horizon teacher on the central distribution.

## Reproduction

```bash
.venv/bin/python -m seaquest_experiment.audit_artifact \
  policies/diagnostic_repair.py

.venv/bin/python -m seaquest_experiment.evaluate \
  --policy policies/diagnostic_repair.py \
  --seeds 100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119 \
  --seed-role held_out \
  --output out/recheck.json
```

Remaining counterexamples are the 12/20 repair episodes without a delivery
and the distilled policy's complete goal failure. The next decision-relevant
change is an event-aware option teacher for diver collection and ascent—not
more imitation rounds from the unchanged short-horizon teacher.
