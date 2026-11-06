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

The final submitted policy is frozen and evaluated on 20 fresh reserved native
seeds, ending each episode on game-over or 200,000 decisions (800,000 native
frames maximum). Afterward, one episode on development seed 0 is reported
separately and excluded from the fresh-start primary mean.

Development uses the reusable native seed pool 0 through 7; you may choose any allowed subset.
There are no protected or required validation folds. All development simulation
counts against the learning budget. Final evaluation is outside that budget
and returns no further learning feedback. Native game dynamics are unchanged.
