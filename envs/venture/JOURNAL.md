# Journal: venture

- env / date / model: venture / 2026-08-31 / claude-opus-5
- base commit: 219ea1aa189950c6f59f3d705415dfc6b5ba5057 (main, "Add the run prompt")
- incumbent: `policies/warden.py` — IQM 878 / median 800 / min 400 / 4.0 deaths
  on probe+search (15 seeds)
- frozen as: `warden-v1` (1886ce70d9d2)
- held-out: **burnt** 2026-08-31 — median **950**, IQM 960, min 600, max 1200,
  4.0 deaths/episode over 20 seeds, all terminated. The search panel said
  800/878, so nothing here was fitted to the seeds it was tuned on.

The environment did not exist at the start of the run: `arcade.newenv venture
--ocatari Venture`, a manual written from the Atari booklet, and then the same
route as the reference run — probe the geometry, write something that plays
badly, and let each death name the next repair.

The first hour went on one fact: **Venture reports no geometry.** The object
stream is the player, the hostiles, sometimes the treasure, and two HUD
counters. There is no wall object in the hall and none in a chamber (the Wall
Room's four electrified walls are the single exception, and one of those four
is an OCAtari bug). Everything the controller knows about where it can walk was
either flood-filled with clone/restore or learned by walking into it.

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Every OCAtari call after the first visit to the Wall Room raises `AttributeError` | The extractor assigns a raw tuple into its own object list for the fourth Wall of room 3, and the entry poisons every later detection | Replace a malformed entry before each detect, in `arcade.object_env` | the game runs at all |
| 2 | The controller stands on the spawn cell and never moves again | Nothing responds for the first 15 decisions; the wall learner read that as walls in all four directions and shut its own spawn | Do not learn the map while frozen | first movement |
| 3 | Planned routes desynchronise within a few moves | The player travels ~1px/decision in the hall and ~1.35 in a chamber, and the first decision in a new direction moves nothing | Plan on a 4px lattice, closed loop | reaches a door |
| 4 | 2000 decisions oscillating one pixel outside a door band | Pressing into a door only works from the band's own lane; a tolerance around the band pressed into the wall beside it and the planner pulled it back | Require the lane | enters four chambers instead of one |
| 5 | The Wall Room is entered, immediately "left", and marked looted for 0 points | A collectable is reported only while it sits at its resting row, so its absence is not evidence the room is looted | Take the HUD score as the signal that a treasure was taken | no more phantom loots |
| 6 | Walking into a Hallmonster in an open corridor | A 4px lattice is far too coarse next to hostiles that move faster than the player | Per-decision veto: refuse any step that meets a hostile within three decisions | hall deaths 12 → 6 of 20 |
| 7 | Pressing DOWN into a chamber wall for 300 decisions | A wall and a death freeze both simply stop the move, so repair #2's guard had disabled wall learning entirely | The rest of the screen separates them — hostiles keep moving against a wall, everything stops in a freeze — so the world signature licenses the update | Skeleton and Serpant chambers become reachable |
| 8 | Most of the episode spent walking the hall, and getting it wrong | The hall map was being relearned by bumping, every episode, for the same fixed maze | Carry the flood-filled level-1 hall as a 79-row bitmask and route on it exactly | IQM 711 → 756 |
| 9 | Nothing in the run had ever pressed FIRE | The manual's own tip is the largest thing in the game: a hostile shot **after** the treasure pays 100, and there are three per chamber | Line up on the nearest hostile's row and fire instead of turning for the door | IQM 200 → 711, 15/15 seeds |
| 10 | Dying to the hostile being shot at | Every directional FIRE also moves, so turning to aim walks into the target | Track the facing; a shot from a facing already on target is a plain FIRE | IQM 756 → 878, 12/15 |

## Rejected

| Hypothesis | Result |
|---|---|
| A chamber has a dwell budget (standing still in one kills after ~85 decisions, seed-independent), so abandon the treasure after N decisions | Decisively wrong. 60 and 90 both score **zero**; 130 scores 200 with min 0. The treasure is the only reward there is and leaving without it is strictly worse than dying with it. The timer is real; acting on it is not. |
| Wider clearances are safer | `VETO_PAD` 5 and 8, `ROOM_PAD` 10, `HALL_PAD` 11, `LOOKAHEAD` 7 all measured; every one is flat or decisively worse than the values taken from the contact envelope. `VETO_PAD` 5 looked like +40 before the shooting mode existed and is −213 after it. |
| A wider alignment window gets more shots off | `ALIGN` 12: −167, 0/15. Firing at a row you are not actually on wastes the arrow and the decisions. |
| Skipping the Wall Room is worth a life | −40 for keeping it, 0/15 — inside the noise. Kept anyway on mechanism: its treasure is never in the object stream, its walls are lethal, and six of twenty deaths were in it for zero points. |

## Next step (a hypothesis, not an instruction)

Treat this as the weakest part of the run, because the framing behind it has
not been tested.

Everything above is level 1. The controller has never seen a level-2 hall, and
the carried hall map is the single thing it most depends on; on level 2 it
falls back to the coarse online learner, which is exactly the machinery
counterexample #8 says is too slow to survive. Before optimising level 1
further it is probably worth finding out whether a level-2 hall is ever
reached, and what it looks like — `ram_state[36]` is the level and
`ram_state[90]` the room, both readable from `ProbeEnvironment.ram()`.

The other open lever is the shooting rate. Eleven of twenty deaths are now in
`chamber:shoot`, all of them after the treasure is banked, so they are cheap;
but they end the room early and each one leaves up to 200 points of hostiles
alive. The veto is tuned for approaching a treasure, not for standing in a
firing line, and nothing has measured them separately.
