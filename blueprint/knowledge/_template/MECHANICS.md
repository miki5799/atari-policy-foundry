# Mechanics: <game>

The world model. **This file persists across sessions and is the main thing a
later session inherits.** It accumulates; it should rarely need rewriting.

Every rule carries an evidence tag and a confidence. `python -m arcade.mechanics
knowledge/<game>/MECHANICS.md` checks the format. Rules still marked `assumed`
or `low` are where the next counterexample usually lives.

Evidence: `probe` (clone experiment) | `trace` (read from complete frames) |
`statistical` (bounded from many frames) | `manual` (stated in the game text,
not yet verified) | `assumed` (guessed; owed a probe).

## Geometry

- **rule**: <the player box is WxH and moves N px per decision on axis A>
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects` at seed 0

## Collision

- **rule**: <what contact is fatal, and with which box>
  - evidence: probe
  - confidence: high
  - source: `Probe.hitbox_scan` / `collision_envelope`

## Scoring

- **rule**: <what actually pays, and how much relative to everything else>
  - evidence: trace
  - confidence: high
  - source: <trace window>

## Resources and state machine

- **rule**: <timers, fuel, cargo, level transitions, immobile phases>
  - evidence: probe
  - confidence: high
  - source: <probe>

## Difficulty ramp

- **rule**: <what changes as the game progresses, measured>
  - evidence: statistical
  - confidence: medium
  - source: <measurement>

## Object-extraction caveats

- **rule**: <categories whose reported box is not the collision box, sentinel
  coordinates, tracks that churn>
  - evidence: probe
  - confidence: high
  - source: <probe>

## Open questions

- <rule you need but have not established, and the probe that would settle it>
