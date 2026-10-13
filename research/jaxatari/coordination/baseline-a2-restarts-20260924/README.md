# Fresh A2 restarts — 24 September 2026

User requested fresh Ms. Pac-Man and Kangaroo runs after the prior validation-gate
failures. Prior runs and unused reserved panels retained; no policy, trajectory,
findings or notes inherited. Fresh six-file capsules, Sol/xhigh, 7200s/1M frames,
no memory instrumentation. Panels 100000120–139 and 100000140–159 reserved via
shared registry. Supervisor PIDs 2081 and 2088. Exact commands in launches.json.

Frozen source 0bc4302 fixes final HNS reporting for Seaquest and Kangaroo using
the existing repository reference scores (68.4/42054.7 and 52/3035).
Four-game table coverage and normalization endpoints checked without game frames.
The initial exact floating-point equality check was replaced by isclose.
No learner-facing change; original A/B validation gate remains required.
Historical Seaquest failure/result files were not rewritten. Standard runtime
preflight executes before learners start; supervisors own freeze and evaluation.
Concurrent CPU use remains a limitation; no causal method-effect claim.

Both standard preflights passed; learning began 09:55:43 UTC, deadline
11:55:43 UTC (13:55:43 Berlin). Learner PIDs 2116 / 2115.
