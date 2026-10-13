# Ms. Pac-Man continuation memory (2026-09-08)

## Selected policy and result

The retained `policy.py` keeps the inherited graph planner and adds only public
respawn handling.  A decrease in HUD `Lives` marks the death animation; the
policy holds its last direction while the screen is frozen, clears player
motion and named-ghost motion memory, and resumes planning after the visible
player position moves more than 16 pixels from the collision position.

Final standalone development evaluation on seeds 0..7 (all natural game overs,
10,000-decision guard) returned:

`[2040, 6640, 1670, 5860, 3410, 3690, 5270, 5320]`, mean **4237.5**.

The unchanged `baseline_policy.py` was reproduced locally before experiments.
It exactly matched the inherited handoff: `[3880, 3990, 1670, 5860, 2360,
3690, 5270, 5390]`, mean **4013.75**, all natural endings.  Thus the selected
paired total is +1790 points (+5.6% mean).  The selected policy improves seeds
1 and 4, ties 2/3/5/6, and regresses 0 and slightly 7; the gain is real on this
development set but high-variance.

Visible pellet-layout replenishments were counted separately.  Baseline had
one (seed 3); the selected policy had two (seeds 1 and 3).  This is a public
layout-change proxy, not a claim about hidden level state.

## Observations and interpretation

Observed: all 24 baseline life losses had an ordinary named ghost nearest the
player; none had `WhiteGhost` nearest.  Several loss windows contained late or
harmful direction changes, but simply increasing avoidance was damaging.
After a nonterminal loss, public positions freeze for about 20 decisions and
then the player and ghosts visibly jump to their starting region.  The inherited
policy carried collision-time motion across that jump; `last_lives` existed but
was unused.

Hypothesis: stale motion/ghost-heading memory and the action requested through
the frozen interval create a poor start for some subsequent lives.  The selected
change is justified by the public discontinuity and matched outcomes.  Whether
freeze-time requests specifically affect the sticky predecessor is not proven.

The plausible alternative was insufficiently conservative normal-ghost safety.
Counterexperiments rejected it as a simple fix:

- interception threshold 13 -> 17: mean 2598.75;
- override followed by local flee inside 25 pixels: mean 2885;
- veto reversals into a close pursuer: mean 3342.5.

Stronger frightened-ghost pursuit also failed (mean 3131.25), so scoring-window
underuse was not selected.  A cleaner reset only at the visible teleport scored
4191.25; holding the collision-time action through the freeze scored 4237.5 and
was retained.

## Matched continuation validation

For each seed 0..7, a live baseline run was checkpointed immediately after its
first public `Lives` decrease.  Candidate memory was rebuilt by public
observation-prefix replay; the candidate is behaviorally identical before that
decrease.  Baseline and candidate were then restored from the same checkpoint
with replacement sticky seeds 101..104 and run up to 500 decisions or the next
life loss.  Across 32 paired branches the selected candidate had **7 return
wins, 25 ties, and 0 losses**.  Improvements occurred at seed-1 and seed-4
checkpoints; seed 0 survived roughly twice as long but earned the same 100
points; the other checkpoint families tied.  These are bounded sticky
continuations, not complete episodes, and native game randomness remained the
saved checkpoint state.

## Assumptions, limits, next bottleneck

- HUD `Lives` is treated as the public reserve-life counter; only decreases
  trigger the logic.  A greater-than-16-pixel displacement while waiting is
  treated as the visible respawn discontinuity.
- Eight fixed reset seeds have already been used repeatedly across generations,
  so selection bias remains.  The matched replacement-sticky branches reduce
  but do not remove it.
- The next bottleneck is still ordinary-ghost interception.  Existing branching
  reachability is valuable per the inherited evidence, yet observed fatal
  approaches show both late and overreactive choices.  A future change should
  improve short-horizon motion calibration at reachable danger checkpoints,
  including tunnel wrapping, without blanket flee/threshold changes.
