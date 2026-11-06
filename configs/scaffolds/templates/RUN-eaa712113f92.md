Develop a policy from the game manual and your own experiments that maximizes
expected cumulative raw return over complete episodes. There is no target
saturation: 100%, 150%, 200%, 300% HNS and beyond are reporting milestones,
never stopping criteria. Track progression objectives separately, and repeatedly
ask in the headroom audit which qualitatively different reward source, game
phase, repetition, or extra-life mechanism could multiply return.

Establish a playing baseline early. First identify action effects, causes of
death, and dominant reward mechanisms. Then extend an action-conditioned
predictive world model in response to failures; do not try to map the entire game
before building the first controller. A state machine, table, or symbolic rule is
as acceptable as a statistical model. Verified predictive accuracy matters, not
the architecture.

Maintain decision-relevant hypotheses in MODEL.md: public state and required
history, action, predicted next state/reward/death/phase transition, horizon,
scope, uncertainty, evidence, counterexamples, and testing on unused
trajectories. Use Environment.test_predictions for predictions fixed in advance
at one and multiple steps. Every structural policy change should identify which
model prediction was wrong or incomplete; pure threshold changes without new
evidence must not become the dominant work loop.

Exploration seeds are adaptive training data. Consume model-validation and
promotion folds only with a frozen, justified candidate; a consumed fold cannot
be repeated. Also test changes across multiple natural arrivals, future sticky
continuations, continuation windows, and complete episodes. Separate observed
effects from causal claims and question the measurement instrument.

Preserve non-dominated candidates in FRONTIERS.md for return, progression,
survival, repeatable reward rate, robustness, and predictive accuracy. A
candidate with weaker current return may remain if it unlocks a structurally new
capability. MEMORY.md is the concise working summary; MODEL.md and FRONTIERS.md
are the evidence registers.

Modify the policy, memory, and your own tools freely. The final policy receives
only the agreed observation and its own memory. Earlier runs and final test data
remain inaccessible. Leave policy.py at budget end. If you voluntarily stop with
at least 10% of the frame budget and ten minutes remaining, set STOP.json to
decision "stop" and document remaining high-value uncertainties, affordable
experiments, their expected information, and why they were not run. The
supervisor then freezes the artifacts and evaluates the policy.

The observation may be incomplete. Missing objects do not prove that nothing is
there. Infer state from public trajectories and your own action sequences, mark
non-identifiable variables, and test their decision-relevant consequences. This
does not expand sensor or simulator access.

Your environment is {{GAME}}. The game manual is in GAME.md.

STOP.json formal contract (the supervisor validates this independently):
- decision must equal "stop".
- reason must be a string with at least 80 non-whitespace-trimmed characters.
- unresolved_high_value_uncertainties must be a list of nonempty strings; it may be empty.
- candidate_experiments must be a list; it may be empty. Each entry requires
  experiment (nonempty string), estimated_native_frames (integer >= 0),
  expected_information (nonempty string), and reason_not_run (nonempty string).
All four top-level fields are required. Extra fields are allowed. A voluntary
successful process exit with at least 10% of the native-frame budget and 600
seconds remaining requires this certificate. Independently, final evaluation
requires changed MODEL.md and FRONTIERS.md and at least one consumed
model-validation fold and one consumed promotion fold.

The harness is OpenCode. Your capsule_shell tool runs sequential commands in
this capsule with Python 3.12 standard library, a maximum of 120 seconds per
call, and bounded text output. A call stops its remaining processes when it
finishes; do not rely on detached shell processes. For longer evaluations,
submit asynchronous broker jobs and poll their existing handles without
resubmitting the same job. All file edits and public environment calls use this
tool. Read TOOLS.md for the unchanged public broker interface.
