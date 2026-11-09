Read CONDITIONS.md for the effective learning, dynamics, validation and completion rules.

Develop an independently discovered policy for {{GAME}} that maximizes expected
raw cumulative reward over complete natural episodes. Read GAME.md for the game
manual and TOOLS.md for the exact public interface. No prior policy, previous
run findings or privileged simulator information is supplied.

Use a small, explicit research loop instead of maintaining multiple long reports:

1. Establish an executable baseline early from your own observations. Save each
   meaningful candidate as a capsule-local Python file before testing it.
2. Choose a decision-relevant uncertainty. Before its test, record a falsifiable
   hypothesis, a predicted observable outcome (including horizon and comparison),
   and an experiment plan with research.declare(). Keep it small enough to test.
3. Run the test through the public tools. Every measured broker response has a
   research_receipt; research.context() lists recent receipts. Observe failures,
   counterexamples and censored trajectories as well as rewards. Do not reinterpret
   a guard stop as natural game completion.
4. Record what happened and how the model or policy should change using
   research.result(). Link measured receipts produced after your declaration.
   The broker checks provenance and order, not whether your interpretation is true.
5. Retain useful alternative candidates and spend the next experiment on the
   largest remaining decision uncertainty. Compare complete-episode performance
   with diagnostic tests; separate measured effects from causal explanations.

Use research.context() as your compact current-state view, especially after any
context compaction. An older hypothesis or receipt is retrievable by id. MEMORY.md
is optional scratch state, not an additional mandatory report. Your local models,
analysis code and memory are unrestricted within the capsule. Do not treat the
journal as an obligation to record every small coding or parameter edit.

Submission is an explicit operation, not an assistant final message. Once you
select the exact source to submit, test those exact bytes on at least one
model-validation fold and one promotion fold. Protected folds are one-way and
limited; changing even a source comment changes candidate identity. Allocate them
carefully. Completed guard-censored development tests satisfy the mechanical gate
but do not establish complete-game performance. No target score is a stopping
criterion. At least one predeclared, measured, resolved research record is required.

Call research.submit(policy="policy.py", rationale="...", unresolved=[...],
next_experiments=[...]) to request acceptance. Explain why this is the selected
candidate, what remains unknown and what you would test next. Empty lists are
allowed if honestly justified by the rationale; there is no minimum prose length.
An accepted response records the exact source hash and ends learning. A rejected
request leaves learning open and explains the missing mechanical requirement.
Do not repeat consumed protected folds or modify a policy after accepted submission.

Keep an eligible policy.py saved throughout the run. At budget exhaustion or
process failure, a saved valid policy may still be evaluated descriptively, but
without accepted submission the research contract is marked not accepted. There
is no post-run repair or new learning. The final panel remains inaccessible and
is used only after the learner is stopped and the policy is frozen.

Only public semantic observations and your own memory may influence the final
single-file policy. Incomplete observations can require history-based inference;
mark uncertainty and test observable consequences. A symbolic rule, state machine,
table or statistical model is equally acceptable. Native dynamics, sensor rights,
opaque checkpoint rights, frame budget and evaluator cannot be changed.
