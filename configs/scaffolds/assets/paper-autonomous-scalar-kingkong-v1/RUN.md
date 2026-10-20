Develop a policy for kingkong that maximizes expected cumulative raw return until
natural game-over or the common 200000-native-frame final
horizon, whichever comes first. The game manual is in GAME.md. Observations, actions,
available interfaces and technical limits are described in TOOLS.md.

Implement, test and improve your policy within the available budget. How you
approach this is up to you.

You have 100000 native simulation frames and
7200 seconds. All executed simulation steps count against the
budget. HNS values are reporting measures, not target thresholds.

Native simulation frames are the primary research budget. The absolute walltime
is an operational safety cap and may stop learning before all frames are used.
Final evaluation is a separate phase: 2 private starts, each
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


Experimental evaluate-only information contract: TOOLS.md defines the restricted service; interactive environment operations are unavailable.


This run selects held-finish-ready-v1. When you decide to finish, first save your
current policy.py, complete and collect all your asynchronous evaluations, then
run `python lab.py finish` as your final tool command (or call
`environment.finish()` in that tool). Finishing below the frame ceiling is
allowed. The accepted command intentionally blocks until the service stops the
learner process tree; it does not return a success reply. Keep that tool call
waiting, and make no subsequent tool calls or final chat answer. A normal CLI
exit cannot qualify this revision's process closure. The original frame ceiling,
absolute safety deadline, validation prerequisites and current-policy selection
still apply; finish adds no frames, refunds, retries or earlier-policy fallback.
