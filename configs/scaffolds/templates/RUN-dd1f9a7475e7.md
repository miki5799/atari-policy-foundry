Develop a policy for {{GAME}} that maximizes expected cumulative raw return over
complete episodes. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

You have {{NATIVE_FRAME_BUDGET}} native simulation frames and
{{LEARNING_SECONDS}} seconds. All executed simulation steps count against the
budget. HNS values are reporting measures, not target thresholds.

Use only the provided information and permitted interfaces.

Leave a standalone policy.py by the end of the budget, defining Policy(),
optional reset(), and act(observation) -> int. Follow the size, import,
validation and isolation rules in TOOLS.md. The selected policy is then frozen
and independently evaluated.

The final submitted policy is evaluated independently on 20 fresh reserved
starts, ending each episode on game-over or a guard of 200,000 decisions
(800,000 native frames maximum). Guarded and natural outcomes are reported
separately. Final evaluation is outside the learning budget and provides no
further learning feedback.

Development uses only native seed 0. There are no protected or required validation folds.
After policy freeze, the evaluator also runs one episode on development seed 0,
reported separately from the 20 fresh-start evaluation. Neither final result
provides further learning feedback. {{GAME_TITLE}} retains its native seeded dynamics;
fixing development seed makes identical action sequences reproducible.
