# Custom-learner S1/S2 block one

The eight learning cells of S1 block one and S2 block one of
`interactive-access-20261116` run again, in the same order, with the custom
learner instead of Codex CLI. Each cell's resolved contract equals the
contract of the corresponding Codex run in every scientific field (game, tool
offer, test mode, feedback, objective, panels, model `gpt-6.1-sol`, reasoning
`xhigh`, 7,200 seconds, 1,000,000 native learning frames). Only the backend
fields differ: `backend`, `context`, `transport`, `model_route`
(`siwc-responses-ws-v3`), `model_retries`, `learner_profile` (`codex-0.160`),
`learner_tools` (`codex-0.160-code-mode-v1`) and `learner_limits`. This was
checked with `inspect` against each Codex run's `recipe.json` before launch.

| Block | Cells, in order | Codex reference runs |
|---|---|---|
| s1-b1 | seaquest-free, seaquest-tests, mspacman-free, mspacman-tests | `s1-b1-*-20261116-a02` (Seaquest), `-a01` (Ms. Pac-Man) |
| s2-b1 | seaquest-tests, mspacman-scalar, seaquest-scalar, mspacman-tests | `s2-b1-*-20261116-a01` |

Added on 19 November: `s1-b1-frostbite-free`, run after the queue's eight cells with the same
contract as the other free cells apart from the game. Frostbite gets only the free-tools
cell, no policy-tests cells, and has no Codex reference run.

Source: package tag `custom-s1-s2-20261118-r2`, commit `8614ca51`
(`work/custom-harness-20261115`), up to `s2-b1-seaquest-tests-a02`; from a03 on
(19 November) `custom-s1-s2-20261118-r3`, commit `c2b31776` (PR #25 branch),
which retries a slow process listing (the cause of a02's launch error) and
freezes every learner's saved policy. Learners then run with the locked `.venv`
instead of `.local/jaxatari/venv`, on the same simulator commit `c805a3db`; the
scheduler, plan and progress record the switch as an operator restart. The queue starts at 2026-11-18 01:00 CET and
runs one learner at a time. Each frozen policy gets the study's fresh-start
evaluation (`eval.json`, 20 fresh starts) right after its learner, on a
GitHub-hosted `ubuntu-24.04` runner in the background (package
`mod-transfer-remote-20261117`, the checkout's locked `.venv`), so evaluations
never hold up the next learner. Run IDs are `custom-<block>-<cell>-20261118-aNN`.

**Evaluation platform differs.** The custom policies are evaluated on Linux
(GitHub `ubuntu-24.04`); the Codex reference runs were evaluated locally on
macOS after each block. Scoring parity between the two platforms has not been
checked. Until it is (for example by evaluating some of the same frozen policies
on both), a score difference between this study and the Codex reference cannot
be attributed to the learner.

[scheduler.py](scheduler.py) is the original study scheduler with these
changes: no Codex executable is passed; a quota stop is also recognized from
the custom learner's stop reason (`account_usage_limit`,
`account_usage_unavailable`); a quota pause lasts 5 h 5 min after the failed
attempt instead of fixed retry times; a second consecutive quota stop of the
same slot pauses the queue until an operator resumes it. Before every launch
the scheduler waits until `api.openai.com` is reachable twice, 60 s apart, with no
sleep in between, so a short maintenance wake on battery does not start a run.

## Outcome classification

The study's source (`8614ca51`) froze a policy after every unsuccessful custom
stop, and the pinned scheduler counts a run as `frozen` when it froze a policy.
Analyses classify each attempt with the common rule of
[the custom learner](../../../../docs/framework/07-custom-learner.md#run-outcomes)
from its `learner-status.json` and `private/frozen/freeze.json`
(`autonomous.frozen_outcome_class`):

| Attempt | Stop reason | Scheduler | Class |
|---|---|---|---|
| `s1-b1-seaquest-free-a01` | `accepted_submission` | frozen, scored | submitted |
| `s1-b1-seaquest-tests-a01` | `accepted_submission` | frozen, scored | submitted |
| `s1-b1-mspacman-free-a01` | `accepted_submission` | frozen, scored | submitted |
| `s1-b1-mspacman-tests-a01` | `account_usage_limit` after 56 requests | frozen; evaluation `missing_score` | failed |
| `s1-b1-mspacman-tests-a02` (manual retry) | `account_access_unavailable` after 74 requests, 860k frames | outside the queue; not evaluated | failed |
| `s2-b1-seaquest-tests-a01` | `account_usage_limit` after 1 request | quota, retried | failed |
| `s2-b1-seaquest-tests-a02` | none: process listing exceeded its 1 s timeout (#26 F2) | launch_error, queue paused | failed |

All eight Codex reference runs are `submitted`; the two earlier Seaquest
attempts `s1-b1-seaquest-free-a01` and `s1-b1-seaquest-tests-a01` exited 1 and
are `failed`. The mspacman-tests retry a02 was launched by hand outside the
queue with the study's package and cell config; its log and a note are in
`.runs/_studies/custom-s1-s2-20261118-retries/`.

The execution copy of this folder and the progress record live in
`.runs/_studies/custom-s1-s2-20261118/`; [job.plist](job.plist) is its
launchd job.
