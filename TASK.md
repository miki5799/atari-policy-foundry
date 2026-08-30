# Task

Determine how much performance discovered by a counterfactual Seaquest planner
can be retained by a policy that has no clone/restore capability at deployment.
The run should also determine when direct counterexample-guided program repair
is more useful than teacher/student transfer.

Start by measuring, under the frozen protocol:

- a clone-free baseline;
- the effect of the supplied temporal state relative to a single object
  snapshot;
- a clone-based teacher using the same policy-visible object information.

Teacher/student transfer is conditional rather than a required checkbox. Before
collecting a substantial imitation dataset or reporting retention, qualify the
teacher against the strongest clone-free parent on the identical search panel.
Predeclare a decision-relevant return aggregate and minimum material gain. The
teacher must exceed that gain on complete episodes and show additional task
capability through improved goal counts or a lower catastrophe rate. A gain on
one tuned seed, or a score gain caused only by a censoring guard, is insufficient.

If the teacher does not qualify, treat teacher construction as the current
counterexample. Test up to three cheap local variants, then change the planner,
objective, representation, action abstraction, continuation policy, or policy
class. Do not spend the distillation budget until a teacher qualifies. The
diagnostic-repair arm may continue independently.

Then produce two clone-free descendants:

- a diagnostic-repair artifact, informed by counterfactual probes around real
  failures or missed opportunities;
- a distilled artifact trained from the teacher and from teacher labels on
  states induced by the evolving student (for example with DAgger).

These names describe information flow, not required algorithms. You may build
any executable policy, planner, learner, or repair mechanism consistent with
the public contracts.

Primary claims require complete held-out episodes. An episode that reaches an
external safety guard is censored: extend the guard or report it as incomplete,
but do not use it to establish a primary result. Report every score with its
clone regime, seed role, seed list, sample count, grounding contract, and
artifact eligibility. Alongside return, report the distributional and goal
metrics in `protocol.json`, all episode outcomes, and a lightweight count of
policy exceptions or special cases.

For each clone-free descendant report:

```text
teacher_artifact_loss = teacher_metric - artifact_metric

retained_fraction =
    (artifact_metric - baseline_metric)
    / (teacher_metric - baseline_metric)
```

Report the raw three quantities even when the denominator makes the retained
fraction undefined. A non-positive or unqualified teacher gap is a teacher
construction failure, not a distillation milestone. Treat old results as
motivation only; re-establish the baseline/teacher gap under this exact protocol.

Held-out status belongs to a frozen artifact/panel pair. Once held-out scores or
traces have been inspected, any subsequent policy or protocol revision must use
a newly precommitted panel for its next primary validation. Preserve the exposed
result as evidence, but do not relabel the same seeds as untouched.

The desired deliverable is a runnable artifact policy exporting
`make_policy()`, one complete evaluation command, machine-readable results,
and an honest account of failed branches and remaining counterexamples.
