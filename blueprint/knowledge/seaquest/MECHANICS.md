# Mechanics: seaquest

Seeded from a completed run. Kept as the worked example of the required format
and depth. Everything here was established by probe or complete trace, not read
off the manual.

## Geometry

- **rule**: the player box is 16x11 and moves exactly 4px per decision in x, in y, or both on a diagonal
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects`, seed 10
- **rule**: player x is clamped to [21, 134]; y lies on the grid 46 + 4k with 46 the surface and 141 the floor
  - evidence: probe
  - confidence: high
  - source: sustained-motion probe against both limits
- **rule**: hostiles and divers occupy four lanes at y = 69, 93, 117, 141
  - evidence: trace
  - confidence: high
  - source: y-histogram over a complete episode

## Collision

- **rule**: contact is an inclusive AABB overlap of the reported boxes and is always fatal
  - evidence: trace
  - confidence: medium
  - source: death frames where the player's top edge equalled a torpedo's bottom edge exactly
- **rule**: the SurfaceSubmarine's reported 8x11 box overstates its lethal rows; only player y <= 51 dies
  - evidence: probe
  - confidence: medium
  - source: `Probe.hitbox_scan` holding each row while the patrol swept past, single seed
- **rule**: after a fatal contact the world freezes for 8-14 decisions and the player sprite is still drawn
  - evidence: probe
  - confidence: high
  - source: rollout survival tests inverted when the horizon was shorter than the freeze

## Scoring

- **rule**: delivering six divers converts every remaining oxygen unit to points, then hands off six divers; this dominates the score
  - evidence: trace
  - confidence: high
  - source: delivery window, complete trace
- **rule**: oxygen pays 20 points/unit on the first delivery and +10 per later delivery; divers pay 50 each and +50 per later delivery
  - evidence: trace
  - confidence: high
  - source: per-step reward during two consecutive deliveries
- **rule**: a kill pays 20-90, which is negligible against a 1500-6000 point delivery; combat is for path clearing, not score
  - evidence: trace
  - confidence: high
  - source: reward attribution over complete episodes

## Resources and state machine

- **rule**: oxygen holds 64 units and drains one per 8 decisions underwater; it does not drain at y = 46
  - evidence: probe
  - confidence: high
  - source: oxygen trace while parked at the surface
- **rule**: touching y = 46 is always a restock: it refills oxygen and charges one carried diver, is fatal with an empty hold unless the tank is already full, and freezes the sub for the whole refill
  - evidence: probe
  - confidence: high
  - source: surfacing probes at cargo 0/1/3 and at full vs partial oxygen
- **rule**: the restock freeze runs at 2 oxygen units per step; a six-diver delivery additionally spends 4 steps per diver
  - evidence: trace
  - confidence: high
  - source: delivery window
- **rule**: a sticky repeat of an upward request can carry the sub onto the surface on its own, triggering an unwanted restock or death
  - evidence: trace
  - confidence: high
  - source: two shallow-death windows; the two largest repairs of the run

## Difficulty ramp

- **rule**: each completed delivery speeds the wave up: sharks and submarines run 2px/decision in wave one and 6px by the fifth; torpedoes reach 9px
  - evidence: statistical
  - confidence: high
  - source: peak observed speed bucketed by delivery count
- **rule**: a SurfaceSubmarine begins patrolling y = 45 after the second delivery, moving right-to-left at ~1px/decision and wrapping near x = 160
  - evidence: trace
  - confidence: high
  - source: complete trace after the second delivery

## Object-extraction caveats

- **rule**: the HUD `Lives` object stops being drawn at zero, undercounting deaths 2 to 4; use the emulator life counter via `env.telemetry()`
  - evidence: probe
  - confidence: high
  - source: `ale.lives()` compared against the HUD object across an episode
- **rule**: the emulator life counter drops on the decision of the fatal contact itself; the explosion freeze follows it, so no walk-back is needed to attribute a death
  - evidence: probe
  - confidence: high
  - source: lives and world-motion logged together across a death, seed 0
- **rule**: ordinary play contains isolated single decisions on which no object moves, so a naive "walk back to the last moving frame" can misattribute a death by several steps
  - evidence: probe
  - confidence: high
  - source: world-motion log, ~1 stalled frame in 8
- **rule**: SurfaceSubmarine x reads 0 during the death freeze, which is a sentinel and not a position
  - evidence: trace
  - confidence: high
  - source: death-window frames
- **rule**: the supplied exponential velocity filter lags a freshly spawned track by up to 10px over 4 decisions and reports spurious vertical drift for lane-locked objects; a one-step difference with per-category caps is better
  - evidence: statistical
  - confidence: high
  - source: 4-step prediction error, ~50k observations

## Open questions

- Six full-overlap survivals against `Shark` remain unexplained by the AABB rule
  and were written off as noise; a `hitbox_scan` on `Shark` would settle whether
  its collision box is also smaller than reported.
- The residual empty-hold surface deaths after the ascent guard were never
  attributed to a mechanism.
