# Seaquest counterexample-guided planner distillation

This experiment tests whether knowledge discovered with opaque clone/restore
can survive in a deployable clone-free policy. Counterexample-guided repair is
the outer loop; diagnostic program repair and online teacher/student transfer
are two possible repair operators inside it.

The implementation intentionally stops short of supplying a baseline policy,
planner, student architecture, rollout objective, or repair grammar. Those are
the scientific variables a coding agent should infer and revise from behavior.

## What is implemented

- identical sticky target dynamics in search and evaluation;
- versioned OCAtari RAM-object grounding without raw RAM/RGB policy access;
- separate artifact and search capability surfaces;
- a minimal replaceable temporal tracker and action-effect belief;
- regime labels required by metric aggregation;
- complete-episode distribution, goal, catastrophe, and retention metrics;
- an executable teacher-qualification check that blocks meaningless transfer;
- sparse counterexample/repair memory with a three-attempt escalation rule;
- representation-neutral DAgger collection on student-induced states;
- a static artifact capability audit;
- agent-facing task, interface, and minimal autonomous start prompt.

## Focused checks

```bash
.venv/bin/python -m pytest -q seaquest_experiment/tests

MPLCONFIGDIR=/private/tmp/seaquest-distillation-mpl \
.venv/bin/python -m seaquest_experiment.smoke
```

The smoke performs only a few environment decisions and a clone continuation
check. It is not a policy result.

Distillation begins only after the teacher qualifies on the same complete
search panel as the strongest clone-free parent. Guarded episodes are censored,
and a held-out panel is rotated after its results inform any later revision.
