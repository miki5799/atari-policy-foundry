# Final v4.1.2 versus A2 — GPT-6.1-Sol/xhigh, 1 October 2026

All eight final panels completed. No learner, supervisor or awake process from
these eight runs remains alive. Both variants had 7200-second / 1M learning-frame
caps, independent contexts and distinct 20-seed final panels.

| Game | A2 mean | v4.1.2 mean | v4.1.2 natural / guard | Learning frames A2 / v4.1.2 |
|---|---:|---:|---:|---:|
| kangaroo | 121,100.0 | 716,600.0 | 0 / 20 | 964,187 / 995,982 |
| donkeykong | 23,785.0 | 66,200.0 | 20 / 0 | 979,042 / 963,099 |
| frostbite | 156,474.5 | 5,611.0 | 20 / 0 | 999,321 / 329,259 |
| seaquest | 287,933.5 | 85,403.0 | 20 / 0 | 972,796 / 984,991 |

Means include recorded truncated returns where guard-censored. Kangaroo v4.1.2
has no natural full-episode score: all twenty reached the 200000-decision guard.
A2 Frostbite has six censored episodes (14 natural, conditional mean 158,108.57).
Other panels have twenty natural endings, zero failed evaluation episodes.

Frostbite v4.1.2 exited 1 after 32 minutes and 329,259 learning frames. Retained CLI
error: "Selected model is at capacity. Please try a different model." Its eligible
frozen policy was evaluated over all twenty natural final episodes (mean 5,611).
The learner did not complete its intended budget; this is an interrupted attempt,
not equivalent budget evidence. No complete CLI usage event, so tokens unavailable.
No automatic rerun or replacement model was used. The other three v4.1.2 learners
exited 0; numerical input/cache/output/reasoning usage is retained in final-report.json.
All supervisor and token-parser processes exited 0. A2's two historical token-parser
exit 2 failures remain preserved; corrected manifest collection supplied actual usage.

Donkey Kong improves descriptively from 23,785 to 66,200 (2.78x); Seaquest falls
from 287,933.5 to 85,403 (0.297x). Every v4.1.2 Donkey Kong return is 66,200 under
sticky0; this is not twenty independent learning replications. The high Kangaroo
truncated return cannot be interpreted as a complete-episode win.

A2 uses sticky .25, protected folds and its original seed/projection contract.
v4.1.2 uses sticky0, development pool0-23, v4-split-first, memory/model/repair
instruments. Different projections, protocols, final panels, actual learning time
and CPU contention prevent causal scaffold attribution. Runtime/policy files match
pinned pre-run snapshots after completion; this is selected file evidence, not a
continuous/full OS-dependency proof. No extra gameplay or policy adaptation.

The last v4.1.2 evaluation finished 17:20:53 Europe/Berlin (Donkey Kong).
Exact source identities, episode summaries, usage, timestamps and limitations:
final-report.json. Final evaluation seeds are marked consumed on main/shared registry.
