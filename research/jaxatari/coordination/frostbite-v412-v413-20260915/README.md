# Frostbite v4.1.2 / v4.1.3 — scheduled pair

User authorized both implementations and fresh Frostbite runs for 15 September
2026 03:00 Europe/Berlin (01:00 UTC). v4.1.2 at 59f55b6 implements I-02/I-05;
v4.1.3 at 06540db adds I-01/I-03. Run preparation commits and exact inputs are
in launch-plan.json. No source changes are allowed on these run worktrees.

Both use Sol/xhigh, CPU, 7200 seconds / 1M learning frames, separate final panels
2500000–2500019 and 2510000–2510019. Fresh 15/17-file capsules contain no prior
policies or findings. Main reserved both before any execution. Current v4.1 run
is unrelated and must not be interrupted or injected with advice.

## Scheduled launch handoff

At 03:00 run dispatch.py with the shared Python, outside an outer sandbox.
--check is read-only and may run before then. Launch checks both exact commits,
clean worktrees, configuration, reservations, upstream commit and public capsule
hashes before spawning either supervisor. Actual sandbox checks run inside each
supervisor before its learning clock. Deadline is two hours from actual start.
The launch window ends at 03:30; a missed window needs a user decision.
Exclusive dispatch.json claims prevent duplicate launch. A failed claim is kept;
never remove it to silently retry. No learner/game is started by --check.

Verify private/status.json, learner-python-preflight.json and thread.started plus
successful public tool use in learner-events.jsonl. Preserve stderr/failures.
Then record launch PIDs/times/context IDs on the run branches and main's
PROJECT_STATE.md/CONSUMED_PANELS.json. Do not send coordinator context or findings
to the learners. Supervisors own source freeze and final evaluation independently.

The app and host must remain running for local scheduled work. The two learners
share CPU resources. Compare results descriptively with HNS; simultaneous runs
and combined interventions do not isolate effects of each idea. No global learning
benefit or context reduction was inferred from the synthetic tests.

Implementation checks: 33/33 and 35/35 tests, five actual sandbox exports per
variant, zero preparation game frames. New production modules: 132 + 118 lines;
two targeted test methods per variant. No broker endpoint/database/executor added.

Scheduling confirmed: active one-shot thread automation
`frostbite-v4-1-2-und-v4-1-3-um-03-uhr-starten`; see schedule.json.
Dispatcher --check and both source-hash checks passed; neither learner started.

## Immediate start supersedes scheduled handoff

On 15 September the user requested "starte beide jetzt". Both started at
00:09:47 Berlin, with learning deadlines 02:09:47. Successful sandbox and
public broker calls verified; per-variant launch.json contains PIDs/context IDs.
The original 03:00 automation is PAUSED. Do not dispatch again.
