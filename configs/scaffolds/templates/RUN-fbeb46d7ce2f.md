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

The final submitted policy is frozen and evaluated on one independent execution,
ending on game-over or 200,000 decisions (800,000 native frames maximum).
{{GAME_TITLE}} native reset seeds do not diversify gameplay. This final seed is
accounting only and is not an unseen-gameplay generalization test.

Development uses the reusable native seed pool 0 through 7; you may choose any allowed subset.
There are no protected or required validation folds. All development simulation
counts against the learning budget. Final evaluation is outside that budget
and returns no further learning feedback. Native game dynamics are unchanged.
