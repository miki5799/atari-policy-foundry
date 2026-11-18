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

Source: package tag `custom-s1-s2-20261118-r2`, commit `8614ca51`
(`work/custom-harness-20261115`). The queue starts at 2026-11-18 01:00 CET and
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

The study runs the custom learner of source `8614ca51`, which froze a saved
policy after every unsuccessful stop (`learner_interrupted`, result
`completed_with_limitations`) instead of failing the run as a Codex process
does. The scheduler counts a run as `frozen` when its lifecycle completed and a
policy was frozen, so such a run was counted and evaluated, while a Codex run
that failed the same way was paused and retried. The pinned scheduler and
learner are not changed. Analyses classify every attempt with the common rule
of [the custom learner](../../../../docs/framework/07-custom-learner.md#run-outcomes-and-the-comparison-rule),
reproducibly from each run's original records: `learner-status.json`
(`stop_reason`) and, for frozen runs, `private/frozen/freeze.json`
(`jaxatari_harness.autonomous.frozen_outcome_class`). Only `submitted`,
`learner_exit` and `budget_stop` attempts have eligible policies. Classified on
18 November 2026:

| Attempt | Stop reason | Scheduler | Common class | Eligible policy |
|---|---|---|---|---|
| `s1-b1-seaquest-free-a01` | `accepted_submission` | frozen, scored | submitted | yes |
| `s1-b1-seaquest-tests-a01` | `accepted_submission` | frozen, scored | submitted | yes |
| `s1-b1-mspacman-free-a01` | `accepted_submission` | frozen, scored | submitted | yes |
| `s1-b1-mspacman-tests-a01` | `account_usage_limit` after 56 requests | frozen; evaluation `missing_score` (the remote run failed) | failed | no |
| `s2-b1-seaquest-tests-a01` | `account_usage_limit` after 1 request | quota, retried | failed | no |
| `s2-b1-seaquest-tests-a02` | none: the harness failed (`ps` timeout, below) | launch_error, queue paused | failed | no |

The same rule classifies the Codex reference: all eight reference runs are
`submitted`; the two earlier Seaquest attempts `s1-b1-seaquest-free-a01` and
`s1-b1-seaquest-tests-a01` exited 1 and are `failed`.

The `s1-b1-mspacman-tests` cell therefore had no eligible attempt, and the
pinned queue will not retry it, because it counted a01 as frozen. Decision of
18 November: retry it once as a separate, explicitly recorded attempt,
`custom-s1-b1-mspacman-tests-20261118-a02`, launched by hand outside the queue
with the study's package and cell configuration; its log and a note are in
`.runs/_studies/custom-s1-s2-20261118-retries/`. The queue's scheduler and
`progress.json` are unchanged, and a01 keeps its identity (it stays `failed`;
its policy can be evaluated only as a diagnostic).

`s2-b1-seaquest-tests-a02` failed in learning because a process listing took
longer than its 1 s timeout (issue #26 F2), and the queue paused for an
operator. The fix (a longer, retried listing) is on PR #25; the study's package
`custom-s1-s2-20261118-r2` still has the 1 s timeout, and switching packages
mid-study is a separate decision. Report attempted-run outcomes,
valid-policy rates and scores conditional on an eligible policy separately.

The execution copy of this folder and the progress record live in
`.runs/_studies/custom-s1-s2-20261118/`; [job.plist](job.plist) is its
launchd job.
