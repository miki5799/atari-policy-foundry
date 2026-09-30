# Ms. Pac-Man A2 model/effort matrix and Kangaroo v4.1.2

Four independent learner runs were requested on 30 September 2026: Ms. Pac-Man
A2 with GPT-6.1-Sol/xhigh, GPT-6.1-Sol/medium, and GPT-6-Luna/max; Kangaroo
v4.1.2 with GPT-6-Luna/max. Each has 7,200 seconds / 1M native learning frames
and a separate 20-seed final panel reserved before launch. A2 uses frozen source
`0bc4302`; v4.1.2 uses frozen source `48319d1`. Capsules are fresh and contain
no prior policy or run findings. Results are pending.

The first two GPT-6.1-Sol attempts used standalone Codex CLI 0.157.1. The
service rejected that model for a ChatGPT account before any game frames or
final episodes; these attempts remain failed and their seed reservations are
not reused. A game-free probe showed that the app-bundled CLI 0.159.2 accepts
GPT-6.1-Sol and emits `turn.completed.usage`. New A2 contexts with fresh panels
were launched using that CLI. The two GPT-6-Luna runs continue with the already
selected standalone CLI. This CLI difference limits model comparisons.

The supervisor retains per-run `learner-events.jsonl` (later `.gz`), including
the CLI usage event. `token_usage.py` is a read-only parser for these events and
status files. A one-shot local collector writes each terminal run
`token-usage.json` and a shared summary at
`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/token-reports/gpt6-model-matrix-20260930.json`.
It records input, cached input, uncached input, output and reasoning output
tokens. Reasoning output is a subset of output, not an extra amount to add.
When the CLI emits no usage event, the record explicitly says `not_reported`
instead of inventing a count. No scheduled notification or new experiment is
attached to this collector. Exact IDs, panels, paths and initial statuses are
in `launches.json`.
