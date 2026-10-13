# User workflow preferences for MZR fidelity — 13 October 2026

These are coordinator instructions, not learner/discovery capsule content.
The user prioritizes progress in empirical fidelity diagnosis and explicitly
allows parallel tools/subagents and intermediate conclusions while work continues.
Original frozen policy behavior remains unchanged; object-adapter porting only.

* New test development is a separate task. Do not routinely add repository pytest
  cases to a fidelity fix. Use targeted native probes, retained traces and unchanged
  policy behavior as evidence; perform existing relevant required checks as needed.
* Errors and hypothesis revisions are normal. Preserve failed attempts and charged
  frames, identify obsolete assumptions, and repeat affected checks rather than
  restarting unrelated work. Avoid optimizing for test-code volume.
* Use JIT for future repeated native JAX diagnostic transitions. Compile/runtime
  overhead and steady-state throughput should be recognized early. The latest
  evaluate.py, run_tests_jit.py and run_tests_enemies.py are compiled; the retained
  failed run_tests.py and ordinary upstream pytest fixture are not globally JIT-fixed.
  Historical evidence scripts must remain labeled with their original scope.
* A plateau is a new finding and a reason to start causal work concurrently, not a
  universal stopping rule. Keep a running rollout when it may inform that question;
  use reserved budgets as bounds. At the room23 plateau, investigate ALE/JAX rope
  anchors/width/control in parallel with the existing rollout and other checks.
* Reuse a working evaluator with explicit source/adapter/seed/limit configuration.
  Avoid per-fix runner proliferation, repeated manual reconstruction of paths and
  manifests, and long reports on the critical path. Freeze/ledger obligations remain;
  their implementation should reuse prior verified identities where appropriate.
* Report concrete completed findings, remaining uncertainty and actual background
  task status promptly. Do not imply scheduled or continued background work unless
  a real running task exists. No automation or independent discovery implied.

Semantics: consistent alternative dynamics can be learnable while violating ALE
fidelity; observation/physics consistency and renderer/adapter issues are separate.
Latest source fix: montezuma-fidelity@433b5750; unchanged policy keeps sword through
room5 and reaches6000/room23, with a bounded20k-decision rope plateau.
