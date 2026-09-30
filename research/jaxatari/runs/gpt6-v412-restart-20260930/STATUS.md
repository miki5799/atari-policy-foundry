# Ms. Pac-Man v4.1.2 restart status

Snapshot: 2026-09-30T17:50:50.598669+00:00

| Model / reasoning | State | Learning frames | Final raw mean | HNS mean | Natural final episodes |
| --- | --- | ---: | ---: | ---: | ---: |
| gpt-6.1-sol/xhigh | learning | 831250 | pending | pending | pending |
| gpt-6.1-sol/medium | completed | 986013 | 8348.0 | 121.0165% | 20 |
| gpt-6-luna/max | completed | 167113 | 2338.0 | 30.563% | 20 |

Two final panels completed naturally with no guard censors and unchanged frozen policies. Xhigh is still learning. Each learner has a distinct held-out 20-seed panel, 7,200 seconds / 1M native learning frames, and the original v4.1.2 control contract.

Token totals and exact live result paths are in `status-summary.json`; the aggregate CLI token report is `.local/jaxatari/token-reports/gpt6-v412-restart-20260930.json` in the shared installation.

A single independent learner per model/effort and different panels support descriptive comparison only. Sol uses app-bundled CLI, Luna uses standalone CLI. HNS uses random 307.3 / human 6951.6 as an Atari reference scale; no ALE equivalence. Original evaluator limits remain: source/Git provenance alone does not prove an unchanged dependency installation.
