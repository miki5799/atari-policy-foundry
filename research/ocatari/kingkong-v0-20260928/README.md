# King Kong OCAtari-v0 independent learning

User-selected variant 1: two fresh independent OCAtari-v0 runs. Implementation branch `ocatari-kingkong-v0-20260928`, commit `8a4f190`. Two-hour wall budget per run, GPT-5.6-Sol/xhigh, automatic once-only 20-episode final panel. No central native-frame quota. Full original v0 diagnosis tools remain available; final policies use public object observations. Grounding uses installed OCAtari vision because its King Kong RAM detector is empty; ladders included, no custom platforms. This is not a matched-sensor JAX comparison.

Both final panels and all adaptive/development panels were reserved atomically in the shared registry (95 seeds per run). Capsule exports contain no prior learned game material. Panel labels/seeds remain visible as in v0; no JAX-style broker hiding is claimed. Runtime/source hashes retained in private/ alongside launcher, preflight, events and status. Initial sandbox preflights failed before learner launch due to resolved Homebrew runtime access; retained as preflight-attempt-1. Corrected sandbox imports and private-source isolation passed before launch.

Public seed-0 diagnostic consumption: 2336 native frames including two failed test-harness attempts; final check reproduced clone/restore exactly and detected seven categories. No protected evaluation executed during preparation.

See launches.json for reservation, PIDs, timestamps and paths. Live status is private/status.json, not this launch snapshot. Learning deadline 2026-09-28 16:06:36 UTC (18:06 Berlin); final validation follows. Final summaries must distinguish natural endings from guard-censored episodes. Current launch is not a result.
