# Mechanics: venture

Two views, and almost everything below is about the fact that neither of them
reports its own geometry. The object stream is the player, the hostiles, one
treasure and two HUD counters; there is no wall object anywhere except the four
electrified walls of the Wall Room, so the map has to be probed or learned.

## Bootstrap

- **rule**: `ALE/Venture-v5` is two views -- a hall patrolled by six Hallmonsters, and eight chambers, each holding one treasure and three hostiles of one kind
  - id: view.two
  - evidence: probe
  - confidence: high
  - source: `arcade.newenv --check`, then the hall flood-fill in `tools/mapper.py`
- **rule**: the hostile category names the chamber: Skeleton, Goblin, Serpant, Wall, TwoHeaded, Troll, Dragon, Spider. Level 1 opens Goblin, Skeleton, Serpant and Wall
  - id: view.identify
  - evidence: probe
  - confidence: high
  - source: `tools/mapper.py`, the categories seen on each door transition
- **rule**: the player is reported as a 1x2 dot in the hall and an 8x12 sprite in a chamber, and the two are different RAM registers; inside a chamber the second one is reported as `Shot` and is the arrow
  - id: extract.player
  - evidence: probe
  - confidence: high
  - source: `tools/probe3.py` -- only the 8x12 `Player` answers the stick in a chamber
- **rule**: taking a treasure pays 200 at level 1, and it is the only reward the controller has yet earned
  - id: score.treasure
  - evidence: probe
  - confidence: high
  - source: `tools/probe4.py`, the flood-fill's rewarded moves
- **rule**: a monster shot after the treasure is taken pays 100 and up
  - id: score.monster
  - evidence: manual
  - confidence: low
  - source: the instruction booklet; nothing in this run has fired an arrow

## Control

- **rule**: nothing responds for the first 15 decisions of an episode, nor for the first 13 after entering a chamber
  - id: control.animation
  - evidence: probe
  - confidence: high
  - source: `Probe.wait_for_control`; `tools/probe5.py` for the chamber
- **rule**: the first decision in a new direction moves nothing; after that the player travels about 1px per decision in x and 2 in y in the hall, and about 1.35 and 2.7 in a chamber
  - id: control.speed
  - evidence: probe
  - confidence: high
  - scope: measured on the hall's bottom corridor and the Goblin chamber
  - source: `tools/probe2.py`, `tools/probe5.py`
- **rule**: the eight actions are a plain 8-way stick and FIRE is orthogonal to it; every FIRE variant moves exactly as its non-FIRE twin
  - id: control.actions
  - evidence: probe
  - confidence: high
  - source: `Probe.action_effects(repeat=8)`

## Geometry

- **rule**: the level-1 hall is a fixed maze over x 0..159, y 25..181 with y odd, and it has eight doors -- two into each of the four chambers
  - id: hall.map
  - evidence: probe
  - confidence: high
  - source: `tools/mapper.py`, flood-filled with clone/restore and unioned over four seeds
  - scope: level 1 only; the hall is redrawn on later levels and nothing here has seen one
- **rule**: a door is a band a few pixels wide; crossing it in the door's own direction switches view and puts the player on the far side of that chamber's doorway
  - id: hall.doors
  - evidence: probe
  - confidence: high
  - source: `tools/mapper.py` -- the eight bands and their spawn points are embedded in `policies/warden.py`
- **rule**: a chamber is entered standing on its doorway; moving back across it returns to the hall next to the door used
  - id: room.exit
  - evidence: probe
  - confidence: high
  - source: `tools/probe4.py` flood-fill exits

## Death

- **rule**: contact with any hostile is fatal, and the reported boxes are the collision boxes -- a hall death has the Hallmonster box overlapping the player box on the impact frame
  - id: death.contact
  - evidence: trace
  - confidence: medium
  - source: `tools/deaths.py` over the probe panel
- **rule**: a death freezes the whole world -- player and hostiles alike -- and the emulator life counter drops 40 or more decisions later
  - id: death.freeze
  - evidence: trace
  - confidence: high
  - source: `tools/deathwindow.py`; the frostbite-style walk-back over the player alone lands inside the freeze, so attribution has to anchor on the world signature
- **rule**: standing in a chamber kills after about 85 decisions, and whatever does it is never reported -- on the impact frame the nearest reported hostile is 30 to 40px away
  - id: room.dwell
  - evidence: probe
  - confidence: medium
  - source: `tools/probe6.py`; the manual's Hallmonster-comes-in-after-you is the obvious candidate and it is not in the object stream inside a chamber
- **rule**: a chamber's hostiles only chase once the treasure is taken
  - id: room.chase
  - evidence: manual
  - confidence: low

## Extraction caveats

- OCAtari's Venture extractor writes a raw tuple into its own object list for
  the fourth Wall of room 3. The entry then breaks every later frame, not just
  its own; `arcade.object_env` replaces a malformed entry before each detect.
- A treasure is only reported while it sits at its resting row (the extractor
  gates each collectable on an exact y). A chamber with no treasure in the
  stream is not necessarily a looted chamber.
- The `Life` HUD object stops being drawn at zero and is absent, not zero.
  Use the emulator counter.
- Inside a chamber `Shot` is the arrow and `Player` is Winky; in the hall the
  roles are the other way round in RAM and only `Player` is reported.

## Open questions

- What does FIRE actually do, and is a shot monster worth 100? Nothing in this
  run has fired. `score.monster` is manual-only.
- Is `room.dwell` a timer, a Hallmonster walking in, or both? A probe that
  varies where in the chamber the player waits would separate them.
- The Wall Room's four electrified walls are the only reported geometry in the
  game, and one of the four is the tuple bug. Its treasure has never been taken.
- Everything under `hall.map` is level 1. What a level-2 hall looks like is
  unknown, and the controller falls back to learning walls by bumping.
