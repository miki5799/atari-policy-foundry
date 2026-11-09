Read CONDITIONS.md for the effective learning, dynamics, validation and completion rules.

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

Exploration seeds are adaptive training data. During discovery, use the shortest
experiment and the fewest seeds that can distinguish the live hypotheses; do
not make broad robustness or complete-candidate evaluation the routine inner
loop. Widen evidence only after a material return or capability signal. Use any protected tests declared in CONDITIONS.md only with a frozen, justified candidate. Use multiple natural arrivals,
continuation windows, exact checkpoint replays, and complete episodes where
they resolve a decision or confirm a serious candidate. Separate observed
effects from causal claims and question the measurement instrument.

Preserve non-dominated candidates in FRONTIERS.md for return, progression,
survival, repeatable reward rate, robustness, and predictive accuracy. A
candidate with weaker current return may remain if it unlocks a structurally new
capability. MEMORY.md is the concise working summary; MODEL.md and FRONTIERS.md
are the evidence registers.

Modify the policy, memory, and your own tools freely. The final policy receives
only the agreed observation and its own memory. Earlier runs and final test data
remain inaccessible. Leave policy.py at budget end. Follow the completion rules in CONDITIONS.md; the supervisor freezes your artifacts.

The observation may be incomplete. Missing objects do not prove that nothing is
there. Infer state from public trajectories and your own action sequences, mark
non-identifiable variables, and test their decision-relevant consequences. This
does not expand sensor or simulator access.

Your environment is {{GAME}}. The game manual is in GAME.md.
