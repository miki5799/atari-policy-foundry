# Journal: seaquest

**Session-scoped and disposable.** Terse: git already records what changed.
Durable facts belong in `MECHANICS.md`.

- env / date / model: seaquest / 2026-08-30 / Opus 5
- base commit: pre-monorepo `b558b63`
- incumbent: `policies/lane_planner.py` — IQM 101,129 / median 89,750 /
  13.3 deaths per episode over probe+search (seeds 0-4, 10-19), all 15 episodes
  terminating naturally. Deaths are high because extra submarines arrive every
  10,000 points; no episode was censored.
- frozen as: not frozen
- held-out: **untouched.** Seeds 1000-1019 have never been run.

Seaquest is warm by design: it is the proof of concept for the harness, not a
clean discovery measurement. `pristine/seaquest` is the cold-start base.

## Counterexamples

The eight repairs that produced this artifact are in the commit history of the
pre-monorepo run, and their conclusions are in `MECHANICS.md`. The two largest,
for orientation:

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| 1 | Empty-hold deaths at the surface | Any contact with y=46 spends a restock: one carried diver, or a life | Refuse any move reaching y<=46, and any upward move from y<=50, unless a surface is wanted or the tank is full | IQM 64,958 -> 104,416 |
| 2 | Deaths frozen in place at the surface | Surfacing locks the sub for the whole refill, in the patrol submarine's lane | Pick the surfacing column whose patrol window outlasts the refill; block the ascent when it does not | large, panel-level |

## Rejected

| Hypothesis | Result |
|---|---|
| Bonus for the number of surviving escape routes | IQM 13,408 -> 4,037 (weight 22) and 4,367 (weight 6). Reverted. |
| Hold-direction survival model instead of grid reachability | Complete traces showed the distinction that matters inside shark waves is whether *an* escape route exists, not whether one direction works |

## Next step (a hypothesis, not an instruction)

Three things are open, in the order I would take them:

1. **Freeze and validate.** The artifact has never met seeds 1000-1019. One
   command, and the run currently has no primary result.
2. Residual `EMPTY_HOLD_SURFACE` deaths survive the ascent guard and were never
   attributed to a mechanism. The guard treats the surface as a line; the
   unexplained cases may be a second way to reach it.
3. `MECHANICS.md` records six frames that survived a full reported-box overlap
   with a Shark. Written off as extraction noise at the time, never checked.

The framing all three assume is that the planner's geometry is right and its
failures are local. That framing produced eight straight wins and could still
be the thing that is wrong.
