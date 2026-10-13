# Ms. Pac-Man v3.0.1 — completed independent run

GPT-5.6-Sol/xhigh, CPU, source 585c3d6. Started 2026-09-08 01:09:35 UTC;
learning finished 02:03:58 UTC; final evaluation finished 02:06:43 UTC.
No coordinator game-specific intervention and no extra evaluation on archival.

## Final result

Twenty pre-reserved held-out seeds 910000–910019, all natural game-over outcomes,
no guard or operational censors and no failed final episodes.

| Metric | Return | Original-Atari HNS |
|---|---:|---:|
| Mean | 2468.5 | 32.53% |
| Median | 2470 | 32.55% |
| IQM | 2438 | 32.07% |

Range 880–3820; sample variance 575866.0526. The final code/runtime remained
unchanged; final policy SHA-256 is recorded in summary.json and freeze.json.
The original runtime freeze metadata keeps its historical relative paths; resolve
those against the retained private/frozen/ directory, not this compact copy.
All 4204 pinned files were rechecked unchanged during archival.

HNS uses random 307.3 / human 6951.6 from DeepMind dqn_zoo/atari_data.py. This
is an original Atari reference scale, not proof of JAXAtari/ALE equivalence.

## Learning and limiting resources

Learning lasted **54m22.56s**, versus a 120-minute cap. **712585 frames charged**,
**711333 completed**, versus a 1M cap. The 1252-frame difference remains charged
under the declared failed/in-flight chunk rules; it is not successful simulation.
Final evaluation consumed **66526 additional native frames** outside learning.
The earlier preparation's 2224 diagnostic frames remain separately accounted.

The next development evaluation, v27, failed with `public history storage quota
exhausted`. The fixed store limit is **256 MiB of compressed public rows**. The
learner then restored its reported best v26 configuration and ended normally
(exit 0). Thus storage, not the nominal time/frame caps, ended experimentation.
The learner explicitly reports this in the retained transcript. No in-run quota
change or privileged intervention was made.

Selected development mean: **4013.75** over seeds 0..7, HNS 55.78%. Final mean
is 38.50% lower. Repeatedly selecting against a small development panel is a
plausible contributor; this single run cannot isolate overfitting from seed
variation or quantify the benefit of additional learning.

The policy builds a navigation grid from public Wall rectangles, uses Dijkstra
routing, food/power-pellet weights and short-range ghost reachability. It learned
from public trajectories, not native targets or collision tables. The learner
reports one development episode advancing to a second maze; final-panel maze
progress was not independently measured. Learner notes are retained verbatim
as LEARNER_MEMORY.md / LEARNER_REPORT.md and are not an audited causal account.
Their statement that the maximum confirmed return was 5860 overlooks the earlier
v1 seed-0 return 6550; 5860 is the maximum in the selected v26 development panel.

## Tokens and errors

The completed CLI turn reports 10989862 input tokens, including 10795008 cached;
194854 uncached input tokens and 45166 output tokens (20851 reasoning output
reported separately). Total input plus output: 11035028; repeated cached context
is included. Exact fields in usage.json; no price inference.

Two broker request failures: one intermediate policy TypeError and the terminal
history quota. Also retained: missing rg in the capsule, learner analysis/smoke
script errors, two patch-context failures and one retried connection drop.
These did not invalidate the frozen policy or the 20 completed final episodes.

## Artifacts

Compact final policy, results, freeze metadata, usage and learner notes are here.
Bulk histories, full runtime identity, capsule, transcript, evaluation logs and
failed experiments remain at the original ignored artifact directory recorded
in summary.json. No raw source-tree expansion or artifact relocation was needed.
