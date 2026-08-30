# Mechanics: bankheist

> **Imported state.** These rules were recovered from earlier object and RGB
> runs. Sources are summarized in `evidence/imported_results.json`. Reproduce a
> rule here before treating its old score as a result of this repository.

## Control and objectives

- **rule**: cardinal input moves the car about two screen pixels per policy decision
  - id: control.cardinal-step
  - evidence: trace
  - confidence: medium
  - scope: early towns under frameskip 4
  - source: historical RGB motion traces
- **rule**: contact with a visible bank starts a long robbery animation and awards the next bank value
  - id: bank.robbery
  - evidence: trace
  - confidence: high
  - source: three initial bank rewards at 10, 20 and 30
- **rule**: destroying a police car can spawn a replacement bank and makes continued bank collection possible
  - id: bank.replacement
  - evidence: trace
  - confidence: high
  - source: historical 50-point police kill followed by 40-point bank
- **rule**: leaving through the upper-right passage changes town only after the route reaches it
  - id: town.exit
  - evidence: trace
  - confidence: medium
  - source: historical complete traces; death/reset can resemble a town reset

## Pursuit and sticky actions

- **rule**: a turn requested too near a junction can be missed because sticky carry-over preserves the previous direction
  - id: sticky.late-turn
  - evidence: trace
  - confidence: high
  - source: repeated overshoot in closed-loop RGB routes
- **rule**: reversing after laying dynamite can drive the car back into its own blast
  - id: mine.reversal
  - evidence: trace
  - confidence: high
  - source: self-blast window following a leftward mine placement
- **rule**: entering a bank while police are close is dangerous because the car is immobile throughout the robbery animation
  - id: bank.freeze-risk
  - evidence: trace
  - confidence: high
  - source: converging police during the third-bank freeze
- **rule**: fixed local threat avoidance can become a safety wall that stops all bank progress
  - id: pursuit.safety-wall
  - evidence: statistical
  - confidence: high
  - source: historical cooldown variants scoring only the first three banks

## Extraction caveats

- **rule**: one-frame RGB bank detections disappear during whole-maze gray flashes and need temporal persistence
  - id: extract.rgb-bank-flash
  - evidence: trace
  - confidence: high
  - scope: historical RGB detector only
  - source: visible gray animation frames
- **rule**: object categories Player, Bank and Police were sufficient for the clone-free temporal parent
  - id: extract.object-core
  - evidence: statistical
  - confidence: high
  - source: object-only held-out IQM 131

## Open questions

- Which public object or geometry representation exposes traversable road
  topology without depending on the old RGB wall mask?
- Can the 424-IQM clone shield be compressed into value-aware options rather
  than per-state action imitation?
