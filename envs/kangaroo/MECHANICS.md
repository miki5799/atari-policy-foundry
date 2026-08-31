# Mechanics: kangaroo

The world model. **Persists across sessions.** Coordinates are screen pixels;
`y` grows downward. One decision is one frameskip-4 step.

## Geometry and movement

- **rule**: The player sprite is 8x24 and stands with its top edge exactly 24px
  above the top edge of the Platform it rests on, so each Platform implies a
  "stand row" at `platform.y - 24`.
  - id: geom.stand-row
  - evidence: probe
  - confidence: high
  - source: every screen; player at y=148 on the y=172 platform, y=100 on 124.

- **rule**: Walking moves ~1.15px per decision in either direction. UP is a
  jump, DOWN is a duck (the sprite's top drops 8px and stays), FIRE is a punch.
  Diagonals combine a jump with a walk. Only the eight joystick directions and
  FIRE do anything; the `*FIRE` compound actions read as no-ops.
  - id: move.primitives
  - evidence: probe
  - confidence: high
  - source: `action_effects(repeat=8)` after `wait_for_control` (35 decisions).

- **rule**: A jump's arc peaks 16px above the stand row but only ever *rests*
  16px or 8px above it -- landing on a log two steps up does not happen. The
  arc lasts about 9 decisions and plateaus for up to two of them at heights
  that are real stand rows elsewhere on the screen.
  - id: move.jump-arc
  - evidence: probe
  - confidence: high
  - source: hold UP at x=32 vs x=56 on screen 2's bottom row, then NOOP to rest.

- **rule**: A jump requested too soon after the previous landing does not lift;
  the player simply keeps walking in the diagonal's direction.
  - id: move.jump-cooldown
  - evidence: probe
  - confidence: medium
  - source: the same launch x leapt from a settled stand and walked off the log
    when re-issued a few decisions after landing.

- **rule**: Climbing is holding UP inside a Ladder's column. At the top the
  player is only half mounted for several decisions: a sideways input there
  slides it back down the ladder.
  - id: move.ladder
  - evidence: probe
  - confidence: high

- **rule**: A Super Leap across a gap has a launch window one to three pixels
  wide, sited at the log's far edge, and its position relative to the reported
  edge is not the same on two different logs. Measured with a plain held
  diagonal: on the log spanning x 16..48 it lands from x=38 and x=40 and dies
  from x=36; on the log spanning x 56..76 it lands from x=69, 70, 71 and dies
  from x=67. Both windows sit about 4px short of the furthest x the player can
  stand at, which is `a1 - 3` on one log and `a1 - 4` on the other.
  - id: move.super-leap-window
  - evidence: probe
  - confidence: high
  - anomaly: no offset from the *reported* span fits both logs, so the reported
    edge is not the edge the leap is measured from.

- **rule**: Missing a leap is a death, not a fall back to the row below: the
  player descends through every platform to y=180 and the life is lost.
  - id: geom.gap-is-fatal
  - evidence: probe
  - confidence: high

- **rule**: The small logs of screens 2 and 3 do not block movement from below
  or from the side -- the player walks straight through them along the bottom
  row and is only ever placed on top of one by landing on it.
  - id: geom.logs-are-one-sided
  - evidence: probe
  - confidence: high

## Hazards

- **rule**: A FallingCoconut drops down a fixed column at 4px per decision and
  passes through every platform. The column is the one the player is standing
  in when the coconut is released, so a stationary player is always hit.
  - id: hazard.falling-column
  - evidence: probe
  - confidence: high
  - source: idle from reset -> a coconut falls at exactly the spawn column x=23
    and kills at step ~108.

- **rule**: A falling coconut directly overhead cannot be punched. Every FIRE
  timing from 12 decisions before contact to 4 died; the only survivor was a
  sideways step of >=7px out of the column.
  - id: hazard.falling-unpunchable
  - evidence: probe
  - confidence: high

- **rule**: Before it falls, a coconut zig-zags rightward along the top of the
  screen with y cycling 9/17/25 and x rising 2px per two decisions. That phase
  is harmless; only the monotone descent matters.
  - id: hazard.coconut-entry
  - evidence: trace
  - confidence: medium

- **rule**: Monkeys enter from a holding pen at x=152 (outside the 16..144
  playfield), descend, then walk along a stand row. Contact anywhere is fatal.
  Sprites are bottom-aligned with the player, so "on my row" is
  `obj.y + obj.height == player.y + 24`.
  - id: hazard.monkey-row
  - evidence: probe
  - confidence: high

## Scoring

- **rule**: Fruit is 100 and is collected by overlapping it. Some fruit rests
  on a row and is walked into; some hovers 16px up and needs a jump.
  - id: score.fruit
  - evidence: probe
  - confidence: high

- **rule**: Punching a monkey pays 200 and removes it. The punch has a reach
  and a wind-up, so it has a band and not a threshold: thrown when the monkey
  is 10-14px away it kills that monkey and often the one behind it; FIRE held
  from 16-20px away, or first thrown at 4-6px, is a death.
  - id: score.punch-band
  - evidence: probe
  - confidence: high
  - source: single-pulse trigger scan against a monkey walking in along a row.

- **rule**: The punch goes where the player is facing (`Player.orientation`).
  A throw issued on the decision after a sidestep faces the wrong way and
  misses. Turning first was worth IQM 13822 -> 30200.
  - id: score.punch-facing
  - evidence: probe
  - confidence: high

- **rule**: Reaching the Child ends the screen and pays the remaining bonus
  timer -- 1500 for a screen-1 route taking about 420 decisions -- then resets
  the timer to 2000 and loads the next screen.
  - id: score.rescue
  - evidence: probe
  - confidence: high

- **rule**: The bonus timer starts at 2000 and a turn lasts about 1310
  decisions; running it out costs a life without paying anything. This, not
  hazards, is what ends most lives for a policy that farms.
  - id: score.timer
  - evidence: trace
  - confidence: high

- **rule**: One extra life arrives at 20,000 points, as the manual says.
  - id: score.bonus-life
  - evidence: trace
  - confidence: high
  - source: lives 1->2 at exactly score 20000.

- **rule**: Monkey income is arrival-limited, not throughput-limited: episode
  return was identical for punch cadences of 9, 11 and 13 decisions and for
  every station position along the log. Total return is therefore fixed by how
  many turns the episode gets, which is fixed by the timer and the life count.
  - id: score.arrival-limited
  - evidence: statistical
  - confidence: high
  - source: `compare --grid` over REFRACTORY and FARM_INSET, 5 seeds, stdev ~0.

## Extraction caveats

- The `Time` HUD reads correctly from 2000 down to about 1000 and then stops
  being legible -- it reports single digits like 9, 8, 4. Its one reliable
  signal below that is that it has jumped *up*, which means a fresh turn.
- `Lives` is reported with a nonsense width (e.g. 2036) and is not a life
  count. Use the emulator's counter for measurement.
- A Monkey parked at x>=148 is in the off-screen pen, not on the playfield.
  Monkeys also appear at absurd y (e.g. 1029) between spawns.
- A jump arc's plateau sits at y values that are genuine stand rows for logs
  elsewhere on the screen, so "player.y matches a row" is not "player is
  standing". Standing needs at least ~5px of the 8px-wide player over the log,
  and even that reads a landing 3px early.
- Ladder objects are 35px tall on screen 1 and only 4px tall on screens 2 and
  3; the one thing that generalises is that a ladder's centre sits in the 24px
  band directly above the platform it leaves.

## Open questions

- **The bell.** The manual says jumping to touch the bell replaces picked fruit
  with more valuable fruit (200/400/800). Scanning x from 78 to 110 on the row
  below screen 1's Bell at (93,36), jumping to a top edge of y=36 -- which
  overlaps the reported bell box -- produced no reward and no change to the
  Fruit list. Either the reported Bell box is not where the bell is, or it
  needs a state the probe did not have (all fruit already picked?). This is
  the largest untested line of the scoring table: three rings would take a
  screen's fruit from 300 to 4500.
- **The Super Leap window.** `move.super-leap-window` has no offset that fits
  both measured logs. The probe that would settle it: for each log on screen 2,
  walk right until the player stops advancing, record that x, then scan leaps
  from x_max-6 to x_max. If "x_max - 4" holds across all of them, screens 2 and
  3 become routable and the timer stops being the binding constraint.
- Whether screens 2 and 3 differ between levels, and whether the level-2
  versions of screen 1 are still routable by the same ladder rule.
