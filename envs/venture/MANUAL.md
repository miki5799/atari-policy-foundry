# venture: manual

The game's own text (Atari 2600 *Venture*, Atari/Exidy), condensed from the
instruction booklet. Approximate about geometry and timing, and largely silent
about the exact scoring weights — it says "and up" where a number is wanted.

## The story

You are Winky, a smiling round adventurer armed with a bow. You are exploring a
dungeon: a hall patrolled by monsters, opening onto chambers, each chamber
holding one treasure. Grab the treasures, keep your distance, and go deeper.

## Controls

Move the Control Stick in any of the eight directions to move Winky through the
hall and the chambers. Winky's bow points the way he is moving; press the red
button to shoot an arrow in that direction.

## Play

- The dungeon level is a **hall** with several **chambers** opening off it. You
  enter a chamber by walking into its doorway.
- Each chamber holds one **treasure** and its own **monsters**. Take the
  treasure by walking onto it.
- Once you have taken a chamber's treasure you cannot go back into that
  chamber. A chamber whose treasure you have *not* taken can be re-entered.
- When you have grabbed the treasure from every chamber, you go down to the
  next dungeon level. The monsters get faster and the points get bigger.

## What kills you

- **If Winky even touches a monster — living or dead — he is eliminated.** A
  monster you have shot still lies there, and it is still fatal to touch.
- **Hallmonsters** patrol the hall. Arrows cannot hurt, stop or slow them in any
  way. If Winky stays too long in any chamber, a Hallmonster will come in after
  him.
- The **Wall Room** is a chamber whose walls are electrified and move. You cannot
  shoot in the Wall Room; getting the treasure out is a matter of timing.
- Winky starts with four lives (one in play, three in reserve). The game ends
  when the last one is gone.

## Scoring

| | |
|---|---|
| Treasure | 200 points and up |
| Monster shot | 100 points and up — **only after you have the treasure** |

Point values increase the deeper into the dungeon you go.

## The manual's own tip

> Seize the treasure, then rack up a high score by shooting away at the
> monsters.

## Difficulty switches

The booklet's four skill levels are set by the console's A/B switches; skill 1
is the easiest. ALE exposes this as the ROM's difficulty/mode setting, and this
environment does not touch it — it runs the default.
