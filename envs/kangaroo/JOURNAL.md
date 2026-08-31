# Journal: kangaroo

- env / date / model: kangaroo / 2026-08-31 / claude-opus-5
- base commit: 8e882874956df021050ac05e94d40b07480e6b34
- briefing: envs/kangaroo/BRIEFING.md at that commit (read; its "probe the
  scoring table first" instruction is what produced the first x3 jump)
- incumbent: `policies/climb.py` — IQM 2700 / med 2700 / 3 deaths on search panel
- frozen as: not frozen
- held-out: untouched

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Livelock at (130,124) pressing LEFT forever | mid-ladder y is equidistant between two stand rows, so the row test picked the row above and re-planned a walk the ladder forbids | `_grounded` / `_on_ladder`: keep pressing UP until a stand row is actually reached | 0 -> 800 |
| 2 | Walked into a monkey on row 76 and died, scoring 200 anyway | monkeys share the row they threaten; contact is fatal but a punch inside ~12px kills them for 200 | punch when a same-row monkey is within 12px | 800 -> 2700 (also unlocked the rescue) |

## Rejected

| Hypothesis | Result |
|---|---|
| A falling coconut directly overhead can be punched | No: every FIRE timing from 4-12 decisions before contact still died. Only a sideways step (>=7px out of the column) survives. |

## Next step (a hypothesis, not an instruction)

Screen 2 is where every seed stalls: its platforms are 8px staircase steps and
its Ladders have height 4, so the screen-1 ladder rule finds nothing and the
policy walks the bottom row until the timer kills it. UPRIGHT visibly climbs
the staircase. The framing this assumes is that screen 2 is worth solving at
all -- the alternative is to farm screen 1 (bell + fruit upgrades) and never
rescue.
