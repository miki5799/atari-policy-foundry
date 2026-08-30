# Private Eye learning prompt

Work in `/Users/mikaelhailu/dev/atari_policy_foundry_mirror`. Read
`AGENT_START.md` first.

Your environment is **`privateeye`**. Read its `MANUAL.md`, `MECHANICS.md`,
`JOURNAL.md`, imported evidence, and existing policies. `LESSONS.md` contains
mechanism classes that transferred across environments.

Branch `run/privateeye/2026-08-30` from `main`, record the base commit in the
environment journal, and commit coherent improvements as you work.

Find the strongest fair Private Eye policy you can. The imported grounded
policy is an inherited capability frontier, not a prescribed controller: it
historically reached five major Case 1 transitions and roughly 72.6k on three
held-out seeds, then timed out while carrying Le Fiend. Reproduce only as much
as is useful, preserve it while exploring, and feel free to replace its state,
representation, skills, planner, or policy class when counterexamples justify
that. Treat the journal's inherited next step as a hypothesis from the old
framing.

Use the manual as a concept inventory, not as an operational world model.
Acquire the mechanics and topology that actually limit end-to-end return.
Clone/restore and diagnostic RAM are available through `ProbeEnvironment` as
learning instruments, but the final artifact may use only
`PolicyObservation` and its own memory. Sticky actions remain enabled for
search and evaluation; do not condition on evaluation seeds or emulator RNG.

Prefer short targeted probes and paired counterexamples while a mechanism is
uncertain. Evaluate complete episodes when judging an end-to-end candidate.
Keep the return incumbent and structurally distinct capability frontiers when
they differ. Update `MECHANICS.md` with evidence and confidence, keep the
session journal terse, and do not spend the untouched held-out panel until a
policy is frozen. Freeze and validate before finishing.
