# Start here

Your goal is the strongest runnable policy you can find for one ALE game, using
only the public object observations and the policy's own memory.

## The one thing to internalise first

Progress in this setting is bottlenecked on **learning the game's rules**, not
on policy search or policy representation. In the run this workspace was
distilled from, a full teacher/DAgger/decision-tree pipeline reached median 260
while a hand-written program with no learning at all reached median 88,045. The
difference was not algorithmic. One spent its budget on transfer machinery; the
other spent the first hour probing mechanics.

So: **when the policy is failing, suspect your world model before your
controller.** Almost every large gain will be "I learned a rule I did not know".

## Work in three phases

**Phase 1 - build the world model.** Produce `knowledge/<game>/MECHANICS.md`.
This is a required deliverable, not a note to self. Start with:

```python
from arcade.probes import Probe
with Probe("<game>", seed=0, sticky=0.0) as p:      # sticky=0 isolates dynamics
    p.advance(40)
    for e in p.action_effects():                     # the movement grid, in one call
        print(e)
```

Then establish, in roughly this order: the movement grid and screen limits; what
contact is fatal and with which box (`Probe.hitbox_scan`, `collision_envelope`);
what actually pays and how much relative to everything else; any resource,
timer, cargo or immobile phase; and how the game ramps. `python -m
arcade.mechanics knowledge/<game>/MECHANICS.md` checks the format.

**Phase 2 - write a policy against that model.** Any Python you like. It sees
`PolicyObservation` and its own history; nothing else. Export `make_policy()`.
Implementing `explain()` is optional but pays for itself: forensics groups
failures by your policy's own modes.

**Phase 3 - counterexample loop.** Run complete episodes, find the costliest
recurring failure, read raw frames around it, identify the *mechanism*, probe if
a rule is missing, repair, measure, keep or revert. Add each new rule to
`MECHANICS.md`.

## Instruments

| Question | Reach for |
|---|---|
| What does each action do? | `Probe.action_effects` |
| What is actually lethal here? | `Probe.hitbox_scan`, `probes.collision_envelope` |
| Which primitive survives from this state? | `Probe.primitive_survival` |
| Was this death avoidable, and from how far back? | `Probe.escapability` |
| What killed me? | `forensics.collect_deaths`, `forensics.classify` |
| What actually happened? | `frames.window` - print twelve frames and read them |
| Did my change help? | `arcade.compare`, `measure.paired_compare` |

Clone/restore lives on `ProbeEnvironment` and is for **diagnosis**. Its highest
value is falsifying your world model, not searching for actions.

## Four traps that have already cost a run

1. **Death detection.** After a fatal contact the world freezes and the player
   sprite keeps being drawn for 8-14 decisions. Any survival test shorter than
   that reports dead branches as alive. Use `arcade.life`; never count HUD life
   objects, which stop being drawn at zero.
2. **Reported boxes are not always collision boxes.** One category's reported
   height overstated its lethal rows by nearly half and silently blocked a
   planner out of a whole band of the screen. Scan before trusting.
3. **The noise floor.** The ALE game is deterministic; across seeds only the
   sticky-action RNG differs. Panels are therefore highly correlated *and* very
   high variance in outcome - per-seed returns spanned 67k-131k. Most scalar
   sweeps resolve nothing. Pair by seed, read the `noise` line, and accept local
   repairs on a **targeted counter** for the failure you are repairing, not on
   return.
4. **Sticky actions are a mechanism, not just noise.** The two largest repairs
   of the reference run were both sticky artefacts: a repeated request carrying
   the agent into a state it never chose. Ask what a repeat of your last action
   would do, especially near irreversible transitions.

## Held-out discipline

`arcade.compare` refuses held-out seeds. Held-out evaluation is gated:

```
python -m arcade.promote freeze   --game G --policy P --name v1
python -m arcade.promote validate --game G --policy P
```

`validate` requires the artifact to match its freeze byte-for-byte and burns the
panel afterwards. **Freeze and validate early and again at the end.** The loop is
seductive: the reference run made ten improvement commits and zero held-out runs
and finished with no primary result.

## Memory

- `knowledge/<game>/MECHANICS.md` - **persists.** Accumulates, rarely wrong,
  the main thing a later session inherits.
- `knowledge/<game>/JOURNAL.md` - **session-scoped.** Terse; git records detail.

If you inherit a JOURNAL with a "next step", treat it as a *hypothesis from
inside a prior framing*, not an instruction. The worst inherited artefact in the
reference run was a confident next step that presupposed the wrong problem.
