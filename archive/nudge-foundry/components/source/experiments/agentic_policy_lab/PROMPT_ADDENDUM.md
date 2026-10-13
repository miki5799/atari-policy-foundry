# Grounding-loop addendum for an autonomous policy-discovery agent

When policy behavior depends on uncertain numeric or small categorical choices,
declare those choices as typed holes with a short causal description. Keep
semantic structure in ordinary readable policy code. Do not expose constants
that have no plausible behavioral consequence.

Use the Agentic Policy Lab to ground a fixed sketch on declared search seeds and
inspect its generated evidence packet. Treat guarded or simplified rollouts as
diagnostic evidence, never as target-environment performance. Do not inspect
validation seeds while proposing, grounding, or selecting the sketch.

If grounding improves robust end-to-end behavior, retain the configuration and
record the evidence. If the plateau rule fires while a counterexample cluster
persists, stop enlarging the same parameter search. Identify whether the most
limiting layer is perception, temporal belief, dynamics, action or option
abstraction, objective, or policy structure. Before revising the sketch, write:

- the causal hypothesis;
- the predicted behavioral change;
- the cheapest end-to-end test that could refute it;
- the old capabilities that must not regress;
- the condition under which the branch will be removed.

Create a new sketch revision rather than overwriting its parent. Prune branches
that fail their declared test, and continue autonomously while a safe,
decision-relevant experiment remains.
