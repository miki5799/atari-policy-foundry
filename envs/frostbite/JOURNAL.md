# Journal: frostbite

- env / date / model: frostbite / 2026-08-30 / claude-opus-5
- base commit: 219ea1aa189950c6f59f3d705415dfc6b5ba5057
- incumbent: `policies/ladder.py` — IQM 7416 / median 7550 / 5.1 deaths on probe+search (15 seeds)
- frozen as: `ladder-v1` (dbd926782bdb)
- held-out: **burnt** 2026-08-30 — median **7390**, IQM 7347, min 4790, max 8240,
  4.8 deaths/episode over 20 seeds. The search panel said 7550/7416, so nothing
  here was fitted to the seeds it was tuned on.

Route: probe the ladder geometry, write something that plays badly, then let
each death class name the next repair. Every accepted change below came from
reading the twelve frames before one death.

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Every death a drowning, landing 5px left of the plate | Air steering aimed at the *edge* of the reachable window, and row speed was differenced per plate across the screen wrap | Aim at the window centre; estimate speed from the row's phase mod spacing | 240 → 240, deaths relocated |
| 2 | The igloo finished and the policy pressed DOWN into the sea | The igloo is entered with UP from the shore; DOWN there is a jump onto row 1 | Enter with UP under the door | 240 → 2989 IQM |
| 3 | Livelock: 25k decisions pressing UP at x = 119 | The entry band is 8px wide at [Door.x-3, Door.x+4]; a ±3 tolerance around one point straddles a 2px walk step | Use the measured band | removes the stall |
| 4 | Standing on ice, then falling off it | The shuffle walked to the literal edge of the support window while the plate slid underneath | 6px edge margin, 3-decision drift lookahead, 2px deadband | drown:row 24 → 9; IQM 2989 → 4572 |
| 5 | Landing on top of a Clam that the jump had been vetted against | Hostile velocity was keyed by `round(x/32)`, which changes as the hostile moves, and air steering re-picked the destination plate every decision | Track drift per row; commit to one plate and one offset for the whole arc | min 1100 → 3260 |
| 6 | Bear kills, mostly while walking the shore to the door | The bear crosses the shore right to left at 1.5px/decision and the shore has no cover | Retreat to the x = 0 hideout (the manual's tip, and it holds) | IQM 5277 → 5763 |
| 7 | Standing still on ice for 22 decisions with no plate anywhere near | Only three plates a row are reported, modulo the screen width; a plate leaving the left edge leaves the object stream while still under the player | No footing ⇒ jump immediately, any direction, any clearance | drown:row 24 → 3 |
| 8 | Bear again, now while retreating | The hideout is safe from the bear and not from the temperature, so waiting there is a slow death | Simulate the walk to the door against the bear's track; if it fails, drop to the ice and come back up after it passes | IQM 5480 → 6891 |

| 9 | Fish walked past | GreenFish is 200 points, paid 30/30/30/30/30/30/20 over seven decisions, and the policy spends ~5 decisions a rung standing still | Chase one when the meeting point — with both the fish and the plate moving — still lands on the plate | 7/4/4 win/loss/tie, fires ~1.5 times an episode |

## Rejected

| Hypothesis | Result |
|---|---|
| Climb out of the sea already aligned with the door, by waiting on row 1 until a plate carries us to x ≈ 123 | IQM 5277 → 3901. Row 1 rarely has a plate in the band and the temperature is spent waiting. Climbing out anywhere and timing the walk is much better. |
| `arcade.life.locate_impact` is usable as-is here | It walks back over an absent or frozen player. A Frostbite drowning freezes the world and *not* the player, so it lands ~20 decisions late, with the ice long gone from the frame. `tools/deaths.py` anchors on the world instead. |
| Never land on a plate that is about to leave the reported set | The cleanest-looking repair in the run, and decisively wrong: 2 wins to 13 losses, −2567 a seed. It cut drownings 20 → 5 and turned them into Bird and Clam contacts, because the jumps it forbids are the ones the escape rules need. Keeping only the weaker half (leave a dying plate, still land on one) was also worse, 5/10. |
| Tune `HAZARD_CLEARANCE`, which blocks 58% of all waiting decisions | 9 → 5591, 11 → 6926, 14 → 7259, 17 → 6377. The value chosen from the contact-death envelope was already the best of the four. |
| The controller wastes decisions waiting, so a shuffle that searches over the wait will speed it up | It did not: rungs per 1000 decisions went 55.2 → 55.3. Kept anyway on return (IQM 6891 → 7259, min 3260 → 4990), but not for the reason it was written. |

## Next step (a hypothesis, not an instruction)

Both framings this run finished on turned out to be weak, so treat what follows
as the third guess, not a conclusion.

The pace framing was measured and mostly disproved: the ladder runs at 55 rungs
per 1000 decisions against a floor of 143, but the two changes aimed at that
number moved it by 0.15. Of the waiting, 58% is a jump refused because a
hostile would be near the landing, and the clearance that refuses them is
already at its best value. So the waiting is not slack — it is the hostiles.

The death framing is what is left, and the deaths are now spread across five
classes with none dominant, which is usually the sign that the next gain is
structural rather than a repair. The structural thing this controller does not
do: it never presses FIRE. Reversing a row costs one block — 10 to 90 points —
and it is the only way to change *when* a plate arrives rather than waiting for
it. If the waiting really is hostile-driven, reversing a row also reverses the
hostiles on it, which is the designer's own advice about the bear. Nothing in
this run measured FIRE at all; `MECHANICS.md` carries it at `evidence: manual,
confidence: low` for exactly that reason.

The other untested claim worth a probe before any of that is
`hostiles.airborne` — if a jump really is invulnerable, most of the 58% of
refused jumps become legal, and the pace and death problems collapse into one.
