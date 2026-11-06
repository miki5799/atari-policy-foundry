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

The frozen policy receives exactly one final evaluation episode, ending at
game-over or 200,000 decisions (800,000 native frames maximum). Final evaluation
is outside the learning budget and provides no further learning feedback.
The native seed does not affect {{GAME_TITLE}} gameplay. Sticky actions and startup NOOPs are
disabled. Changing seed numbers does not create new gameplay situations.
This evaluates performance on the deterministic start, not generalization.
