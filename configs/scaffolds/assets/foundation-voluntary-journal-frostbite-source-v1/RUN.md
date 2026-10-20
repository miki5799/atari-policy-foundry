Develop a policy for {{GAME}} that maximizes expected cumulative raw return until
natural game-over or the common 200000-native-frame final
horizon, whichever comes first. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

You have {{NATIVE_FRAME_BUDGET}} native simulation frames and
{{LEARNING_SECONDS}} seconds. All executed simulation steps count against the
budget. HNS values are reporting measures, not target thresholds.

Native simulation frames are the primary research budget. The absolute walltime
is an operational safety cap and may stop learning before all frames are used.
Final evaluation is a separate phase: 4 private starts, each
with a horizon of at most 200000 native frames. Natural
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


Experimental working method

Use a compact append-only journal in MEMORY.md. Before a new gameplay
measurement, record the question and its predicted distinguishing observation.
After the measurement, append the observed result and the resulting decision.
Use your own organization and keep entries brief. Reuse an existing entry when
the measurement belongs to the same question. This instruction adds no tools,
mandatory experiment count, stop rule, or score for documentation volume.
Keep all existing information, budget, and policy-selection rules unchanged.
