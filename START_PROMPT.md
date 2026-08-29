# Start prompt

Read `TASK.md`, `GAME.md`, `INTERFACE.md`, `protocol.json`, and `MEMORY.md`.

Build the strongest clone-free Seaquest artifact you can under the declared
object-input and sticky-action protocol. Use complete behavioral traces and
real counterexamples—deaths, stalls, missed goals, low-value decisions, or
teacher disagreements—to decide what to investigate and change.

Run one experiment with two complementary uses of the same clone capability:

1. diagnostic counterfactuals that inform an explicit artifact repair;
2. an online planner/teacher whose decisions are distilled into a clone-free
   student, including data from states visited by that student.

The two arms are repair operators inside one counterexample-guided outer loop;
neither replaces that loop. Report the clone teacher separately and evaluate
only clone-free artifacts as final policies. Measure the teacher-to-artifact
loss and how much improvement over the clone-free baseline survives
distillation.

The supplied temporal layer is a minimal starting point, not a mandated final
representation. Change or replace it when evidence warrants. Likewise, choose
the policy class, planner, training method, action abstraction, objective,
diagnostics, and structural revisions yourself. Prefer the smallest experiment
that can materially improve or falsify the current approach, and continue
autonomously while a safe, decision-relevant next step remains.

Maintain `MEMORY.md` as compact persistent memory: commands, seeds, parent
artifact, hypothesis, predicted change, headline result, important failures,
and next step.
