# Mechanics: pitfall

> **Imported state.** The strongest historical policy used RGB-derived geometry
> and a long scene counter. Its object port is intentionally labelled grounded
> and remains unvalidated here.

## Control and route

- **rule**: holding FIRE does not repeatedly jump; a new jump needs a visible press/release edge
  - id: control.fire-edge
  - evidence: trace
  - confidence: high
  - source: sustained LEFTFIRE and periodic-pulse probes
- **rule**: period-8 leftward fire pulses survived complete sticky episodes on four historical search seeds
  - id: control.safe-pulse
  - evidence: statistical
  - confidence: high
  - scope: survival baseline, not treasure collection
  - source: four 27,000-decision runs
- **rule**: a surface wrap is route progress and increments a policy-owned scene counter
  - id: route.surface-wrap
  - evidence: trace
  - confidence: high
  - source: player x discontinuities in the route atlas
- **rule**: an underground scene advances farther through the circular map than one surface scene
  - id: route.underground-shortcut
  - evidence: manual
  - confidence: high
  - source: game instructions

## Obstacles and skills

- **rule**: DOWN releases Harry from a caught vine; release on the leftward swing preserves forward momentum
  - id: vine.release
  - evidence: trace
  - confidence: high
  - source: motion-history release traces
- **rule**: underground progress stalls at walls until Harry aligns with a visible stair and climbs UP
  - id: ladder.exit
  - evidence: trace
  - confidence: high
  - source: historical ladder diagnostics
- **rule**: some wide blue ponds require synchronizing with a vine, while a no-vine crocodile pond requires phase-timed jump pulses
  - id: water.modes
  - evidence: statistical
  - confidence: medium
  - scope: early historical leftward route
  - source: wide-pit and crocodile sweeps
- **rule**: closing pits can be invisible while closed and require remembering their last observed opening before crossing
  - id: pit.closing-phase
  - evidence: trace
  - confidence: high
  - source: historical scenes 3, 17, 24, 25, 27 and later variants
- **rule**: compact hazards and fire/log sprites need different jump trigger distances from open pits
  - id: obstacle.trigger-class
  - evidence: statistical
  - confidence: medium
  - scope: grounded route controller
  - source: targeted RGB threshold sweeps
- **rule**: walking rather than jumping into a nearby treasure is necessary because indiscriminate pulses can leap over it
  - id: treasure.walk
  - evidence: trace
  - confidence: high
  - source: first +2,000 treasure collection

## Extraction caveats

- **rule**: the HUD life object reports spare lives and disappears before the final life loss
  - id: extract.spare-lives
  - evidence: trace
  - confidence: high
  - source: historical object-only death audit
- **rule**: RGB floor gaps and crocodile phase do not have a demonstrated one-to-one mapping to current OCAtari boxes
  - id: extract.object-port-gap
  - evidence: assumed
  - confidence: low
  - anomaly: the grounded object port has not been replayed
  - source: porting audit

## Open questions

- Reproduce how `Pit`, `StairPit`, `Waterhole`, `Crocodile`, `Rope` and `Stair`
  boxes map to the old visual skill predicates.
- Replace the historical scene exception chain with a compact location graph
  only after the 9.5k capability is reproduced.
