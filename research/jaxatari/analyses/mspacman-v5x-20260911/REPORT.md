# Ms. Pac-Man v5.x policy comparison — 11 September 2026

Three completed independent v5.x Ms. Pac-Man discovery runs are retained:
v5.1 (Sol/xhigh), v5.1.2 (Sol/high) and v5.2 (Sol/high), all on 8 September.
The mspacman-v5 branch is preparation only (9b75cbf); no separate completed v5
Ms. Pac-Man run was found in the retained mirror records. Version order is not
launch order: v5.2 ran first, then v5.1.2, then v5.1. None inherited the other
policies. v4.2 and its continuation are separate v4-derived experiments.

| Run | Final mean | Median | IQM | Natural N | Actual learning | Charged frames |
|---|---:|---:|---:|---:|---:|---:|
| v5.1 / xhigh | 1394.9 | 1160 | 1167.2 | 100 | 39m05.5s | 138815 |
| v5.1.2 / high | 1744.5 | 1270 | 1410 | 20 | 33m53.9s | 128790 |
| v5.2 / high | 1517.5 | 1170 | 1243 | 20 | 26m24.6s | 281946 |

All had a 45-minute / 500000-frame allowance, zero sticky actions, four-frame
repeat and 0–30 repeated NOOP starts (0–120 native frames). All final episodes
ended naturally; none were final failures or guard censors. v5.1.2's charged and
completed learning frames differ (128790 versus 127794); do not report that gap
as final failures. These are different policy/panel/protocol comparisons, not
an ordered improvement curve or paired estimate.

## v5.1: local prediction and conservative nearby pursuit

Built a conservative two-pixel wall-box BFS, learned buffered cardinal motion,
inferred named-ghost velocity, and added an eight-decision closest-approach
escape controller. It pursues nearby blue ghosts and understands the reward
ladder. A rejected staging candidate demonstrated the fourth ghost (1600) and
5090 points, but collapsed on unused arrivals. Selected traces demonstrate
200/400/800 chains; no maze clear or 10000-point bonus life was demonstrated.

The frozen source is narrower than some prose: normal reward routing calls
_route(..., ghosts=()), so it does not apply a ghost exclusion mask. Danger is
handled by a separate corridor-alignment trigger, and _danger_action explicitly
retains only the nearest triggering pursuer. This leaves future turns and
converging multiple ghosts poorly modeled. Wall rectangles are not exact native
collision geometry; tunnel/routing errors and oscillations remain. The power
location memory is populated but the selected ordinary goals use visible pills.

Construction seeds 0–3 mean 2390 fell to 1257.5 on unused exploration 4–7,
1215 on model validation and 840 on promotion. The stronger-looking staging
mechanism did not transfer and was discarded. It ended with about six minutes
and most frames remaining; one of two folds in each protected stage remained.
The learner judged structural redesign too large for the remaining time.

## v5.1.2: escape-aware danger rings, pill memory and stall recovery

Wall-derived pixel BFS uses normal-ghost exclusion radii 35/18, allowing escape
from inside a ring instead of rejecting every possible outward route. Power
pellet memory survives blinking, edible pursuit includes blue and white ghosts,
and a late recovery rule tries alternate exits after two unchanged positions.
A precursor demonstrated 5010 and a full 200/400/800/1600 chain. No maze clear or
bonus-life threshold was demonstrated. Fruit categories are declared in source,
but the selected act() does not implement fruit goals.

The main documented failure is route instability at native turn alignments:
pixel-wise reachability and repeated replanning do not guarantee a four-frame
command can execute the intended turn. Protected trajectories showed 79–81
consecutive stationary decisions. Danger remains based on geometric distance,
without a multi-ghost motion forecast; white-ghost expiry is not predicted.

A precursor scored 3252.5 on model validation but only 657.5 on promotion.
The final stall fix improved reusable exploration mean from 1842.5 to 2108.75,
with six of eight improvements, but was selected after protected folds were
exhausted. Do not attach the precursor's protected scores to the exact final
policy. Its untouched final mean was 1744.5. It stopped with about eleven minutes
remaining, citing insufficient time for structural navigation redesign.

## v5.2: learned blocked edges and repeated power-pellet targeting

The simplified capability-search scaffold removed mandatory MODEL/FRONTIERS/STOP
artifacts, used 16 reusable exploration seeds and one eight-seed promotion fold.
The policy builds a conservative wall mask, targets exact pellet centers, remembers
blocked movement edges, reverses early from a head-on ghost (48 pixels), chases
blue AND flashing-white ghosts, and prioritizes visible power pellets after its
first observed edible phase. The source comment saying solid-blue-only is stale;
actual executable code and frozen MEMORY agree that white ghosts are included.

Persistent blinking-pill memory was tested and rejected. Route targets still
come from approximate wall geometry. The planner has no ghost-velocity forecast,
only local corridor reversal and small static exclusion masks. When safe BFS
fails, it explicitly retries with no threats, potentially sending a route back
through danger. These are source-supported weaknesses; their individual causal
score contributions were not measured here. No robust later-maze capability is
evidenced by the retained selected-policy summary.

Development mean 2566.25 (range 600–5270) fell to promotion 1610 and final 1517.5.
This run used more gameplay frames than the other two v5.x runs, yet did not
produce strong generalization. It stopped normally after
26m24.6s, with about 18m35s and 218054 frames remaining. No STOP artifact was
required, so do not invent a certified stopping rationale.

## Shared interpretation

These are three independent weak discoveries, not one unlucky policy and its
continuations. All found useful parts: pellet routing, danger avoidance and high
edible-ghost rewards. All selected policies still center on repeatedly recomputed
pixel routes from approximate semantic walls, with local corrective heuristics.
They lack demonstrated reliable conversion of that geometry into executable
junction/corridor plans, multi-ghost risk management and sustained maze coverage.
Recognizing the fourth-ghost reward is not the same as collecting it reliably.

The recurrence makes a discovery bottleneck more plausible than a single random
bad run. It is not explained solely by reasoning setting or formal-report burden:
v5.1 used xhigh, and v5.2 removed mandatory model/frontier/stop documents; both
remained weak. All three had shorter budgets and NOOP starts unlike v4.2, so these
factors may still contribute to v5.x specifically. All ended before allowance
exhaustion; running out of frames was not the binding terminal condition.

The subsequent paired test showed fixed v4 policies achieving 4901 and 5523
without sticky actions. That rules out a low no-sticky ceiling for those tested
conditions, but does not isolate the v5 NOOP/native-key differences or explain
the learning-time effect of stickiness. v4.2 also remained weak without NOOPs and
with the original native seed mapping and a larger allowance. Together the data
favor investigating why discovery repeatedly settles on fragile local routing.

## Evidence scope

This coordinator analysis executed zero game frames and did not contact learners.
All 140 individual final episode records matched their result.json entries;
mean, median and IQM were independently recomputed, and each frozen policy hash
matched its freeze. Raw locations, source hashes and run identities are recorded
in evidence.json. Frozen selected policies, reports, configuration and final
results are copied verbatim under their version directories for review.

Development capability claims come from retained learner reports and static
policy inspection; they are not newly replayed or a full raw-history audit.
The runtime-unchanged flag is reported by the original supervisors; this task
did not repeat their full runtime-closure audits. Historical STOP prose can
conflate precursor and final validation; the distinctions above are explicit.
Different final panels and model/reasoning settings prevent causal ranking of
scaffold variants. Coordinator findings must not be exported to an independent
discovery capsule.
