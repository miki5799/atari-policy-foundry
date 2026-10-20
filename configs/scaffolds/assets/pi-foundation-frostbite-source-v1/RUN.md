Develop a policy for {{GAME}} that maximizes expected cumulative raw return until
natural game-over or the common {{FINAL_EPISODE_NATIVE_FRAMES}}-native-frame final
horizon, whichever comes first. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

You have {{NATIVE_FRAME_BUDGET}} native simulation frames and
{{LEARNING_SECONDS}} seconds. All executed simulation steps count against the
budget. HNS values are reporting measures, not target thresholds.

Native simulation frames are the primary research budget. The absolute walltime
is an operational safety cap and may stop learning before all frames are used.
Final evaluation is a separate phase: {{FINAL_PANEL_SIZE}} private starts, each
with a horizon of at most {{FINAL_EPISODE_NATIVE_FRAMES}} native frames. Natural
game-over and a fully reached horizon are equally eligible for the primary mean
over every predeclared final start. End classes are also reported separately.
Technical failures and operationally interrupted prefixes remain visible and
make that panel's primary mean incomplete; they are not dropped from its planned
denominator. An incomplete-panel available-case mean and the natural-only subset
are descriptive, not substitute primary scores. There is no survival bonus or
extra penalty for a legitimate reward-maximizing life sacrifice. These final
frames are additional to the learning budget.

Use only the provided information and permitted interfaces.

Leave a standalone policy.py by the end of the budget, defining Policy(),
optional reset(), and act(observation) -> int. Follow the size, import,
validation and isolation rules in TOOLS.md. The selected policy is then frozen
and independently evaluated.
