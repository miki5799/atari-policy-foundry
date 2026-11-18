# JAXAtari reward-source audit — 28 September 2026

Static audit of all 13 games with a manual/game brief imported into a foundry scaffold. No game was executed, no new evaluation panel consumed, and no clone files were modified. Event values below describe default constants, not optional mods. Manual comparison is in MANUALS.md; source differences alone do not prove ALE disagreement.

## Versions

- Used/local checked-out `master`: `c805a3db961c9d1a503af5791b320965d337b02c`. Explicitly pinned by the Montezuma transfer reservation-v2; this is the audit baseline, not a claim that every historical run used that commit.
- Latest **locally available development ref**: `origin/dev`, `0c2828349be1ac67e945d816865a1f38f2f7dfbc`, committed 2026-09-25 14:51:27 +0200. No fetch; not asserted to be current remote HEAD.
- Clone `/Users/mikaelhailu/dev/JAXAtari`; origin `https://github.com/miki5799/JAXAtari.git`. No tracked dirty changes; untracked `uv.lock` excluded. SHA256 inventory: `source_versions.json`.
- Default game files unchanged between pins: Frostbite, Kangaroo, Seaquest, Pong, KingKong, BankHeist, Venture. Montezuma, Asterix, MsPacman changed as described below. HERO, Pitfall, PrivateEye have no implementation in either tree.

## Reward return and wrapper contract

Montezuma, Frostbite (BCD decoded), MsPacman `_get_reward`, Kangaroo, Seaquest, Asterix, KingKong, Venture use score delta. BankHeist uses money delta. Pong uses delta of player score minus opponent score. MsPacman native step returns its event sum with freezes forced to zero; its Gym adapter recomputes score delta. These are raw rewards, not a universal living/death penalty.

JAX `AtariWrapper` preserves native reward in `info.env_reward`; default object/pixel wrappers sum frame-skip rewards and **clip to sign by default**, although `clip_reward=False` preserves the sum. Their scans execute the full repeat, even after an early done, so terminal repeat handling should be pinned. LogWrapper preferentially logs unclipped `env_reward`. Gym adapter calls `_get_reward(state,next_state)`. Reward sums/clipping paths are unchanged in dev. New dev NoiseWrapper passes rewards through; optional mods are outside default-game scope.

Parent separately inspected foundry `jaxatari-baseline-A2:scaffolds/common/runtime.py` (39–76,142–150): native rewards are summed as float32 and stepping stops at termination, without clipping. Therefore JAX library wrapper defaults should not be assumed to explain foundry score differences.

Sources: [wrappers.py:193–230](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/wrappers.py#L193-L230), [wrappers.py:303–343](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/wrappers.py#L303-L343), [wrappers.py:937–976](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/wrappers.py#L937-L976), [gym_wrapper.py:76–88](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/gym_wrapper.py#L76-L88).

## Montezuma’s Revenge

| Event | Score and raw reward |
|---|---:|
| Key | 100 |
| Amulet | 100 |
| Jewel | 1,000 |
| Sword | 1,000 |
| Torch | 1,000 |
| Open door using key | 300 per door |
| Enemy killed using sword | 100 per enemy, without enemy-type distinction |
| Unarmed enemy contact / life loss | No direct score penalty; collision removes enemy even without sword |

The item dispatch explicitly distinguishes only types 0 (key) and 2 (amulet); every other item receives 1,000. Manual-derived discrepancies include sword, amulet and skull/spider kill values. Torch manual transcription is internally inconsistent, so resolve original scan/ALE before assigning its target value. Bonus-room respawning gems use the same jewel path. Sources: [games/jax_montezumarevenge.py:647–686](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_montezumarevenge.py#L647-L686), [games/jax_montezumarevenge.py:758–771](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_montezumarevenge.py#L758-L771), [games/montezuma_revenge/core.py:63–63](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/montezuma_revenge/core.py#L63-L63), [games/jax_montezumarevenge.py:1007–1012](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_montezumarevenge.py#L1007-L1012).

Dev does **not** change rewards. It adds `prev_is_fire` and rising-edge jump initiation; that can change reachable reward trajectories, not event amounts.

## Frostbite

Let m=min(level,9).

| Event | Score and raw reward |
|---|---:|
| Turn white ice row blue | 10m |
| Eat fish | 200 |
| Completed igloo tally | 10m per removed block; 16 blocks gives 160m |
| Remaining temperature tally | 10m per degree |
| Reverse ice / lose life | No direct score penalty found; reversal consumes igloo progress |

Extra life every 5,000 score, capped at nine reserve lives. Score stored in six decimal BCD digits. **Boundary caveat:** accumulation wraps at 1,000,000 while reward is plain new-minus-old decoded score, so crossing rollover produces a large negative reward; this is a static edge case requiring ALE comparison, not runtime-validated. Sources: [games/jax_frostbite.py:493–501](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L493-L501), [games/jax_frostbite.py:1146–1151](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L1146-L1151), [games/jax_frostbite.py:1285–1340](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L1285-L1340), [games/jax_frostbite.py:2345–2352](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L2345-L2352), [games/jax_frostbite.py:2438–2484](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L2438-L2484), [games/jax_frostbite.py:2573–2581](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_frostbite.py#L2573-L2581). File unchanged in dev.

## Ms. Pac-Man

| Event | Score and raw reward |
|---|---:|
| Dot / power pellet | 10 / 50 |
| Fruit by type (cherry, strawberry, orange, pretzel, apple, pear, banana) | 100,200,500,700,1,000,2,000,5,000 |
| Successive frightened ghosts per power pellet | 200,400,800,1,600; simultaneous collisions use ordered multipliers |
| Maze completion | No additional bonus; `LEVEL_COMPLETED_POINTS=500` is unused |
| Death/start freeze | 0 |

Extra life once on crossing 10,000. Sources: [games/jax_mspacman.py:91–96](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_mspacman.py#L91-L96), [games/jax_mspacman.py:274–282](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_mspacman.py#L274-L282), [games/jax_mspacman.py:330–335](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_mspacman.py#L330-L335), [games/jax_mspacman.py:505–526](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_mspacman.py#L505-L526), [games/jax_mspacman.py:782–794](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_mspacman.py#L782-L794).

Dev retains event values but changes dynamics/timing: adds 260-frame startup delay, movement every other frame, ghost-eating freeze, speed/alignment and compact-action mapping fixes. Rewards are now also zero during startup/eat freeze. Therefore **same event schedule does not imply same timed reward stream**. See dev [games/jax_mspacman.py:329–397](https://github.com/miki5799/JAXAtari/blob/0c2828349be1ac67e945d816865a1f38f2f7dfbc/src/jaxatari/games/jax_mspacman.py#L329-L397).

## Kangaroo

| Event | Score and raw reward |
|---|---:|
| Fruit, successively replenished by bell | 100,200,400,800 |
| Punch monkey | 200 |
| Punch falling coconut/apple | 200 |
| Reach baby / complete screen | Remaining timer |
| Punch thrown coconut/apple | No 100-point reward path found |
| Death | No direct score penalty |

Full score addition is fruit + monkey + remaining timer + falling coconut. The thrown-projectile controller updates motion/state but has no distinct punching reward. This is a **static candidate omission** versus the manual's thrown-apple 100, requiring a focused event reproduction. Reset action18 would reset score and produce negative delta, but lies outside normal ACTION_SET, so do not call it a normal gameplay penalty. Sources: [games/jax_kangaroo.py:709–719](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L709-L719), [games/jax_kangaroo.py:1296–1314](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1296-L1314), [games/jax_kangaroo.py:1350–1400](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1350-L1400), [games/jax_kangaroo.py:1645–1649](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1645-L1649), [games/jax_kangaroo.py:1842–1851](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1842-L1851), [games/jax_kangaroo.py:1960–1978](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1960-L1978). File unchanged in dev.

## Seaquest

Let r=number of previously completed six-diver rescues; rescue tally explicitly uses successful_rescues-1 after increment.

| Event | Score and raw reward |
|---|---:|
| Shoot shark/submarine | min(20+10r,90) each |
| Ram shark/submarine/surface submarine and die | Same kill value once for collision |
| Full-rescue diver tally | min(50+50r,1,000) per diver |
| Full-rescue remaining oxygen tally | min(20+10r,90) per internal oxygen unit |
| Collect diver underwater / partial surfacing | No separate immediate point award found |
| Death / oxygen depletion | No direct negative reward |

Rescue reward is distributed across animation: oxygen every two ticks, divers every16. Extra life at each10,000 crossing. Ramming reward is explicit source behavior, not yet demonstrated to be wrong in ALE. On a death frame, `death_animation_state` sets score from the pre-step score plus collision points (line2556), potentially dropping simultaneous projectile-kill points; flag this for event-order comparison rather than claiming a confirmed ALE defect. The manual's oxygen prose does not establish unit conversion, so avoid declaring an oxygen mismatch without comparison. Sources: [games/jax_seaquest.py:99–112](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L99-L112), [games/jax_seaquest.py:342–344](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L342-L344), [games/jax_seaquest.py:439–448](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L439-L448), [games/jax_seaquest.py:2022–2029](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L2022-L2029), [games/jax_seaquest.py:2335–2390](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L2335-L2390), [games/jax_seaquest.py:2624–2635](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L2624-L2635). Default file unchanged in dev; optional mods changed.

## Pong

| Event | Raw reward |
|---|---:|
| Player wins rally | +1 |
| Opponent wins rally | -1 |
| Other frames | 0 |

Game ends when either reaches21. [games/jax_pong.py:483–495](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_pong.py#L483-L495). File unchanged in dev.

## Asterix

| Event | Score and raw reward |
|---|---:|
| Asterix item progression, 50 items per stage | 50,100,200,300; repeats |
| Obelix item progression, 50 items per stage | 400,500,500,500,500; repeats |
| Enemy hit / life loss / pause | No negative score reward; pause suppresses collection |

Score calculation uses progression counters and collision count, not each collided sprite's visible type. Extra-life thresholds10k,30k,50k,80k,110k, then every40k. Sources: [games/jax_asterix.py:89–96](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_asterix.py#L89-L96), [games/jax_asterix.py:480–520](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_asterix.py#L480-L520), [games/jax_asterix.py:582–592](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_asterix.py#L582-L592), [games/jax_asterix.py:733–735](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_asterix.py#L733-L735). Dev fixes compact-action double decoding; **no reward schedule change**. Upstream issue proposals should not treat the decoder as unfixed at this local development state.

## King Kong

| Event | Score and raw reward |
|---|---:|
| Jump regular bomb | 25 |
| Jump magic bomb | 125 |
| Reach princess / finish level | **0 additional bonus in implementation** |
| Death | No direct score penalty |

Each bomb can score once per jump; landing resets award flags. Timer starts990 and decrements10 every63 gameplay ticks. Despite a code comment promising remaining timer added on success, the **only positive score mutation in this file is bomb-jump scoring**. Gameplay-to-success and success-to-respawn preserve score; `_step_success` increments level without adding bonus. This is a strong static missing-reward finding, not yet executed as a checkpoint test. Sources: [games/jax_kingkong.py:193–196](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L193-L196), [games/jax_kingkong.py:323–332](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L323-L332), [games/jax_kingkong.py:851–910](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L851-L910), [games/jax_kingkong.py:1696–1709](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L1696-L1709), [games/jax_kingkong.py:2003–2070](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L2003-L2070), [games/jax_kingkong.py:2190–2198](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kingkong.py#L2190-L2198). File unchanged in dev.

## Bank Heist

| Event | Money and raw reward |
|---|---:|
| nth bank robbery in city | 10*min(n,9) |
| Destroy police with dynamite | 50 if zero inactive police slots,30 if one,10 otherwise; recalculated during kill loop |
| Leave city after at least9 robberies | [93,186,279,372][level mod4] +372*difficulty_level |
| Leave earlier / lose life | No direct score award/penalty |

Sources: [games/jax_bankheist.py:161–165](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L161-L165), [games/jax_bankheist.py:551–555](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L551-L555), [games/jax_bankheist.py:670–702](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L670-L702), [games/jax_bankheist.py:792–802](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L792-L802), [games/jax_bankheist.py:1091–1099](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L1091-L1099). File unchanged in dev.

## Venture

| Event | Score and raw reward |
|---|---:|
| Collect room treasure | 200, independent of world |
| Kill monster before that room's treasure | 0 |
| Kill monster after that room's treasure | 100 |
| Finish world / lose life | No separate score award/penalty found |

Treasure sets per-room kill_bonus_active; base KILL_REWARD=0. Sources: [games/jax_venture.py:381–382](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_venture.py#L381-L382), [games/jax_venture.py:820–827](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_venture.py#L820-L827), [games/jax_venture.py:880–888](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_venture.py#L880-L888), [games/jax_venture.py:1682–1689](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_venture.py#L1682-L1689). File unchanged in dev.

## H.E.R.O., Pitfall!, Private Eye

No implementation exists in either audited Git tree. Manuals can supply desired behavior, but there is no local JAX reward contract to compare. Do not label these games misaligned.

## Score-triggered lives and other gameplay bonuses

These affect episode opportunity rather than directly adding scalar reward. Static audit:

| Game | Implementation / comparison |
|---|---|
| Montezuma | Starts lives=5; only ordinary lives update decrements on death. No score-triggered extra life found, versus retained manual every10,000 (maximum six). |
| Kangaroo | Starts lives=3; death controller decrements only. No every20,000 extra-life path found, versus retained manual. |
| Frostbite | Every5,000, reserve-lives cap9; BCD rollover caveat above. |
| MsPacman | Once on crossing10,000. |
| Asterix | 10k,30k,50k,80k,110k, then every40k. |
| Seaquest | Every10,000 crossing checked in ordinary gameplay branch, cap6. Rescue-animation branch deserves a threshold-crossing test because scoring occurs separately there. |
| BankHeist | Leaving city with at least9 robberies grants one life, separate from money bonus. |
| KingKong / Venture | No score-triggered extra-life path found; retained manuals must establish any expected bonus before alleging an omission. |
| Pong | Not applicable. |

Montezuma and Kangaroo omissions are strong static candidates for separate gameplay-bonus bugs, not empirically reproduced results. Sources: [Montezuma lives update](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_montezumarevenge.py#L802-L821), [Kangaroo lives controller](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_kangaroo.py#L1208-L1223), [BankHeist extra life](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_bankheist.py#L786-L790), [Seaquest threshold check](https://github.com/miki5799/JAXAtari/blob/c805a3db961c9d1a503af5791b320965d337b02c/src/jaxatari/games/jax_seaquest.py#L2624-L2630).

## Limits and follow-up

This audit identifies explicit values, score-changing paths, default wrapper transformations, and source-level omissions. It is not an exhaustive proof of reachable transitions, asset independence, ALE's actual reward reader, or score rollover behavior in ALE. Strong next checks are Montezuma item/enemy events and KingKong successful rescue; then Kangaroo thrown-projectile punch. Venture’s retained manual lacks numerical values, so its schedule needs an authoritative reference before alleging misalignment. Preserve event-level raw reward and score before/after in any reproducible test.
