# Seaquest v4.1.4 continuation — completed

Run `jaxatari-seaquest-v414-cont-sol-xhigh-20260916-01` completed at 2026-09-16T12:40:24.839603+00:00.

| Final metric | Raw return | HNS |
| --- | ---: | ---: |
| Mean | 30367 | 72.16% |
| Median | 27230 | 64.69% |
| IQM | 27045 | 64.25% |

20/20 natural episodes, no failed or guard-censored episodes. Reserved panel
2930000–2930019 is consumed. Frozen manifest independently rechecked; unchanged
policy `880c6003835ddc613c07ca0568d4df617ed10b2dd202f4acce5a922790f19f07`. No fallback. Learner exit code 0, voluntary stop.

15,742,451 new learning frames + 11,205,043 parent frames = 26,947,494 / 100M.
New learning window: 7200 seconds. Start 2026-09-16T11:24:45.186151+00:00; learning-finished
marker 2026-09-16T12:38:13.183311+00:00 (includes archival), approximately 73m28s.
Around 46m32s of the new window and 73,052,506 cumulative frames remained.
The learner attributed stopping to completed mechanism comparisons and weaker
alternatives; this is its assessment, not proof that learning potential was exhausted.

This is an explicitly inherited own-artifact continuation, not an independent
replication. Final values come from the held-out panel; previously reported
individual development batches describe different adaptive data. HNS references:
random 68.4, human 42054.7; HNS = 100*(return-68.4)/(42054.7-68.4).

No game execution, candidate reselection or policy modification during this audit.
Raw artifacts: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/seaquest-v4.1.4-continuation/.local/jaxatari/runs/jaxatari-seaquest-v414-cont-sol-xhigh-20260916-01`. Machine-readable audit in `result-audit.json`.
