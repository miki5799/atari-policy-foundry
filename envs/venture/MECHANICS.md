# Mechanics: venture

> **Imported state.** Object and RGB runs agreed that room identity, doorway
> state and return-to-hall events are the missing control state.

## Hall and rooms

- **rule**: Hallmonsters appear in the hall and provide a public hall-versus-room discriminator
  - id: location.hall
  - evidence: trace
  - confidence: high
  - source: historical object-only policy
- **rule**: entering a room creates an approximately 20-decision settling interval during which movement is ineffective or dangerous
  - id: room.entry-freeze
  - evidence: trace
  - confidence: high
  - source: repeated room-entry traces
- **rule**: room treasures use category names ending in _Collectable and award positive return when reached
  - id: treasure.category
  - evidence: trace
  - confidence: high
  - source: object-only diagnostic repair
- **rule**: returning a collected treasure to the hall is distinct from merely touching it
  - id: treasure.bank
  - evidence: trace
  - confidence: high
  - source: thirteen historical held-out room/hall returns

## Navigation and danger

- **rule**: direct treasure chase can cross a room enemy; projected enemy clearance converts the first room from death to a 200-point return
  - id: room.enemy-clearance
  - evidence: probe
  - confidence: high
  - source: matched clone branch at historical seed 0 step 583
- **rule**: the first lower-left chamber can be exited alive by moving right, up and right after collection
  - id: route.room-one-exit
  - evidence: trace
  - confidence: high
  - scope: grounded three-room route
  - source: historical RGB frontier
- **rule**: the second chamber exit required two eight-decision settle windows with y alignment near its doorway
  - id: route.room-two-settle
  - evidence: statistical
  - confidence: medium
  - scope: grounded three-room route
  - source: settle-length sweep 4/8/12/20
- **rule**: the third chamber can be collected and exited by a closed coordinate-feedback loop along its corridors
  - id: route.room-three
  - evidence: trace
  - confidence: medium
  - scope: grounded three-room route
  - source: historical seed-0 route traces

## Extraction caveats

- **rule**: a flat action classifier fit teacher labels but disagreed on student-induced states and retained no matched-seed teacher gain
  - id: distill.aliasing
  - evidence: statistical
  - confidence: high
  - source: 900-label DAgger run
- **rule**: the final terminal life loss can be missed when the Life HUD object disappears
  - id: extract.life-hud
  - evidence: trace
  - confidence: high
  - source: historical complete episodes

## Open questions

- Establish a reusable room/location belief and solve the fourth room rather
  than adding more flat action labels.
