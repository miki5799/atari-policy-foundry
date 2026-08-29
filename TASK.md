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

Then produce two clone-free descendants:

- a diagnostic-repair artifact, informed by counterfactual probes around real
  failures or missed opportunities;
- a distilled artifact trained from the teacher and from teacher labels on
  states induced by the evolving student (for example with DAgger).

These names describe information flow, not required algorithms. You may build
any executable policy, planner, learner, or repair mechanism consistent with
the public contracts.

Primary claims require complete held-out episodes. Report every score with its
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
fraction undefined. Treat old results as motivation only; re-establish the
baseline/teacher gap under this exact protocol.

The desired deliverable is a runnable artifact policy exporting
`make_policy()`, one complete evaluation command, machine-readable results,
and an honest account of failed branches and remaining counterexamples.
