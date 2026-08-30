# Kangaroo learning prompt

Work in `/Users/mikaelhailu/dev/atari_policy_foundry_mirror` on a checkout of
`main` that is not being used by another active environment run. Read
`AGENT_START.md` first.

Your environment is **`kangaroo`**. Read its `MANUAL.md`, `MECHANICS.md`,
`JOURNAL.md`, imported evidence, and existing policy interface example.
`LESSONS.md` contains mechanism classes that transferred across environments.

Create branch `run/kangaroo/2026-08-30`, record the base commit and model in the
environment journal, and commit coherent improvements as you work.

Find the strongest fair Kangaroo policy you can. There is no eligible imported
incumbent: the old `expert_v4` is reference evidence only because it received a
raw RAM screen id and motion/mode fields absent from `PolicyObservation`. It did
show a real capability frontier under sticky dynamics: on a fresh common
20-seed cohort it improved mean return from 1,870 to 2,120 and completed Screen
1 in 6/20 episodes instead of 0/20. Reuse or reject its mechanics as evidence,
but do not recreate its privileged inputs in the artifact.

Use the manual as a concept inventory, not an operational world model. Acquire
the public state and dynamics that actually limit end-to-end return. A public
layout belief, temporal object association, closed-loop platform skills or a
completely different representation are all available choices; the scaffold
does not prescribe one. Preserve structurally distinct capability frontiers
when they reach a new screen even if their initial return is noisy.

Clone/restore and diagnostic RAM are available through `ProbeEnvironment` as
learning and instrument-validation tools. Use matched counterfactuals when
they answer a mechanics question cheaply. The final artifact may use only
`PolicyObservation` and its own memory. Sticky actions remain enabled for
search and evaluation; do not condition on seeds, emulator RNG, raw RAM,
telemetry or clone state at inference time.

Let real failures and missed rescues choose repairs. Track complete-episode
return, but also record screen/layout transitions, child rescues, stable
platform arrivals and avoidable deaths so sparse capability gains remain
visible. Prefer paired targeted comparisons over broad scalar sweeps; the old
fixed entry-wait search is a documented counterexample to small-panel timing
optimization.

Update `MECHANICS.md` with evidence and confidence, keep `JOURNAL.md` terse,
and do not spend the untouched held-out panel until an artifact is frozen.
Freeze and validate before finishing.
