# Local mechanics contract, before qualification

Revision `seaquest-quantized-motion-mechanics.1`; base40786df. This is developer
repair of one existing policy, not an independent learner or a new game run.
Original/current policies, original repository and previous traces remain
unchanged. Main onboarding/coordination has precedence over historical files.

## Question and selected change

The retained candidate public path has Shark-y97→96→96→95. At input85 its old
motion repair chooses UPFIRE, moves player75→71, then at input86 (zero observed
delta) chooses DOWNFIRE and moves71→75. The source uses only the latest y-delta,
so one quantized zero collapses its motion forecast. Both previously declared
encounter windows had zero life losses. The observed reversal is not evidence
of collision, a failed shot or a performance loss.

Use one bounded uncertainty interval after a unique consecutive nonzero public
delta followed by one zero: include both zero and that last delta for exactly
one decision. The observed delta itself remains zero; no native velocity is
invented. A second zero expires the interval. A new nonzero delta immediately
replaces it, including a sign reversal. Nonconsecutive observations, life/reset,
ambiguous previous/current matches, large jumps or new unmatched spawns clear
this extension. Matching thresholds stay those of40786df. One-decision swept
boxes retain current occupancy and all endpoints of this interval. Shot-risk
discount may apply only when the fireline remains inside every predicted box
at the existing bounded hit time; uncertainty never promises a kill. All other
target, oxygen, surface, horizontal and action machinery stays unchanged.

This is deliberately a local heuristic. A stationary shark immediately after a
move may receive one extra conservative sweep; the contract does not pretend
that its hidden phase/velocity is known. Intervals are not extended indefinitely,
and no game or global collision-proof semantics are added.

## Desired reaction fixed before reading controller outputs

1. Primary retained candidate input86: matched Shark(46,96,8,7), player(48,71,
   16,11), preceding public Shark97→96. The interval[-1,0] means swept y95..103.
   A return down to player-y75 has gap9 and enters the existing strict risk band
   `gapy<10`; holding y71 has gap13. The new chosen action must avoid immediate
   downwards return and keep predicted vertical box gap>=10 for this shark.
   Report all Original/current/new outputs, including any earlier differences;
   do not demand a particular replacement action or a higher score.
2. Pure -1/0/-1 and +1/0/+1 cases retain one zero interval; stationary0/0/0
   remains[0,0]. -1/0/+1 adopts the positive sign immediately. The next zero after
   a hold clears it. No extension survives reset/gap/ambiguous identity.
3. Finite firing geometry: a currently aligned target at y80,h7 and fireline87
   with uncertainty[-1,0] must not receive the old0.45 shot-risk discount. At
   stationary[0,0] it must retain the old discount under otherwise identical
   conditions. These are geometric preconditions, not actual bullet-hit claims.
4. Actual full-controller regression cases use the previous three stationary
   y-sequences70/82/95, plus declared reversal, gap, ambiguity and reset cases.
   Fresh stationary outputs must match Original/current/new. On the final
   reversal/gap/ambiguity input new must match current40786df; a reset followed
   by the same stationary sequence must reproduce its fresh outputs. Report
   The full motion-then-stop97→96→96→96→96 sequence must match current from
   the second zero onward, so there is no continued flight from retained motion.
   sequences in full; if a desired condition fails, retain the failed result
   and reassess this specific hypothesis rather than tune arbitrary constants.

## Method and information boundary

Actual original/current/new full controllers run in three native Seatbelt
PolicyProcess workers with the existing explicitly pinned Python. Only public
objects and episode_step cross the policy boundary. Auth/provider/JAX/runtime
are never imported. Source/process/worker/interpreter/data/contract hashes are
recorded. Pure authored helper methods are separately AST-extracted to inspect
motion/geometry; the full controller is never run in the coordinator process.

Both chronological retained paths contain every public input0..87. Original
must reproduce its own historical88 actions, current must reproduce its own88;
all three then receive both paths with reset. After a changed action, subsequent
observations still come from that retained path: **teacher forcing**, not a new
candidate trajectory. In particular a new action at86 does not change the
retained player input87. The geometric assertion concerns the declared input
and modeled one-step action endpoints, not an unobserved successor trajectory.

No gameframes, new starts/reservations, full episodes, finals or learned benefit
are measured. No action-change count/return establishes improvement. The finite
local mechanical result and remaining native behavioral benefit are reported
separately. No automatic native follow-up, new policy iteration or measurement
budget is authorized by this contract. Source must be clean/committed before
any worker; use a fresh output directory and retain every attempt.
