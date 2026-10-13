# Findings from this capsule (2026-10-07)

Final retained winner: `fast_capture.py`, installed as the sole `policy.py`.
Complete raw return 56,900 on every development seed 0..23, guard 20,000,
native game_over at 5,158 decisions. Exact final entry was evaluated in isolation
on seeds 8..23; its source hash matches the earlier 0..7 evaluations.
Matched seeds 0..7 improve v14's 51,800 by 5,100 on every seed. INCUMBENT.json
records immutable hashes, all results and the selected artifact. These are
adaptive development observations; identical trajectories are not independent
evidence from repeated deterministic trials. HNS and final seeds are unavailable.

Later candidates, all complete episodes, seeds 0 and 1 unless stated otherwise:
v9: 6,800; v13: 10,100; v14: 51,800; v15: 39,200; clear_v16: 39,500;
farm_right: 48,200; farm_left: 49,700. No weaker candidate replaced the winner.
Fixed first-floor farming positions (seed 0, same guard) returned:
bottom: 4,400; x=32: 13,700; 39: 17,600; 55: 24,500; 71: 29,300;
87: 29,300; 103: 15,200; 119: 5,300. Actual stopping position can coast beyond
the target while the current jump finishes.

Important repairs and remaining questions:
- Rivet screen starts at Player (32,150) jumping, ground y=155. Left ladder
  alignment 39 or 40 works. Four rivet floors have ground y=127,99,71,43 and
  rivets at (52 or 104, 144/116/88/60). Right outer ladder from floor 1 to
  floor 2 did not climb in the public scan. Ladder 96 does climb.
- Removed rivets become dangerous holes. Continuous directional FIRE alone
  can land inside a hole. A fresh moving jump from a suitable takeoff clears
  it. The late case `removed_left_rivet_gap` fails for all tested policies:
  it is already committed to a bad jump, so keep it as an honest failure.
- v13 carried stale gap state between floors; v14 resets that memory.
- Stationary FIRE repeats jumps. Grounded post-observations occur sparsely;
  controls can wait forever if they require ground AND a narrow enemy window.
  `fire_phase_probe.json` shows RIGHTFIRE begins movement on a later jump,
  UP eventually climbs from x=96, and NOOP ends the current jump.
- `escape_probe.json` correctly ranked moving LEFTFIRE above stationary FIRE
  and plain LEFT at a 40-step island case on declared reward/progress/life utility.
  Better local progress did not improve full return.
- Additional screen completion and farm-then-exit candidates are being tested;
  so is a barrel hammer opportunity. Keep all comparisons and explicit failures.

Repair recipes are in cases.json; definitions case_tests_v1.py. All setup
digests reproduced in the suites. v13/v14 pass first ladder, barrel clear, top
crossing and initial rivet progress; both fail the late gap case. Final policies
must remain standard-library-only, with all instance memory deepcopy-compatible.

Only GAME.md and public object experiments were used. Seeds 0 and 1 have
produced identical early trajectories for each tested controller; these are
adaptive development results, not independent validation.

- Initial FIRE starts play and initiates a stationary jump. Wait ten decisions
  before aligning the first ladder; moving during that jump changes the later
  position lattice. Horizontal speed is approximately 4/3 pixels per decision.
- UP has priority over horizontal input in diagonal actions. UP+RIGHT does not
  walk. Visible ladder envelopes include broken ladders.
- Verified ascending barrel route: sprite left coordinates 105, 77, 85, 65,
  105. The final visible ladder is at x=76; its likely alignment is x=75.
  x=97 on the fourth floor does not climb. x=45 is usable but the initial
  arrival collides with a descending barrel during ascent.
- Player floor height changes with horizontal position. A decrease in y while
  walking is not evidence of ladder ascent. Track the previous action and
  finish a climb when upward motion stops, rather than using a fixed y cutoff.
- LEFTFIRE maintains horizontal movement and repeated jumps. From the saved
  upper-platform case it passed a barrel and earned 100 points; LEFT collided.
  A single earlier jump expired before the crossing. The jump sprite is five
  pixels above its corresponding grounded box; native jumping also affects
  collisions beyond what box overlap predicts.
- Death animation freezes public sprites before Lives changes. Lives denotes
  reserves and only a later decrease confirms a lost life. Public freeze alone
  is not survival or safe ladder completion.

Sources and evidence: baseline_v0.py, climb_v1.py, route_v2.py through
route_v4.py, controller_v5.py; baseline01.json, climb01.json, route2_01.json,
controller_v5_result.json; cases.json, case_tests_v1.py, regressions.jsonl;
route_probe.json, upper_probe.json, jump_probe.json. Declared model rankings
were checked with repair.test_decisions. The padded upper-ladder probe changed
arrival timing and caused deaths that the direct x=65 natural route avoided.

Later controlled failures (complete seeds 0/1, guard 20,000): hammer_inc 8,100; hammer_aligned 7,900; hammer_safe 8,000; hammer_safe4 5,600. The saved post-hammer ladder repair passes (old fails), but native arrival timing still collides, so none replaced v14. fast_farm 5,000; fast_safe 5,300; fast_safe3 7,400; fast_safe4 5,300. A successful ascent alone leaves the second-floor fireball on the other side of the removed right rivet; capture timing is being tested. safe_climb_probe has two incorrect ranking pairs and observed regret 2,060: waiting 20 decisions survived; 45 did not. Direction of both floor fireballs is required, not just distance. Keep these wrong predictions as counterexamples.

PROMOTED fast_capture.py to policy.py after complete matched seeds 0..7: every return 56,900 versus v14 51,800 (+5,100 per seed), game_over at 5,158, guard 20,000. Sources frozen at hash 87cf4bdc2582981701b3e6240df893164e0adb37d2d3fa086980649f38774692. First four repair cases pass for both. Late removed gap and post-hammer ladder both fail for both. Old right-island arrival gives a return regression for new prefix-conditioned memory (0 vs 12,800); neither meets exit contract, and new policy naturally reaches a different island arrival. Inner-ladder case new passes; old is unknown at 160, not a pass. fast_capture6/7 tie 56,900. Failed early hammer departure scores 7,800.

Capture mechanism probe capture_probe.json from natural inner-ladder top: immediate RIGHTFIRE earns 100/90 decisions, NOOP10+FIRE15+RIGHTFIRE65 earns 1,000, stationary FIRE earns 400; declared rankings have zero wrong pairs, one overlapping/unknown pair, regret 0. Immediate leaves Fireball at x100 on the other side of right gap; delayed leaves x108 on Player side. run_cases capture: immediate unknown at 120, timed passes with 30-step handoff at 71 and reward800. Completion variants remain failures: farm_finish 36,100; finish_early 8,200, complete on both seeds0/1.

Rivet completion frontier: farm_finish3 41,000; farm_facing_only 41,400; early3 8,300 (both0/1, complete). Facing repair passes saved pickup case, old fails, +800 local points. Natural full route removes seven rivets before stalling on DOWN at Player39,y71. Descent probe rejects release hypothesis (wrong ranks2, unknown2, regret28); RIGHT1 then DOWN gives progress28, hold/release/RIGHT2 give0. Alignment x40 is accepted for DOWN; x39 works for UP but not this descent. New descent repair passes plus handoff; old unknown at70. farm_complete5 is being checked as a whole episode, rather than promoted on progress.

A later descent contrast revised the alignment explanation: horizontal input releases the completed ladder, whereas NOOP does not. RIGHT1+DOWN55 reaches only y99 from y71; RIGHT1+DOWN24+RIGHT+LEFT+DOWN29 reaches y127. Model ranking has zero wrong, one unknown, regret0. Both saved descent contracts pass for farm_complete7 (baseline unknown, not passed). Nonetheless complete7 returns39,400 and stalls on FIRE at ladder bottom. complete8 adds plain step-off and confirms hammer facing with the held public Hammer position. complete9 exits farm at2,500 bonus for more time. Natural shared farm arrival is now an executable case at1000 decisions.


Final rejected frontier: complete8/10 41,000, complete9/11 35,600,
complete12 20,400, complete13 18,500. Complete12 actually clears the rivet
screen at decision 1,875, then loses all lives on the next barrel screen.
Startup delays 0/50/100 each return 20,400; added stationary protection on that
barrel screen returns 30,000. All are complete matched seeds0/1 and remain below
56,900. The down endpoint needs two additional DOWN decisions after observed
y=127, followed by three plain RIGHT steps before moving FIRE. The successful
local step-off does not establish a better complete policy. The later model
probe rejects stationary-jump and settle alternatives; preserve its wrong and
unknown rankings. Short moving jumps advance about 11 pixels, so existing gaps
need a suitable takeoff; do not infer safety from visual box overlap alone.
