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

## How to work

One loop, not three phases. Establish a small bootstrap, write a policy, and let
its failures tell you which rule to chase next. In the run this workspace came
from, four rules were probed before the first policy existed and the other
sixteen were each forced out by a specific failure. **Do not survey the game.**
Exhaustively mapping every collision box before a policy exists is the same
mistake as building a transfer pipeline before a world model - budget spent on
scaffolding instead of on the loop.

**Bootstrap - three questions, then stop probing.**

```python
from arcade.probes import Probe
with Probe("<game>", seed=0, sticky=0.0) as p:   # sticky=0 isolates dynamics
    p.wait_for_control()                          # games ignore input during intros
    for e in p.action_effects(repeat=8):          # hold: one step moves nothing
        if e.controls: print(e)                   # read vs_noop, not the raw delta
```

1. What do my actions do? (`action_effects`)
2. What kills me? (`forensics.classify` over a few episodes)
3. What pays, and how much relative to everything else? (reward attribution on
   one complete trace)

That is enough to write something that plays. Anything more up front is
speculation about which rules will matter.

**Then loop.** Run complete episodes, find the costliest recurring failure, read
raw frames around it, identify the *mechanism*. If the mechanism turns on a rule
you do not have, probe for it now - a probe is cheapest when a concrete failure
tells you exactly what to ask. Repair, measure, keep or revert, and record the
new rule in `knowledge/<game>/MECHANICS.md`.

**MECHANICS.md grows with the loop.** It is a required deliverable but not a
required *survey*: a young file is short by design, and `assumed` entries are a
queue to draw from when one blocks progress, not a debt to clear before
proceeding. Rules carry `scope` and `exceptions` because the expensive failure
is a rule true in general and quietly false in one mode - the reference run lost
a whole band of the screen to a collision box that was right for three
categories and wrong for the fourth. Record an `anomaly` you cannot explain
rather than dropping it. Correct a rule with `status: superseded` and
`superseded-by`, never by deleting it. `python -m arcade.mechanics
knowledge/<game>/MECHANICS.md` checks the format and prints the open queue.

**Your policy** may be any Python. It sees `PolicyObservation` and its own
history; nothing else. Export `make_policy()`. Implementing `explain()` is
optional and pays for itself: forensics groups failures by your policy's own
modes.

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

`ProbeEnvironment.ram()` is privileged and deliberately awkward to reach. Use it
to check that an *instrument* is honest - that a death detector fires on the
right decision, that a tracker has not swapped two objects. Avoid sourcing a
world-model rule from it: a fact visible only in RAM may describe state that
never reaches the object stream, and a controller shaped around it cannot cross
the artifact boundary. If one does come from there, tag it `evidence: ram` and
find its public counterpart before relying on it.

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
