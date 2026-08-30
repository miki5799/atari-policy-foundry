# Mechanics: montezumarevenge

> **Imported state.** The policy is a public-object closed-loop skill graph.
> Its coordinates and state thresholds were learned from bounded probes and are
> therefore stored under `policies/grounded/`.

## First-room skills

- **rule**: the start room must be decomposed into rope, ladder, floor-crossing and return skills rather than one open-loop macro
  - id: route.skill-graph
  - evidence: trace
  - confidence: high
  - source: frozen 500-point first-room artifact
- **rule**: a rope must be dismounted laterally before its endpoint; raw descent is fatal
  - id: rope.lateral-dismount
  - evidence: probe
  - confidence: high
  - source: bounded rope-action branches
- **rule**: the first skull crossing is robustest as release, one closing walk, one tap-jump and plain walking through the airborne arc
  - id: skull.tap-jump
  - evidence: probe
  - confidence: high
  - source: 3,816 public-distinct continuation search
- **rule**: sticky carry-over can partially execute the requested release, so the closing step must be omitted when visible collision intervals are already near
  - id: sticky.skull-release
  - evidence: trace
  - confidence: high
  - source: crossing failures after sticky release
- **rule**: collecting the first Key and opening its Barrier produces score 100 then 300 and exposes the next corridor
  - id: inventory.key-door
  - evidence: trace
  - confidence: high
  - source: ten complete frozen episodes
- **rule**: the Sword can be collected from the later room and is visible in public inventory as Sword_HUD
  - id: inventory.sword
  - evidence: trace
  - confidence: high
  - source: frozen artifact traces

## Skull-room extension

- **rule**: the torch-room upper-right platform is a safe passage into a ladder corridor
  - id: room.torch-exit
  - evidence: probe
  - confidence: high
  - source: one-action boundary counterexample
- **rule**: waiting at the upper ladder endpoint with Sword_HUD lets the first skull consume the sword for 2,000 points
  - id: skull.sword-contact
  - evidence: trace
  - confidence: high
  - source: search and held-out reward sequence
- **rule**: Sword_HUD disappearance or score 2,500 is the public cue to flee left before the second skull
  - id: skull.escape-cue
  - evidence: statistical
  - confidence: high
  - source: ten complete frozen episodes
- **rule**: three visible Ladder objects identify arrival in the next room and the current safe frontier
  - id: room.three-ladder-frontier
  - evidence: trace
  - confidence: high
  - source: frozen 2,500-point artifact

## Extraction caveats

- **rule**: Life HUD changes can lag or disappear, so recovery also waits for the public spawn pose
  - id: extract.recovery-pose
  - evidence: trace
  - confidence: medium
  - source: first-room recovery logic

## Open questions

- Build persistent named checkpoints at room entrances for search, then solve the
  three-ladder room without adding seed-specific branches.
