# Donkey Kong learning report

The selected policy is `policy.py`, identical to `fast_capture.py`.
The objective was complete-episode raw return. HNS is unavailable. Only GAME.md
and public object observations, action histories, and public experiments were
used. All results below are adaptive development data; final seeds were inaccessible.

## Selection evidence

Every comparison used explicit seeds and a 20,000-decision guard, except the
early zero-return baseline, which used 5,000 and finished at 513 decisions.
Later selected episodes finished at native game-over rather than the guard.

| Policy | Seeds | Return on every listed seed | Decisions | Outcome |
|---|---|---:|---:|---|
| baseline_v0 | 0,1 | 0 | 513 | game_over |
| controller_v5 | 0,1 | 300 | 819 | game_over |
| controller_v8 | 0,1 | 4,400 | 5,158 | game_over |
| controller_v9 | 0..7 | 6,800 | 807 | game_over |
| controller_v13 | 0..7 | 10,100 | 1,675 | game_over |
| controller_v14 | 0..7 | 51,800 | 5,158 | game_over |
| final policy.py / fast_capture | 0..23 | 56,900 | 5,158 | game_over |

The matched v14/fast_capture comparison has eight gains of 5,100, no losses,
ties, failures, or incomplete pairs. Source hashes and evaluation references
are in INCUMBENT.json and the result files. The exact final policy.py also passes seeds 8..23: all 16 returns are 56,900,
with native game-over at 5,158 and no failures or guard truncations. Identical deterministic trajectories across tested seeds are not
independent evidence from rerunning the same policy on the same seed.

## Behavior and useful mechanisms

The policy clears the first barrel screen, then climbs two rivet floors. It
waits for a safe ascent window using the observed direction of both fireballs.
At the second floor, it times its moving jump so the fireball remains to the
right when the right rivet disappears. Stationary repeated FIRE then earns
jump rewards until bonus expiry. It repeats after the remaining lives reset.
The shorter route improves the time available for this reward source.

The capture contrast earned 1,000 points for timed entry, 100 for immediate
entry, and 400 for staying, over equal 90-decision branches. Public endpoints
place the fireball on opposite sides of the removed rivet in the first two
branches. The executable capture repair passes with handoff; the immediate
baseline exhausts its horizon and is unknown, not a pass.

## Repairs, prediction failures, and rejected candidates

Recipes are in cases.json and versioned contracts in case_tests_v1.py.
repair.run_cases outputs are preserved in regressions.jsonl and the named
regression files. Against v14, fast_capture preserves passes for the first
ladder, barrel clearance, top crossing, and initial rivet progress. Both fail
the already committed late gap and post-hammer cases. The old island arrival
has a prefix-conditioned local return regression for fast_capture; its own
natural island arrival differs, and its complete native episodes improve.
Prefix conditioning is explicitly not proof of natural reachability.

A hammer repair passes locally and adds 800 points, but its complete policies
lose lives later. Faster ascent without timing fails; ascent without capturing
the fireball leaves it across the gap and yields little reward. Waiting for
only the upper fireball was a wrong mechanism hypothesis: the lower fireball
can meet the player as the jump ends. Distance and direction both matter.

Further state-machine repairs remove seven rivets, reacquire descending
ladders through horizontal input, finish the descent before stepping off, and
shift the jump takeoff away from an existing gap. They eventually clear the
rivet screen but then lose lives on the next barrel screen. Full returns of
20,400 and 18,500 reject these candidates despite their local progress. Startup
delays of 0, 50, and 100 after that clearance each return 20,400. Additional stationary protection on the later barrel screen returns 30,000.
Failed policies never replaced the full-episode winner.

Declared multi-action predictions were scored with repair.test_decisions.
model_rankings.json includes correct, wrong, and unknown pairs and observed
regret. In particular, safe_climb_probe has two wrong pairs and regret 2,060;
descent_probe has two wrong pairs and regret 28; ladder_bottom_probe has three
wrong pairs and regret 993. These contradictions are retained. Later capture,
hammer-facing, and horizontal-descent contrasts support narrower corrected
rules, without claiming general model correctness.

episode_comparisons.csv preserves per-seed results. MEMORY.md records practical
findings and remaining limitations. The final controller uses instance memory,
is deepcopy-compatible, has no external imports or resources, and has been
evaluated through the isolated policy evaluator.

The final frontier repair was also compared against the retained winner at a shared natural farm arrival. The completion candidate passes the departure contract with 3,500 local points; the incumbent is unknown at the 500-decision horizon and earns 5,800. Its full return of 30,000 remains below 56,900, so progress does not justify promotion. The stop rationale and authoritative remaining budgets are recorded in STOP.json.
