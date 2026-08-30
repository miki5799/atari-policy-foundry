# Mechanics: hero

> **Imported state.** The object policy is relational and closed-loop; the
> higher-scoring macro is kept separately as a grounded timing program.

## Control and interaction

- **rule**: sustained directional FIRE both moves and cuts or attacks in the facing direction
  - id: control.move-fire
  - evidence: trace
  - confidence: high
  - source: first-wall and creature probes
- **rule**: DOWN places dynamite and the blast can open otherwise solid walls
  - id: control.dynamite
  - evidence: trace
  - confidence: high
  - source: historical levels 3--5 routes
- **rule**: touching a visible EndNPC rescues the miner and begins a large score-count animation before the next level
  - id: rescue.transition
  - evidence: trace
  - confidence: high
  - source: repeated miner rescues
- **rule**: miner rescue pays at least 1,000 plus remaining resource bonuses
  - id: rescue.reward
  - evidence: trace
  - confidence: high
  - source: historical score transitions

## Geometry and planning

- **rule**: bottom Wall intervals expose traversable floor gaps when their horizontal separation is at least the player's width
  - id: geometry.floor-gaps
  - evidence: trace
  - confidence: high
  - source: object-policy gap planner
- **rule**: when aligned over a floor gap, releasing horizontal intent permits gravity-driven descent
  - id: geometry.gap-descent
  - evidence: trace
  - confidence: high
  - source: second-rescue repair
- **rule**: enemy occupancy of a candidate gap predicts a dangerous descent and should rank that gap behind a clear one
  - id: danger.gap-occupancy
  - evidence: probe
  - confidence: high
  - source: equal 500-step two-gap clone branches
- **rule**: enemies near the player's horizontal band can be killed by firing toward their relative x position
  - id: combat.band
  - evidence: trace
  - confidence: medium
  - source: retained object-policy repair

## Grounded route evidence

- **rule**: a reward-synchronized five-level macro completed four miners and reached 14,810 on five sticky validation seeds
  - id: route.macro-frontier
  - evidence: statistical
  - confidence: high
  - scope: historical RGB contract; timing-grounded
  - source: validation seeds 200--204
- **rule**: the object-only relational planner reliably rescues three miners before a level-4 wall/lamp/enemy stall
  - id: route.object-frontier
  - evidence: statistical
  - confidence: high
  - source: ten held-out returns, mean 11,480

## Extraction caveats

- **rule**: current object categories sufficient for the relational artifact are Player, Wall, Enemy and EndNPC
  - id: extract.core
  - evidence: statistical
  - confidence: high
  - source: frozen object-only policy

## Open questions

- Resolve the level-4 continuous-wall state with a local reachability model or a
  bounded search teacher; avoid more global timing constants unless they extend
  the grounded frontier.
