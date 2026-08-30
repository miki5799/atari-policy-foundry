# Mechanics: kangaroo

> **Imported reference state.** Earlier work constructed a strong symbolic
> Screen-0/Screen-1 prior, but its decision loop consumed a raw RAM screen id
> and OCAtari fields absent from the current public contract. Its mechanics and
> frozen comparisons are retained; no deployable score is claimed here.

## Progress and representation

- **rule**: the game is partitioned into distinct platform-and-ladder layouts, and a child rescue changes the active layout
  - id: location.layout-transition
  - evidence: trace
  - confidence: high
  - source: historical Screen-0 and Screen-1 transition traces
- **rule**: the historical controller's raw `RAM[36]` screen id is forbidden at deployment and needs a public replacement based on layout objects and policy memory
  - id: location.public-belief-required
  - evidence: trace
  - confidence: high
  - source: audit of the historical expert input contract
- **rule**: the first layout can be traversed by alternating ladder targets near x=136, x=24 and x=136 before approaching the visible Child
  - id: route.screen0-ladders
  - evidence: statistical
  - confidence: high
  - scope: historical grounded route
  - source: frozen expert_v1 and expert_v4 cohorts
- **rule**: progress should be measured with layout transitions and child rescues in addition to return because incidental fruit can alias route capability
  - id: objective.rescue-events
  - evidence: statistical
  - confidence: high
  - source: historical paired expert evaluations

## Platform and rescue skills

- **rule**: stable platform support was predicted by horizontal containment, player bottom within two pixels of platform top, stable player height and no recent vertical displacement
  - id: geometry.stable-support
  - evidence: probe
  - confidence: high
  - source: root-replay upper-platform branches
- **rule**: two upper Screen-1 steps were crossed by walking to visible support edges and initiating one diagonal jump, then steering and terminating from observed landing geometry
  - id: option.upper-platform-crossing
  - evidence: probe
  - confidence: high
  - scope: historical Screen-1 upper route
  - source: continuation-exact root replay
- **rule**: from stable top support and horizontal proximity to the visible Child, `UPRIGHT` held for eight decisions completed the rescue while shorter holds did not
  - id: option.child-rescue-pulse
  - evidence: probe
  - confidence: high
  - scope: historical Screen-1 top platform
  - source: all-action counterfactual comparison from one frozen top state
- **rule**: binding the rescue pulse to visible Child proximity and stable support improved Screen-1 completion from 0/20 to 6/20 on a fresh common cohort
  - id: option.child-rescue-gate
  - evidence: statistical
  - confidence: high
  - source: historical seeds 400-419, expert_v4 versus expert_v1

## Hazards and sticky control

- **rule**: moving monkeys and thrown or falling projectiles need temporally estimated motion; single-frame distance is insufficient for collision avoidance
  - id: danger.temporal-motion
  - evidence: trace
  - confidence: high
  - source: recurring historical Screen-1 phase-1-to-3 crashes
- **rule**: a bounded punch sequence can address a monkey immediately ahead on the current route, but blind global punch timing is not a complete safety policy
  - id: danger.bounded-punch
  - evidence: trace
  - confidence: medium
  - source: historical timed-punch counterexamples
- **rule**: a fixed 48-decision wait at Screen-1 entry appeared positive on small search and holdout panels but regressed from 6/20 to 2/20 completions on fresh confirmation
  - id: rejected.entry-wait
  - evidence: statistical
  - confidence: high
  - source: frozen expert_v4 versus expert_v5 confirmation
- **rule**: the remaining selected-policy failures concentrate before the upper route, around platform edges and already-moving projectiles
  - id: frontier.screen1-early-phases
  - evidence: statistical
  - confidence: high
  - source: 23 non-completions across two disjoint confirmation cohorts

## Extraction caveats

- **rule**: the current `PolicyObservation` omits velocity, climbing and crashed flags used by the old expert, so any successor must infer relevant motion and mode from public object history
  - id: extract.temporal-fields
  - evidence: trace
  - confidence: high
  - source: public-contract audit against the historical object facts
- **rule**: a death animation can lag the lethal decision by up to sixteen policy decisions in the current environment check
  - id: extract.death-lag
  - evidence: probe
  - confidence: medium
  - source: `python -m arcade.newenv kangaroo --check`

## Open questions

- Which public layout signature and transition detector replace the historical
  raw screen id without confusing death/respawn with a rescue?
- Which minimal temporal association reliably estimates Player, Monkey and
  projectile motion from the current object contract?
- Can the early and middle Screen-1 crossings be expressed as the same
  support/edge/flight/landing option used on the upper platforms?
- What mechanics and route appear after a reliable Screen-1 rescue?
