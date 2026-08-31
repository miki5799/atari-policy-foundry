# Journal: kangaroo

- env / date / model: kangaroo / 2026-08-31 / claude-opus-5
- base commit: 8e882874956df021050ac05e94d40b07480e6b34
- briefing: envs/kangaroo/BRIEFING.md at that commit. Its one instruction --
  probe every line of the scoring table before writing a controller -- is what
  produced the two largest jumps (the punch, then the punch's *band*).
- incumbent: `policies/router.py` — IQM 30600 / med 30600 / 4 deaths, search panel
- frozen as: router-v1 (19ce99093bd0)
- held-out: **burnt 2026-08-31 by router-v1** — IQM 30600, median 30600,
  min = max = 30600 over all 20 seeds, 4 deaths/ep, 20/20 terminated.
  `out/held_out_router-v1.summary.json`

The run went 2700 -> 30600. Almost none of that came from navigation: the
policy still cannot finish screen 2. It came from finding out what a punch
actually is.

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Livelock at (130,124) pressing LEFT forever | mid-ladder y is equidistant between two stand rows, so the row test picked the row above and re-planned a walk the ladder forbids | keep pressing UP until a stand row is actually under the feet | 0 -> 800 |
| 2 | Walked into a monkey on row 76, scoring 200 on the way | monkeys share the row they threaten; contact is fatal, a punch is worth 200 | punch a same-row monkey inside 12px | 800 -> 2700 (also unlocked the rescue) |
| 3 | Screen 2 never climbed; the ladder rule found nothing | screens 2/3 are 8px staircase logs with 4px ladder stubs | BFS over a Platform-segment graph: ladder edges plus one-step hops | — |
| 4 | The planner cancelled its own leaps mid-arc | a jump arc plateaus at y values that are real stand rows for *other* logs | hold the launched action until the log we aimed at is under the feet, and require 5px of footing | — |
| 5 | The leap was cancelled on the launch decision itself | a jump takes ~5 decisions to lift, so the launch position looks like a settled landing | do not call it landed until the feet have left the launch row | — |
| 6 | Farming station died on schedule at the same spot | a falling coconut aims at the column the player is standing in; punch was outranking dodge | dodge first, and pick the escape direction that has no row monkey in it | 2800 |
| 7 | Punched a monkey at 12px and still died | the punch has a wind-up and a recovery; holding FIRE is one throw, not a stream | throw once inside a 7-12px band, then stay quiet 10 decisions | 2800 -> 13822 |
| 8 | Throws missed the monkey that killed us | a punch goes where `Player.orientation` faces, and a sidestep turns her away | turn toward the target for one decision before throwing; hold a dodge until clear | 13822 -> 30200 |

## Rejected

| Hypothesis | Result |
|---|---|
| A falling coconut overhead can be punched | No. Every FIRE timing from 12 decisions before contact to 4 died; only a >=7px sideways step out of the column survives. |
| Super Leaps across the gaps between logs can be executed from a fixed offset | No. `compare --grid SAFE_ONLY=false` is decisive at 2200 vs 30600. The launch window is 1-3px wide and sits at a different offset from the reported edge on two different logs. |
| Measure each log's true right edge at runtime (walk until the player stalls) and launch from x_max-4, which fits both measured windows | No, as implemented: sticky actions swallow a RIGHT and look exactly like the log running out, and the same code path serves the overlapping hops where there is no edge to find. Collapsed to 2100. The idea is still the best lead — see MECHANICS `move.super-leap-window`. |
| Farm screen 1 to the end of the timer, then rescue, to avoid spending a turn on a fast rescue | Exactly flat at every threshold (0/600/800/1000). Correct answer: rescuing resets the timer, so the episode's total farming time is fixed wherever it is spent. |
| Punch faster (REFRACTORY 6/8/10) or stand elsewhere on the log (FARM_INSET 0/10/24/44) | All flat to within 0. Monkey income is arrival-limited, not throughput-limited. |
| Ring the bell to upgrade the fruit (100 -> 200 -> 400 -> 800) | Could not ring it. Scanned x 78..110 under screen 1's Bell at (93,36), jumping to a top edge of y=36 that overlaps its reported box: no reward, no change to the Fruit list. |

## What the score is made of

Every seed, held-out included, returns 30600. Four turns of ~1310 decisions
each (three lives plus the 20,000-point bonus life), each turn ending when the
bonus timer runs out rather than on a hazard, each worth ~7500 in punched
monkeys at an arrival-limited ~5.7 points a decision, plus 2100 once for
screen 1's rescue. The number is that stable because none of its terms is
stochastic: sticky actions change the path, not the budget.

## Next step (a hypothesis, not an instruction)

The binding constraint is the bonus timer, and the only thing that resets it
without spending a life is reaching the Child. So the whole remaining headroom
is behind one measurement: the Super Leap's launch window. `move.super-leap-window`
records the two windows measured and the offset that fits both; the probe that
would settle it is in MECHANICS' open questions. If it holds across screen 2's
logs, the policy stops being timer-bound and starts looping screens.

The framing this assumes is that the leap window is a *property of the log*
that can be measured once. It might instead depend on the jump's phase or on
what the player did in the preceding decisions -- the same launch x leapt from
a settled stand and walked off the edge when re-issued shortly after a landing
(`move.jump-cooldown`). If that is what is going on, no per-log constant will
ever fit, and the right instrument is a settle-then-launch protocol rather than
a better offset.
