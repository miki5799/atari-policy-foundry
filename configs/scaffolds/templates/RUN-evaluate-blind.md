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


Experimental evaluate-only information contract: TOOLS.md defines the restricted service; interactive environment operations are unavailable.
