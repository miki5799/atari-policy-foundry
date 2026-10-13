# Model matrix status snapshot

Snapshot: 2026-09-30 12:54 UTC. Live status, results, and token records under the run roots remain authoritative.

| Run | State | Learning frames | Final natural episodes | Mean | IQM | CLI input tokens | CLI output tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| jaxatari-mspacman-a2-gpt6-luna-max-20260930-01 | completed | 627080 | 20 | 2646.5 | 2209.0 | 11206894 | 89656 |
| jaxatari-kangaroo-v412-gpt6-luna-max-20260930-01 | learning | 274655 | — | — | — | pending | pending |
| jaxatari-mspacman-a2-gpt61-sol-xhigh-20260930-02 | completed | 915037 | 20 | 8779.5 | 8023.0 | 6233221 | 55001 |
| jaxatari-mspacman-a2-gpt61-sol-medium-20260930-02 | completed | 843518 | 20 | 7244.5 | 7056.0 | 4862859 | 35815 |

All three completed Ms. Pac-Man runs have 20 natural final episodes, zero guard censors and no failed episodes. Their results use separate held-out panels, so these are descriptive single-run comparisons. GPT-6.1-Sol used app-bundled CLI 0.159.2; GPT-6-Luna used standalone CLI 0.157.1. No ALE-equivalence claim.

The two initial GPT-6.1-Sol attempts failed at zero game frames because standalone CLI 0.157.1 received a model authorization error. They have no CLI usage event; their tokens are explicitly `not_reported`. Their reserved panels remain unused and are not reused.

Token summary: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/token-reports/gpt6-model-matrix-20260930.json`. Reasoning tokens are already included in output tokens.
