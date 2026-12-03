# Game manuals

Each game folder holds `game.json`, a `GAME.md` manual and a `SCHEMA.md`
observation schema. Capsules pass `GAME.md` and `SCHEMA.md` to the learner
unchanged. The manuals are prior information about the original console game,
not measurements of the JAXtari implementation, and contain no policies or run
findings. Original-console claims may differ from the running game.

## Sources

Every manual is the AtariAge transcription of the original booklet, served as
plain text or HTML at `https://www.atariage.com/2600/manuals_old/<page>.html`.
The current AtariAge site lists the same manuals with scans and search, for
example <https://www.atariage.com/system_items.php?itemTypeID=MANUAL&searchValue=frostbite>.

A manual keeps what the booklet says about the game in its default one-player
variation: the premise, controls, play, scoring, special features, hints and
designer tips. It leaves out console set-up and hardware notes, the TV-type and
game-select switches, other variations and multi-player rules, clubs, contests
and offers, addresses, trademark, copyright and warranty lines, figures and
score cards, transcribers' notes, and background beyond the premise (stories,
legends, essays). Typographic errors are corrected and the layout is
normalized; otherwise the wording is the booklet's.

| Game | Booklet | Page |
|---|---|---|
| Asterix | not stated in the transcription | `asterix` |
| Asteroids | Atari | `asteroids` |
| Bank Heist | Fox Video Games, 1983 | `bank_heist` |
| Breakout | Atari, 1978 | `breakout` |
| Donkey Kong | Coleco | `donkey_kong` |
| Enduro | Activision | `enduro` |
| Frostbite | Activision, 1983 | `frostbite` |
| Gravitar | Atari, 1988 | `gravitar` |
| Kangaroo | Atari | `kangaroo` |
| King Kong | Tigervision, 1982 | `king_kong` |
| Montezuma's Revenge | Parker Brothers | `montezuma` |
| Ms. Pac-Man | Atari, 1987 | `ms_pacman` |
| Phoenix | Atari, 1982 | `phoenix` |
| Pong | Atari, *Video Olympics*, 1977 | `video_olympics` |
| Seaquest | Activision, 1983 | `seaquest` |
| Skiing | Activision, 1980 | `skiing` |
| Venture | Atari, 1988 | `venture` |

Caveats:

- **Asterix**: the transcription does not describe the joystick directions.
- **Asteroids**: the booklet gives two UFO timings (from 15,000 points in the
  difficulty section, from 7,500 at the a level in the closing note); both stay.
- **Breakout**, **Pong**: the booklets are for paddle controllers. Each manual
  opens with that note and names the default variation. Pong's cartridge is
  *Video Olympics*; its manual keeps the general Pong rules and Robot Pong.
- **Enduro**, **Venture**: the booklets give no point values.
- **Seaquest**: the booklet's "Getting the feel" and designer tips are left out
  for now, pending a decision on adding them.
- **Montezuma's Revenge**: the booklet gives the torch as 300 points in its
  description and 3000 in its scoring table. The ROM and `jaxtari` award 3000,
  the older `jaxatari` 1000. The learner gets both figures unannotated.

## Game modifications

JAXtari registers modifications ("mods") for most games; Asterix and King Kong have
none. JAXtari ([upstream](https://github.com/k4ntz/JAXtari)) documents them in its README ("Game modifications"), its
contribution guide ("Adding a mod") and each game's page under
`docs/source/introduction/Environments/`. The mods we run are those of our fork at
the pinned commit, `src/jaxtari/games/mods/` in
<https://github.com/miki5799/JAXAtari/tree/d48cd0b07f91b110f9788b81541ce46629fed32e>.
Upstream lists them per game but does not separate visual from gameplay mods.

Our runtime applies mods only in evaluations (`"mods": [...]` in an
evaluation config), never while learning. A learner sees the game only through its
object observation (`SCHEMA.md`), so a mod that changes colours, sprites, themes or
what is drawn leaves the learner's game unchanged. Such a mod is no transfer
condition for our learners, although it would be one for a pixel agent.

The mods below are invisible to our learners. Each one only overrides colours,
sprite files or render code, and three random-action episodes per mod (2,000
decisions, seeds 0 to 2) gave the same observations and rewards as the unmodified
game, on `jaxtari-v1` (pin `d48cd0b0`). Every other mod changes dynamics, layout or
reward, even where random play did not reach the changed part. JAXtari's internal
`_`-prefixed building blocks are not listed. Which of the visible mods are meaningful variants for
our policies is in [MODS.md](MODS.md).

| Game | Mods invisible to learners |
|---|---|
| Asteroids | matrix_theme |
| Bank Heist | blue_player, golden_banks, grey_road, red_police_cars |
| Breakout | ball_color, block_color, player_color |
| Donkey Kong | none |
| Enduro | filled_road, hud |
| Frostbite | change_sprites, dark_night, lightblue_ice, recolored_obstacles, tiger, white_igloo |
| Gravitar | grayscale, inverted_colors, neon_mode, red_alert (see below) |
| Kangaroo | chains, collectable_coins, collectable_diamonds, render_debug_info, replace_bell_with_cactus, replace_bell_with_danger_sign, replace_bell_with_flame, replace_child_with_monkey, ropes, tanks |
| Montezuma's Revenge | debug_hud, ladder, reveal_map |
| Ms. Pac-Man | invisible_dots (pellets stay in the observation), matrix_theme, set_maze_1 (the default maze) |
| Phoenix | blood_moon, boss_late_missiles (draws boss missiles later; the observation lists them as before), grayscale, inverted_colors, matrix_theme, night_mode |
| Pong | change_background_color, change_player_color |
| Seaquest | change_background_color, fireballs, mines (enemies still observed as sharks and submarines), random_color_enemies |
| Skiing | blue_skiier, change_sprites, classic_trees, green_flags, invert_flag_colors, thin_moguls |
| Venture | blood_moon, grayscale, inverted_colors, matrix_theme, night_mode |

Two mods change only the reward, not what the learner sees: Skiing's
`reward_at_gate` (+1 per gate instead of ALE's time and missed-gate penalties) and Montezuma's
`sword_kill_bonus`. Kangaroo's `lethal_flame` differs from the invisible
`replace_bell_with_flame` by making the bell lethal.

The mod path differs from the unmodified game at the end of an episode in two games,
with any mod: in Gravitar the game over is missed, so the episode continues and the
score reset counts as a negative reward; in Ms. Pac-Man an episode can end one
decision later. JAXtari's mod wrapper recomputes `done` and the reward from the state
after the step, and Gravitar's state no longer carries the game over. Mod evaluations
of Gravitar are not valid until this is fixed
([fork issue #1](https://github.com/miki5799/JAXAtari/issues/1)).
