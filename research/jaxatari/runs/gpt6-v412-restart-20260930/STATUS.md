# Ms. Pac-Man v4.1.2 restart status

Snapshot: 2026-10-01T09:45:15.193951+00:00

| Model / reasoning | State | Learning frames | Final raw mean | HNS mean | Natural final episodes |
| --- | --- | ---: | ---: | ---: | ---: |
| gpt-6.1-sol/xhigh | completed | 868777 | 12712.5 | 186.7044% | 20 |
| gpt-6.1-sol/medium | completed | 986013 | 8348.0 | 121.0165% | 20 |
| gpt-6-luna/max | completed | 167113 | 2338.0 | 30.563% | 20 |

All three final panels completed naturally with no guard censors and unchanged frozen policies. Xhigh reached the learning time budget and was terminated by the supervisor (learner exit -15); its policy remained eligible and all final episodes completed. No complete CLI token event was emitted for xhigh, and its numeric token total remains unavailable. Each learner has a distinct held-out 20-seed panel, 7,200 seconds / 1M native learning frames, and the original v4.1.2 control contract.

Token totals and exact live result paths are in `status-summary.json`; the aggregate CLI token report is `.local/jaxatari/token-reports/gpt6-v412-restart-20260930.json` in the shared installation.

A single independent learner per model/effort and different panels support descriptive comparison only. Sol uses app-bundled CLI, Luna uses standalone CLI. HNS uses random 307.3 / human 6951.6 as an Atari reference scale; no ALE equivalence. Original evaluator limits remain: source/Git provenance alone does not prove an unchanged dependency installation.
