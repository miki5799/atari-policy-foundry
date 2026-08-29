# Persistent experiment memory

No policy experiments have been run under this protocol yet.

## Frozen starting point

- Target dynamics: frameskip 4, sticky probability 0.25 per emulated frame.
- Grounding: versioned OCAtari RAM-object observations; no raw RAM or RGB.
- Search may use opaque clone/restore; reported artifacts may not.
- Outer loop: real counterexamples and missed opportunities.
- Repair operators: diagnostic structural repair and online teacher/student
  transfer on student-induced states.
- Primary claim: complete clone-free held-out episodes.
- Frozen seed panels: diagnostic 0--4, search 10--19, held-out 100--119.

## Current hypothesis

A counterfactual teacher can expose locally and temporally useful decisions,
but successful transfer will require labels on the evolving artifact's own
state distribution. Persistent failures after agreement improves should trigger
a representation, objective, planner, or policy-class revision rather than
unbounded additional imitation.

## Next step

Establish fresh snapshot-only, temporal, and clone-teacher baselines on the
frozen panels before selecting either descendant.
