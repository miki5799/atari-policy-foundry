# Game modifications, illustrated

What the main JAXtari mods change, shown with paired screenshots, for Seaquest,
Frostbite, Kangaroo, Donkey Kong, Ms. Pac-Man and Montezuma's Revenge. King Kong
and Asterix have no mods in JAXtari. Which mods are meaningful variants for our
policies, and why, is in [configs/games/MODS.md](../../configs/games/MODS.md).

JAXtari lists each game's mods on its environment pages
(`docs/source/introduction/Environments/<game>.rst`); the lists are incomplete
(Donkey Kong's and Seaquest's are empty), and what a mod does is described only in
its plugin class. The descriptions below follow the plugin code at our pinned fork
commit, [`src/jaxtari/games/mods/`](https://github.com/miki5799/JAXAtari/tree/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods),
and what the learner observes was checked in the harness observation.

**Reading the figures.** Each panel is the same episode (seed 0, the same scripted
actions, no startup NOOPs, no sticky actions) with a different mod, so panels
differ only by their mod. A solid box marks what a panel shows where it differs
from the first panel; a dashed box marks what only the first panel shows there,
something the mod moved away or removed. A trail panel overlays a window of
frames, older ones fainter. [`figures.py`](figures.py) renders them:
`.venv/bin/python docs/mods/figures.py [seaquest/lanes ...]`.

## Seaquest

Mods in [`seaquest_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/seaquest/seaquest_mod_plugins.py).
The submarine dives and then waits.

![Seaquest lane mods](seaquest/lanes.png)

- `shift_lanes` moves the enemy lanes and their torpedo rows 10 px down.
- `inverted_lanes` reverses each lane's direction of travel, so enemies enter from
  the other side.
- `random_spawns` gives sharks, submarines and divers a random height within
  their lane band when they spawn, kept until they leave.

![Seaquest enemy speed](seaquest/speed.png)

`slower_enemies` halves the enemies' horizontal speed; `faster_enemies` adds about
0.5 px per frame to enemies and their torpedoes. Because spawning depends on
enemies leaving the screen, later waves also differ (here submarines appear
earlier with `faster_enemies`).

![Seaquest no enemy torpedoes](seaquest/torpedoes.png)

`no_enemy_torpedoes` removes enemy torpedoes every step; collisions with enemies
stay lethal.

![Seaquest tiny divers](seaquest/tiny_divers.png)

`tiny_divers` shrinks the divers' sprite and hitbox; the observation reports them
4 × 5 px instead of 8 × 11.

## Frostbite

Mods in [`frostbite_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/frostbite/frostbite_mod_plugins.py).

![Frostbite igloo](frostbite/igloo.png)

`left_igloo` builds the igloo, and places its door, at the left of the shore
instead of the right. The player hops between the floes to add blocks. The
observation does not show where the igloo is, only its progress
(`IglooProgress`), so a policy cannot see that the goal moved.

![Frostbite ice](frostbite/ice.png)

`static_aligned_ice` stops the floes, aligned and centred; `static_misaligned_ice`
stops them all at x = 68, off centre.

![Frostbite enemies](frostbite/enemies.png)

`no_enemies` removes the bear, geese, crabs and clams but keeps the fish: here a
goose's slot holds a fish, observed as `Fish`. `early_bear` brings the polar bear
from level 1 instead of later levels; standing still on the shore, the player in
this run loses its three reserve lives to it within 250 decisions.

## Kangaroo

Mods in [`kangaroo_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/kangaroo/kangaroo_mod_plugins.py).

![Kangaroo ladders](kangaroo/ladders.png)

`invert_ladders` mirrors the ladders, and the bell, horizontally; `center_ladders`
puts every ladder at x = 76; `four_ladders` adds a fourth ladder at the right of
the second floor. The observation's `Ladder` objects move with them.

![Kangaroo start](kangaroo/start.png)

`spawn_on_second_floor` starts the mother kangaroo on the bell's floor, one below
the joey, instead of the bottom floor.

![Kangaroo no monkey](kangaroo/no_monkey.png)

`no_monkey` disables the monkeys that climb down the right and throw coconuts; the
coconut dropped from above stays.

![Kangaroo lethal flame](kangaroo/lethal_flame.png)

`lethal_flame` draws the bell as a flame and makes touching it lethal. The
observation still reports a `Bell` with the same box, so the change is visible in
the pixels only. It is shown as an example of MODS.md's group 3, not as a
candidate variant.

`high_thrown_coconuts` makes monkeys always throw at head height; in a 355-decision
episode without input it produced no difference, so it has no figure.

## Donkey Kong

Mods in [`donkeykong_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/donkeykong/donkeykong_mod_plugins.py).

![Donkey Kong ladders](donkeykong/ladders.png)

`shifted_ladders` replaces the ladder table of both levels; `center_ladders` moves
ladders inward toward the centre. **The observation does not follow:** its
`Ladder` objects come from JAXtari's fixed `OBS_LADDER_BOXES_LEVEL_1/2`, so with
either mod the learner observes the original ladders while the game draws and uses
the moved ones.

![Donkey Kong start](donkeykong/start.png)

`start_top_platform` starts Mario on the girder just below Kong's, at the right.

![Donkey Kong barrels](donkeykong/barrels.png)

`aggressive_barrels` doubles barrel speed (2 px per frame) and raises the chance a
barrel rolls down a ladder from 0.14 to 0.35 in the first round (0.36 to 0.60 in
the second); in this run a barrel reaches Mario. `no_barrels` turns barrels off.

## Ms. Pac-Man

Mods in [`mspacman_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/mspacman/mspacman_mod_plugins.py).

![Ms. Pac-Man mazes](mspacman/mazes.png)

`set_maze_2`, `set_maze_3` and `set_maze_4` start the game in another maze and
return to it after every cleared level, so the whole episode stays in that maze.
The observation's `Wall` objects change with it; the bonus fruit changes too.

![Ms. Pac-Man ghosts](mspacman/ghosts.png)

Ghost paths over decisions 100–200 while Ms. Pac-Man stands still.
`no_start_delay` removes the 260-frame ready delay, so ghosts leave the house at
once. `only_2_ghost` keeps two randomly chosen ghosts and jails the other two.
`random_ghost_navigation` replaces chase and scatter with random movement.

## Montezuma's Revenge

Mods in [`montezuma_revenge_mod_plugins.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/montezuma_revenge/montezuma_revenge_mod_plugins.py)
and, for custom rooms, [`custom_rooms.py`](https://github.com/miki5799/JAXAtari/blob/d48cd0b07f91b110f9788b81541ce46629fed32e/src/jaxtari/games/mods/montezuma_revenge/custom_rooms.py).

![Montezuma's Revenge start](montezumarevenge/start.png)

`start` switches to JAXtari's custom room set and begins in its room 5, which has
two skulls and no ladders. (Its docstring, copied from `sword_kill_bonus`,
describes a sword bonus; the code sets `CUSTOM_ROOMS` and `INITIAL_ROOM_ID`.)

![Montezuma's Revenge skull](montezumarevenge/skull.png)

`center_bouncing_skull` takes the single rolling skull of a room, fixes it at the
centre and makes it bounce in place. `no_enemies` removes the current room's
enemies after each step (the first frame still shows the skull).

![Montezuma's Revenge fast player](montezumarevenge/fast_player.png)

`fast_player` sets the player speed to 2. Four decisions into climbing down the
first ladder, the faster player is already at its foot: it climbs 8 instead of 4 px
per decision. Walking speed is not exercised here; on the conveyor below, the
conveyor carries both at 2 px per decision.
