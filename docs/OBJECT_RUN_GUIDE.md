# Object-policy continuation guide

This guide applies only to a continuation with an explicitly chosen object
observation contract. Start with the repository's AGENTS.md and PROJECT_STATE.md.
It is not the RGB independent-discovery contract.

The deployed artifact sees PolicyObservation and its own memory, with no raw
RAM, telemetry or clone/restore. Learning-time probes may use privileged tools
only when the declared run contract permits them. Sticky actions remain enabled
for comparisons and validation. A diagnostic with altered dynamics must be
labeled as such. Audit the artifact and use the selected branch's verified
freeze path; main's legacy promote command alone is insufficient.

Read the selected environment's manual, mechanics and journal; pin the actual
base commit. Keep durable changes in that environment's directory, with shared
infrastructure changes explicit. Other branches are available to coordinators
and authorized continuations. A registered independent run instead obeys its
sanitized capsule and must not receive these historical notes.

## Notes from that run

**The bottleneck was the world model, not the policy.** A teacher/DAgger/
decision-tree pipeline reached median 260. A hand-written program with no
learning in it at all reached median 88,045. The difference was that one spent
its budget on transfer machinery and the other spent the first hour finding out
how the game worked. When the policy fails, it is usually worth suspecting the
world model before the controller.

**Rules arrived one counterexample at a time.** Four were probed before the
first policy existed; the other sixteen were each dragged out by a specific
failure. Surveying the game up front mostly produced facts that never mattered.
A cheap start: what do my actions do, what kills me, what pays — then write
something that plays and let it fail informatively.

**Four things that cost real time there:**

- *Death is not where it looks.* After a fatal contact the world freezes and the
  player sprite keeps being drawn for 8-14 decisions. Short survival rollouts
  reported dead branches as alive. HUD life counters stopped being drawn at zero
  and undercounted deaths. `arcade.life` exists because of this.
- *Reported boxes are not always collision boxes.* One category's reported
  height overstated its lethal rows by nearly half, and quietly blocked a
  planner out of a whole band of the screen.
- *The noise floor is high.* The ALE game is deterministic; across seeds only
  the sticky RNG differs, so panels are strongly correlated and still spread
  67k-131k in return. Most scalar sweeps resolved nothing. Pairing by seed and
  scoring a repair on a counter targeted at the failure worked better than
  scoring it on return.
- *Sticky actions are a mechanism.* The two largest repairs were both sticky
  artefacts — a repeated request carrying the agent into a state it never chose,
  near an irreversible transition.

**Historical context:** that development session ended without held-out validation.
The unchanged Seaquest planner subsequently completed frozen validation on
7 September 2026: median 96,560, IQM 96,623, all 20 episodes naturally terminated.
See PROJECT_STATE.md for the result branch and consumed-panel record.

**The manual is a hypothesis.** Game text is often approximate about geometry,
timing and scoring weights. `evidence: manual` exists to mark a rule you have
read but not yet seen.

## Instruments

| Question | Reach for |
|---|---|
| What does each action do? | `Probe.action_effects` |
| What is actually lethal here? | `Probe.hitbox_scan`, `probes.collision_envelope` |
| Which primitive survives from this state? | `Probe.primitive_survival` |
| Was this death avoidable, and from how far back? | `Probe.escapability` |
| What killed me? | `forensics.collect_deaths`, `forensics.classify` |
| What actually happened? | `frames.window` — print twelve frames and read them |
| Did my change help? | `arcade.compare`, `measure.paired_compare` |
| Is my instrument honest? | `ProbeEnvironment.ram()` |

```python
from arcade.probes import Probe
with Probe("<game>", seed=0, sticky=0.0) as p:   # sticky=0 isolates dynamics
    p.wait_for_control()                          # games ignore input during intros
    for e in p.action_effects(repeat=8):          # one step may move nothing
        if e.controls: print(e)                   # vs_noop, not the raw delta
```

Nothing here is required. If an instrument is in your way, ignore it or write a
better one — `arcade/` is game-agnostic, but it is not sacred.

## Memory

`envs/<env>/MECHANICS.md` persists and is the main thing a later session
inherits; `python -m arcade.mechanics <path>` checks the format and prints what
is still open. `JOURNAL.md` covers one run — pin the base commit in its header,
and keep it terse. If you inherit a journal with a "next step", it is a hypothesis from inside a prior framing — the
worst thing the reference run handed forward was a confident next step that
presupposed the wrong problem.
