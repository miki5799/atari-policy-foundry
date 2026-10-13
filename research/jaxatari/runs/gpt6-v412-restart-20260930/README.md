# Ms. Pac-Man v4.1.2 matrix restart — 30 September 2026

Three fresh independent replacements started with GPT-6.1-Sol/xhigh,
GPT-6.1-Sol/medium and GPT-6-Luna/max, as explicitly requested. The previous
attempts ended without final results; their capsules, evidence and reserved
unused panels are preserved. The replacements use new contexts and panels,
not partial policies or development findings from the interrupted attempts.

The clean frozen source remains `48319d18f6fc1ce4606ff42fa24572b18174d1a6`.
Each run has 7,200 seconds / 1M native learning frames, 20 held-out final
seeds, semantic-object observations, repeat 4, sticky 0 and no startup NOOP.
Sol uses app-bundled CLI 0.159.2; Luna uses standalone CLI 0.157.1, matching
the original model matrix. Independent panels and this CLI difference limit
model comparisons. Exact identities, seed panels and status paths are in
`launches.json`; the shared registry is authoritative for reservations.

The one-shot `run_once.py` wrapper is owned by macOS launchd, verified with
wrapper PPID 1, live supervisor/learner processes and active caffeinate
children. The wrapper prevents idle sleep until its supervisor exits and then
runs the existing token parser. The launchd job has RunAtLoad=true and
KeepAlive=false; it does not repeat or restart the same experiment. No app
automation or scheduled notification was created. Machine restart, logout or
forced process termination can still interrupt a run; the prior cause remains
unknown. Game code and evaluator were not changed.

The token parser records CLI input, cached input, output and reasoning tokens
from complete usage events; reasoning is included in output tokens. Missing
telemetry is explicit. The aggregate report is
`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/token-reports/gpt6-v412-restart-20260930.json`;
each terminal run also gets `token-usage.json`. Initial tokens are pending.

Validation: all three real learners passed their source/Python isolation preflight
and processed native frames. A synthetic zero-game wrapper check completed the
supervisor lifecycle and terminal token-parser call successfully.
