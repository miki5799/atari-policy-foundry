# Choosing game modifications

Which JAXtari mods are meaningful variants for evaluating our learned policies,
and why. What each mod does is documented by JAXtari: its
[README](https://github.com/k4ntz/JAXtari) ("Game modifications"), each game's page
under `docs/source/introduction/Environments/`, and the plugin classes in
`src/jaxtari/games/mods/` of our fork at the pinned commit
(<https://github.com/miki5799/JAXAtari/tree/d48cd0b07f91b110f9788b81541ce46629fed32e>).
Mods that leave the learner's observation unchanged are listed in
[README.md](README.md#game-modifications) and are not repeated here. Asterix and
King Kong have no mods.
Screenshots of the main mods for Seaquest, Frostbite, Kangaroo, Donkey Kong,
Ms. Pac-Man and Montezuma's Revenge are in [docs/mods](../../docs/mods/README.md).

## Filter

A policy is code over object observations. A mod that changes what the policy
observes or how the game responds is a risk to the policy and therefore a
candidate, whether it makes the game easier or harder.

Excluded:

1. **Reward or score only**, the game itself unchanged: Skiing `reward_at_gate`,
   `invert_flags`; Montezuma's Revenge `sword_kill_bonus`; Venture
   `reward_for_kill`; Bank Heist `dynamite_penalty`; Asteroids `dont_shoot`;
   Ms. Pac-Man `fruit_ghost_bonus`, `greedy_pacman`; Pong `zero_score` (a game
   never ends). Some change the displayed score, which a policy could read; a
   minor risk.
2. **Harmless enemies, invincibility, infinite resources**: Gravitar
   `harmless_enemies`, `infinite_fuel`; Phoenix `no_enemy_fire`, `infinite_lives`,
   `invincible_player`; Seaquest `peaceful_enemies`, `unlimited_oxygen`,
   `no_surfacing_death`; Asteroids `no_ship_collisions`; Montezuma's Revenge
   `god_mode`, `infinite_amulet`, `no_fall_damage`; Ms. Pac-Man `caged_ghosts`;
   Bank Heist `unlimited_gas`.
3. **Roles changed but unchanged in the observation**: Seaquest `lethal_divers`,
   `swap_diver_shark_roles`, `collectable_sharks`, `shootable_divers`,
   `inverted_controls`; Kangaroo's trap mods (`flame_trap`, `cactus_trap`,
   `danger_trap`, `lethal_flame`).
4. **A changed native action set**, which breaks our action mapping: Pong
   `no_fire`, Asteroids `instant_turn`.

Group 4 cannot run: the action mapping no longer fits. Group 3 changes dynamics or
roles without a cue in the observation; a robust policy may still cope, but a drop
there is not a failure to generalise from what the policy sees. Report it apart
from the map below, if at all; it fits a few-shot repair ablation better.

Kept: mods that remove enemies, threats or objects (the observation changes);
mods that run correctly even if extreme (Seaquest `no_divers`, `only_sharks`;
Breakout `big_paddle`, `small_paddle`); reward changes that come with a dynamics or
observation change (Bank Heist `2_police_cars`, Ms. Pac-Man `speed_frenzy`, Seaquest
`penalize_diver_shooting`); finite extra resources (Montezuma's Revenge
`three_swords`, Bank Heist `fuel_for_banks`, Seaquest `slow_oxygen_drain`); and
Ms. Pac-Man `cozy_start` (ghosts are released after 500 steps).

Gravitar's mods are blocked until the mod path keeps game over
([fork issue #1](https://github.com/miki5799/JAXAtari/issues/1)). In Ms. Pac-Man an
episode under any mod can end one decision later than in the unmodified game
([manuals](README.md)); qualify its mod results accordingly.

Identical for the learner: Kangaroo `chickens`, `snakes` and `polarbears` are
`no_thrown_coconut` with another sprite, and `dragons` is
`replace_coconut_fireball`; Montezuma's Revenge `change` is `no_enemies`. Run one
of each.

## Map

A variant is informative when it keeps the rules and moves the instance along one
axis: layout, start state, dynamics or enemy behaviour, or the presence of
objects. Layout and start-state mods matter most in the deterministic games
(Donkey Kong, Kangaroo, Montezuma's Revenge, Breakout, Enduro, Pong, Skiing,
Phoenix), where startup NOOPs are the only variation and an open-loop policy can
score. Harder mods confound fragility with difficulty: prefer difficulty-neutral
shifts, pair harder with easier mods where possible, and report the drop relative
to the same policy on the unmodified game. Check in the modified episodes that
the changed element actually appears; a mod for a level or room a policy never
reaches shows nothing.

★ marks a primary set of about five per game, with one removal mod wherever the
game has one. Fix the set evaluated before looking at any mod results.

| Game | Layout or start | Dynamics or behaviour | Removal | Other |
|---|---|---|---|---|
| **Seaquest** | ★`shift_lanes`, ★`inverted_lanes`, ★`random_spawns`, `dynamic_lane_drift`, `continuous_random_spawns`, `vertical_oscillation` | ★`faster_enemies`/`slower_enemies`, `fast_oxygen_drain`, `slow_oxygen_drain`, `momentum`, `gravity` | ★`no_enemy_torpedoes`, `disable_enemies`, `no_divers`, `only_sharks`, `only_submarines` | `tiny_divers`, `surface_sub_always`, `penalize_diver_shooting` |
| **Frostbite** | ★`left_igloo` | ★`static_misaligned_ice`, `static_aligned_ice` | ★`no_enemies` | ★`early_bear` |
| **Kangaroo** | ★`invert_ladders`, `center_ladders`, `four_ladders`, ★`spawn_on_second_floor` | ★`high_thrown_coconuts`, `pin_child`, `replace_coconut_fireball` | ★`no_monkey`, `no_thrown_coconut`, `no_falling_coconut`, `no_danger`, `no_bell`, `no_fruit` | `first_level_only`, `second_level_only`, `third_level_only` |
| **Donkey Kong** | ★`shifted_ladders`, `center_ladders`, ★`start_top_platform` | ★`aggressive_barrels`, `speedrunner` | ★`no_barrels`, `pacifist` | |
| **Ms. Pac-Man** | ★`set_maze_2` (or `_3`/`_4`), ★`no_start_delay` | ★`random_ghost_navigation`, `fragile_ghosts`, `ghost_magnetism`, `speed_frenzy`, `teleportation_error` | ★`only_2_ghost`, `only_1_ghost`, `only_3_ghost` | `cozy_start`, `constant_fruits`, `random_power_pellets` |
| **Montezuma's Revenge** | ★`start`, `quick_game` | ★`center_bouncing_skull`, ★`fast_player`, `super_jump`, `rolling_skulls`, `moving_snakes`, `jumping_spiders` | ★`no_enemies` | `three_swords` |
| **Breakout** | ★`shift_paddle_row` | ★`ball_drift`, `ball_gravity`, ★`speed_mode` | — | ★`wider_paddle`, `big_paddle`, `small_paddle` |
| **Enduro** | ★`start_in_curve`, `start_in_max_curve` | ★`snow`, ★`fog`, `day`, `night`, `dawn`, `sunset`, `short_days` | ★`no_opponents` | |
| **Pong** | ★`shift_player_plane`, `shift_player`, ★`shift_enemy` | ★`lazy_enemy`, ★`random_enemy`, `slower_enemy`, `linear_movement` | — | `triple_pong` |
| **Skiing** | ★`random_flags`, `hall_of_fame` | ★`moving_flags`, `speed_burst`, `jump_to_break` | — | ★`moguls_to_trees`, ★`off_piste`, `flag_flurry` |
| **Phoenix** | ★`shift_player_row` | ★`fast_player`, ★`fast_enemy_bullets` | — | ★`no_ability_cooldown` |
| **Bank Heist** | ★`random_spawns`, ★`random_city` | ★`moving_banks`, `double_speed` | ★`no_police` | `2_police_cars`, `fuel_for_banks`, `revisit_city` |
| **Asteroids** | ★`shift_initial_rocks` | ★`slow_asteroids` | — | |
| **Venture** | — | ★`fast_enemies`/`slow_enemies` | ★`remove_overworld_mobs` | |
| **Gravitar** (after the fix) | — | `zero_gravity`/`hyper_gravity`, `anti_gravity`, `high_speed`, `fuel_crisis`, `rapid_fire`, `slow_enemies` | — | `long_range_tractor`, `valuable_reactor` |

Enduro's track and car order are fixed when the game is built (seeds 42), so its
start-state mods are its strongest test of a memorised route.

Two ★ mods change something the observation does not show, so they are partially
observed interventions, not visible layout shifts; report them apart from those: Donkey Kong's ladder mods (`shifted_ladders`, `center_ladders`) move
the game's ladders, but the observed `Ladder` objects come from fixed JAXtari
constants and stay where they were; Frostbite's `left_igloo` moves the igloo, whose
position the observation does not contain.
