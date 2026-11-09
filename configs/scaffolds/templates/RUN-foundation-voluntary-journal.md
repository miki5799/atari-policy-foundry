Read CONDITIONS.md for the effective learning, dynamics, validation and completion rules.

Develop a policy for {{GAME}} that maximizes expected cumulative raw return until
natural game-over or the evaluation horizon in CONDITIONS.md, whichever comes first. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

HNS values are reporting measures, not target thresholds.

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
