# Focused custom-backend qualification

Proposed execution inputs, 16 November 2026. The queue position depends on
the authorized handoff from the interactive-access study. This specification
allocates no runs or seeds.

Use the designated macOS Foundry installation and existing scientific Python
3.12.14 interpreter. The immutable tag
`custom-harness-qualification-20261115-r1` pins source
`74f23333288416a83f52bdc17afa62b35aecf33c` with manifest SHA-256
`cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e`. Use the
same owner-confirmed SIWC registration and included allowance with credit
fallback disabled. The [prior qualification record](../custom-harness-qualification-20261115/SEAQUEST_PILOT_RESULT_2026-11-15.md)
records why the first candidate uses the backend's 512 KiB response default.

## Order and acceptance

| Learning input | Technical evidence required |
| --- | --- |
| [Free, async](seaquest-free.json) | Repeats the original pilot with only `learner.limits.response_bytes` raised from 65,536 to 524,288. Complete an actual asynchronous Train policy test and retrieve its result. |
| [Policy tests, sync, trajectory](seaquest-tests-trajectory.json) | Complete a synchronous Train test and observe the trajectory projection and permitted history handle. |
| [Policy tests, sync, scalar](seaquest-tests-scalar.json) | Complete a synchronous Train test and observe scalar feedback without a trajectory handle, raw seed or observation payload. |

These are serial technical checks. Start each learner in its own fresh
capsule and model context, without transferring policy files, test output
or earlier transcripts. The recipes retain the same fixed Train start.
Reserve any held-out start only after the corresponding policy freezes.

Each learner uses Seaquest, `gpt-6.1-sol` at low reasoning, 20 attempted
model requests, 300 seconds, and 16,000 native learning frames. The fixed
test horizon and learning objective each use 4,000 action frames. Limits
also include a 256 KiB serialized request, 512 KiB received SSE per attempt,
12 seconds and 16 KiB per tool, and 8 MiB of private transcript. The existing
storage, account, package and simulator preflight applies before allocation.

Each learner must show a completed provider tool continuation, a passed
Seatbelt preflight, an accounted test with the projected feedback above,
settled frame accounting, explicit accepted submission and verified
immutable freeze. Verify the learner-visible test reply from the recorded
tool result as well as the completed broker test. Then run one independent
[fresh held-out evaluation](../custom-harness-qualification-20261115/pilot-evaluation.json)
of that frozen policy at 4,000 action frames plus up to 30 startup no-ops.
Keep the interpreter, packages, simulator and assets unchanged. Use the
five-minute evaluator interrupt deadline from the
[original pilot plan](../custom-harness-qualification-20261115/PILOT_PLAN.md).
Require a terminal score and matching evaluated policy hash.

Stop the extension on the first technical or qualification failure.
Preserve all claims and attempted outcomes. Use fresh IDs through the shared
allocator, and allow no retries, restarts, alternate model routes or
additional discoveries. The full extension allows at most three learners
and three conditional evaluations, 60 attempted model requests, 48,000
native learning frames and 12,000 held-out action frames plus up to 90 total
startup no-ops. Report observed usage separately from interrupted usage.

The evidence checks execution, accounting and feedback delivery. Scores are
single-policy measurements for the qualification records.
