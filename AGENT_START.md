# Start here

**Goal: the strongest policy you can find for one ALE environment.** Strongest
means episode return over complete episodes, measured on the held-out panel.

You get the game's manual, an object-level environment, and a box of
instruments. How you get from here to there is yours to decide.

You are working on **one** environment. Everything you produce belongs under
`envs/<env>/`; `arcade/` is shared, and changing it is allowed but is a
deliberate act, not a side effect.

## The rules

1. The artifact sees `PolicyObservation` and its own memory. No clone/restore,
   no RAM, no `telemetry()`. `python -m arcade.audit <policy>` checks it.
2. Clone/restore and `ram()` live on `ProbeEnvironment`, for use while learning.
   Use them however you like there.
3. Sticky actions stay on, during search and during evaluation.
4. Held-out seeds sit behind `arcade.promote`: freeze an artifact, then
   validate it. The panel burns on use. `arcade.compare` refuses to touch it.
5. Leave `envs/<env>/MECHANICS.md` behind. A later session inherits it.
6. Work only in your own branch. Do not read, check out, diff, or log any git
   ref other than your own branch and the commit it branched from —
   `git show other-branch:file` included.

That is the whole contract.

The environment-specific input is `envs/<env>/MANUAL.md`, and it is the game's
own text: approximate about geometry and timing, often silent about scoring
weights, sometimes wrong. `evidence: manual` marks a rule you have read but not
yet seen. `LESSONS.md` holds mechanism classes that held in more than one
environment; other environments' `MECHANICS.md` are readable too, their
policies are not worth reading.

Everything below is a note from a previous run on a different game — offered
because it was expensive to learn, not because you have to agree with it.

## Notes from that run

**The bottleneck was the world model, not the policy.** A teacher/DAgger/
decision-tree pipeline reached median 260. A hand-written program with no
learning in it at all reached median 88,045. The difference was that one spent
its budget on transfer machinery and the other spent the first hour finding out
how the game worked. When the policy fails, it is usually worth suspecting the
world model before the controller.

**Find what pays before building anything that moves.** Three runs now have
made the same mistake: optimising the thing already in front of them instead of
the thing that scores. Venture's manual says to shoot the monsters after taking
the treasure; that run read it, wrote it down, then spent hours on navigation
with the score pinned at exactly 200 on every seed before ever pressing FIRE.
Establishing it took fifteen minutes and moved IQM 200 → 711 on 15/15 seeds.
A cheap habit: take the manual's scoring table and probe each line — what does
this pay, and under what precondition — before a controller exists. Write the
policy against the largest number, not the most obvious verb.

**Scalar sweeps before the structure settles are usually waste, and sometimes
worse.** Venture swept four safety constants over seven cells while the policy
scored a flat 200; every cell was inside the noise, and the apparent winner was
decisively the worst once shooting existed. Seaquest and Bank Heist each lost a
sweep the same way. Sweep what a counterexample points at, after it stops
moving the number structurally.

**A real mechanism is not automatically an actionable one.** Venture
established a genuine chamber dwell timer, built a probe and a policy branch
for it, and found that acting on it scored zero — leaving without the treasure
is strictly worse than dying with it. Worth separating "this is true" from
"this should change what I do".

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

**That run made ten improvement commits and zero held-out runs, and finished
with no primary result.** Freezing early costs one command.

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
| Where is the policy stuck? | `arcade.timeline` — spans by mode, flags going nowhere |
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
