# Mechanics: seaquest

> **Format example, not inherited knowledge.** This is the world model left by
> a completed Seaquest run, kept to show what the fields look like once a file
> has been through a few counterexamples. A fresh session starts from
> `knowledge/_template/`; copying this in would hand the agent the answers.

Seeded from a completed run, kept as the worked example. Note the shape of how
it was actually acquired: four rules were probed before the first policy
existed, and the other sixteen were forced out one at a time by a failure the
policy was having. That is the intended pattern -- not an up-front survey.

## Bootstrap

- **rule**: the player box is 16x11 and moves exactly 4px per decision in x, in y, or both on a diagonal
  - id: control.grid
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects`, seed 10
- **rule**: contact with any non-diver object is fatal
  - id: death.cause
  - evidence: probe
  - confidence: high
  - scope: Shark, Submarine, EnemyMissile, SurfaceSubmarine
  - source: `forensics.classify` over five episodes
- **rule**: delivering six divers converts every remaining oxygen unit to points, then hands off six divers; this dominates the score
  - id: score.dominant
  - evidence: trace
  - confidence: high
  - source: delivery window, complete trace

## Geometry

- **rule**: player x is clamped to [21, 134]; y lies on the grid 46 + 4k with 46 the surface and 141 the floor
  - id: geometry.limits
  - evidence: probe
  - confidence: high
  - source: sustained-motion probe against both limits
- **rule**: hostiles and divers occupy four lanes at y = 69, 93, 117, 141
  - id: geometry.lanes
  - evidence: trace
  - confidence: high
  - source: y-histogram over a complete episode
- **rule**: a torpedo is emitted at y = player_y + 7, travels ~20px per decision, and only one may be in flight
  - id: geometry.torpedo
  - evidence: probe
  - confidence: high
  - source: fire probe across every player row

## Collision

- **rule**: contact is an inclusive AABB overlap of the two reported boxes
  - id: collision.aabb
  - evidence: trace
  - confidence: medium
  - scope: Shark, Submarine, EnemyMissile
  - exceptions: collision.patrol-box
  - anomaly: six frames survived a full reported-box overlap with Shark and were written off as noise; a `hitbox_scan` on Shark would settle whether its box is also smaller than reported
  - source: death frames where the player's top edge equalled a torpedo's bottom edge exactly
- **rule**: the SurfaceSubmarine's reported 8x11 box overstates its lethal rows; only player y <= 51 dies
  - id: collision.patrol-box
  - evidence: probe
  - confidence: medium
  - scope: SurfaceSubmarine
  - source: `Probe.hitbox_scan` holding each row while the patrol swept past -- single seed, worth repeating
- **rule**: after a fatal contact the player sprite freezes in place for ~8 decisions, then stops being drawn for ~14 more, while the rest of the world keeps moving
  - id: death.animation
  - evidence: probe
  - confidence: high
  - source: player position and life counter logged together across a death

## Scoring

- **rule**: oxygen pays 20 points/unit on the first delivery and +10 per later delivery; divers pay 50 each and +50 per later delivery
  - id: score.rates
  - evidence: trace
  - confidence: high
  - source: per-step reward during two consecutive deliveries
- **rule**: a kill pays 20-90, negligible against a 1500-6000 point delivery; combat is for path clearing, not score
  - id: score.combat
  - evidence: trace
  - confidence: high
  - source: reward attribution over complete episodes

## Resources and state machine

- **rule**: oxygen holds 64 units and drains one per 8 decisions underwater; it does not drain at y = 46
  - id: oxygen.drain
  - evidence: probe
  - confidence: high
  - source: oxygen trace while parked at the surface
- **rule**: touching y = 46 is always a restock: it refills oxygen and charges one carried diver, is fatal with an empty hold unless the tank is already full, and freezes the sub for the whole refill
  - id: surface.restock
  - evidence: probe
  - confidence: high
  - source: surfacing probes at cargo 0/1/3 and at full vs partial oxygen
- **rule**: the restock freeze runs at 2 oxygen units per step; a six-diver delivery additionally spends 4 steps per diver
  - id: surface.freeze-length
  - evidence: trace
  - confidence: high
  - source: delivery window
- **rule**: a sticky repeat of an upward request can carry the sub onto the surface on its own, triggering an unwanted restock or death
  - id: sticky.ascent
  - evidence: trace
  - confidence: high
  - source: two shallow-death windows; the two largest repairs of the run

## Difficulty ramp

- **rule**: each completed delivery speeds the wave up: sharks and submarines run 2px/decision in wave one and 6px by the fifth; torpedoes reach 9px
  - id: ramp.speed
  - evidence: statistical
  - confidence: high
  - source: peak observed speed bucketed by delivery count
- **rule**: a SurfaceSubmarine begins patrolling y = 45 after the second delivery, moving right-to-left at ~1px/decision and wrapping near x = 160
  - id: ramp.patrol
  - evidence: trace
  - confidence: high
  - source: complete trace after the second delivery

## Extraction caveats

- **rule**: the HUD `Lives` object stops being drawn at zero, undercounting deaths 2 to 4; use the emulator life counter via `env.telemetry()`
  - id: extract.hud-lives
  - evidence: probe
  - confidence: high
  - source: `ale.lives()` compared against the HUD object across an episode
- **rule**: the emulator life counter drops on the decision of the fatal contact itself, so no walk-back is needed to attribute a death
  - id: extract.lives-timing-v1
  - evidence: probe
  - confidence: medium
  - status: superseded
  - superseded-by: extract.lives-timing
  - source: world-motion log at the drop -- the error was reading *any* object's motion as proof the player was still alive, when only the player freezes
- **rule**: the life counter drops ~23 decisions after the fatal contact, once the freeze and the sprite-absent run are both over; attribution must walk back over both
  - id: extract.lives-timing
  - evidence: probe
  - confidence: high
  - source: player position and life counter logged together, seed 10
- **rule**: SurfaceSubmarine x reads 0 during the death freeze, which is a sentinel and not a position
  - id: extract.patrol-sentinel
  - evidence: trace
  - confidence: high
  - source: death-window frames
- **rule**: the supplied exponential velocity filter lags a freshly spawned track by up to 10px over 4 decisions and reports spurious vertical drift for lane-locked objects; a one-step difference with per-category caps is better
  - id: extract.velocity
  - evidence: statistical
  - confidence: high
  - source: 4-step prediction error, ~50k observations

## Open questions

- The residual empty-hold surface deaths after the ascent guard were never
  attributed to a mechanism.
- Whether `collision.aabb` also needs a scope exception for Shark; see its
  recorded anomaly.
