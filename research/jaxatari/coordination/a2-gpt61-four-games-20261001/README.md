# Scheduled fresh A2 four-game experiment

Start requested 1 October 2026, 11:10:52 UTC, after 45 minutes: 11:55:52 UTC
(13:55:52 Europe/Berlin). All four use GPT-6.1-Sol/xhigh, 7,200 seconds and
1,000,000 native learning frames. Exact sources, panels, capsule names, hashes,
and launchd plists are in launches.json; plan.json freezes runtime identities.

Seaquest, Frostbite and Kangaroo use A2 commit 0bc4302. Donkey Kong uses A2
commit 99dd673, which supplies its game adapter. These are original A2 contracts,
not the concurrent A3 work. No historical policy, findings, coordinator context
or memory instrumentation is given to the independent learners.

freshness.json records the 268-file retained-ledger/registry/source-repo audit.
The 80 final seeds are reserved on main and in the shared registry. No gameplay
or learner calls occurred during preparation. The ten common A2 synthetic tests
passed for both sources during this session. Actual sandbox denial checks and
runtime freeze occur in the source supervisor before each learner starts.

The Codex heartbeat is the only scheduling mechanism. dispatch.py --check
verifies hashes and reservations without launching. Normal dispatch refuses an
early start and creates exclusive per-run claims before launchctl bootstrap.
A claimed attempt is never automatically retried, including an ambiguous or
failed bootstrap. The unchanged run_once.py wrapper also has its own exclusive
claim, owns supervisor/caffeinate lifecycle, and collects CLI tokens on exit.

Runtime fingerprints cover selected source/assets/interpreter and package
versions, not a full OS/dependency image. Four simultaneous CPU runs can contend
with the two existing 5.6-Sol runs; wall-clock throughput is consequently limited
as comparative evidence. Separate final seed panels are descriptive samples.

After scheduled dispatch, verify actual sandbox proofs, model/effort, learning
status, native commands and unchanged runtime, preserve failures, then update
PROJECT_STATE and the ledger with evidence. Do not automatically retry runs.

## Actual manual start

The scheduled heartbeat did not dispatch by 14:23 Berlin. On explicit user
request it was deleted via the Codex automation tool; all four prepared launches
were dispatched exactly once at 14:26:29, with learner time starting 14:26:33.
Their learning deadlines are 16:26:33 Berlin. manual-start-audit.json records
actual model/effort, sandbox proofs, unchanged runtime and startup progress.
Historical plan/automation/preparation snapshots above remain as evidence of
the original reservation; the heartbeat is no longer active.
