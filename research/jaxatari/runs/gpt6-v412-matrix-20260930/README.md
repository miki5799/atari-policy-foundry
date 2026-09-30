# Ms. Pac-Man v4.1.2 model/effort matrix

Three independent Ms. Pac-Man v4.1.2 learners were launched on 30 September
2026: GPT-6.1-Sol/xhigh, GPT-6.1-Sol/medium, and GPT-6-Luna/max. All use
clean frozen source `48319d18f6fc1ce4606ff42fa24572b18174d1a6`,
JAXAtari semantic-object observations, repeat 4, sticky 0 and no automatic
startup NOOP. Each has 7,200 seconds / 1,000,000 native learning frames and
a distinct reserved 20-seed final panel. The three capsules are independent
sanitized exports with no inherited policy or prior findings.

The Sol runs use app-bundled Codex CLI 0.159.2, previously verified to accept
GPT-6.1-Sol; Luna uses standalone CLI 0.157.1. This runtime difference and
the separate final panels limit paired model comparisons. No ALE-equivalence
claim is made. The shared run registry is the authoritative reservation;
`launches.json` records identifiers, seeds, source and live status paths.

Learner CLI token usage is read from `private/learner-events.jsonl` (or its
gzip archive) by the read-only collector. It writes terminal `token-usage.json`
per run and a combined report at
`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/token-reports/gpt6-v412-matrix-20260930.json`.
Reasoning tokens are a subset of output tokens. Missing CLI usage is reported
explicitly; no amount is inferred. This is a one-shot local collector, not a
scheduled notification.
