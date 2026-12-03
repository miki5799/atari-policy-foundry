# Game manuals

Each game folder holds `game.json`, and for most games a `GAME.md` manual and a
`SCHEMA.md` observation schema that capsules pass to the learner unchanged.
The manuals are prior information about the original console game, not
measurements of the JAXAtari implementation, and contain no policies or run
findings. Original-console claims may differ from the running game.

Sources:

- **Seaquest**: a concise paraphrase of the original Activision instructions,
  <https://www.atariage.com/2600/manuals_old/seaquest.html>. Not a full booklet.
- **Frostbite**: the historical OCAtari manual text (Activision, 1983, designed
  by Steve Cartwright), reproduced from the Arctic Architect's Handbook with
  gameplay sections, scoring and designer tips. Ordering information, mailing
  address, the essay on Arctic life and an editorial directional correction
  are left out; console setup is abridged. Cross-checked against
  <https://www.atariage.com/2600/manuals_old/frostbite.html>.
- **Kangaroo**: the historical OCAtari manual text (Atari, 1983) from the
  cartridge booklet, without console handling and two-player variations.
- **Montezuma's Revenge**: the Parker Brothers (1984) manual, HTML transcription
  by Paul Vidro, <https://www.atariage.com/manual_html_page.php?SoftwareLabelID=310>,
  checked against the five-page scan
  <https://www.retrogames.cz/manualy/Atari2600/Montezuma_-_Atari2600.pdf>.
  Punctuation and table leaders normalized, warranty and back cover omitted.
  The manual gives the torch as 300 points in its description and 3000 in its
  scoring table. The ROM and `jaxtari` award 3000, the older `jaxatari` 1000.
  The learner gets both figures unannotated.
- **Ms. Pac-Man**: the original-console manual transcript.
- **Pong**: short instructions retained from scaffold v2, not a recovered
  cartridge booklet. No historical OCAtari Pong manual exists in the sources.
- **Donkey Kong**, **King Kong**: original manual texts, without editorial notes.

The following come from the AtariAge transcriptions of the original booklets
(`https://www.atariage.com/2600/manuals_old/<game>.html` unless noted), with
gameplay sections, scoring and tips. Obvious typographic errors are corrected.

- **Asterix**: no publisher or year given. Story shortened, console set-up and
  the two-player variation omitted. The transcription does not describe the
  joystick directions.
- **Asteroids**: Atari. Console set-up, the 66-variation Game Select Matrix,
  two-player and children's matter, shields and flip, and the mailing address
  omitted. The transcription gives two UFO timings (from 15,000 points in the
  difficulty section, from 7,500 at the a level in the closing note); both stay.
- **Bank Heist**: Fox Video Games, 1983, by Bill Aspromonte
  (<https://atariage.com/manual_html_page.php?SoftwareLabelID=1008>). Console
  set-up, high-score table, other Fox games and the transcriber's remarks
  omitted.
- **Breakout**: Atari, 1978. Console set-up, multi-player and team rules, timed
  and Breakthru games and the variation matrix omitted.
- **Enduro**: Activision, by Larry Miller. Console hook-up, Roadbusters offer,
  warranty and score card omitted. No scoring table beyond odometer and day count.
- **Gravitar**: Atari, 1988. Console setup, trademark and address lines and the
  levels other than the default omitted.
- **Phoenix**: Atari, 1982, licensed by Centuri. Mailing address, console notes,
  the phoenix legend, figure captions and the scorecard omitted.
- **Skiing**: Activision, by Bob Whitehead. Console hook-up, other variations,
  the Ski Team offer and the ski-position diagram omitted.
- **Venture**: Exidy. Console setup and the ASCII dungeon drawing omitted. No
  scoring table or point values in the transcription.

## Game modifications

JAXtari registers modifications ("mods") for most games; Asterix and King Kong have
none. Our runtime applies them only in evaluations (`"mods": [...]` in an
evaluation config), never while learning. A learner sees the game only through its
object observation (`SCHEMA.md`), so a mod that changes colours, sprites, themes or
what is drawn leaves the learner's game unchanged. Such a mod is no transfer
condition for our learners, although it would be one for a pixel agent.

The mods below are invisible to our learners. Each one only overrides colours,
sprite files or render code, and three random-action episodes per mod (2,000
decisions, seeds 0 to 2) gave the same observations and rewards as the unmodified
game, on `jaxtari-v1` (pin `d48cd0b0`). Every other mod changes dynamics, layout or
reward, even where random play did not reach the changed part. JAXtari's internal
`_`-prefixed building blocks are not listed.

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
of Gravitar are not valid until this is fixed.
