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
never hold up the next learner. The Codex study evaluated locally on macOS after
each block; the runner platform is not treated as an experimental condition. Run IDs are `custom-<block>-<cell>-20261118-aNN`.

[scheduler.py](scheduler.py) is the original study scheduler with these
changes: no Codex executable is passed; a quota stop is also recognized from
the custom learner's stop reason (`account_usage_limit`,
`account_usage_unavailable`); a quota pause lasts 5 h 5 min after the failed
attempt instead of fixed retry times; a second consecutive quota stop of the
same slot pauses the queue until an operator resumes it. Before every launch
the scheduler waits until `api.openai.com` is reachable twice, 60 s apart, with no
sleep in between, so a short maintenance wake on battery does not start a run. As in the Codex
study, a run that stops early but freezes a valid policy counts as frozen.

The execution copy of this folder and the progress record live in
`.runs/_studies/custom-s1-s2-20261118/`; [job.plist](job.plist) is its
launchd job.
