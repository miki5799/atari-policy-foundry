# Seaquest development notes

All evidence comes from this capsule's public experiments. Development seeds are
adaptive data; exact replays are diagnostic, not independent samples.

## Incumbents

- v01: early diver-chasing baseline, static box repulsion, oxygen threshold 18.
  Full episodes on seeds 0..3 returned 380, 1040, 280, 160.
- v02: movement bounds corrected to x=21..134, y=46..141; nearby enemies influence
  firing direction. Improved all 12 matched seeds 0..11 (all game-over episodes).
  Mean on seeds 0..3: 4645 versus v01's 465. Broad seeds 4..11: +5420 mean delta.
- v03 (former incumbent): oxygen threshold 10; diver aim height 3 pixels higher;
  target x clamped. On seeds 0..7, 7 gains and 1 loss versus v02. On seeds 8..15,
  4 gains, 4 losses, +1061.25 mean delta; all full episodes. Retained for higher
  expected return across the combined panel, while preserving v02 and failures.

## Mechanics and failures

- Initial oxygen refills from 0 to 64 at roughly 2 units/decision. Movement is
  disabled until refill finishes (~32 decisions). Nominal movement is 4 px per
  decision. Underwater oxygen drains ~1 unit per 8 decisions.
- First diver/shark lane coordinates cluster around 69, 93, 117, 137/141.
  Shark display y oscillates. Enemy/diver x motion initially ~1.33 px/decision;
  enemies speed up after full deliveries and can appear as coincident pairs.
- PlayerMissile x moves ~20 px/decision. Its public y changes with player y;
  public boxes are not established native collision geometry.
- At the recorded left-boundary failure, 40 RIGHTFIRE decisions give +20 with no
  lost life; LEFTFIRE, UPFIRE and DOWNFIRE lose a life. The original prediction
  that UPFIRE was safe was false (decision_mechanics.json).
- At a separate v02 natural arrival after a delivery, 40 UPFIRE gives +60,
  RIGHTFIRE and LEFTFIRE survive with 0, DOWNFIRE loses a life. Declaring LEFTFIRE
  unsafe was false (decision_motion.json). Vertical firing/collision bands need
  measurement rather than trusting displayed rectangle overlap.

## Executable evidence

cases.json contains replayable public-prefix recipes. case_tests.py version 1
defines an 80-decision survival contract. v02 and v03 both fail the two recorded
cases; these failures remain counterexamples, despite full-episode gains.
repairs_v02.jsonl and repairs_v03.jsonl preserve reports and history references.
v04's shot/danger forecast improved a case but lost six of eight complete episodes;
it was rejected. Static geometry with careful goals remains competitive.

## Later improvements and model tests

- v14 (former incumbent): includes SurfaceSubmarine in avoidance, descends
  vertically below y=60 after refilling, and keeps diver targets at x=32..123.
  Across all 24 matched seeds, mean return 14875.42 versus v03's 8932.5:
  17 gains, 7 losses, zero incomplete episodes. See comparison_v14_v03_24.json.
  It passes paired-sharks and patrol-departure cases, but fails two lane traps.
- Wider x=40..115 margin v15 improved early seeds but was weaker than v14 on
  the broader cohort. All comparisons remain adaptive development evidence.
- Pure low-difficulty farming (v09/v10) was much weaker and rejected.
- Partial-refill banking (v20/v21) helps some early seeds, but neither beats
  v14 across the combined first 16 seeds. Sources and complete results retained.
- No-diver enemy hunting v23 improves full 24-seed mean to 16619.58 from v14's
  14875.42 (14 gains, 10 losses). Early threat-facing v26 does not beat v14
  across the first 16 full episodes. Observed-heading-only v25 is weaker alone.

Patrol return mechanics observed in public traces:
- The surface patrol moves ~1 px/decision to the left. It clips at x=0 near
  exit; in one natural trace it was absent for 25 decisions before x=159 reentry.
- It pauses during full-group oxygen bonus and diver transfer, resumes during
  oxygen refill, and can kill the immobile player before refill finishes.
- At seed 12's v14 return from (33,114), cargo=6, oxygen=45, patrol x=92,
  holding x=33 loses a life during refill. Action branches to x=97 and x=129
  complete refill with minimum public patrol gaps of 15 and 53 respectively.
  Predicted ordering was correct (decision_return.json). v27's planned column
  passes the 150-decision executable case where v14 fails.
- Controls during initial refill are ignored: early LEFTFIRE then DOWNFIRE keeps
  later shots facing right; sustained LEFTFIRE through activation turns left.
  First emitted missile is a poor heading measure because it may precede the
  first active control. v2 uses the latest shot (decision_facing_v2.json).

The replay suites use recorded-observation-prefix conditioning as specified by
repair.py. Action-dependent facing/goal memories can be counterfactual; local
results do not establish natural reachability. Whole episodes are required.

## Final selection and retained alternatives

The selected root policy.py is byte-identical to v34.py (6955 bytes; source SHA256
e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3).

- v33 adds shot-aware body repulsion to v23. It estimates missile travel and
  firing delay against an approximate body closing time. Discounting repulsion
  when a shot is predicted to arrive first gives mean 44662.50 across all 24
  complete episodes. This is a useful heuristic, not verified exact dynamics.
- v34 adds a patrol-aware return column and observes actual horizontal movement
  to track facing. It resets facing right on observed life loss. Requested
  horizontal controls can be ignored at refill/bounds, so requested-action
  facing is unreliable. The combination gives mean 47917.92, median 43515,
  range 10120..99120 on all 24 complete episodes, guard 20000 throughout.
- Against v23, v34 wins all 24 seeds, mean delta +31298.33. Against v33, it has
  15 gains and 9 losses, mean delta +3255.42. These are adaptive development
  comparisons, not independent validation or final-seed estimates.
- The return planner is approximate: it predicts patrol motion during arrival
  and refill with a modulo wrap, although one observed exit has a 25-decision
  absence. It passes the recorded patrol-refill case; it is not a proven model.
- v35 (return planner without observed heading) is weaker in the first eight
  episodes. v37 (higher bottom diver target alone) is also weaker than v34.
- v38 narrows vertical body avoidance globally and raises the bottom target.
  It passes all six local cases, but loses 8676.25 mean return versus v34 over
  eight matched complete episodes (four gains/four losses). Retain as a
  counterexample to selecting a policy solely for better local survival.
- v39 restricts the narrowed margin to bottom bodies and bottom player candidate
  positions. Its bottom case still fails. Seeds 0..3 have three gains/one loss,
  mean delta -995. Over complete seeds 0..7 it loses 8027.5 mean return, with
  four gains/four losses; it is rejected. See comparison_v39_v34_8.json.

The exact root policy.py was submitted to the isolated evaluator on seed 1,
guard 20000. It reproduced return 10120, 3054 decisions, 12216 native frames,
ending at game over. This validates the artifact and reproduces an existing
deterministic result; it adds no independent performance evidence.

## Final executable cases and model falsifications

cases.json has six recipes with public-prefix digests, original actions/seeds,
source versions, and version-1 executable survival contracts. v34 passes five;
the bottom-boundary-approach remains a failure. repairs_compatible.jsonl compares
v34, v33 and v38 with heading reconstructed from public motion during the prefix
and first branch act. All six setups are tested; there are no unknown outcomes
or setup mismatches. v33 passes four, v38 six. Counterfactual goal memories remain
prefix-conditioned and do not demonstrate that a candidate naturally reaches
the state. Sources, recipes, test functions and reports are preserved.

Multiple-action predictions were declared before decision-ranking experiments:
- decision_surface.json and decision_departure.json correctly distinguish safe
  descent/escape actions from lethal alternatives, subject to overlapping
  utility intervals reported as unknown.
- decision_facing.json uses the initial shot and makes two wrong rankings;
  decision_facing_v2.json corrects the measurement to the latest shot. The
  observed respawn-facing probe also supports resetting heading to the right.
- decision_return.json correctly ranks wide refill gaps above holding the
  unsafe column, but subsequent survival beyond the measured refill is not
  established by that gap utility alone.
- decision_shooting.json and v2 wrongly predict that a horizontal or one-step
  upward firing branch survives. In decision_shooting_v3.json, two vertical
  alignment steps plus correct facing survive, with or without firing during
  alignment. Predicting that early firing is unsafe is false. Delayed firing
  is therefore not an established explanation for the failure.

Bottom geometry, upper-lane pressure during bottom escape, missile alignment,
coincident fast enemies, and patrol reentry timing remain useful open questions.
Full-episode evidence takes priority over a locally plausible explanation.
