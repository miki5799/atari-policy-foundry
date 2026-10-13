# Seaquest 100M attempt-03: interrupted learning, no final score

Used 11,205,043 native learning frames. The learner logged connection/request timeouts and was terminated by the supervisor (exit -15, stop reason deadline). STOP.json remained empty. No further automatic restart.

All 20 final episode processes failed before environment reset while loading the frozen policy. Final mean/HNS are unavailable, not zero. Frozen policy.py imports baseline.Policy; its bundle contains only policy.py. The learner had developed and evaluated reactive.py separately. Replacing the final artifact with a coordinator-selected candidate would be a different evaluation, and was not done.

One preserved development candidate completed all 24 development seeds with mean 21695 (51.51% HNS). This adaptive development result is not an independent final score, and the candidate was not declared final.

History quota did not fail. The documented learning deadline was 04:44:43 UTC, recorded shutdown 05:52:09 UTC. The monitor itself ran substantially later than its trigger timestamp; cause of scheduling/host delays remains unresolved. Do not interpret elapsed wall time as active learning time.

Panel 2920000–2920019 records 20 failed pre-reset attempts, retained as failed reservations rather than silently fresh seeds. Raw evidence: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/seaquest-v4.1.4-100m-restart/.local/jaxatari/runs/jaxatari-seaquest-v414-100m-sol-xhigh-20260916-03`. No new evaluation or game frames were used for this report.
