# Current research state

## External compute feasibility — 28 October 2026

[Provider comparison and proposed worker contract](research/jaxatari/analyses/external-compute-20261028/REPORT.md)
reviews GitHub Actions, the official Colab CLI, Kaggle, Modal, Codespaces,
Lightning and Oracle using current primary documentation. Frozen evaluations
are the recommended first scope: GitHub macOS is the closest platform match;
Linux backends require qualified policy isolation. Current core forces CPU JAX
and rejects non-Darwin policy workers. Free accelerator access therefore does
not establish an immediate speedup. Provider quotas, account access, actual
performance and cross-platform equivalence remain unqualified.

Proposed remote workers receive finite locally reserved manifests and return
verified evidence; they never allocate seeds or replace local registry authority.
Full remote learning adds authentication, capsule isolation and changed wall-clock
resource conditions. Current local-machine-only execution rule remains in force.
[Source identities and scope](research/jaxatari/analyses/external-compute-20261028/EVIDENCE.json).
Research only: zero game frames, policy/model calls, reservations, installations,
external jobs or production/active-run changes. Implementation remains open.

## Batched frozen-policy evaluator analysis — 27 October 2026

[Source review and proposed backend](research/jaxatari/analyses/batched-evaluator-20261027/REPORT.md)
cover one policy across 20 native seeds. Main/installed paper finals are serial;
historical A3.2/v4.1.2 finals use two separate JAX processes per supervisor;
development threads share a scalar kernel. Native JIT/vmap support was already
verified locally, but no end-to-end 20-lane evaluator throughput/RSS study was
located. Historical two-worker results were game-dependent, and October QoS/IPC
audits do not establish a profitable batch width or sustained speedup.

Recommended candidate: one trusted JAX process, batched existing transitions and
unchanged projection/control/seed mapping, fresh isolated Python policy memory
per seed, independently bounded policy-call concurrency. Default upstream wrappers
change the evaluation contract; arbitrary Python policies remain a host barrier.
Exact source/report hashes and historical Git retrieval pointers are retained in
EVIDENCE.json. Analysis only: zero game frames, policy/model calls, reservations
or production-route/active-run changes. Implementation and measurement remain open.

28 October follow-up: [single-process cost model and historical CPU/GPU evidence](research/jaxatari/analyses/batched-evaluator-20261027/SINGLE_PROCESS_20261028.md).
Recomputed matched warm means put full Runtime.step at60–68% of timed act+step;
this includes host decoding/bookkeeping, not just four-frame simulation. Serial
Python requests remain compatible with one batched transition. Actual width20
transition timing is still missing. The retained CPU/Metal comparison measures
batch4 reset only; Seaquest Metal stepping failed. Additional Pong/Metal raw
outputs were explicitly deleted in the historical cleanup. No new execution.

## Frostbite / Ms. Pac-Man frozen-policy mod transfer running — 27 October 2026

User-authorized diagnostic: six frozen policies per game (four study cells,
selected best retained v4.1.2 and A3-family references), 20 paired native seeds,
800K native frames per episode, repeat4/sticky0/no startup NOOPs. Frostbite:
base, left_igloo, early_bear (360 episodes). Ms. Pac-Man: base, set_maze_1–4,
random_ghost_navigation (720 episodes). [Contract and limitations](research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/README.md)
and [reservation](research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/RESERVATION.json).

44 exclusive IDs 100002486–100002529: two disjoint 20-seed evaluation panels,
plus two qualification seeds per game. Seeds are intentionally paired across
all policies/conditions inside each jointly reserved game panel. Maximum864M
evaluation frames plus4,608 qualification frames. Source `1f115357`;
unchanged frozen policy/sensor/action contract, no production-route changes,
learning or model calls. All twelve workers passed zero-frame Seatbelt preflight.

`left_igloo` is explicitly included despite its target coordinate being absent
from the unchanged object sensor. `set_maze_1` is a repeated-first-stage control;
other maze mods force levels3/5/7 and combine maze/stage changes. Native RNG
remains active; equal seeds need not match random events across mods. Original
Frostbite broad8-Free final failure remains unchanged. Selected historical
references and one learner per study cell do not establish method superiority.
Both game qualifications passed (4,608 native frames total); the detached
one-episode-at-a-time queue is running and has started its first base control.
[Launch and qualification evidence](research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/LAUNCH.json).
Live authority: `.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01/`
(`queue-status.json`, `results.json`, per-episode progress and compressed traces).
No completed transfer result is claimed by this launch snapshot. No automatic
retries; failures and unstarted reservations remain explicit.

## ALE high-score map extended to 36 games — 27 October 2026

The [score map](research/ale-high-score-map-20261026/README.md) adds sixteen
requested games to the original twenty; the original row records are unchanged.
GPT-6-Luna compiled local literature references and primary-source web evidence,
with coordinator review. The [local index](research/ale-high-score-map-20261026/LOCAL_REFERENCES.md)
contains 83 references for the additions. The full map has 32 pinned human/random
HNS pairs and 15 standard Atari100K members. Human high scores remain historical
reported records. Freeway's strict surveyed 100K selection is CURL 26.7;
demonstration-assisted and uncertain-budget results are separate. Haunted House
and Flag Capture have local JAXAtari ESBM references but no verified ALE policy
score or Atari57 HNS pair in this survey. Inclusion does not establish that the
sixteen additions were played locally. [Evidence and limitations](research/ale-high-score-map-20261026/EXTENSION_NOTES_20261027.md).
Literature-only work: zero game frames, episodes or reservations; no registry changes.

## Kangaroo frozen-policy object-mod transfer completed — 27 October 2026

Four frozen policies: recent Free/Rollout, historical A3.2, and historical
v4.1.2 from the 24,846,100-point / 20M-frame run. Base plus six object-visible
layout/hazard mods, up to 800K native frames per cell. The [four-column report](research/jaxatari/evaluations/kangaroo-mod-transfer-20261027/RESULT.md)
and structured evidence retain all 28 cells. The original 21 results are unchanged.
[Three Matplotlib figures](research/jaxatari/evaluations/kangaroo-mod-transfer-20261027/figures/README.md)
show score retention, duration versus progression, and hazard input/action
invariance. PNG/SVG exports include reproducible source and input hashes;
no new game frames or evaluations.
Three original base references reproduced exactly; v4.1.2's new 800K base control
scored 992,600. All selected before/after runtime, asset and policy identities match.

Consumed 12,042,638 evaluation frames plus 448 qualification frames;
zero learning/model calls or production-route changes. Original accounting IDs
100002458–100002478/source 57b56171; v4.1.2 IDs 100002479–100002485/source a539784a.
Every mod changes public object coordinates/counts/trajectories. No visual-only
condition or policy adaptation. One deterministic trajectory per cell; learner
methods and mod solvability are not established by this comparison. The raw
rescue pulse counter is invalid under repeat4; progression uses level transitions.
A zero-score horizon can contain repeated life decrements under the pinned done rule.
The first outer-sandbox setup failure remains separate, with all 21 IDs retired;
no completed gameplay cell was retried. [Reservations and limitations](research/jaxatari/evaluations/kangaroo-mod-transfer-20261027/README.md).
Raw runs: `.runs/_diagnostics/kangaroo-mod-transfer-20261027-02/` and
`.runs/_diagnostics/kangaroo-mod-transfer-v412-20261027-01/`.

## Asterix 20M selected-seed restart — 27 October 2026

User requested restarting the interrupted seed850019 episode from frame zero.
The prior attempt remains preserved:22,746,500 at3,997,928frames, stopped by a
policy-response timeout during a recorded lid-close sleep/wake interval.
The restart keeps the exact frozen policy and original runtime/sensor, repeat4,
sticky0.25 and20M-native-frame cap. Only the local policy-client watchdog changes:
30seconds plus host-pause grace without resending actions. Four targeted fake-clock
checks and real Seatbelt reset/act passed with zero gameframes. Temporary idle-sleep
prevention lasts only while the evaluator lives. No learner or new seeds allocated.
[Evidence](research/jaxatari/evaluations/asterix-20m-selected-seed-20261027-restart01/README.md).
Live: `.runs/_diagnostics/asterix-20m-selected-seed-20261027-restart01/`.
Launched08:28UTC, PID48011; result/progress written separately from the failed run.


## Asterix selected strong seed, 20M-frame evaluation — 26 October 2026

User requested one strong original seed at up to20M native frames. Seed850019
(original800K return4,563,000) is deliberately reused with unchanged frozen
policy5b790ceb…735a30 and original v2 runtime/evaluator source. Repeat4/sticky0.25,
5M-decision guard; natural game over ends early. Selected-seed diagnostic only,
no new learner, fresh panel or aggregate. Python patch/assets changed since the
original run; source/package identity and an800K score reproduction gate are
recorded in [reservation](research/jaxatari/evaluations/asterix-20m-selected-seed-20261026/README.md).
Live evidence: `.runs/_diagnostics/asterix-20m-selected-seed-20261026/`.
Launched16:52UTC, PID42140; lifecycle and per-1K-decision results update there.
At16:55:50UTC the800K checkpoint exactly reproduced4,563,000; evaluation continued
beyond the original guard (observed864K frames,4,922,500 points).


## ALE literature high-score map — 26 October 2026

User-requested GPT-6-Luna literature research covers the twenty games with
retained gameplay records. The [score map](research/ale-high-score-map-20261026/README.md)
and [row-level evidence](research/ale-high-score-map-20261026/scores.json) separate
published ALE policy scores, standard Atari100K results, additional-data results,
reported human high scores and pinned human/random HNS references. Highest
located scores are bounded by the surveyed sources, not certified current world
records; human-world-record tables retain their historical scope. Missing
Donkey Kong/King Kong reference fields remain explicit. Restore-assisted
exploration archives do not substitute for evaluated policy scores. Literature
only: no game execution, final episodes, panel reservations or policy changes.

## Consolidation documentation reduced — 23 October 2026

[Current consolidation](docs/CORE_CONSOLIDATION.md) replaces chronological plans
and the separate adoption summary. Runtime packaging retains one technical result
and compatibility report. [Storage evidence](research/jaxatari/coordination/STORAGE_EVIDENCE.md)
replaces duplicate narratives; original JSON hash/transfer/audit evidence remains.
[Dashboard plan](docs/DASHBOARD_PLAN.md) moved out of /tmp. Productive package
selection and experiment-recipe design remain open. No runtime or data changes.

## Runtime packaging integrated — 23 October 2026

Main 0a5a85b1 (with 33b228a7) adopts maintained operational sources and bounded
immutable source packages with commit/file manifests, shared routing resolution
and explicit installation context. Framework and per-learner capsules remain
separate. [Review and scope](research/jaxatari/coordination/runtime-packaging-20261023/RESULT.md).
Six package checks independently passed; main route listing works. No production
package activated: profile selection awaits experiment-recipe design. Existing
routes, pins and registry unchanged; zero model calls, game frames or reservations.
Onboarding edits remain subject to the agreed final user discussion.

## Dashboard replay identity and storage integration — 23 October 2026

Adjacent dashboard `fix/relocated-replay-links-20261023@1cf09bc` restores existing
replays in both designs when catalog and retained media keys differ. All55 ready
entries resolve to files; Seaquest A3 playback verified in both browsers' designs.
Remote-only history receipts now retain the archived annotation without downloads.
[Change, checks and remaining interfaces](research/jaxatari/coordination/dashboard-storage-integration-20261023/RESULT.md).
Existing catalog/relocation/gzip/heartbeat adapters cover the reviewed cases.
Still needed: durable small development-score summaries before archival and
publication of existing verified core diagnostic media into the dashboard manifest.
No learner/evaluation/replay/export, game frames, model calls or reservation change;
only dashboard service restarted. Original run evidence and preferences retained.

## Seed-breadth queue continued after storage recovery — 22 October 2026

The previous dispatcher stopped at its 4 GiB disk floor after eight of twelve
learners had closed. With 29.26 GiB free and the verified Hugging Face completion
hook enabled, the four original unstarted reservations were dispatched at
20:30 UTC / 22:30 Berlin. Frostbite fixed-seed-0 free and rollout learners are
verified learning with GPT-6.1-Sol/xhigh; Ms. Pac-Man broad-seed-0..7 rollout and
free follow automatically after that pair closes. Queue PID 44814; at most two
executions run concurrently. Eight existing results and all source pins, recipes,
budgets and reserved final seeds are retained; no new reservations or learner
retries. The standard starter offloads closed histories with remote hash
verification before eviction, without changing the installed research runtimes.
The prior disk-floor stop is retained separately. The separately authorized
Frostbite final repeat remains outside this continuation.

Evidence: [storage recovery launch](research/jaxatari/studies/seedbreadth-access-v1/STORAGE_RECOVERY_20261022.json).
Live state: `.runs/_studies/seedbreadth-access-storage-recovery-20261022/queue-status.json`.

## Verified private Hugging Face histories — 22 October 2026

Implementation ac170b0f connects the existing completion hook and SQLite reader to
private dataset miki5799/jaxatari-run-histories through the authenticated hf CLI.
149 closed histories offloaded: one real pilot plus 148 bulk transfers; zero errors.
Full pinned-commit download/hash verification precedes every local gzip removal.
The pilot remote-only query returned 241225 rows, then removed its temporary cache.
At least 16.147 GiB allocated archive storage removed, plus 105 MB initially raw
SQLite data (approximately 16.2 GiB total). Policies, results and source pins remain.
13 ambiguous/sidecar records excluded; frozen eligibility prevents touching ongoing
runs or adding newly finished runs. Small budget ledgers remain local.
[Completion evidence](research/jaxatari/coordination/STORAGE_EVIDENCE.md).
No model calls, frames or reservations. See docs/RUN_STORAGE.md for standard commands.

## SQLite completion archives and on-demand reading — 22 October 2026

Implementation 80df7574: closed public-history/budget-ledger databases now have
verified gzip archival and scoped read-only inflation (2 GiB default cache limit).
The standard starter postprocesses finished start/execute calls without changing
installed execution pins; already running queues remain unchanged.
[Backfill evidence](research/jaxatari/coordination/STORAGE_EVIDENCE.md):
52 files across 51 closed records, 5.239 to 2.117 GiB, 3.123 GiB saved. Nine records
were skipped for missing terminal closure or SQLite sidecars. No game frames,
model calls, reservations or changes to active run files. Use
tools/sqlite_runs.py query for archived DB access; see docs/RUN_STORAGE.md.

## Dashboard live learner heartbeat adapter — 22 October 2026

Adjacent dashboard `fix/learner-status-adapter-20261022@52fba54` consumes
`private/learner-status.json` during learning for start time, live budget
counters and freshness. Lifecycle remains authoritative in `private/status.json`;
evaluating, terminal and verified archived runs cannot inherit the learner
phase or PID. Learner PID is a fallback to legacy supervisor PID, retaining
the process-command/run-path identity check. Both designs use generic run-process
wording. The old static phase file no longer creates false stale warnings.
Seven targeted synthetic checks cover the new heartbeat, real stale detection,
PID identity, terminal/evaluation/archive precedence and legacy status behavior;
JS syntax checks passed. Live API verified both Seaquest learners alive with
start times/frame counters and fresh status; Classic browser shows no warnings.
No learner restart, policy evaluation, game frames, panel reservation, run-data
change or new dependency. Only dashboard service restarted (PID21543 on8765);
previously dismissed overview entries remain hidden.

## Frostbite free broad8: accepted closure and explicit final repeat — 22 October 2026

The user explicitly accepts `seedaccess-frostbite-broad8-free-20261021-01`
as completed with a visible limitation. The dashboard completion flags are set;
original result bytes, failed seed100002323 and incomplete primary remain intact.
A separate one-shot repetition of all20original consumed final starts plus seed0
was reserved before execution and started14:54UTC (16:54Berlin), PID21485; no fresh seeds, no policy or runtime changes,
no retry-until-success and no feedback to the ongoing learners.
[Reservation and exact contract](research/jaxatari/studies/seedbreadth-access-v1/analyses/frostbite-final-repeat-20261022/RESERVATION.json).
The repeat uses the original982285a5 evaluator, unchanged timeouts and800Kframe
horizon, sequential episodes. Its result must be reported separately from the
original19/20panel, whose primary mean remains unavailable. Live evidence:
`.runs/_diagnostics/frostbite-broad8-free-final-repeat-20261022-01/`.
[Launch/preflight evidence](research/jaxatari/studies/seedbreadth-access-v1/analyses/frostbite-final-repeat-20261022/LAUNCH.json).
This explicit user instruction supersedes the earlier no-retry decision for
this one separately recorded evaluation attempt only; the study queue is unchanged.

## Seaquest fixed0 development reconstruction — 22 October 2026

[Analysis and evidence strength](research/jaxatari/studies/seedbreadth-access-v1/analyses/seaquest-fixed0-development-20261022/ANALYSIS.json)
reconstructs both completed learners from all40 retained evaluation traces,
version hashes, learner feedback and source diffs; no new native frames,
reservations or policy evaluations. Both built tracked-object dynamics and
short-horizon planning. Rollout candidate3->5 changes only the high-speed
interception/target/waiting logic: seed0 return298400->549880, full-group
surface entries38->69; additional score is entirely accounted for by increased
surface-position reward (other-position reward falls). Candidate5->6 adds
facing/ingress memory only: first life decrease12422->23106; selected c6 reaches
100Knative-frame development cap with531610 and4reserve lives. Final seed0
575240 and20fresh mean520936.5 remain separate outcomes.

Free v12 reaches346130 on seed0 and is retained after8later variants consume
465322frames without improvement. Six interactive sessions cost only2252 of
989320total frames (0.23%); broad claims of wasted interactive budget are not
supported. Several later changes combine interception, pickup scoring, firing,
tracking or search edits, so their failures do not isolate interception's value.
Free first life decrease3808; at72956native frames score346130/lives0 versus
rollout c6 score407650/lives6. The selected-policy difference supports a
mechanistic hypothesis, not a causal access-condition effect (one learner/cell).
All original learning/final artifacts and ongoing queue unchanged; historical
background-agent reports remain unread.

## Queue receipt repair and four final policies — 22 October 2026

[Current cohort snapshot](research/jaxatari/studies/seedbreadth-access-v1/STATUS_20261022.json)
and [dispatch incident](research/jaxatari/studies/seedbreadth-access-v1/DISPATCH_REPAIR_20261022.json).
The amended dispatcher stopped on21October10:47UTC because it read
`private/terminal-report.json`; the production publisher writes the run-root
receipt. Its synthetic fixture duplicated that wrong location. A targeted
publisher-consumer integration regression now uses `terminal.execute_registered`
and rejects private-path decoys. Queue-only pin
`e8b13887ad5c7781848751f851fdbaa01a7c006f` is installed clean; no learner,
simulator, evaluator, profile or execution route was changed.

Four original SF learners are closed and reporting-complete, verified from
run-root receipts. Seaquest fixed0: free304873.5 versus rollout520936.5,
20/20 fresh starts each, all natural endings. Frostbite broad8: rollout550058.5,
20/20 natural endings; free19/20 valid starts, **primary mean unavailable**,
descriptive available-case mean419215.2632 (15natural,4horizon endings).
Free seed100002323 failed with `PolicyError: Policy response timeout`; its
incomplete prefix is not a final score and is not retried. All four retain
unchanged runtime/policy identities and GPT-6.1-Sol/xhigh launch evidence.

The eight unstarted existing reservations are now dispatched in the original
amended order: MsPacman fixed0, Seaquest broad8, Frostbite fixed0, MsPacman broad8.
Both MsPacman fixed0 learners are in learning with model/effort verified;
remaining six are queued. Max2concurrent,
no automatic retries, no new reservations or final reevaluations. Existing SF
pins982285a5 and MsPacman pinsb98468cf remain exact; registry cursor100002437.
New live queue: `.runs/_studies/seedbreadth-access-dispatch-repair-20261022/queue-status.json`.
Prior queue errors and results are preserved. Earlier launch sections are dated
snapshots, not current live-state claims. No game yet has all four cells;
no seed-breadth or replicated learning-method effect is established.

## Game correction: Ms. Pac-Man replaces unstarted Donkey Kong cells — 21 October 2026

The user intended Ms. Pac-Man, not Donkey Kong, in the twelve-run factorial.
[Amendment](research/jaxatari/studies/seedbreadth-access-v1/MSPACMAN_AMENDMENT.json)
and [cancellation, new reservations and status](research/jaxatari/studies/seedbreadth-access-v1/MSPACMAN_LAUNCH.json).
All4 mistaken DK learners were cancelled before start:0model calls/0native
frames. Their reservation IDs and seeds100002353–100002356 are retired, never
reused; original receipts and registry entries retained. Per-run cancellation status and
catalog metadata identify the withdrawal. The original queue dispatcher alone
was stopped; running Frostbite evaluator children were preserved.

Effective cohort remains12learners: Seaquest/Frostbite/MsPacman × native seed0
or pool0..7 × free/rollout-only, all GPT-6.1-Sol/xhigh,1M learning frames/7200s,
no mandatory folds and no startup NOOPs. MsPacman retains native seeded ghost
variation. Four new profiles use separate installed source/route
`b98468cfe80aae55d08a5be758a205c757390788` / `seedbreadth-mspacman`;
all8 Seaquest/Frostbite reservations, profiles and execution pins stay at982285a5.
New MsPacman final IDs100002357–100002436 supply80fresh starts plus4separate
seed0 diagnostic episodes; all12 intended policies receive20fresh +1seed0.

The amended queue adopts existing process identities and requires terminal
closure receipts before marking them complete; no learner is restarted. Next
batches: MsPacman fixed0, Seaquest broad8, Frostbite fixed0, MsPacman broad8.
At most2active executions; no automatic retries. Live status:
`.runs/_studies/seedbreadth-access-mspacman-20261021/queue-status.json`.
Two targeted synthetic tests cover4new exports/lifecycles and monitor adoption.

First complete current-cohort results: Seaquest fixed0 free mean304873.5,
rollout520936.5 on20fresh seeds each (all natural endings, identities unchanged).
Separate seed0 results346130/575240. Broad-seed Seaquest still queued; no
learning-method advantage inferred from one learner per condition. Frostbite
broad8 final evaluation was ongoing at the amendment snapshot; partial episode
records are not a complete primary score. Earlier launch section below records
the original mistaken game name and is superseded by this amendment.


## Seed breadth × experimental access: twelve learners — 21 October 2026

[Contract](research/jaxatari/studies/seedbreadth-access-v1/CONTRACT.json),
[qualification](research/jaxatari/studies/seedbreadth-access-v1/ACCEPTANCE.json) and
[launch/registry snapshot](research/jaxatari/studies/seedbreadth-access-v1/LAUNCH.json).
Seaquest, Frostbite and Donkey Kong each have four fresh GPT-6.1-Sol/xhigh
learners: development seed0 versus reusable0..7 pool × free versus rollout-only.
All use1M native learning frames /7200s, no compulsory/protected folds, unchanged
native dynamics/sensor, repeat4, zero sticky and no startup NOOPs. Broad means
available pool; actual sampled seeds must be reported, no forced cycling.
Donkey Kong native seeds produce identical gameplay: its broad condition is a
negative control for redundant starts/pool labels, not diverse environments.
The optional startup-NOOP alternative was not selected before launch.

All12 source/registry loads passed after reservation. Exact installed pin
`982285a531413d42244d3e86e0b4866d99390ea0`, route `seedbreadth-access`, admits
only these12new profiles and preserves earlier source routes. Finite queue
starts the Seaquest fixed0 pair, then counterbalances breadth order across games;
at most2learners concurrently. No automatic retries or score-based replacements;
later batches stop on failure/disk floor for inspection. Live status:
`.runs/_studies/seedbreadth-access-v1-20261021/queue-status.json`.

Finals: Seaquest/Frostbite each20fresh starts plus a separately reported seed0
episode; DK one accounting-seed episode, all at800K native-frame cap. Registry
reserves164IDs100002193–100002356:160stochastic fresh starts and4deterministic
accounting starts;8consumed-seed0 diagnostic episodes add no fresh allocation.
One learner per factorial cell; evaluation seeds do not establish a replicated
learning-method effect. Historical background reports remain unread.

Status reconciliation: the prior three-run follow-up is now complete. Its original
queue recorded a DK launch failure, but DK was later run separately and completed
at2026-10-20T19:42:25Z. The prior launch snapshot below is historical, not live status.


## Free versus rollout: matched NOOP perturbations — 20 October 2026

[Matched final-policy comparison](research/jaxatari/studies/experiment-design-v1/analyses/startup-noops-free-20261020/RESULTS.json)
adds 40 episodes for the unchanged free-access policies, reusing the exact 20 NOOP
lengths, order, simulator seeds, placements, source `397cb59f` and evaluator of the
rollout diagnostic below. The 100K total native-frame cap includes startup;
2,058,157 new native frames, zero learning/model calls or retries. All 40 paired
native states and public observations match at policy resume; policy and runtime
identities verified before and after execution.

Donkey Kong: free mean 180, median 100, range 100–1,700, all 20 natural endings;
rollout mean 57,625, median 500, range 400–229,100, five cap endings. Paired
free/tie/rollout wins: 1/0/19. Kangaroo: free mean 127,085, range 126,100–127,600;
rollout mean 118,530, range 117,900–119,700. Both reach the cap in all 20
conditions; free wins all 20 pairs (mean difference +8,555, approximately 7.2%).

Two full trace audits verify frame/reward sums and NOOP placement. These compare
selected final policies under startup perturbations, not replicated learner
conditions; no causal effect of experimental access identified. Other study
runs untouched.

## Fixed development seed0 / no-fold follow-up — 20 October 2026

[Contract](research/jaxatari/studies/fixed-seed0-v1/CONTRACT.json) and
[launch/reservation snapshot](research/jaxatari/studies/fixed-seed0-v1/LAUNCH.json):
three explicitly authorized fresh GPT-6.1-Sol/xhigh learners, each1M native
learning frames /7200s. King Kong free and rollout-only learn exclusively on
native seed0 with no protected/required folds; unchanged native RNG, sensor,
action-repeat4 and zero sticky/startup NOOPs. Each frozen policy receives20
fresh final starts plus one seed0 diagnostic, reported separately from the fresh
primary mean. Donkey Kong free uses the installed deterministic no-fold successor,
one final accounting seed. Queue dispatches King Kong pair first, then Donkey Kong;
max2 learners and no automatic retries. Live status is in
`.runs/_studies/fixed-seed0-v1-20261020/queue-status.json`.

King Kong exact installed source `c3f0cf8db9939ce89f4cdb3f8105d2f8e122a951`,
separate route `kingkong-fixed0`; Donkey Kong source remains `77d383dc`.
Registry reserves41 fresh final IDs100002152–100002192; development seed0 reuse
is explicit and not a fresh allocation. Five targeted synthetic checks and
[installed admission](research/jaxatari/studies/fixed-seed0-v1/INSTALLATION.json)
preserve all old routes/profiles. No outcomes at launch. Against prior King Kong,
seed breadth and fold obligations change jointly; one learner per condition does
not establish a causal method effect. Historical background reports remain unread.


## Paired frozen-rollout NOOP perturbations — 20 October 2026

[Reserved panel and full results](research/jaxatari/studies/experiment-design-v1/analyses/startup-noops-20261020/RESULTS.json)
cover20unique native NOOP counts from1..30, drawn once and paired across the
unchanged DonkeyKong/Kangaroo rollout policies. Forty episodes, exact100Ktotal
native-framecap including startup; 2,541,500actual frames, no learning or
model calls. Original397cb59f runtime and policy identities verified pre/post.
DK NOOPs follow the original first FIRE/repeat4; pre-FIRE NOOPs are inert.
Kangaroo NOOPs follow reset. Native seed is fixed/reused within each game.
DK mean57625,median500,range400–229100;
5/20reach the cap, all on tested counts divisible by4. Other15
end at400–500points. Kangaroo mean118530,range117900–119700,
20/20reach the cap. Existing zero-NOOP100Kreturns229100/119700.
These are startup perturbations, not learner replications or varied native seeds.
Two complete trace audits verify NOOP placement/count, reward/frame sums and
the exact framecap, including a shortened final action. Other study runs untouched.

## Deterministic Pong successors installed — 20 October 2026

New deterministic Pong starts use exact source `e9488a38ae6732ca53e308bdf2bdda6f6eaff5d9`
through separate route `pong`: development start[0], no protected or required
seed-generalization folds, exactly one final episode capped at800K native frames.
Four successors preserve classic v4.2/instruments/discovery/hypotheses APIs; v4.2
keeps its research-artifact and conditional stop-certificate rules. Final seed
reservation is accounting only. New core/paper inspect/reserve/start with the four
old deterministic IDs selects successors; historical standard new starts explain
the new entry point. Existing execute/status/continuations, reservations, results,
queues and all original/Kangaroo/Donkey Kong route pins remain unchanged.
Sticky-action/random-NOOP variants retain their contracts.

[Usage and thirteen targeted synthetic checks](research/jaxatari/coordination/pong-deterministic-20261020/README.md)
and [preservation/installed admission](research/jaxatari/coordination/pong-deterministic-20261020/ACCEPTANCE.json).
Zero real frames, seed reservations or model calls; no remote publication.

## Deterministic Donkey Kong successors installed — 20 October 2026

New deterministic Donkey Kong starts use exact source `77d383dc566dc5c9ecf59d5932f362ed4658517a`
through separate route `donkeykong`: reusable development start[0], no protected
or required seed-generalization folds, exactly one final episode capped at800K
native frames. A3.2/free/rollout successors are separate contracts; the original
study cohort, reservations, execution pins, results and Kangaroo route remain
unchanged. New core/paper inspect/reserve/start with old Donkey Kong study IDs
select these successors. Final seed reservation is accounting, not unseen gameplay.

[Usage and ten targeted synthetic checks](research/jaxatari/coordination/donkeykong-deterministic-20261020/README.md)
and [preservation/admission evidence](research/jaxatari/coordination/donkeykong-deterministic-20261020/ACCEPTANCE.json).
Zero real frames, seed reservations or model calls. No remote publication.

## Deterministic Kangaroo successors installed — 20 October 2026

New deterministic Kangaroo starts use exact source `d88f9f967d83a7ca5a246667ebb35b91075138f1`
through the separate `kangaroo` route: one reusable development start, no
seed-generalization/protected folds, one final episode capped at800K native
frames. Three explicit successors cover A3.2 and the free/rollout interaction
conditions. The reserved final seed is accounting only, not unseen gameplay.
Old study names on new core/paper inspect/reserve/start calls select the successors;
the historical standard start explains the new entry point. Existing execute,
continuations, queue reservations, all original source pins and results stay
unchanged. The original six-run cohort retains20 final starts and its original
folds; the successor conditions are a separate contract, not a cohort amendment.
Sticky-action/random-NOOP profiles are unchanged.

[Change, usage and six targeted checks](research/jaxatari/coordination/kangaroo-deterministic-20261020/README.md)
and [installed-source/admission preservation](research/jaxatari/coordination/kangaroo-deterministic-20261020/ACCEPTANCE.json).
No real frames, model calls or seed reservations; no remote publication.

## DonkeyKong strategy and old A3.2 bottleneck reconstructed — 20 October 2026

[Source/feedback reconstruction](research/jaxatari/studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/STRATEGY_RECONSTRUCTION.json)
and [exact-action offline tracing](research/jaxatari/studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/STRATEGY_AUDIT.json)
compare the named261,700A3.2learner with the new981,900rollout learner.
Final pocket2→pocket3 changed late close-fire jumping and lower/all-floor ladder
waiting together:86,200natural→229,100at100Kwith all lives. Separate rule credit
is not identified. The selected policy executes22,430lower-ladder waits and
5,172pre-rivet-removal waits in the recorded final episode; explicit farm0.
OldA3.2already tested ladder safety; a general pause regressed to8,700, then a
stage3-only pause improved to261,700. Terminal stage2climb remains unprotected.
Old first life loss31,048frames versus new429,324. Early old required validation
cost315,156frames versus new51,224; new later spends400Kfinal validation.
Old post-breakthrough confirmations cost2×99,501frames, leaving5,564.
No capability barrier or causal rollout benefit established; one learner each,
different interfaces/prompt details and deterministic starts. No new simulator
steps, policy evaluation, reservation or background-report review this analysis.

## DonkeyKong frozen-policy viewing replay verified — 20 October 2026

One explicitly authorized replay on consumed final seed100002032 reproduces
981,900return,110,567decisions/442,268native frames and natural game-over exactly,
using the original397cb59f evaluator/runtime and unchanged80e96f3b policy.
Its first25,000actions/rewards/observations exactly match the stored100K-frame
development episode (229,100); the two scores are different horizons of the
same frozen policy. Learner model: GPT-6.1-Sol/xhigh; no model calls in playback.

[Verification, protocol comparison and media pointers](research/jaxatari/studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/VIEWING_RESULT.json)
and [full offline event analysis](research/jaxatari/studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/VIEWING_ANALYSIS.json)
resolve the earlier final-trace gap:89barrel+88rivet clears;672,900completion
bonus points (68.53%); zero decisions in the explicit farming branch. First
life loss is at429,324frames; all three hit events coincide with timer expiry.
1x/8xvideos and complete trace reside in
`.runs/_diagnostics/donkeykong-rollout-viewing-20261020-01/`.
Two videos sample one simulation; total additional consumption442,268frames,
zero new seeds and no learning. Deterministic starts/one learner still preclude
replication or causal treatment claims. Historical background reports remain
unread. Earlier analysis entries below retain their original evidence scope.

## DonkeyKong rollout development reconstructed — 20 October 2026

The pilot's rollout learner completed with981,900raw return on all20final
episodes, each naturally ending at442,268native frames. Retained commands and
broker records support40synchronous requests/51episodes, fixed100Kdevelopment
ceilings and completed-history analysis; no observed alternate simulator or
interactive access. Learning consumed918,336frames in34m52s.

[Evidence and corrected interpretation](research/jaxatari/studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/SYNTHESIS.json)
separate intermediate jump farming from the selected policy's demonstrated
progression:229,100at100Kframes,21barrel+21rivet clears and no lives lost.
Final episode records lack transition histories, so later farming contribution
and death mechanism remain unknown. The old A3.2best261,700ended at99,501frames:
3.752xreturn accompanies4.445xepisode duration, under the same800Kfinal ceiling.
Identical deterministic starts provide no effective seed variation or learner
replication; no causal rollout advantage is established. No new simulator steps,
evaluations, learner launches or reservations; historical background reports
remain unread. Earlier launch snapshots below retain their dated scope.

## Experimental access pilot started — 20 October 2026

Installed common-core successor: `397cb59ffe9e809e841400998f7707bdec0efa1b`.
Six explicitly authorized GPT-6.1-Sol/xhigh A3.2-derived runs compare free
interaction against synchronous fixed100K-frame policy rollouts, both with
completed histories. Two DonkeyKong learners started at14:21UTC; Kangaroo and
KingKong follow as bounded pairs in the durable queue. Fresh120 final starts
reserved in100002032–100002151. Each run has1M learning frames/7200s and20
fresh final episodes capped at800K frames. No outcome claim yet; one learner
per arm/game is exploratory. Kangaroo is a fresh-panel successor, not the
historical overlapping final[0] contract. Failed starts remain retained; no
automatic retry or score-triggered replacement.

[Preregistered contract](research/jaxatari/studies/experiment-design-v1/STUDY.md),
[18 targeted checks and independent review](research/jaxatari/studies/experiment-design-v1/ACCEPTANCE.json),
[dated launch snapshot](research/jaxatari/studies/experiment-design-v1/LAUNCH.json).
Live queue: `.runs/_studies/experiment-design-v1-20261020/queue-status.json`;
per-run manifests, broker ledger and results remain authoritative. Main stays
the coordination entry; exact source executes from `.local/jaxatari/sources/`.
Historical Frostbite/DonkeyKong and Seaquest/Kangaroo reports are complete under
their `/tmp/historical-*-20261020/` paths and deliberately not reviewed yet.
No remote publication. Earlier adoption entries below retain their dated scope.

## Current research environment adopted on main — 20 October 2026

The common implementation, profiles, targeted tests and standard entry point are
now on main. Installed execution pin: `ee4e6b104ac7847b9aa736435be2a7ac457ca6a6`.
`tools/run_scaffold.py paper` (alias `core`) starts current autonomous
blind/scalar/trajectory and independent/revision K4 search. See
[commands](docs/PAPER_SCAFFOLDS.md) and [acceptance](docs/CORE_CONSOLIDATION.md).

Three real technical runs completed: autonomous trajectory, search S and search R;
5,600 actual frames including six bounded final episodes. Policy/result readers,
dashboard, central catalog and verified terminal gzip pass. A prohibited interactive
request was rejected without consumed evaluation attempts. A discovered legacy
status-projection bug was corrected without changing native stop/result evidence.
[Evidence and limitations](research/jaxatari/coordination/core-qualification-20261020/README.md).
These are technical qualification runs, not paper scores. Blind/scalar gate tests
supplement the shared real autonomous path. Original runs retain source c67ed5a9.

Historical data remains centrally readable with original identities; no historical
replay is required. Production admission is limited to five current profiles and
three explicit technical profiles. Historical C4/backend/context variants and
foundries are retained separately, awaiting concrete research need. Worktrees
remain development tools; all new run evidence goes to shared `.runs/`.

Earlier progress entries below describe their dated scope and are superseded by
this acceptance for current methods only. No remote publication was performed.

## Pi methods and Foundation export/scoring — 19 October 2026

Implementation `ab22da7b` includes Pi reservation/factory commit `7a00e8c4`,
registers Pi v1/events-v2 (104 development profiles), and connects source-exact
Foundation capsule rendering and complete-panel scoring. Pi binary/source pins
and model metadata are checked before allocation; fixture failures preserve the
registry. Synthetic assemblies and actual broker hook checks pass. Foundation
scoring withholds primary_mean on missing starts or runtime/policy identity drift;
learner/reporting status remains independent. Source-differential export/scoring
and focused common-evaluator checks passed. No actual SDK/model/game or registry
reservation. Foundation durable storage, telemetry and owned termination remain
in progress; Foundation admission, later matrix variants and productive cutover
remain open. Evidence: implementation `docs/CORE_CONSOLIDATION.md` and session
plan `docs/CORE_CONSOLIDATION.md`.


## Distinct OpenCode journal contexts — 19 October 2026

Implementation `d0df3a2f` registers integrated/full/compact journal treatments
(102 development profiles). Original integrated dynamic context is preserved
separately from later tool-result snapshot contexts. All three registered recipes
passed accepted/unaccepted synthetic lifecycle and broker-contract checks;
source/pure Node/mocked adapter evidence covers their context differences.
No native backend/game/model qualification or production route change.
Foundation resource/storage/scoring, Pi admission, later source variants and
full cutover remain open. See implementation `docs/CORE_CONSOLIDATION.md`
and `docs/CORE_CONSOLIDATION.md`.


## Source-specific game bindings — 19 October 2026

Implementation `a86d0f90` registers77 additional fresh-panel game bindings,99
catalog development profiles total. All77 resolve;7 retained historical fixed-[0]
Kangaroo bindings explicitly fail admission pending reservation support. Source
export evidence covers all84 generated bindings. Excluded source combinations
were not invented. No games/models/reservations; no production routing change.
Later game branches, Foundation variants, Pi/journal/controllers and full runtime
qualification remain open. Evidence: implementation `docs/CORE_CONSOLIDATION.md`
and `configs/scaffolds/bindings/game-profile-bindings-20261019.json`.


## Journal evidence and accepted-policy freeze — 19 October 2026

Implementation `33f1b8ef` wires the explicit OpenCode journal to common broker
measurements, receipts and acceptance closure. The lifecycle freezes verified
accepted bytes; an unaccepted current policy is evaluated only descriptively and
marked completed_with_limitations, preserving original source rules. OpenCode
stops its owned learner after the source response-delivery grace. Two synthetic
integration checks, a mocked acceptance/cleanup check and affected byte-preserving
freeze check passed. No real model/game or reservation. Journal/Pi profiles,
additional game admission, full qualification and cutover remain open.
Evidence: implementation `docs/CORE_CONSOLIDATION.md`, session working plan
`docs/CORE_CONSOLIDATION.md`.


## OpenCode profiles and game adapters — 19 October 2026

Implementation `013e28f9` on `work/jaxatari-core-consolidation-20261019`
adds OpenCode shell/native profiles to the shared core (22 development profiles),
explicit OpenCode auth-file reservation, and DonkeyKong/Asterix adapters.
Both profiles complete the synthetic common lifecycle; native bridge evaluation,
history and release were checked against the real broker with synthetic runtime.
Game adapters have NumPy-only source checks. No real backend/game qualification
or production cutover is claimed. Game-profile admission, historical fixed final
panels, journal/Pi/controllers and full matrix qualification remain open.
Evidence: implementation `docs/CORE_CONSOLIDATION.md`; working plan
`docs/CORE_CONSOLIDATION.md`. No model calls, native frames or
new authoritative seed reservations.


## Early methods and A-family integrated — 19 October 2026

Implementation `8ec27c70` (including `60a40c61`) on
`work/jaxatari-core-consolidation-20261019` registers twenty Frostbite development
profiles. Minimal v1/dense/v2, sessions v3/v301/v302 and A/A3/A31/A32 now share
execution with enforced public API differences, source budgets and completion
contracts. A32 adds its exact version/catalog-bound isolated Codex context.
Targeted synthetic lifecycle/API checks and source/mocked adapter checks passed;
no native model launch or game qualification is claimed. Remaining game bindings,
OpenCode/Pi/journal and paper-controller integration and final cutover remain open.
Details: implementation `docs/CORE_CONSOLIDATION.md`; live session plan
`docs/CORE_CONSOLIDATION.md`. No seed reservation, game frames,
model request or productive routing change. User terminated an unidentified
large Python process; subsequent live process inspection and all agents showed
no running test or interrupted evidence. Nothing was automatically restarted.

## Natural-control integration and early-method ports — 19 October 2026

Implementation `6a01b4a6` (including `bde5c9c9`) on
`work/jaxatari-core-consolidation-20261019` registers ten Frostbite development
profiles, adding v4.2/v5/v5.1.2/v5.2. Natural startup, actual frame settlement,
startup termination and distinct natural-only scoring match pinned source
contracts in targeted synthetic/source-differential checks. The starter now uses
a backend factory and generic executable reservation fields. Minimal capability
ports and legacy snapshots are implemented; v3/v301/v302 exact profiles are
prepared but not catalog-enabled. Four A-family profiles remain agent work.
Details: implementation `docs/CORE_CONSOLIDATION.md`; live plan
`docs/CORE_CONSOLIDATION.md`. No model call, native game,
authoritative reservation or production routing change. Full matrix and real
qualification remain open; preparation is not claimed as full method acceptance.

## Six development profiles integrated into shared core — 19 October 2026

Implementation `4032c9dd` (including `ac88b6d7`) on
`work/jaxatari-core-consolidation-20261019` integrates common declared panels and
completion gates, classic v4/early-v4.1 and v4.1.3 Discovery/v4.1.4 Hypotheses
alongside A2/v4.1.2. All six Frostbite bindings passed the synthetic shared
lifecycle. Exact capsule exports, classic session/probe accounting, sticky
reseed, history-capacity rules and completion boundaries have targeted evidence.
Classic upstream pin and frozen research artifacts are enforced; historical
post-final identity-drift classification is explicit. OpenCode adapters/factory
are implemented and tested separately, without enabling an OpenCode profile.
See implementation `docs/CORE_CONSOLIDATION.md` and the live plan at
`docs/CORE_CONSOLIDATION.md`. Full matrix, other game bindings,
remaining backends/controllers and real qualification are still open. No model
request, real reservation, Atari frame or production routing change.

## Core profile contracts and launcher correction — 19 October 2026

Implementation `f8d7d496` (including `6eece9b9`) on
`work/jaxatari-core-consolidation-20261019` adds a declarative profile catalog,
source/file identity checks and rejection of unsupported execution contracts.
Exact public capsule export parity remains checked. Launcher review found and
fixed loss of virtualenv semantics during reservation: keep the selected Python
path, separately pin its target and bytes. Two focused catalog/contract checks
and the updated isolated reservation check passed. No real reservation, model
request or game frames; production routing is unchanged. Steps 1/2 remain
implemented but not fully execution-qualified. Separate later-stage agent ports
are not yet integrated profiles. Evidence: implementation branch
`docs/CORE_CONSOLIDATION.md`; live plan `docs/CORE_CONSOLIDATION.md`.

## Shared A2/v4.1.2 core implementation started — 19 October 2026

Implementation `0590989a` on `work/jaxatari-core-consolidation-20261019`
provides shared recipes, Broker/history/evaluation, parameterized dynamics,
policy contracts, exact capsules, Codex backend and autonomous lifecycle for
first A2/Frostbite and v4.1.2/Frostbite profiles. Source record:
`.local/jaxatari-core-consolidation-20261019/docs/CORE_CONSOLIDATION.md`
(branch file `docs/CORE_CONSOLIDATION.md`). Approved four design decisions are
recorded there; the live session plan is `docs/CORE_CONSOLIDATION.md`.
25 targeted checks passed, including actual trivial Seatbelt workers and
synthetic transition/assembly tests. No model inference, Atari frames or real
reservation. Existing production routes remain unchanged. New reserve/execute
refuses without clean exact-source installation and explicit core routing.
Steps 1/2 are not yet fully accepted: final launcher/prepared-run integration
review and minimal real end-to-end qualification remain. This is not a port of
all matrix/game variants and not a productive successor selection.

## Complete JAXAtari porting inventory — 19 October 2026

[Porting matrix](research/jaxatari/coordination/scaffold-porting-matrix-20261019/MATRIX.md)
accounts for 93 component/contract rows, 154 non-history local branches,
506 locally available refs and 50 recorded run-source commits. It separates
classical v1–v5.2, A–A3.2/Foundation, OpenCode/Pi and recent paper procedures,
with per-row port targets and acceptance criteria. Current paper profiles are
one research strand, not the canonical scientific method. Full implementation
is pending; reference coverage is not a whole-history semantic equivalence proof.
No runtime change, run, reservation, migration or archive move; Resume remains
internal error handling and additional-learning continuations remain out of scope.

## Current paper scaffolds share one implementation — 19 October 2026

[Implementation and checks](research/jaxatari/coordination/paper-scaffold-consolidation-20261019/RESULT.md)
record source `393103ab`: autonomous Blind/Scalar/Trajectory and controlled S/R
Best-of-K share Foundation/Broker/evaluation/storage while retaining distinct
controllers and selection rules. [Profiles and recipes](docs/PAPER_SCAFFOLDS.md)
are inspectable via `python3 tools/run_scaffold.py paper --profiles`; check is
read-only by default. Foundation, information and search now route to this same
source. Standard and historical fixed-C4 search-information remain separate.
28 targeted tests passed; no model/game/reservation, historical rewrite or push.
No forkguard integrated. Scientific completion remains Broker/Supervisor-owned;
automatic archival remains a separate unresolved operational limitation.


## Main directory is the project entry point — 19 October 2026

The installation's main repository directory now checks out `main`, with current
coordination, overview documents and the common `tools/run_scaffold.py` starter.
[Session routing](AGENT_START.md) leads from current state to the separate exact
installed implementations and shared `.runs/` evidence. No scaffold was merged.
README's result preview remains explicitly dated; current studies live here.

[Change and targeted checks](research/jaxatari/coordination/project-entry-20261019/RESULT.md)
record the safe checkout handoff. The old `coordination-main-v42` worktree remains
detached at `dbe5f475` with its unrelated PROJECT_STATE edit and untracked analysis;
the maintenance branch remains at `a5a6f762`. All 210 preexisting root untracked
entries retain their contents, including 47 files identical to `main` whose
originals are also preserved locally. Three worktrees resolve the same storage;
all six supported family CLIs passed read-only `--help` at the recorded pins.
Registry, availability, catalog and relocation bytes are unchanged. No run,
reservation, evaluation, replay, data migration or process stop occurred.
This entry change is local and does not publish branches or authorize experiments.

## Run storage independently rechecked and corrected — 19 October 2026

[Independent audit and direct fixes](research/jaxatari/coordination/STORAGE_EVIDENCE.md)
correct the earlier blanket completion claim. All 403 owners, 75,536 original
manifest entries, 416 metadata hashes, 886 retained export locations and exact
229-record / 179-package / eight-study reconstruction passed. Large unchanged
raw files reuse previous complete hash evidence with current stat checks.
Registry/availability and original executed plan/index bytes remain unchanged;
all 341 original media/preference files retain their hashes.

Nine defects or stale dependencies were addressed: OCAtari source/support/result
export, gzip dashboard stat, two lost technical media aliases, relocated video
export inputs, historical JAXAtari export scope, native child admission proof,
durable inventory input, one stale main-worktree registration, and unsafe
supervisor compression eligibility. Updated exact source pins and dashboard
are active; [current operating contract](docs/RUN_STORAGE.md) lists them.
The dashboard shows 229 catalog records plus two explicit media evaluations,
which are excluded from scientific successful comparisons.

**Remaining feature limit:** automatic compression in all three supervisor
successors is disabled because known-process closure cannot prove absence of
unknown/reparented writers. Successful data remain plain with an explicit
deferred status; a generic externally attested ordinary-owner compression CLI
is still missing. Explicit native closure/archive/compression works with
hash-bound actual parent admission. Historic compression remains verified.
No experiment, reservation, evaluation, model request, game frame or replay
was started. Missing results/policies/source pins and scientific STOPs remain;
changes are locally committed, not pushed. Earlier reports keep dated scopes.

## Shared run storage migration completed — 19 October 2026

The user subsequently authorized and the migration now completes the earlier
inventory/plan below. [Completion and acceptance](research/jaxatari/coordination/STORAGE_EVIDENCE.md)
and [storage/start contract](docs/RUN_STORAGE.md) define the active local setup.
The shared installation's private `.runs/` owns 229 catalog records, 179 technical
packages and eight studies, including all 166 existing scientific physical
records / 163 authentic IDs and 36 native attempts. Four deleted tombstones,
ten never-created scientific paths and 47 unopened native slots remain absent.
All 403 owner manifests passed; 886 historical Gitexport locations remain intact.
388 closed, accepted large JSON/JSONL files were losslessly compressed with full
read-back checks, reducing stored file bytes by 5,860,236,404 (about 5.86 GB;
not a claim of exclusive APFS space). Existing gzip transports remain unchanged.

Supported starts now use `tools/run_scaffold.py` and three separate exact local
successor pins in the guide; installed clean sources, stable runtime, dashboard
and exporters use the shared catalog. Maintenance is released after acceptance.
Historical entry points are retired for production; native session resume is
explicitly unsupported. Neutral native contexts have parent ownership and an
implemented explicit, externally attested closure/archive path. Historical
absolute config/plan/source bindings remain unchanged; unknown pins and missing
results remain unknown/missing. Registry (202 rows, next seed 100002016),
availability and all preexisting consumption entries are unchanged. No new
reservation, model request, evaluation or game frame occurred. Earlier scientific
STOPs and run contracts remain in force; technical routing enables no experiment
by itself. Changes are locally committed, not pushed. The earlier inventory and
all historical verification snapshots retain their dated scopes.

## Complete local run inventory and storage migration plan — 19 October 2026

[Inventory](research/jaxatari/coordination/run-storage-inventory-20261019/INVENTORY.md),
[machine-readable records](research/jaxatari/coordination/run-storage-inventory-20261019/INVENTORY.json)
and [concrete migration plan](research/jaxatari/coordination/run-storage-inventory-20261019/MIGRATION_PLAN.md)
cover 166 existing scientific storage records / 163 authentic IDs, eight studies,
36 native generation attempts, 13 study diagnostics, 179 additional technical
packages and 886 export locations. All 202 registry rows and 328 discovered
config-shaped roots are reconciled. Ten never-created scientific plan paths,
47 unstarted generation slots and four previously deleted Seaquest tombstones
remain distinct. Thirty primary runs lack final results (33 physical records
including retained preparations/admission failure); unknown source pins remain
unknown. 4,994 existing file/embedded hash references passed; this is not a full
raw-byte manifest or a reproducibility/resume claim.

**Analysis and documentation only:** no run moved, deleted or compressed, no
runtime code changed, no new reservations, model requests or game frames.
The plan preserves original config/plan/hash bindings, maps family-specific
layouts, requires a coordinated old-start/reservation freeze and file/mode
verification before a later migration, and switches supported new starts only
after complete migration and acceptance. Neither migration nor implementation
is authorized by this inventory. Original foundries and historical exports
remain separate. Registry/availability and all pre-existing ledger records are
unchanged; the ledger adds only this documentation pointer. The 17:36 MESZ
no-writer observation is a historical snapshot and must be renewed before moves.

## Seaquest v4.1.4 100M records removed by user — 19 October 2026

The three 100M attempts (20260916-01/02/03) and their continuation have had their four complete local run trees, four named research exports, and three coordination directories removed at the user’s explicit request. This includes local policies/results, not only history databases. [Deletion manifest](research/jaxatari/coordination/seaquest-v414-deletion-20261019/DELETION.json) records every removed path, size and SHA-256. Historical entries below retain their original scope; references into these directories are no longer live evidence links. Git history is retained. Reservations and consumed panels remain unchanged; no resume is available from the removed local runs. Local run availability is recorded separately in `.local/jaxatari/run-availability.json`.


## Search-baseline pilot: one S/R K4 pair completed — 19 October 2026

Adaptive R selectedSlot2(SHAa825c67d…) and returned75/575 on matched F2; independent S selectedSlot4(SHA330016bb…) and returned175/275. All4finals natural/valid; means325R/225S, descriptive R−S differences−100/+300,mean+100. **One ordered pilot pair, not a robust effect/generalization claim.** [RESULT/all raw pins](research/jaxatari/paper/harness-causal-20261016/diagnostics/search-baseline-v1/RESULT.json), SHA26f96e2109a705c5d15d29e99afd936cff1449c77aca82d8721bf71446e86a02.

All8native attempts terminal:4/4valid R versus2/4valid S; Sslots1/2stopped cleanly at900s without policy, missingnot0, no retry/replacement. External V3selector unchanged; unequal delivered banks retained.204805development+22839final=227644actualFrames versus1.2Mcap,0uncertaindevelopment;34episodecalls. Both ownerSessions71449/79630Exit0, captures drained, two deadline owned-tree stops verified; stronger natural-exit tree proof not claimed. Source3df505d5/Scientific1903fb2b/Brief533bd470; actual Sstdin byte-identical across4contexts/toR1, Ronly own priorcode/Amean; no universal isolation proof.6/8turns reported113165input/191248output(131844reasoning); timeout/provider/retry/money totals unknown.

Direct user-authorized pilot-local storage solved admission without changing frame/time/scientific limits. Maxobserved DB26.4MB/history19.9MB/receipts167KB/1063telemetryslots versus3GiB/512MiB/1GiB/65536caps. Same7starts consumed, Registry202/Cursor2016/SHAa30a2be1… unchanged after administrative rebind. Original0model admissioncut below remains intact. **STOP:**no further starts, reservations, repairs, resumes, replacements or automatic expansion. Foreign coordination work preserved.

## Independent search versus feedback revision: historical admission cut — 18 October 2026

Seven private A2/V3/F2 starts100002009–100002015 are shared across the fixed R→S pair; Registry202/Cursor100002016/SHA959ab031…, all200old rows unchanged. Source5987841a/Scientific1903fb2b/Brief533bd470/Contract90a2198e and both genuine Search prepares are pinned in [HANDOVER](research/jaxatari/paper/harness-causal-20261016/diagnostics/search-baseline-v1/HANDOVER.json). The one R outer driver/child exited1 before any candidate slot because unchanged telemetry admission required22.024GiB free; later observed14.801GiB. **0native model starts,0consumed slots,0games/frames; S unstarted; all seven starts reserved-unused.** [Admission RESULT](research/jaxatari/paper/harness-causal-20261016/diagnostics/search-baseline-v1/execution01/RESULT.json), SHA`0a4796e14a6d049409171f6c337e51684e7895f5d8f0b1419a3bd97a7b7fa3d0`. Outer capture drained; no owned-tree stop receipt claimed. Suspended pending Root's disk-remedy/administrative-start decision; no quota change, cleanup, retry, resume or score observation. Planned ceiling remains8native starts/44episodes/1.2Mframes. Prior cohorts and old B2–4 remain unchanged/stopped.

## Blind/Scalar: six policy-quality pairs complete — 18 October 2026

All six policy-quality pairs complete: Scalar-minus-Blind paired F2 means
475,+12.5,+312.5,+225,0,+100; descriptive mean187.5, sampleSD(n−1)186.077941,
range0…475. Arm means235.416667Scalar/47.916667Blind. [RESULT: all raw values/pins/costs](research/jaxatari/paper/harness-causal-20261016/diagnostics/blind-scalar-v1/RESULT.json), SHA0f1db2252f9ab461232458e289de9609ef6f9bbca844a2869ea98a4553920d61.
12policies/24valid natural finals; no significance/equivalence/robust generalized
or mechanism claim, prior cohorts separate.781083learning+171042final=952125actual
Frames versus6Mcap,0uncertain. All delivered-policy held-finish/owned-tree stop/
Drain/accounting closed; native token/request/retry/money totals unknown, not0.
All12qualitylearners0history; per-arm actual-response evidence retained, no perfect
isolation claim. Ord12 async3submit+3result exposed only opaque job/SHA plus neutral
status/fold/time/attempts;F0/0natural,71510Frames.

13nativeStarts include the original0Frame quota failure and exactly one fresh user-
authorized replacement for Pair3Blind, same pins/budgets/unused panel, no old policy/
history and no score choice. Original failure/closure evidence remains unchanged in
methods/artifacts, no extra randomized unit. [Amendment](research/jaxatari/paper/harness-causal-20261016/diagnostics/blind-scalar-v1/amendment01/AMENDMENT.json).
Source441b6743/Scientific2bd35607…/Registry200/eb1861aa…/cursor100002009 unchanged.
STOP:all assigned attempts terminal; no further starts/retries/repairs/replacements/
reservations or automatic expansion. Old B2–4 remain stopped. Foreign work preserved.

## Information replication: all six pairs completed — 18 October 2026

All12fresh GPT-6.1-Sol/xhigh Learners delivered current policies;24/24F2 finals
ended naturally. Trajectory-minus-Scalar pair means:−100,+50,+712.5,−212.5,+562.5,+875;
mean314.5833, sampleSD(n−1)459.0354, range−212.5…875. Arm means750Trajectory/
435.4167Scalar. Descriptive six-pair result; prior pilot separate, no significance,
equivalence, robust generalized effect or mechanism claim.
[RESULT: all raw returns/pins/costs](research/jaxatari/paper/harness-causal-20261016/diagnostics/info-replication-v1/RESULT.json).
Learning865091 +final220485 =1085576actual frames versus6Mcap;0uncertain.
All held-finish/owned-tree stop/drain closures verified. Native token/request/retry/
money totals remain unknown, not zero. Trajectory historycalls159/162/136/148/163/149;
Scalar0. Actual response-match coverage retained per arm; no universal isolation proof.
Ordinal12 returned1950/200,73800learning+17686final=91486frames;
149own-history calls/18462saved transitions, then permitted untested post-B revision.
[Ordinal12 reconciliation](research/jaxatari/paper/harness-causal-20261016/diagnostics/info-replication-v1/execution01/ordinal12-trajectory/RECONCILIATION.json).
Source73f652fe/Scientific367cf014…/Registry187/Cursor100001949/SHA3b8b4ffb… unchanged.
60reserved start-state IDs, private A4/B4/F2 shared within pair/disjoint across pairs;
Explore0/1explicitly reused. Shared RNGinitialconditions are not identical trajectories.
STOP:12preassigned attempts terminal, no retry/repair/replacement/additional start;
old B2–4 remain stopped. Archiver started none; foreign coordination work preserved.

## Paper information ablation: one feasibility pair completed — 18 October 2026

Scalar returned675/250 (mean462.5), Trajectory50/275 (mean162.5) on shared
private F2 starts100001887/1888; all four finals ended naturally. Paired T−S
values−625/+25, mean−300. Two fresh native GPT-6.1-Sol/xhigh learners,
source73f652fe/Scientific39e3fc24…, once-randomized Scalar→Trajectory.
Learning frames69280/86108, finals18118/12012:185518total versus1Mcap.
Both held-finish/owned-tree stop/drain/accounting closed;0uncertainframes.
Native token/request/retry/money totals remain unknown, not zero.
Trajectory actually made173own-history calls on10episodes and analyzed
21528recorded transitions; final code changed after ValidationB without
another game rollout. Observed Scalar replies contain permitted scalars;
no universal rest-channel isolation or robust trajectory effect claimed.
[RESULT/raws](research/jaxatari/paper/harness-causal-20261016/diagnostics/info-ablation-v1/RESULT.json),
SHAc4234e95…; Registry175/Cursor100001889/SHAbeadcc08… unchanged.
STOP for this pair; no retries/replacements. Old B2–4 remain halted.

## Paper regime bridge: one ordered pair completed — 18 October 2026

Controlled C4 returned150/50 (mean100); autonomous returned475/725 (mean600)
on shared private starts100001877/1878. All four finals ended naturally.
Learning frames:30000 controlled versus99237 autonomous; final frames35944,
total165181 versus930000 planned ceiling. Five native learner processes started
(4+1); no retry, repair, replacement or additional pair. Controlled used three
fixed A2 panels; autonomous used seven interactive resets and six policy evaluations
(14 episode records), then explicit held-finish/verified owned-tree stop.
Both frozen policies/runtime bindings passed their existing final checks.

[RESULT](research/jaxatari/paper/harness-causal-20261016/diagnostics/regime-bridge-v1/execution01/RESULT.json), SHA67b39091a0ad013bf47a1d47cb7baf12771e7f4a0532311eb166bfb74b3df478,
retains exact sources, policies, episode raws, lifecycle and separate clocks;
[portable raw manifest](research/jaxatari/paper/harness-causal-20261016/diagnostics/regime-bridge-v1/execution01/MANIFEST.json) binds local paths to archived bytes.
Four controlled completed turns report97929input/126331output (including77194reasoning).
Autonomous held-finish stopped an open turn: token/request/retry/money totals remain
unknown, not zero. Actual frame/tool/context/inference allocations differ;
this single ordered pair is descriptive, not an isolated causal component effect.
Agent AutoReview rejection consumed0starts; Root accepted the unchanged autonomous
launch under direct exact human authorization. No further runs; old B2–4 halted.

## Historical prestart cut: exact human release received — 18 October 2026

Root approved the exact pair and authentic plan/receipt bindings, as retained in
research/jaxatari/paper/harness-causal-20261016/diagnostics/regime-bridge-v1/proposal01/EXECUTION_AUTHORIZATION.json;
READY.md in the same directory describes the prepared route. This coordination
approval is distinct from execution permission accepted by automatic review.
Automatic approval review rejected the same launch twice before CreateProcess:
first no trusted exact-run user authority was recognized; then the complete
quoted general Learner authorization was judged untrusted transcript content.
Both rejections cited potentially substantial GPT usage without hard token/money
caps. Zero Learners/model starts/game frames; no session or launch artifacts.
The two shared private Final starts100001877/100001878 remain reserved-unused.
The new exact human question call_2fbc476c7aab46e6a07307720499a1ee/Item0
explicitly covered controlled4×900s/7200s then autonomous100K/7200s plus shared
finals, planned≤930Kframes and no hard token/money cap. Direct answer:
“solche vergleiche sind ok”. Recorded additively in EXECUTION_AUTHORIZATION.json.
The same unchanged route is now submitted with this new specific authority;
no alternate route/limit change. At this note:0starts; prior two denials remain.
No runtime/model failure is inferred. The unchanged reserved contract follows.

Separate one-pair contract269a13435b5ddb88706584b8a6c5d574b27e8ada09e5c5f0fa1808ee0445e0f6:
controlledR4→autonomous, both from scratch, Sol6.1/xhigh and identical public facts.
Source8d115e34253698ea6dd9a9c08d397adf44f5da93; four controlled900s turns,
A2 only C1–C3, C4-only/nofallback, then unchanged autonomous held-finish supervisor.
Separate100K/7200s learning caps; shared F2=100001877/100001878, each200K/600s.
Registry173/cursor100001879, a8c61e74cf0baae93298789f49a5002163f24d85f27a2fee4448855e6d71d235;
all171prior rows unchanged. Planned≤930Kframes, no token/money hardcap.
Prestart package+authentic receipts+Root execution reference:
research/jaxatari/paper/harness-causal-20261016/diagnostics/regime-bridge-v1/PRESTART_MANIFEST.json.
At this prestart archive: zero learner/game calls. No retries/resumes/replacement,
no score gate before autonomous; concrete unresolved lifecycle/identity/info error
suspends further start. Temporary utility-bound caffeinate-i for each supervisor,
inner flags unchanged. Old B2–4 remain halted; earlier probes stay separate.

## Paper posthoc public-history replays completed — 18 October 2026 (Berlin)

Exactly two diagnostic calls reused seed100001875 with unchanged briefing-ablation01
pair3 policies: Full300/6982native frames, Short0/6328, both natural ends.
13310 actual frames versus400K upper bound; no models, new allocations, retries
or independent finals. Existing Broker.evaluate/history retained every public
observation/action/reward decision row. Four Full reward windows (+25/+125/+125/+25)
show FIRE/NOOP/FIRE/NOOP; only one directly follows NOOP→FIRE. NOOP also accompanies
horizontal displacement, and both policies initially request FIRE. This selected
case supports temporal description, not a bomb/action cause or briefing-effect claim.
Result: research/jaxatari/paper/harness-causal-20261016/diagnostics/briefing-replay01/RESULT.json,
SHA256 5061962182f08f5559e061037953d63aaced8d67f6e774277161445a13580b3d.
Four-native-frame decision resolution; matched Short indices have different states.
Registry171/cursor100001877 unchanged. Paper totals now25native generation starts
and33separate gameplay calls/174588frames (161278prior+13310replay). Old B2–4 and
regime bridge remain off; replay task complete, no further starts.

## Paper briefing ablation completed — 18 October 2026 (Berlin)

Briefing-ablation01 completed at 2026-10-17T22:16:58.826907+00:00 under the unchanged
contract d0e13f7424833d41a927c699e9c3e1a48058ee8d6b70bde4952e66605bd7f23e.
Six native start opportunities consumed: five naturally completed policies
admitted, first pair1-full retained as operator_abort without replacement.
All six terminal outcomes froze before one shared fresh final panel,
100001875/100001876. Ten of ten episodes valid, all natural ends: 60012 actual
native frames versus a 2000000 started-call upper bound. No learning games,
selection, repair, retry or replacement. Short returns: pair1 0/0, pair2 0/0,
pair3 0/0. Full returns: pair1 missing, pair2 0/0, pair3 300/75. Paired mean
full-minus-short differences: missing, 0, 187.5. No complete three-pair mean,
zero imputation, significance or robust briefing-effect claim. Documentation
and text length change together; one common two-start panel, not generalization.

RESUMED_RESULT.json SHA256 2179ec07a85e6ca361435bcc91d11cb03f4a6db13d967f9bd3a26033e8e83a8e, with raw scores,
policy/episode hashes, usage coverage and separate clocks:
research/jaxatari/paper/harness-causal-20261016/diagnostics/briefing-ablation01/RESUMED_RESULT.json.
Original RESULT.json/manifest/plans/inputs and the first abort remain unchanged;
RESUME_DECISION.json and RESUME_MANIFEST.json bind the additive continuation.
Temporary caffeinate -i was bound to each remaining controller utility lifetime,
no persistent settings. Root reported a read-only filtered pmset review with
14 sleep intervals/10973s, largely explaining the first attempt's10933.845643s
wall-minus-monotonic gap; no separate raw powerlog artifact was retained.
This is reported temporal evidence, not sleep-to-websocket causality; the first
abort at751.146s monotonic remains explicitly below the900s scheduled stop.

Registry171 entries/cursor100001877, SHA256
9d33384b97219bc4cad73bdda3ccd48bd6587de08f888a2aa54365082ada0c3f;
all170 prior rows and52 original reserved-unused starts unchanged. Current
Paper accounting:25 native starts =9 original-study +2 earlier non-game
diagnoses +2 one-pair revisions +6 feedback repetitions +6 briefing starts;
not25 provider requests. Separate gameplay probes:31 episodes/161278 actual
frames =101266 prior +60012 here, excluded from original SBR learning charges.
Native usage covers only five completed briefing turns:41170 input/157428
output, including116522 reasoning tokens; aborted usage/full provider retries
and money unknown. No pooling with earlier feedback probes. Old B2–4 remain
halted; regime bridge remains implementation only. No further starts planned.

## Historical Paper S/B/R first-abort snapshot — 17 October 2026

This historical cut is superseded by the resumed completion above.
Briefing-ablation01 was halted after a coordinator/operator abort, terminal cut17 October2026 21:24:18UTC.
pair1-full actually started and consumed1opportunity;5remaining starts were not
started and are held, no retry/replacement/continuation. The abort followed
observed websocket idle-timeout/reconnect and unresolved long wall lifetime;
controller751.146s monotonic<900scheduled stop versus11684.992s wall. This was
NOT a900s model timeout; the wall/monotone discrepancy cause remains unknown.
Native46493 exited−9; outer session58848 exited0. Actual stop receipt says
stopped/live_owned_tree_verified=true; kernel readback of46490/46493 null.
The raw initial label pre_start_failure is preserved but does not describe
the actually started attempt. Structured observe_started drain coverage is
absent on the interrupt path; no completed turn/source/usage captured.
0policies/game calls/frames/reservations; all3paired differences null, no
briefing-effect observation or zero-score imputation. Operator_abort is an
explicit execution deviation, not a change to the frozen contract.
Contract d0e13f7424833d41a927c699e9c3e1a48058ee8d6b70bde4952e66605bd7f23e,
manifest/plans/inputs and prior acceptance remain byte-unchanged. Result:
research/jaxatari/paper/harness-causal-20261016/diagnostics/briefing-ablation01/RESULT.json,
SHA2568cc256b15c1a23d2e1b8b50bbacee9787bf79fecfaf2e2505de3b793f440ce14;
7small completion/abort/start/raw files added, no report or manuscript effects.
Old B2–4 remain halted; regime-bridge has no real start in this cut.
Historical completed results follow separately.

Feedback-reproducibility01
completed17 October2026 13:48:09UTC under the previously frozen contract
5fefa973e3b97ddab4d1e0af36301a558e5240f8bcfdc2b3ef4801eeee690b8c.
6/6children admitted,14/14episodes valid,66266 actual native frames out of a
70000 started-call upper bound. One parent and6children shared fresh starts
100001873/100001874; parent0/0. Drawn pair orders B→R/B→R/R→B:
B0/0 in every pair; R0/0,100/0,0/0. Paired mean differences0,50,0;
full3pair descriptive mean16.6667, not pooled with the earlier25vs0 probe.
All6 terminal generation outputs froze before evaluation, no selection/repair/
retry/replacement. One parent, one common2start panel and3generation pairs do
not establish a robust performance or causal feedback effect; episodes remain
nested measurements. The parent was measured once per start, not3replications.
Completed native episode/process evidence supports all scores, including zeros.
Result: research/jaxatari/paper/harness-causal-20261016/diagnostics/feedback-reproducibility01/RESULT.json,
SHA256884431e2ec165969c062752164baa4b39aac085799a38a31fe1810aea51d3837.
Freeze, freshness, reservation/readback,6generation results and14native episode
JSON added alongside unchanged contract/order/Root acceptance/6plans.

Ordinary Learner processes and comparable bounded evaluations remain generally
user-authorized, independent of codex exec versus Responses, without repeated
small-scope approval requests. The explicit old B2–4 stop persists, all unstarted.
Original Block1 remains9native starts,0policies/A/V/F/gameplay frames, no return
contrast; all52 original gameplay starts reserved-unused, no replacements.
Source cb583b682239cee5f4c69c2fbc220aa628a99a1f and original Scientific plan
f6b6345e76d3d6cb89d0bf587faf3f15675ef6b924eb59ea21035ff5a384a96d unchanged.

Earlier feasibility90001 delivered one policy after485.980s; its standalone5K
episode on100001870 returned0.0. The earlier single fixed-order B/R probe used
2generations/6valid episodes/30000frames, parent0/0,B0/0,R25/25. These retain
their separate scopes and are not pooled with the3pair repetition. Native usage
is only observed CLI telemetry; full provider requests and monetary costs unknown.

Registry now170 entries/cursor100001875, SHA256
459b2f47b62cd62064a64fec4d74a9e8f73b0a97b06d2ceef6932457ee593510.
Generations are separated:9original-study starts,2earlier non-game diagnoses,
2feedback-feasibility starts,6reproducibility starts and1operator-aborted
briefing start=20native starts, not completed-turn/HTTPrequest totals. Separate gameplay probes total21episodes /
101266 reported frames, excluded from original SBR. Manuscript tables distinguish
the one-pair and3pair observations and their limits. No automatic scaling.
Entry: research/jaxatari/paper/harness-causal-20261016/STATUS.md.

## Paper harness causal study preparation — 16 October 2026

The new Paper coordination branch work/paper-harness-research-20261016 is
preserved at 86c06deb88b5cafe92303698e40efeffe006664d and fast-forwarded locally into main.
Its charter, decisions, revised study draft, dated positioning/runtime reviews
and STATUS entry prepare a causal study; they are not a frozen execution
contract. The proposed R−S comparison matches candidate slots and selection;
blind serial B and an empirical bridge to the autonomous harness remain required
for the corresponding stronger claims. The completed horizon archive audit
establishes early reward signal in twelve selected long learning traces, not
selector ranking validity for fresh candidates; all twenty historical Finals
exceed 5K. Concrete resource, runtime/evaluator and analysis decisions remain
open. The pure data core and generation/artifact adapter are implemented on
separate branch work/paper-feedback-core-20261016 at
ec7d60c39921dafb2509dfd768c0dc90881990e7, based on Runtime
898ed7484edd9293fc19c03b80a0ea1d693e78fb, with bounded partial Root acceptance.
This is no complete study controller, OS-isolation or evaluation/resource
integration acceptance. Implementation code is not integrated into main.

The bounded existing-evidence review covers four historical cohorts with their
JAX raw returns, costs, failures and claim limits. The native generation document
remains a proposal: bounded K opportunities, outer time and own capture/artifact
limits are described; hard total token, provider-request or money caps are not
established. The concrete resource decision remains open. No study execution
is authorized.

Four synthetic CLI starts and six loopback POSTs are archived separately from
zero real model calls, gameplay frames or panels; no reservations or Registry
changes. Export restrictions and an active codehost rejection were observed;
the positive file control failed, cause remains open, no full fail-closed claim. The original six-Learner development program remains closed; its
consumed starts grant no new launch authority. The consumption ledger records
paper_harness_preparation_20261016 with new_frames=0 and new_panels=0.
Entry: research/jaxatari/paper/harness-causal-20261016/STATUS.md.
Decisions: research/jaxatari/paper/harness-causal-20261016/DECISIONS.md.
Existing evidence: research/jaxatari/paper/harness-causal-20261016/EXISTING_EVIDENCE.md.
Generation proposal: research/jaxatari/paper/harness-causal-20261016/GENERATION_PROPOSAL.md.
Report: research/jaxatari/paper/harness-causal-20261016/REPORT_002.md.
Compact contract proposal: research/jaxatari/paper/harness-causal-20261016/EXPLORATORY_CONTRACT_DRAFT.md.
Evaluation route: research/jaxatari/paper/harness-causal-20261016/EVALUATION_ROUTE.md.

## Report021: original six-series program closed — 16 October 2026

This entry supersedes earlier live/pending continuation cuts below. The human
amended the development goal to final accounting, unchanged frozen analysis and
reproducible handoff of exactly the original six Learners. All five closeout
criteria are fulfilled: six terminal statuses (five successes, one technical
failure), all three original pairs retained, bounded process review, final
research finding and consistent handoff. No original slot remains live/unstarted.

544,434 learning plus311,605 separate Finalframes =856,039 native frames;20
nested natural episodes across five valid panels, two complete pairs. Actual
costs reconcile, four uncertainty/gap counters0. Provider requests/tokens/money
unknown. Original B2 journal failed on telemetry admission before Finals, not
a zero score or established journal-caused failure. Frozen reducer ran once,
exit0, no new game/provider calls: B1+412.5, B2null, B3-275. Full-three-pair primary,
SD/SE/min/max remain null;68.75 is only the selected two-complete-pair mean.

O01's original finite all-Learner/failure-analysis criterion is accepted. O02's
complete original journal-effect question remains unmet. The prior25 accepted
scopes are unchanged;26 finite acceptances do not fulfill every broad original
research goal. Assigned journal instruction, actual use, control spontaneous
notes and unknown timing/reuse remain separate. No compliance filter/relabeling.

Study33f87a14622ade465a31c5c049758bb912c61026; runtime898ed7484edd9293fc19c03b80a0ea1d693e78fb.
Final Research8f9ccfb0842cd772e1a936ce0ad4568884d0c683; process708d045641016feecb5f3d47b64a83823f39b4d0.
Registry155records/cursor100001818, SHA72e1f316872b9bc8b2ca8acc3a9a20dd3f298a1f4742a5ff9f910f71af0036e5.
All12 reserved distinct starts consumed by at least one original arm; no new
allocation/retry/resume/extension/replication. Historic implementation index and
reports retain their dated scopes, with separate editorial/reissue records.

Report: research/jaxatari/development/harness-20261014/reports/REPORT_021.md.
Handoff: research/jaxatari/development/harness-20261014/PROGRAM_HANDOFF.md and.json.
Final decision: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/final-closeout/FINAL_RESEARCH_CLOSEOUT_ACCEPTANCE.json.
The development program ends here under the human amendment. Further games,
experiments, harnessintegration and general robustness are proposals only for a
separate subsequent Paper task. Only the already approved private documentation
branch is published; this step does not publish local main/runtime/dashboard.

## Report020: fifth accepted; last original control running — 16 October 2026

Five original slots are terminal: four successes and one technical failure.
445,191 learning plus236,066 separate Finalframes reconcile;16 nested Finals.
B3 journal panelmean1056.25; B1 remains only complete pair until lastcontrol.
B2 journal lacks Finals, so full-three-pair primary/SD/SE unavailable. O01/O02
remain open under original criteria;25 other scoped acceptances preserved.

Last original B3 control runs as exec36276, Supervisor99055/native99082 from
20:00:57UTC, deadline22:00:57UTC/00:00:57Berlin on17October. No other original
slot remains unstarted; no extra cohort/retry/resume/extension is authorized.
Its live costs are excluded from terminal totals. Shared gate passed once;
known-owned fifth closure and nine retained completed Jobrecords are reviewed.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_020.md.

## Fifth original pilot accepted; last control next — 16 October 2026

B3 journal actually ended Supervisor exit0, native-9 via verified known-owned
held finish and drained capture. 98,900 learning and59,604 Final frames reconcile;
all four uncertainty/gap counters0, A/B each consumed once. Four natural eligible
Finalreturns675/800/425/2325 yield1056.25. Root verified67Manifestfiles and99
original references plus SQL. Nine retained completed Asyncjobrecords hold15
seed results, each independently matched to history. Completion/close drain active
work; nonempty archived results are permitted. Earlier strict reader assumption
and its incomplete copy are retained; no runtime or Learner retry.

Five terminal slots consumed445,191 learning and236,066 Final frames,681,257total.
Four successful panels, one original technical failure; only B1 complete pair.
B2 journal remains missing; no zero score, imputation or replacement. Full-three-
pair primary unavailable; original O01/O02 criteria remain binding.

One unchanged finite loading pass serves slot5 postgate/slot6 pregate. Only last
original B3 control has separate one-launch authority, unstarted at this cut.
Same source/caps/consent and preassigned shared B3 panel, no result feedback.
After this sixth slot no additional Learner is authorized by the six-run consent.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT05_ROOT_TERMINAL_ACCEPTANCE.json.

## Report019: failed fourth slot retained; original fifth running — 16 October 2026

Four original slots are terminal: three successes, one technical telemetry failure.
346,291 learning and176,462 Final frames are reconciled. Slot4 has no Final
starts/scores or successful freeze; missing is not zero. Known-owned cleanup and
Capturedrain verified, no pending native charges. The full-three-pair primary is
unavailable because B2 journal lacks its panel. O01/O02 remain open; original
criteria apply, no substitution of failure documentation for a missing effect.

Original fifth B3 journal runs as exec82581, Supervisor92879/native92989 since
19:38:23UTC, deadline21:38:23UTC/23:38:23Berlin. Sixth remains unstarted.
Same frozen source/caps/consent and fresh capsules; no retry/replacement/extension.
Live fifth-slot costs are excluded from terminal totals. Report019 records
quota diagnosis, exact failure costs, process scope and critical team assessment.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_019.md.

## Fourth original pilot failed; costs reconciled, B3 journal next — 16 October 2026

B2.journal_instruction actually terminated with Supervisor exit1 after its fixed
telemetry admission quota exhausted:65,534 of65,536 slots were already charged;
the next dispatch required5. Physical event log was90,040,019B, below1GiB.
No final evaluator or successful freeze started; its four Final scores remain
missing, not zero. Known observed owned-tree cleanup and drained capture are
verified; all49,222 learning frames reconcile across SQL and public history.
All four uncertainty/gap counters are0, no pending receipts/jobs or close errors.
Root verified all28 failure archive manifest files and43 original hash references.
Provider request/token usage unknown. No retry, replacement, resume or extension.

Four original terminal slots consumed346,291 learning and176,462 Final frames.
Only B1 is a complete pair. Because B2 journal lacks its Final panel, the frozen
all-three-pair primary/SD/SE remain unavailable even if the last two slots succeed.
This is missing evidence, not a null/negative journal effect. Original O01/O02
criteria remain binding. Historical finite O10/O18/O20 scopes are retained; no
end-to-end100K telemetry-throughput guarantee is inferred from them.

One unchanged loading pass serves slot4 postgate/slot5 pregate. Original B3 journal
has separate one-launch authority, not dispatched at this cut; B3 control follows
only after its predecessor is actually closed and reconciled. Both retain the
original source, caps, panel and consent. No findings enter their fresh capsules.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT04_ROOT_TERMINAL_ACCEPTANCE.json.

## Report018: three original learners accepted, fourth running — 16 October 2026

Three original slots are fully closed and accepted: 297,069 learning frames,
176,462 separate final frames, twelve nested natural episodes. Latest B2 control
primary is 1143.75; only B1 is a complete pair. Full-study primary and uncertainty
remain unavailable. 25/27 accepted in declared scope; O01/O02 remain open.
Original slot4 B2.journal_instruction actually runs as exec 74140, Supervisor
87142/native 87163, since 18:48:35 UTC; safety deadline 20:48:35 UTC (22:48:35
Berlin). Root follows the actual process handle. Its live costs are excluded
from terminal totals. Two later original slots remain unstarted. Same fixed
order, 100K/7200s limits and explicit consent; no retry/replacement/extension.
Report018 preserves actual costs, process limits and critical team assessment;
original audit 23 plus later O13/O20 account separately for the 25 accepted points.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_018.md.

## Three original pilot learners accepted; B2 journal next — 16 October 2026

B2.control actually ended with Supervisor exit 0 and verified known-owned held
stop. Its 99,756 learning frames reconcile across ledger/history; all uncertainty
counters are zero. Four natural local finals used 44,991 frames and returned
1575/1150/1125/725, complete-panel mean 1143.75. Ops independently checked SQL,
24962 history rows, receipts, no pending work and frozen policy/runtime bytes;
Root verified all 49 review-manifest files. Provider request/token usage unknown.

The three accepted learners consumed 297,069 learning and 176,462 final frames.
Only B1 is a complete pair; no full-study effect or uncertainty is available.
An unchanged single loading pass serves slot3 postgate and slot4 pregate.
Original B2.journal_instruction has separate one-launch authority and remains
unstarted at this cut. It receives no prior findings, policy or final feedback.
Three original slots remain, same fixed order and 100K/7200s caps; no retry,
replacement, resume or extension. O01/O02 stay open; Main/runtime remain local.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT03_ROOT_TERMINAL_ACCEPTANCE.json.

## Report017: first pair accepted, third original learner running — 16 October 2026

Two of six fixed slots are fully closed and accepted: 197,313 learning frames,
131,471 separate final frames, eight nested natural episodes. The one B1 paired
difference is 412.5 (journal 1087.5 minus control 675); full-study primary/uncertainty
remain unavailable until all three pairs. 25/27 accepted in scope; O01/O02 open.
Slot3 B2.control actually runs as exec 57211, Supervisor 82368/native 82396, since
18:28:49 UTC; safety deadline 20:28:49 UTC (22:28:49 Berlin). Root follows its
actual process handle. Current slot3 costs are excluded from terminal totals.
Three later original slots remain unstarted. Same fixed order/caps/consent;
no retry/replacement/resume/extension or prior-result feedback. Report017 retains
actual frame/time costs, process limits and constructive team assessment.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_017.md.

## First original pilot pair completed; B2.control next — 16 October 2026

B1.control actually ended with Supervisor exit 0, verified known-owned held stop,
drained capture and complete reconciled accounting: 98,144 learning frames,
53,628 final frames, all uncertainty/gap counters 0. Four natural final returns
625/150/1025/900 give the complete-panel primary 675.0. Together the original B1
pair used 197,313 learning and 131,471 final frames. Journal 1087.5 minus control 675
is 412.5 for this single pair; full-study primary and uncertainty stay unavailable
until all three original pairs. Provider requests/tokens remain unknown.

Ops independently reconciled SQL, full history, no pending jobs/receipts and
freeze/policy bytes; Root verified all 51 review-manifest files. One unchanged finite
loading pass serves slot2 postgate and slot3 pregate. The next original slot
B2.control has separate one-launch authority; its private directory remains
unstarted at this cut. Research may code only the closed bound control artifacts.
The remaining four original slots keep their 100K/7200s caps and fixed order;
no retry/replacement/resume/extension. O01/O02 remain open. Main/runtime stay local.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT02_ROOT_TERMINAL_ACCEPTANCE.json.

## Report016: first full pilot accepted, paired control running — 16 October 2026

Report016 records the first actual full Supervisor/learner/freeze/final path,
99,169 learning and 77,843 final frames, primary 1087.5 over four natural episodes.
Slot2 B1.control has actually started: exec 59156, Supervisor 76676/native 76700,
18:07:17 UTC, safety deadline 20:07:17 UTC (22:07:17 Berlin). Root follows the
actual process handle; its live cost cut is not a terminal total. A fresh private
context received only its own approved capsule. The remaining four original
slots are unstarted. O01/O02 remain open; 25/27 remain accepted in declared scope.
Original fixed caps/order and no retry/replacement/resume/extension continue.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_016.md.

## First journal pilot completed; original control slot next — 16 October 2026

B1.journal_instruction completed on the unchanged 898ed Supervisor. Root observed
actual exec session 77109 terminate with exit 0. The held finish caused the
verified owned-tree learner stop (-9); capture drained, pending jobs/receipts and
all four uncertainty/gap counters are zero. Independent SQL/history/hash readback
and Root review reconcile 99,169 learning frames, with A/B one fold consumed each.
Four natural local finals used 77,843 actual frames and returned 875/1175/1325/975;
complete-panel mean 1087.5. This is one learner with four nested final episodes,
not four independent learners or a journal-effect estimate. Provider requests and
tokens remain unknown because the stopped turn has no completed usage record.

One unchanged finite loading pass serves both slot1 postgate and slot2 pregate;
no second invocation is claimed. Root accepted a hash-sealed read-only copy of
48 small own capsule files; large originals remain hash-bound for process coding.
The next original B1.control remains subject to separate Root one-launch authority
and exclusive claim, under the same explicit six-run consent and100K/7200s caps.
No final score, prior policy or notes enter its fresh capsule. O01/O02 remain open
until all six original slots and all three pairs have been analyzed. No retries,
replacement, resume or budget extension; Main/runtime stay local.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT01_ROOT_TERMINAL_ACCEPTANCE.json.

## First independent journal pilot Learner running — 16 October 2026

The first original slot B1.journal_instruction has actually started on the pinned
898ed Supervisor: process 67516, native Learner 67540, Root exec session 77109.
Learning began 17:41:59 UTC; safety deadline 19:41:59 UTC (21:41:59 Berlin).
The explicit six-run productive consent, current finite loading/disk check and
exclusive Root claim were bound before launch. Model is 6.1/xhigh, learning cap
100,000 native frames. The next five slots remain unstarted. Root follows the
actual process handle; dated cost cuts do not claim terminal losslessness.
No final panel result exists at this cut. No successor may start until actual
Supervisor exit, owned closure/capture/accounting and loading postgate are
reconciled. O01/O02 remain open; the original all-six-slot analysis is required.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT01_ACTUAL_START.json.

## Explicit six-Learner pilot export approved — 16 October 2026

The human answered the concrete productive export question with "Diese sechs
Pilot-Learner freigeben". This approves exactly the six existing v3 slots and
the reviewed contents to the ChatGPT Codex responses endpoint: GPT-6.1-Sol/xhigh,
one Learner at a time, at most 100,000 learning frames and 7,200 seconds each,
plus separate local four-start finals at most 200,000 frames per episode.
No automatic retry, replacement, resume or budget extension is approved.

Bound review a30f2ee7 and original capsule/config/source identities are unchanged.
Root must still bind current per-slot source/loading/disk checks and exclusive
launch authority, then retain actual Supervisor exit, owned closure, accounting
and final outcomes. This consent record itself starts zero models/game frames.
O01/O02 remain open until the full six-slot evidence and analysis are available.
Record: research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/PILOT_EXPLICIT_EXPORT_CONSENT_20261016.json.

## Pilot metadata admission passed; productive export decision pending — 16 October 2026

Report015 confirms 25 of 27 goals in their declared scope; O01/O02 remain open.
The existing passive check-prepared completed once with actual exit 0 and all
six Registry/Main/config bindings matched. Operations independently checked the
six current entries and public files. Previous 149-row preservation is a primary
executed-mutator proof; an independent complete before buffer was not retained.
No new model, authentication, learner, learning frame or final was executed.
The concrete productive six-Learner export question is awaiting the user's answer.
Local Main reservation c231e1f remains valid; six slots and twelve private starts
are reserved-unused. After consent, existing per-slot source/loading/disk gates,
Root authority, actual Supervisor exit and terminal reconciliation apply.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_015.md.

## Six-run journal pilot reserved locally — 16 October 2026

The fixed v3 pilot now has six reserved, unused run IDs and twelve private final
starts, four shared within each assigned pair. Registry allocation completed once
with an actual exit 0: 155 records, next_seed 100001818, Registry SHA 88b8949e….
The previous 149 records remain intact. Source 33f87a1 / Runtime 898ed74 and all
six original configs are unchanged. A single passive current loading pass bound
18,251 paths, including 58 production sources; freeze SHA da3a36b6…. This is a
finite selected byte/alias closure, not continuous filesystem or whole-OS proof.

Only GPT-6.1-Sol/xhigh is selected. The fixed order is journal/control,
control/journal, journal/control; one Learner at a time, at most 100,000 learning
frames and 7,200 seconds each. Separate local finals allow four starts × 200,000
frames per run. The later 1M learning-frame ceiling remains per Learner and does
not extend this pilot. Failures, missing finals and non-adherence stay in their
original slots; no automatic retry, replacement or resume.

This reservation consumes zero frames and authorizes no model or Learner run.
O20-specific export consent remains limited to its completed diagnostic. The
concrete six-capsule export review is local on Research commit 0ed1242; explicit
approval for its productive dynamic contents and target is still required.
O01/O02 remain open. Record:
research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/CANONICAL_RESERVATION.json.
Main remains local; no runtime or Main remote publication.

## Actual selected-model context verified; 25 of 27 goals — 16 October 2026

Report014 accepts O20 only for selected GPT-6.1-Sol/xhigh on the pinned
Foundation Completion profile. One actual a03f/EA04 series under explicit
4809/b4ba content-and-destination consent made two6.1 requests and one5.6 request.
For6.1 all four full documents are byte-equal in the actual inferred follow-call;
60306 independently reconstructs source/CLI/catalog/General/tools/usage.
Historical collector false flags remain: its JSON-only reader missed plaintext.
5.6 proposed sed, the unchanged literal-cat guard refused before tool effect;
no follow-call, unqualified and not selected for pilot. Provider26871 input,
7808 cached input,354 output; two private authimports,0gameframes/reservations.
Two separate actual nativeCLI/canned-loopback/Toy completion cases on898ed pass;
20Toy units are not gameframes or full Supervisor/final qualification. Earlier
five Purechecks missed the real writer whitelist;8b plus one real Writer/AST
check corrected it. O20 four original plus three targeted mocks remain distinct.
Six actual v3 local capsules were prepared once on33f/898ed under RootSPECe7a7;
26 common fields, only RUN journal append,59 files Rootchecked. Still unadmitted,
0allocations/learners/frames; Registry149/next100001806 unchanged. O01/O02 remain
open: actual reservation/freeze/concrete export review/authority, six serial100K
learners and all-slot pair analysis. Later1M learningframe ceiling is per run.
Broad local-only restriction is lifted; narrow O20 export consent grants no
additional learner export/run authority. Readiness overstatement corrected.
Report:research/jaxatari/development/harness-20261014/reports/REPORT_014.md.
Older entries retain their historical scope; no main/runtime remote publication.


## Bounded model and independent learner work authorized —16 October2026

The user explicitly lifts the previous local-tests-only restriction and clarifies
that it was not intended as a project-wide model/learner ban. Resume the original
full plan: first the already reviewed O20 document diagnostic (two declared models,
<=3 requests/180s each,0gameframes), then the fixed six-learner journal pilot
(100K learningframes each,600K total; separate4x200K finals per run,<=4.8M total).
The later1M learningframe ceiling remains per learner. Existing isolation, source/
loading/context freeze, unused paired-panel allocation, canonical reservation and
Root authority gates remain required. The general launcher does not implement the
study model/intervention/shared panels; a thin explicit study start is needed.
At this authorization record:0newrequests/authimports/learners/frames/reservations;
24of27goals remain accepted, O01/O02/O20 still incomplete. Historical restriction,
failed approval and verification snapshots remain unchanged with original scopes.
Record:research/jaxatari/development/harness-20261014/diagnostics/EXECUTION_AUTHORIZATION_20261016.json.


## Learned return-skill comparison accepted; 24 of 27 goals — 16 October 2026

Report013 accepts the original finite O13 reuse criterion. Four fixed scripted
cases on reused development starts100001796/797 complete on Collector47d and
adapter/controller051b, after canonical preexecution reservation4635 and actual
Root claim/authority. Original/bypass returns20060/26060 and26010/11450 give mixed
pair deltas-6000/+14560; predeclared mean4280, not general superiority.33 public
own-trajectory windows;64425 charged=observed=completed frames,0uncertain. One
natural endpoint includes an actual1-frame final repeat; three reach16384frames.
Actual controller exit0/four Rootcommits/known empty groups/postgates confirmed.
Primary e7f, independent full raw d95 and original-criteria298 reviews agree;
dated5ce erratum separates measured indices from predeclared definitions.
Registry149/next100001806 unchanged; no new seeds/guards/model/auth/learner/final.
Historical reservation/terminal cuts kept; metadata annotation closes review.
Open O01/O02/O20 require real model evidence and remain user-deferred under
local-tests-only. The full goal remains active; no additional O13 run is needed.
Report:research/jaxatari/development/harness-20261014/reports/REPORT_013.md.
Older entries retain their original source/status/qualification scope.


## O13 learned-skill local comparison reserved — 16 October2026

One fixed four-case original/return_position-body-ablation comparison on reused
development starts100001796/797 is reserved, <=65536nativeframes/4096decisions
per case<=16384frames,120s case/600s series. Collector47d, adapter/controller051b;
18,044current file/loading paths checked. Root finite bridge binds unchanged
v412 worker/isolation and historical120s trusted-group qualification, corrected
Collector fault checks, separate adapter/controller5+5metadata groups and peers.
Analyzer57c/149be has3synthetic groups; predeclared fixed4slots/2pairs, no fallback
mean for incomplete pairs. Registry149/next100001806 unchanged; no newseeds/guards.
This commit records0gameframes and no runtime/model/auth/learner/final execution.
Separate actual canonical claim and Rootauthority are required before the single
series. prep02 builder limitation retained; prep03+Root metadata readback adopted.
Program23/27 accepted;O01/O02/O13/O20 remain open. Localtests-only applies.
Evidence:research/jaxatari/development/harness-20261014/diagnostics/o13-return-native.
Older entries retain their original cuts and limitations.


## Original27 criteria audited; O13 local components prepared —16 October2026

Report012 confirms23 scoped completions/four open:O01/O02/O13/O20. Independent
6819 binds145inputs/229manifestmembers to originalcriteria; no functional reopen.
CurrentO18/O27stale remaining metadata corrected separately; historical cuts kept.
O13adopts historical learner return_position reuse versus exact current-x body
ablation on40786/v412, unchanged family Runtime/Worker. Old Publicoracle2c997:
17fixed windows/13successes/3losses/1expiry,not newutility. Initial1834/67411pure
checks retained; peer7539 found3collector gaps. Corrected47d/bf4153targetedgroups/
4cannedcalls and312peer close after-write successor/technical-status/stream-close
primary gaps. Root accepts local components only. Four fixed reused-development
796/797cases<=65536frames prospective,unreserved/unstarted; actual loading/outer/
Rootauthority next.0newgameframes/models/auth/SDK/learners/finals. Localtests-only
continues; no actual productive followup or independent study. Goal remains active.
Report:research/jaxatari/development/harness-20261014/reports/REPORT_012.md.
Older entries preserve their original pins,status cuts and limitations.


## Local comparison and adapter milestones accepted;23 of27 goals — 16 October 2026

Report011 accepts O08fixed policy-vs-replay on diagnosed A/B799/800:450/350
versus predeclared0/50,8192 charged=observed=completed,0uncertain. Canonical
preexecution427, client276f/collector5eef/Root e030; independent8f0 SQL agrees.
No fresh/final/independent claim. Guards801/802 untouched;148Registryrecords/
next100001806 unchanged. Historical terminaled06/receipts preserved; separate
metadata-onlyCAS0c4e corrects three stale allocation fields with originals kept.
O03NoResume study7c9/edb8/9fc2:actual6.1/xhigh,22equal fields,onlyRUNjournal
intervention,6slots/3pairs/100Klearning.7puremetadata checks;panel/actualloading/
provider executiongates stillfuture. O17optional. O24Pong4ce8/9771/080c source/
synthetic binding/sensor/strictcontract accepted,0newPongnative. O15explicit
FoundationPi integration+publicBroker parity/errorreceipt+targetedactualSDKabort,
known-live-rootstop and5original artifact-freezeASTstatements accepted. Four
SDK/Fauxsessions,6callbacks;Toy36charged/28observed-completed/0uncertain/24public,
0gameframes fromPi. Three failed-retained preparations plus fourthabort-only
pass remain distinct;nojointfullsuite/fullSupervisor/final claim.
Open4:O01/O02/O13/O20. Localtests-only remains:user-deferred realmodels/auth/
independentlearners;no newfinals. O13concrete learnedabilityreuse design next.
Report:research/jaxatari/development/harness-20261014/reports/REPORT_011.md
Older entries retain original report cuts, pins and limitations.

## King Kong original-policy followup reserved — 16 October 2026

Exactly one fixed A/B followup is reserved, <=8192 native frames: original Rep1
policy on already diagnosed development starts100001799/100001800, paired with
the frozen chronological prior replay cases. No fresh-start/final/independent-
learner claim. Client276f/collector5eef/Root e030; binding37ab3f9, bridge57d7377.
Separate error-preservation8+1 and initial-CAS unknown1-case evidence is peer
reviewed; source/loading inputs rechecked. Shared Registry has148 records,
next_seed100001806 unchanged, no new seeds/guards. Original801/802 remain inert
reserved-unused metadata. This commit records0 frames and no execution; separate
Rootauthority/claim is required before the single <=120s/case,600s series.
No model/auth/new learner/finals/retry/resume/replacement/extension. Local tests
only; the27-point program stays19 verified/8 open. Evidence:
research/jaxatari/development/harness-20261014/diagnostics/kingkong-followup-native.
Older entries preserve their original scope and status at the report cut.

## Controlled recovery accepted;19 of27 development goals — 16 October 2026

O17 now satisfies its declared finite controlled in-place resume contract.
Existing c086 actual localCLI/Toy recovery and725 actualSeaquest128-frame
checkpoint evidence combine with792c2f5 mutable capsule identity admission.
Seal includes policy/notes/mailbox/PATH entries after known-stop and verifies
before OwnerCAS/Broker and after restore before launch; no repair/legacy
migration/newdeadline/fold or automatic final. Source703d4d2 evidence retains
9 first-pass cases+1 targeted fixture-corrected case; independent9285696 verifies
16 artifacts/43 source comparisons. No new CLI/native run on792 is inferred.
Report010 adds0 gameframes/reservations/SDK/model/auth/learner/finals.
Eight goals remain:O01/O02/O03/O08/O13/O15/O20/O24. O08 original-policy8192
followup remains unreserved/unstarted while its primary-reporting errors are
fixed. Pong source/synthetic diagnostic contract and explicit FoundationPi
backend integration are separate next work. User mode stays local tests only.
Report:research/jaxatari/development/harness-20261014/reports/REPORT_010.md.
Earlier report and reservation entries retain their original scope.

## Seaquest finite checkpoint verified — 16 October 2026

One reserved scripted native Seaquest pair completed exactly128 charged,
observed and completed frames,0 uncertainty:64 frames/16 decisions/17 historyrows
per arm. Committed-prefix hardkill/resume restores all33 private state leaves,
public history/session/budget/deadline and original request without duplicate
effect. Five known process roots reaped; both short sessions remain live.
Source7252985/wrappere6af6f9, canonical preexecution reservation24c6bf8,
terminal registryb149eaa0; nextseed100001806, guards804/805 reserved-unused.
Independentc4e37a4 rechecks raw states, histories, SQLite and source receipts.
Report009 retains18/27 verified;9 open. O17 now has its actual game component;
the concrete remaining gap is mutable learner capsule identity at pause/resume.
O08 two-case original-policy followup and Pong disabled export are prepared,
unreserved/unexecuted.0 model/auth/CLI/learner/finals/retry; local tests only.
Evidence/report: research/jaxatari/development/harness-20261014/
{diagnostics/seaquest-checkpoint-native,reports/REPORT_009.md,status.json}.
Older entries below retain their original report/reservation scope.

## Seaquest finite checkpoint diagnosis reserved — 16 October 2026

Exactly one <=128-native-frame scripted pair is reserved on clean7252985:
reference16 decisions versus committed-prefix8+8 hardkill/resume, same fresh
exploration100001803 intentionally reused. Protected100001804/100001805 remain
reserved-unused. Existing shared registry EX/CAS advanced147 records/next100001806;
selected retained-source freshness and current canonical ledger were checked.
Freeze b8771eb binds18127 paths with the declared finite loading/alias scope.
This reservation consumed0 gameframes. Source-bound before-arm loading gates,
separate Root claim and final sealed inputs remain required before execution.
No models/auth/CLI/policyworker/finals/retry/fallback/replacement/extension.
Evidence: research/jaxatari/development/harness-20261014/diagnostics/seaquest-checkpoint-native.
The27-point program remains active at18 verified; O17 is not yet complete.

## King Kong finite local variation measured — 16 October 2026

One reserved six-phase native diagnostic completed on5eef312/8758595 after
committed canonical reservation5d193c7 and separate Root authority. Exactly
24576 frames charged/observed/completed,0 uncertainty,6144 settled steps; known
process group empty and post-source/loading checks passed. All six phases
reached1024 decisions/4096 frames: R policy/reset/replay returns475/475/475,
A replay/repeat0/0, B replay50. R triple and A repeat public traces are exact.
Fixed-action public variation reaches the predeclared bomb-nearness criterion
at observations336(A) and352(B), each with a common following observation.
This is no adaptive-policy A/B comparison, independent learner or final result.
Guards100001801/100001802 remain reserved-unused.0 models/auth; no retry.
Evidence: research/jaxatari/development/harness-20261014/diagnostics/kingkong-native.
Independent raw recomputation confirms all six phases and relevant bomb variation.
Report008 records18/27 verified points;9 remain open. O27 adopts the
question-driven KingKong core/Pong extension matrix; the pilot itself is unrun. Seaquest128-frame
checkpoint source/Toy preparation is qualified; its native test is unreserved.
Report: research/jaxatari/development/harness-20261014/reports/REPORT_008.md.

## King Kong finite local diagnostic reserved — 16 October 2026

Exactly one public-API six-phase diagnostic is reserved on client5eef312 and
Root8758595: R/A/B100001798..100001800, protected guards100001801/100001802
reserved-unused. Existing shared registry was exclusively locked and atomically
advanced to100001803 after current main/retained-source freshness checks.
Full Freeze03Draft12d4f5b and two actual normal Seatbeltworkers on7446cfd qualify
the declared static/loading/isolation scope; no dynamically complete host claim.
Ceiling24576 native frames,120s/case,600s series; no models/auth/learner/finals,
replacement, retry or extension. This entry records reservation only:0 new
gameframes. Separate Root authority and committed canonical ledger are required
before execution. O08 adaptive-policy comparison on A/B is not this six-phase
replay diagnosis. Evidence: research/jaxatari/development/harness-20261014/
diagnostics/kingkong-native and current raw-alias-freeze/freshness analyses.

## Harness development local milestone007 — 15 October 2026

The27-point program remains active;16 requirements are verified in explicit
scope. O14 now satisfies finite local before/after mechanics and relevant
regressions: Seaquest5dd6fa8 retains one quantized-motion uncertainty interval,
a6d3e91 qualifies three workers and50cba2a adds two activated-expiry workers.
Root and independent aa1b4d3 verify exact public prefixes/geometry and15 files.
No native new-policy trajectory, collision/fire-hit, survival or score benefit
is measured; independent final superiority is a separate research question.
Controlled learning c0866fc passes two actual local CLI/Loopback/Toy boundaries:
8 requests/4 launches, same session/deadline/folds, committed12 or uncertain12
Toyunits without duplicate effect; known observed roots exited. Actual game
checkpoint/unknown lineage remain O17. Two reporting guards on89d7ed5 are separate.
Attempt01 remains failed-partial with unknown cause. KingKong's first alias-
capable bytefreeze passed its static scope but peer review found an unbound
intermediate-link form; raw-component fix5eef312/Root8758595 is separate work.
Native24576-frame diagnosis remains unreserved/unexecuted at this report cut.
User mode remains local tests only, <=1M learning frames per learner-run.
This report adds0 gameframes/models/auth/reservations; prior costs unchanged.
Report/evidence: research/jaxatari/development/harness-20261014/
{reports/REPORT_007.md,diagnostics/seaquest-quantized-motion,
diagnostics/controlled-learning-native02,status.json}. Older snapshots retain scope.

## Harness development local milestone006 — 15 October 2026

The27-point program remains active;15 requirements stay verified in explicit
scope. Pi-v2 runtimec322de3 has accepted bounded source-bound event admission,
actual request identity and unknown callback handling; nine SDK/Faux calls and
thirteen SDK checks retain source57331b1, later0SDK cleanup guards remain separate.
Root/peer reviews reproduce five logs; private sessions/requests remain excluded.
Controlled instrumented learning has8 local checks on0d8db108 plus3 streaming
checks onf0e5bec; all26 actual config composition fields survive export.
Its actual5a6f31b CLI-loopback attempt failed at final controlled stop after
four requests/two generations. Foreign-owner triggering row is unknown;
cleanup diagnostics require correction, so native composition is not accepted.
KingKong88e4257 has an actual120s owned-host/Seatbeltworker watchdog;7904650
adds separately checked safe own-Popen startup cleanup. First actual byte freeze
failed on a Python stdlib directory alias before MachO scanning; explicit alias
closure is new work. Native24576-frame draft remains unreserved/unexecuted.
Seaquest now has a concrete0Frame quantized-motion mechanism question; no new
native improvement is claimed. The no-resume journal pilot does not require
optional controlled resume. User mode remains local tests only, <=1M learning
frames per learner-run. This report adds0 gameframes/models/auth/reservations.
Report/evidence: research/jaxatari/development/harness-20261014/
{reports/REPORT_006.md,diagnostics/pi-events-v2,diagnostics/controlled-learning,
diagnostics/kingkong-root,status.json}. Older entries retain original scope.

## Harness development local milestone005 — 15 October 2026

The27-point program remains active;15 requirements are verified in explicit
scope. O09 now accepts harness-no-trajectory-cache.1: reproduction, effective
start variation and independent learners are distinct; every new accepted
episode follows ordinary reserve/settlement, with conservative charged uncertainty.
No cache is selected or required by the plan. O19 accepts historical a0af1c5
local CLI0.160/catalog/context captures; O20 actual model-selected provider
continuation remains deferred. Both corrections have independent criteria reviews.
Foundation telemetry9e4afc0 is locally accepted:22 composition fields preserved,
independent persistent quotas and capture fail-stop; no whole-private-disk or
exclusive-host-space promise. Empty own-run capability capsule aafd398 is
technically qualified; learned reuse/planning benefit and full lifecycle remain O13.
KingKong6883c1c uses actual public Export/Mailbox/Broker with ToyRuntime and
seven isolated workers;19 evidence files/138 Foundation comparisons verified.
Native24576-frame draft remains unreserved/unexecuted pending its own Root closure.
Controlled instrumented learning resume and Pi-v2 integration are in progress.
User mode remains local tests only, <=1M learning frames per learner-run.
This report adds0 native game frames/models/auth imports/real reservations.
Report/evidence: research/jaxatari/development/harness-20261014/
{reports/REPORT_005.md,diagnostics/local-acceptance-review,status.json}.
Older dated entries retain their original scope and counts.

## Harness development local milestone004 — 15 October 2026

The27-point program remains active;13 requirements are now verified in their
explicit scope. O18's four declared local synthetic reconstruction criteria are
accepted on bb9074e/evidence5540c491:13 exact sanitized streams,11 focused tests,
5 recovery gates and independent failure/source review. Productive Foundation
quota/source/freeze adoption and live Pi-v2 integration remain separate work.
Controlled production learning resume db09e70 uses the actual shared coordinator
with native CLI0.160/ToyRuntime: one CAS winner, unchanged UUID/home/history/
deadline/folds, committed replay or12 charged/observed/uncertain gap units.
Deadline-after-restore a690521 and exited-root exceptional cleanup920dda5 have
separate zero-native guard tests; they do not change the native probe's source.
This explicit learning-only revision forbids automatic finals. Full O17, real
JAX game checkpoint and unknown/natural process closure remain unqualified.
User mode remains local tests only, <=1M learning frames per learner-run.
This report adds0 native game frames/models/learner auth imports/reservations.
Telemetry adoption, an empty learner-authored capability capsule and a narrow
KingKong runner are in preparation. New game-frame budgets are unreserved drafts.
Report/evidence: research/jaxatari/development/harness-20261014/
{reports/REPORT_004.md,diagnostics/telemetry/ROOT_REVIEW.json,
diagnostics/production-resume/ROOT_REVIEW.json,status.json}.
Older dated entries below retain their original scope and counts.

## A3.2 foundation local composition accepted — 15 October 2026

Future explicit local contracts may select foundation1d7cc0a: mandatory bounded
storage4827d46 plus raw-return scoring0e7c8b3, without a broad family/policy merge.
Root verified18 unchanged component byte comparisons and22 capture source hashes;
actual arithmetic SQLite recovery retains primary300 after complete gameplay,
while a reply-quota gap retains16 charged/observed/uncertain and no primary.
The portable exporter preserves all18 config/freeze composition fields. This is
local composition and metadata qualification:0 new game frames, models, auth
inspections, real reservations or learners. Existing CLI/capacity/dashboard proofs
keep their original pins; full learner/freeze lifecycle, O17/O18 integration,
actual provider context and exact paired study freeze remain open. No new goal
is counted complete:12/27 remains the Report003 scope.
Evidence: research/jaxatari/development/harness-20261014/diagnostics/foundation/ROOT_REVIEW.json.

## Harness development local milestone003 — 15 October 2026

The27-point program remains active;12 requirements are verified in explicit
scope (new: O06/O10/O12/O26 since Report002). User mode remains local tests only:
no real provider/model learner; ceiling1M learning frames per learner-run.
The prepared100K pilot/finals and all historical contracts are unchanged.
A3.2 scoring0e7c8b3 uses unmodified return until natural termination or a common
horizon; incomplete panels have no primary mean. Exportera6aee9f and isolated
Dashboard6fd95ce preserve this through actual metadata payload checks, including
valid complete gameplay plus a failed reporting lifecycle. A3.2 storage4827d46
adopts explicit <=1M quotas and the actual historical-corpus100K/1M SQLite proof;
this is not arbitrary-payload or full-learner throughput qualification.
Joint CLI/Broker crash recovery35d043b preserves committed replay/folds and
settle-gap uncertainty. Known natural-exit child cleanup and the forced-finish
saved-orphan correction5bd5c55 are narrowly qualified (evidence1c14c36); complete
process lineage and production resume remain O17 work. Common telemetry and a coherent combined
A3.2 study foundation are in progress on separate branches.
Local Seaquest repair40786df used104,870 native diagnostic frames under prior
Main reservation03d51eb: all four predeclared cases naturally completed with
verified process closure. Vertical-motion-dependent action changed, but first
encounter windows show no advantage and paired return directions conflict;
O14 benefit remains unproven. Seaquest has finite positive between-seed public
variation; Kangaroo's earlier finite no-variation result and two unused protected
seeds remain. Literature now retains79 historical rows and41 checked primary
entries across9 sources; no direct policy ranking follows.
Report/status/evidence: research/jaxatari/development/harness-20261014/
{reports/REPORT_003.md,status.json,diagnostics/seaquest-repair/RESULT.md}.
Older dated sections below retain their original verification/report scope.

## Harness development local milestone002 —14October2026

The full27-point program remains active; eight requirements are verified in
explicit scope. Local-only tests are the user-selected mode: no real provider
requests or independent learner inference. The ceiling is1M learning frames per
learner-run; the100K journal pilot and separately declared finals remain unrun.
Pi SDK1.0.2@16fa0bd now has actual local SDK/OS/broker/freeze conformance and
pre-reservation/start/child source-closure gates. Native CLI hardkill/resume at
an already completed document-tool boundary is evidenced atc75ee1f; joint
session/broker/budget/fold/history recovery remains under development.
Local replay/cache/own-capability tools are prepared, not empirical benefit proof.
Kangaroo diagnosis on clean A3.2@ee7fe74 used16,764 native diagnostic frames,
zero learners/inferences: all12 cases reproducible, no between-seed public
trace variation under either declared action sequence. Three fresh exploration
seeds consumed; two genuinely reserved protected seeds remain unused with0claims.
Sources, public inputs, evaluator and runtime were frozen before Main reservation
1b29fc7; public/Broker accounting and after-run identity agree. Finite trace
equality is not global determinism or cache eligibility. Literature now retains
79 existing rows plus29 checked primary entries across7 sources; Atari100K in
the published EfficientZero protocol is400K native frames, unlike our100K pilot.
Evidence/status/critical team review: research/jaxatari/development/harness-20261014/
{reports/REPORT_002.md,status.json,diagnostics/kangaroo-seed/RESULT.md,LITERATURE.md}.
Separate implementation branches and unrelated local work remain preserved.

## Harness development implementation milestone001 —14October2026

The full27-point program is active with three developer/research agents and one
coordinator. Separate A2/A3.2 working branches repair pre-reservation runtime
identity and public-history freeze metadata; A3.2-pilot.1@2cae76e declares smaller
learning budgets and separate final horizons. Operations@d9b33fe supplies additive
result semantics, measured history limits, durable broker effects/fold claims,
process pause and transport telemetry. Root exporter and dashboard consumer
5addebf keep horizon, operational prefix and reporting outcomes separate.
All nine retained learners/180 finals are analyzed; no best repetition selected.
A100K/learner journal-instruction pilot is prepared, with three learners per arm,
<=600K total learning frames and separately declared four200K-frame finals/run.
The user clarified the final ceiling as1M learning frames per learner-run.
The first100K pilot stays unchanged; later stages need separately frozen contracts.
The user currently selects local tests only: no real provider diagnosis or new
independent learner inference. Those full-plan requirements remain open.
Actual provider follow-up, reserved seed diagnosis, independent comparison,
full destroyed-CLI recovery, Pi adapter, abilities and targeted game repairs
remain open. Higher configured history quota is not20M capacity proof.
Report001 is a0-new-frame/0-inference/0-reservation cut, with critical reviews and
all27 statuses: research/jaxatari/development/harness-20261014/{status.json,
reports/REPORT_001.md}. Original contracts/results and unrelated work are preserved;
coordinator evidence is never independent-discovery input.

## Harness and scaffold development plan — 14 October 2026

The development plan covers all27 audited points in seven packages: start/context,
results/operations, variation/game selection, controlled comparisons, abilities/
policy repair, Pi integration and literature. Each point states its intended goal,
concrete work scope, completion evidence and implementation/dependency freedom.
The four satisfied requirements are retained; completed finals need no replacement
runs. First work closes CLI/start and result-contract gaps, analyzes existing
history/repetitions and prepares one controlled comparison. Model/provider/catalog,
reasoning, dynamics, information and resource conditions remain explicit; changes
to frozen contracts require separately declared future experiments. Coordinator
infrastructure and research reviewers checked the plan; all27 IDs are indexed.
Evidence: research/jaxatari/analyses/harness-open-points-20261014/
{DEVELOPMENT_PLAN.md,development-plan-index.json}. Planning only: no implementation,
policy, runtime or experiment changes, inference, game frames, reservations or
panel consumption. The plan and historical coordinator findings are not discovery
input; earlier audit statuses and verification retain their original scope.

## Harness and scaffold backlog reconciled — 14 October 2026

Coordinator audit reconciles the 27 open points from the 13 October chat inventory:
four satisfied within their reporting/contract/result scope, twelve partial,
eleven open. The three 20M additions and six A3.2 Donkey Kong/King Kong repetitions
have completed finals; local status, 20 natural outcomes, means and frozen policy
hashes agree with the retained catalog for all nine. No replacement run is needed.
A2's default CLI path is still missing; A3.2 pins CLI0.160.0 while its configured
host path now reports0.162.0-alpha.17.2. Baseline history-freeze metadata and generic
guard/completed aggregation remain unchanged. First priorities are versioned start
and result-contract repairs, then telemetry/history analysis and a controlled
comparison with matched dynamics, budgets and horizons. Pi remains a proposed
adapter, not an evaluated alternative. Evidence and all 27 decisions:
research/jaxatari/analyses/harness-open-points-20261014/{RESULT.md,audit.json}.
No implementation, policy or experiment changes; zero inference, game frames,
reservations or panel consumption. Existing dated verification and failures retain
their scope. Absence findings apply to the inspected sources/artifacts, not every
external repository; productive post-capsule request context remains unverified.

## Alternative Classic dashboard design — 14 October 2026

Standalone dashboard `feat/classic-design-alternative@501169d` restores the
pre-redesign focus layout from `ff8ebdc` under `/classic/`; the current research
workspace remains at `/`. Header links retain compatible selected run/game
routes. Both use one current Python server, API, dataset and media store.
Classic preserves current panel eligibility, full provider identities,
comparison boundaries and corrected evaluation provenance. Restored layout
assets and source hashes are recorded in `classic/RESTORATION.json`.
38 synthetic Python tests, existing JS suites and Classic integration checks
passed. Browser verified game coverage, Seaquest final distribution/replay
source and focus-preserving switch in both directions without overflow.
No new service, dependencies, replay jobs, learner launches, game frames,
panel reservations or historical run changes. Dashboard PID11312 on8765.

## Historical Kangaroo 30,600 video — 14 October 2026

Unchanged OCAtari router-v1 from source/seaquest-framework (not early JAXAtari)
replayed consumed seed1000: natural30,600,5690 decisions/22760 native frames.
Full normal-speed60fps video379.333s,640x840; full decode/final score checked.
No fresh panel, policy adaptation or learning; present dependencies recorded.
Output: outputs/kangaroo-30600-20261014/kangaroo-30600.mp4.
Evidence: research/evaluations/kangaroo-30600-video-20261014/.

## Combined full ALE/historical JAX video — 14 October 2026

ALE left/JAX right in one960×674,30fps video; right turns black after78.87s,
ALE continues to377.4s. Existing complete episode videos only; zero new native
frames, seeds, policies or tests. Metadata/full decode/black panel verified.
Output: outputs/montezuma-simple-full-videos-20261014/ale-vs-jax-full-episodes.mp4.
Evidence: eval/montezuma-jax-transfer-20260924@edf168e,
research/evaluations/montezuma-simple-full-videos-20261014/combined-video.json.

## Simple complete ALE/historical JAX videos — 14 October 2026

Two plain normal-speed original-policy episode videos: historical JAX d3b7649
ends naturally at4729native frames/3900points (~79s); ALE continues naturally
through22642/38400 (~377s), about299s beyond JAX end. Own retained policy inputs,
no new decisions, policy/source changes, learning or tests. Display unshifted,
no zooms/rewinds/contact overlays; only thin English environment/end caption.
Natural terminal state and stored positions/rewards/lives verified; H.264480×674,
30fps, metadata/previews/full decode checked.27371native replay frames; consumed
seeds100001774/100001775 explicitly reused, no fresh seeds/panels. Historical
snapshot retains multiple later-fixed reward/enemy, pickup, geometry, skull and
timer problems; video is not a claim about the current environment or learning.
Outputs: outputs/montezuma-simple-full-videos-20261014/{ale,jax}-full-episode.mp4.
Evidence: eval/montezuma-jax-transfer-20260924@ce21428,
research/evaluations/montezuma-simple-full-videos-20261014/README.md.

## Paper visual design study v2 — 13 October 2026

Bolder alternative retained at publication/supervisor-review-20261008@27effc9,
output/pdf/paper-design-v2/: two visually checked PDF pages, dark oversized
teaser, illustrated method and six-game plots. Object geometry, A/B trajectories
and pseudocode explicitly schematic; upstream game image not a policy replay.
Same 8 October exploratory data and limitations as v1; no new frames, gameplay,
evaluation, seeds or consumed panels. Reproducible source and input hashes saved.

## Paper visual design study — 13 October 2026

Publication branch `publication/supervisor-review-20261008@fb8fff6` retains a
visually checked two-page PDF with teaser, method diagram and six-game episode
plots in `output/pdf/paper-design-v1/`. English prose is proposed layout copy,
not the shared manuscript. Data retain the 8 October exploratory scope,
Frostbite replay and Kangaroo horizon qualifications. Upstream game illustrations
are explicitly not learned-policy replays. Source hashes, plotted records,
standalone vector figures and build script accompany the PDF. No game execution,
new frames, seeds, evaluations or panel consumption. No push.

## Storage re-audit — 13 October 2026

Read-only file inventory confirms30.098GB allocated file blocks /29.756GB logical
bytes in the project; six external worktrees add61.571MB blocks. Central runstores
18.150GB plus8.379GB nested in older worktrees dominate. Central capsule4.708GB
is mostly learner-generated history JSON, not duplicate initial input capsules.
All3846 central capsule JSON/JSONL files compressed in memory with exact round
trips:4.665GB ->79.195MB. One998.480MB Seaquest prior/history pair is SHA256-identical.
Combined5.584GB logical savings potential, excluding archive overhead/APFS effects;
no originals deleted or runtime/storage formats changed. All history databases
20.549GB blocks, mostly compressed; two4096-row samples suggest indexed block
compression merits prototyping, with exact JSON and original quotas preserved.
Fresh GitHub bare clone52.448MB plus main tracked blobs27.871MB confirms80.3MB.
Three old central records still say learning; ps denied, stopped writers unproven.
No games, learners, tests, frames, reservations or panel consumption. Evidence:
research/jaxatari/coordination/storage-audit-20261013/evidence.json.

## Shared GitHub and local workspace consolidated — 13 October 2026

Local and GitHub main now have the same coordination and overview role.
All Foundry branches and original tags are published under their local names,
including formerly local-only history snapshots; no implementation histories
were rewritten or merged together. BRANCHES.md and CONTRIBUTING.md route work.
All 76 central-run artifact snapshots include 65 byte-verified frozen policy sets,
available final episode records, failures, stop/freeze identity and source hashes.
The selected result tables retain their 8 October scientific scope.
Frozen learner notes retain 110 original files from 26 runs, with source hashes
and explicit unvalidated/template status. Small Montezuma comparison videos and
their final-frame overview are accessible directly in Git, with their own
diagnostic scope and unchanged source identity.
The NUDGE archive adds two method reports and Seaquest/Frostbite component variants.
External JAXAtari completed changes and a clearly provisional working-state capture
are preserved as exact patches/source selections; source checkouts stay untouched.
Runs remain local to the designated research machine. Raw stores, registries,
environments and caches remain local; essential evidence is exported into Git.
This consolidation launches no games/learners and consumes no frames or panels.
Evidence: archive/consolidation-20261013.json, results/run-artifacts.json,
archive/nudge-foundry/README.md, archive/source-workspaces/jaxatari-fidelity/README.md.

## Dashboard critical review — 13 October 2026

Standalone dashboard source `feat/research-workspace-redesign@1fde0de` reviewed;
findings retained in documentation commit `54d7c9a`. Existing 37 Python cases,
JS suites and 18 workspace groups pass. Actual SVG export claims complete
matching contracts for nine incomplete-contract observations and drops the UI
warning. A dismissed Frostbite link silently opens latest Ms. Pac-Man; synthetic
missing-result probe retains successful cached scores without a stale warning.
Terminal-row process markers and default mobile navigator also need correction.
124 discovered runs, 97 eligible panels, only 19 eligible complete protocols;
counts are this review snapshot. Process inspection denied in review sandbox,
so active file states are not confirmed running learners. No application fix,
new game frames, learner/evaluator launches, reservations or panel consumption.
Evidence: `dashboard-atari-learner/reviews/dashboard-review-20261013.json`.
Earlier implementation and validation records retain their historical scope.

## Private Atari Policy Foundry publication completed — 12 October 2026

User-authorized independent publication is available at
https://github.com/miki5799/atari-policy-foundry (verified private).
First published main: publication/supervisor-review-20261008@3d47d85.
The curated review surface contains concise illustrated READMEs, dated preliminary
results and selected Foundry-only NUDGE manuscripts, prototypes and five figures.
All 72 imported author files have exact-byte/source manifests; no donor Git
history was merged. NUDGE and symbolic-ce-repair remain independent and unchanged.
All 100 pre-publication ordinary heads and eight original tag objects were
preserved; 116 history/tag refs were verified against the uploaded object IDs.
Six dirty worktrees were snapshotted without changing their files or staging;
four research snapshots are private-export history, two collection snapshots
remain local. Raw runtime stores, dependencies and original checkouts remain local.
The concurrently completed Montezuma diagnostic is additionally retained at
history/2026-10-12/montezuma-finalized-diagnostic@f142a9f; it does not revise the
selected 8 October results or become a held-out claim. This coordination entry is
retained at history/2026-10-12/publication-coordination.
Checks: editorial links/JSON, exact source hashes, history identities and private
remote; full credential-pattern scan had zero matches. This publication work
ran no games, learners or policy evaluations and consumed no frames or panels.
Evidence: publication branch archive/publication-20261012.json,
archive/history-20261012.json and archive/publication-hygiene-20261012.json.

## Private supervisor publication preview — 9 October 2026

User-authorized first GitHub cleanup completed on
`publication/supervisor-review-20261008@fee7a13`.
Private destination: https://github.com/miki5799/atari-policy-foundry.
The curated default view contains concise English READMEs, six preliminary
v4.1.2-20M episode distributions, all 76 central-run statuses, nine A3.2 context
runs, a separate Montezuma fidelity diagnostic and 114 exact source-reading files.
Frostbite's corrected consumed-panel replay and Kangaroo's retrospective single
horizon episode are explicit; no controlled comparison or final paper claim.
All 99 pre-cleanup local heads are preserved under `history/2026-10-08/`;
five dirty worktrees were snapshotted without changing their files/staging.
Three dirty-work snapshots are private-export history, two remain local-only
under `history-local/2026-10-08/` with paper/generated artifact collections.
Original raw stores, dependencies, checkouts and separate foundries stay intact.
Checks: curated links/JSON, 99 history identities, 114 exact source hashes,
credential-pattern/large-blob audit and visual figure inspection. No gameplay,
learners, policy evaluation, new reservations or panel consumption. Reproduction
is deliberately not packaged; public licensing/material review remains open.
Publication manifests and maintenance record live in that branch's `archive/`.

## Independent evaluator audit with two analysts — 8 October 2026

User-authorized scheduling and evaluator/IPC analysts ran no benchmarks; coordinator
executed serial zero-gameplay transport/decode checks, then independent source review.
Cache instance monkeypatch fork-ownership defect reproduced; class binding stub safe.
Write-first stale EAGAIN timeout reproduced; corrected harness passes focused tests.
20 protocol cases,600 float32 parity cases+11 boundaries,72 decode timing blocks;
instrumented IPC gains mixed, adoption deferred. Four frozen source inputs unchanged.
Worker limits are per supervisor/broker, not machine-wide. Historical burner sample
included PRI46; audit hashing/short blocks confound fixed performance attribution.
No production changes, frames, new final panels or learners. C1/C2 equal-work plan
76800 frames remains unexecuted/unreserved; batch design deferred. Evidence:
analysis/v412-20m-evaluator-20261005@604161f,
research/jaxatari/analyses/parallel-evaluator-audit-20261008/RESULT.md and two reports.
Original raw evidence retained; dated errata appended to earlier reports.

## Dashboard research workspace — 7 October 2026

Standalone dashboard branch `feat/research-workspace-redesign` at `f3556c3`
(backend `944d9e0`, workspace `991b78c`) adds Runs / Analysis navigation,
experiment coverage and timeline, game drilldowns, four analysis presets,
and browser-local frozen summary snapshots with JSON / SVG exports.
Unknown contracts remain separate; retained failed/cancelled outcomes stay
in denominators. Published references are contextual, not matched rankings.
Snapshots preserve selected run summaries and decisions, not raw episode archives.
Validation: 37 Python tests, 10 workspace invariant groups, existing JS suites;
desktop and 390px browser checks. Local dashboard restarted on port 8765.
No learners, policy evaluations, replay generation, frames or panels consumed.
An unrelated dashboard server.py A2-source change was preserved uncommitted.


## Frostbite corrected final panel published — 7 October 2026

User requested verification of changed frostbranch-fix and replacement final
results with a dashboard note. Current JAXAtari654b5bb exports148 Python files
identical to previously tested1c6d00f; only extra tests removed. Frozen original
policy unchanged; original20-seed panel100001445–464 deliberately replayed.
20/20 natural endings, zero conflicts at decision boundaries, no failures/censors;
mean52123, median47370, IQM49986;419902 additional native frames in86.64seconds.
Original partial evaluation/status/logs archived under the run's private/
evaluation-revisions/original-c805a3d-before-frostbranch-fix-654b5bb/. Displayed
final result and status now corrected; learning/config/freeze/install untouched.
217 original inputs verified including archives; no fresh-panel/ALE parity claim.
Dashboard@ff8ebdc displays note and correct evaluation environment;33 Python and
both JS suites pass, live API verified20/20. Evidence:
analysis/v412-20m-evaluator-20261005@ce6522b,
research/jaxatari/analyses/frostbite-final-fix-20261007/RESULT.md.

## Frozen Frostbite policy passes bounded igloo/bear regression — 7 October 2026

User-requested corrected environment test: JAXAtari frostbranch-fix@1c6d00f,
compared with immediate pre-fix base139774c. Original v4.1.2-20M policy unchanged.
Seed100001449 matches recorded action/reward/selected-state prefixes through5362:
base conflicts at5363 and stalls54980; fix completes entry, level15 at5406,
natural game over79450/level18 at6974 decisions. All nine corrected episodes end
naturally, zero conflicting flags at decision boundaries; control100001445
reproduces66680/6860 decisions/27439 frames. Deliberate consumed-seed reuse;
255947 diagnostic frames,352 file hashes unchanged, no installs or active-run edits.
No general ALE parity claim; other historical failures not individually diagnosed.
Evidence: analysis/v412-20m-evaluator-20261005@f8a538f,
research/jaxatari/analyses/frostbite-fidelity-policy-20261007/RESULT.md.

## Three v4.1.2-20M additions started — 7 October 2026

User authorised fresh Ms. Pac-Man, Donkey Kong and King Kong learners with
GPT-6.1-Sol/xhigh, CPU,7200s/20M charged learning frames. Source67180a1
on v412-20m-three-bindings-20261007 starts from canonical20M@046f7cd;
retained Donkey Kong@0cafd39 and King Kong@59d9c15 sensors/manuals/schema
and King Kong compact action binding imported; Ms. Pac-Man unchanged.
Original15-file templates, tools, evaluator, sticky0/repeat4/no startup NOOPs
and reusable development0–23 retained; no policies/findings/history exported.
40 synthetic tests:37 passed,3 optional isolation tests skipped. Initial assembly,
invocation and inherited1M fixture failures retained, corrected retry passes.
Zero diagnostic game frames/model inferences. CLI0.160.0 and4295 selected
runtime files/packages/interpreter pinned; per-run actual isolation gates required.
897 canonical/branch/retained metadata checks; new20-seed panels:
Ms. Pac-Man100001714–733, Donkey Kong100001734–753, King Kong100001754–773.
Reserved unused before launch, no recorded overlap. Final5M decisions at
repeat4 (20M native frames/episode),7200s timeout. launchd owns learning,
freeze/finals/awake/token collection, no retry or model substitution.
Evidence: research/jaxatari/coordination/v412-20m-three-additions-20261007/.
All three started11:39:44 Berlin, learning deadlines13:39:44. Startup audit
verified learning, native CLI commands and first80/348/120 charged frames
(Ms. Pac-Man/Donkey Kong/King Kong), both Python isolation probes per run,
4295 unchanged runtime files and all12 owned processes alive. Final panels
remain reserved unused. Process PRI/nice/CPU captured once; no continuous
QoS/scheduling proof or completion audit. Concurrent CPU contention
prevents a causal scaffold comparison; selected runtime hashes are not a full OS proof.

## Evaluator optimizations tested at PRI20 under CPU competition — 7 October 2026

Bounded Kangaroo diagnosis:96000 dev0 native frames,24 identical full public/action
traces and native final-state hashes. Normal process/thread PRI31 and utility-clamped
PRI20 verified for evaluator, policy worker and JAX threads. Four disposable CPU
competitors reaped. Combined mean decision times without extra load0.498→0.350ms
at31 and0.481→0.357ms at20; with load1.031→0.849ms at31 and4.360→1.859ms at20.
Two reversed-order short rounds only: utility+load original5.61/3.11ms versus
combined2.19/1.53ms; cache+decode alone less reliable under contention. No fixed24%
or57% historical/20M forecast. OS-initiated downgrade reason and memory pressure
not reproduced; no production runtime, policies, scores, learning or final panels
changed. Evidence: analysis/v412-20m-evaluator-20261005@e9488ad,
research/jaxatari/analyses/priority-savings-20261007/RESULT.md; canonical ledger
priority_savings_diagnosis_20261007. Frozen identities unchanged.

## Baseline A2/A3 consistency audit — 7 October 2026

Coordinator audit of A2@ae47b81, A3@0984344, A3.1@45a5d44 and A3.2@5bf7f66.
44 targeted synthetic tests pass;23 fresh exports inspected. Confirmed stale A2
CLI path, guard returns counted as completed, deterministic Kangaroo fold limits,
A3.1 unchanged512MiB history capacity risk, and stale freeze information contract.
Intended sticky/budget/context differences agree with implementation. No runtime,
policy or run edits; no learners, model calls, game frames or panels. Not a full
historical result or production isolation audit. Evidence and recommendations:
research/jaxatari/analyses/baseline-consistency-20261007/{RESULT.md,evidence.json}.

## Historical evaluator slowdown includes reported priority downgrade — 7 October 2026

User reports priorities31→approximately20 during historical evaluation. Benchmarks
and retained samples did not log a priority/QoS time series; historical launcher
ProcessType/Nice/LowPriorityIO fields unset. Separate scheduling from implementation:
88–119min and scaled67–91min are not normal-priority forecasts. Short benchmark
paired savings remain observed;26.7→20.4min projections are not sustained-run proof.
Next comparison must track/match priority/QoS, CPU/wall time and global concurrency.
Correction: analysis/v412-20m-evaluator-20261005@cd796f7,
research/jaxatari/analyses/runtime-savings-20261006/PRIORITY_NOTE.md. Zero new frames
or scheduling/runtime/launcher changes; preserve all historical measurements.

## Sidebar GIF preview quality — 6 October 2026

Standalone dashboard main@7a8512a enlarges sidebar previews to 48x64,
uses smooth downscaling to preserve thin sprites, and mounts cached GIFs
within 120px of the visible sidebar without a second lazy-loading gate.
Existing animation assets and image-node reuse remain in place.
Both JS suites, syntax and diff checks passed; browser verified loaded
48x64 previews with smooth scaling. No learner or runtime changes,
new dependencies, simulations, panel consumption or replay jobs.

## All-games tiles include looping previews — 6 October 2026

Standalone dashboard main@6398744 embeds existing bundled documentation GIFs
in all nine game-coverage tiles. Small64x80 previews are lazy decoded, have no
separate action/controls, and retain their image nodes on polling/sorting.
Existing tile-to-game navigation and sidebar state remain intact.
Both JS suites/syntax checks passed; browser verified9 tiles/9 loaded GIFs
and no horizontal overflow. Existing assets/cache reused; no extra poll,
dependencies, simulation, replay jobs or learner/runtime changes.

## Dashboard sidebar remains stable during selection — 6 October 2026

Standalone dashboard main@1094296 retains sidebar rows when only focus/selection
changes, updating the pressed marker directly. The list's displayed-data
signature excludes clocks/current selection; real displayed-data changes still
refresh content with scroll and Completed open state retained. Automatic
selection scrolling/expansion was removed. Search expands matching results
when the query changes; subsequent selections/polls preserve manual collapse.

Both JS suites and syntax checks passed. Browser confirmed run-to-run selection
at4901px sidebar scroll, filtered selection at4575px retaining query video,
collapsed Completed retained through a comparison link and later polls, and
Pong game selection at571px retaining name sorting. Central focus changed
normally. No dependencies, extra requests, game frames, replays or learner
changes. Historical runtime/panel evidence remains unchanged.

## Completed-run dashboard focus redesigned — 6 October 2026

Standalone dashboard main@115ed53 now leads completed/completed-with-limitations
runs with Final evaluation in the learning-card style: large final median,
ranked episode-return dots, median reference line, limits and compact outcome
counts. Accepted incomplete panels are explicitly labelled Partial final
evaluation. Failed/cancelled episodes remain in the counts; distributions only
plot recorded valid returns. Ranked scores are not chronological learning data.

Ready videos sit alongside the chart when the detail area is wide, below when
narrow. Game comparisons follow, then collapsed Learning history. Active runs
retain learning-first order. Learning-history expansion and video playback
survive polls and responsive resizing (55s uninterrupted playback observed).
32 synthetic Python checks, JS suites and negative/zero-score/partial-panel
render checks passed. Browser checked1280px and390px without horizontal overflow;
normal viewport restored. No extra requests, dependencies, replay execution,
game frames, learner changes or panel consumption. Startup remains unchanged.

## A3.2: three Donkey Kong and three King Kong runs (2026-10-06)

Six independent sanitized-capsule learners started at15:55:18 UTC, all
GPT-6.1-Sol/xhigh on jaxatari-baseline-A3.2@5bf7f66. Learning limits remain
7200s/1M charged native frames, deadline17:55:18 UTC, followed by the unchanged
final protocol. Three fresh20-seed panels per game reserved atomically:
Donkey Kong100001587–606 /100001607–626 /100001627–646;
King Kong100001647–666 /100001667–686 /100001687–706.

Installed CLI updated to0.160.0; one local first-request capture qualified the
existing Sol6.1 catalog with identical general instructions/tool size, no skills
or delegation, sleep/view_image retained, and zero inference/game frames. Only
CLI binding and its mismatch fixture changed; historical checks retain scope.
All six production sandbox preflights passed; startup audit observed active
supervisor/learner PIDs and state learning. No earlier policies/findings/history
exported. Run IDs use jaxatari-{donkeykong,kingkong}-a32-sol61-xhigh-20261006-01..03.
Raw authoritative config/launch/status records are under .local/jaxatari/runs/;
startup snapshot: .local/jaxatari/diagnostics/a32-donkeykong-kingkong-20261006/
startup-audit.json. Shared registry and ledger contain reservations; panels were
unused at this startup snapshot. No completion audit or persistent monitor.


## Evaluator micro-optimizations measured with trajectory parity — 6 October 2026

Bounded coordinator dev0 comparison on unchanged be90484/c805a3d/JAX0.11.1.
Cached18 JAX action scalars, NumPy-to-Python decode via tolist and write-first IPC
combined reduce warmed act+step time23.7 % Kangaroo,19.8 % Frostbite,23.8 % Seaquest.
Each variant/game two reversed-order rounds of800 decisions;600 timed per round.
Actions/public observations/rewards and full native end-state hashes identical
across all variants. Cache alone is most robust; IPC alone no stable improvement.
No measured20M speedup, no production/training/runtime or historical run changes.
400 decode parity cases,4 timeout/invalid-action probes;4285 original runtime
files checked, zero mismatches. First6400-frame attempt failed because diagnostic
cumulative frame counters were not cleared between resets; artifacts retained.
Corrected retry96000 frames; total102400 dev0 diagnosis frames, no final panels
or learners. Recommendations/limits: analysis/v412-20m-evaluator-20261005@d554a0c,
research/jaxatari/analyses/runtime-savings-20261006/{RESULT.md,summary.json}.
Prioritize action cache/decode, Frostbite defect handling, then controlled global
worker-load comparison. Large batching redesign potential remains unmeasured.

## Existing dashboard videos made discoverable — 6 October 2026

Standalone dashboard main@0e0cb00 marks exported runs with Video available and
allows searching video/replay. A completed run missing an export says so and
links up to three existing recordings from the same game; those links open the
original run and never substitute footage for the selected policy. The selected
new Seaquest A3.2 run is outside the original reserved80-entry export snapshot.
All55 ready recordings are present and serve verified206 byte ranges from the
dashboard-owned .local/videos; later runs do not automatically trigger exports.
32 synthetic Python tests and both JS suites passed. Browser verification
opened an existing Seaquest recording from the missing-export links and started
playback. Old process metadata was stale after a manual server restart; the
actual listener's command/working directory were checked before replacing only
the dashboard server. No game frames, new replay jobs, panels or learner changes.

## Frostbite evaluation fully stopped; completion accepted — 5 October 2026

User requested full termination and completed status with JAXAtari error comment.
Seven exact owned processes stopped and verified absent; launchd job removed.
Seeds100001461/462 retained as user-cancelled censors;100001463/464 never started.
Run/lifecycle completed by explicit acceptance with final_panel_incomplete=true;
live dashboard verifies completed and shows diagnosed pinned-upstream c805a3d
Frostbite igloo/bear deadlock as stopping reason. Eight natural episodes,nine
censors,one separate policy timeout remain;18/20 records, no fabricated outcomes.
All20 seeds retain consumed/quarantined status. No new frames or policy/runtime
changes. Evidence: research/jaxatari/analyses/frostbite-evaluation-stop-20261005/.
Earlier snapshots retain their historical scope; Frostbite is no longer evaluating.

## Deterministic Kangaroo finals use one seed0 — 5 October 2026

Nine canonical no-sticky/fixed-start scaffolds updated: A3/A3.1/A3.2,
v4.1-ocatari/v4.1.2/v4.1.2-20M/v4.1.3/v4.1.4/v4.2. Export and supervisor
require [0]; integrated reservers preserve next_seed. No version bump and no
training changes.27 synthetic tests plus8 allocator checks passed, zero frames.
Canonical branch commits and limits: research/jaxatari/analyses/
kangaroo-final-seed-policy-20261005/{branches.json,RESULT.md}. Old game-run
branches/frozen sources remain historical; use updated canonical heads for starts.
Earlier sticky0.25 variants retain panels. v5 variants have random startup NOOPs
(seed0=28 decisions,seed1=1), so seed-invariant premise does not hold there;
clarification requested before reducing their panels. Training deduplication is
recommended only for identical starts; changed search budget/validation protocol
would justify a separate scaffold revision. Existing results/panels preserved.

## Kangaroo effective final panel reduced to one seed — 5 October 2026

User requested one evaluation episode instead of20. Effective config now selects
seed100001426, the first completed seed in original order; result.json contains
that original episode only: return24846100,20M native frames, decision_guard.
Completed1/1, no failures in selected panel; live dashboard API verifies successful.
This is a retrospective panel reduction, not an originally prespecified one-seed
experiment. Original config/status/lifecycle and revision evidence preserved under
private/panel-reduction-1seed-20261005/ in the Kangaroo run; all original episode
files and20-seed consumed/quarantined reservation remain intact. Frozen policy
hash unchanged, zero new frames. Historical results and failure remain available.

## Kangaroo completion accepted with partial final panel — 5 October 2026

User explicitly requested completed status after stopping redundant deterministic
Kangaroo evaluations. Run status and lifecycle now completed; six horizon episodes,
one failure, two user-cancelled censors and eleven unstarted seeds remain recorded.
The entire original panel stays consumed/quarantined; no results fabricated and
no new frames. Dashboard commit93590d8 honors explicit accepted partial completion
with an incomplete-panel notice while excluding it from successful comparisons.
Live API verified completed. All31 synthetic Python tests and JavaScript checks pass.
Historical cancellation records remain intact.

## Two stalled Frostbite episodes forcibly stopped by user — 5 October 2026

User requested immediate forced termination of affected processes. Seeds100001459
and100001460 plus their policy workers killed via SIGKILL; four owned processes
verified absent. Original last checkpoints retained as user_cancelled censors.
Supervisor resumed to evaluate other seeds; no whole-run cancellation or restart.
Original20-seed reservation remains consumed/quarantined. No extra diagnostic
frames. Evidence: analysis/v412-20m-evaluator-20261005@e2a9e3a,
research/jaxatari/analyses/v412-20m-evaluator-20261005/frostbite-forced-stop/.

## Frostbite deadlock illustrated with original frames — 5 October 2026

User requested frames and simulator-versus-policy attribution, with minimal
additional work. Unchanged frozen policy/runtime replay on already-consumed
seed100001449 produced native frames21448/21452/21564/24000. Images show igloo
entry, bear catch at y54 and the ensuing left-edge stall. Upstream Frostbite
source is unmodified at c805a3d; this is a defect in that pinned simulator,
triggered by the policy's route. Normal actions cannot resolve the reached state;
prior all18-action and bear-latch intervention probes remain the causal evidence.
Extra24000 illustration frames only, no fresh panel or active-run changes.
Source/policy identities verified unchanged; rendered contact sheet inspected.
Evidence on analysis/v412-20m-evaluator-20261005@50356ea:
research/jaxatari/analyses/v412-20m-evaluator-20261005/frames/README.md and PNGs.

## Kangaroo v4.1.2-20M finals stopped by user — 5 October 2026

At18:36:22 Berlin, user cancelled further redundant deterministic Kangaroo
final episodes. Exact wrapper/supervisor/awake and two episode/policy process
pairs stopped; launchd job removed and verified absent. Six completed20M-frame
horizon returns24846100 each and one prior policy timeout retained unchanged.
Two active seeds100001432/433 marked user-cancelled with last checkpoints;
eleven queued seeds100001434–444 never started. Run/lifecycle now cancelled,
not a completed20-seed panel. Frozen policy unchanged; token usage collected.
All original20 reserved seeds retain consumed-before-first-episode quarantine;
no seeds reclaimed, new gameplay or restart. Frostbite still evaluating;
Seaquest remains completed. Evidence on analysis/v412-20m-evaluator-20261005@e397f70:
research/jaxatari/analyses/v412-20m-evaluator-20261005/kangaroo-cancellation/RESULT.md.
Earlier diagnosis snapshots retain their original scope.

## Frozen Montezuma policies tested on montezuma-fidelity — 6 October 2026

User-requested policy test on clean JAXAtari montezuma-fidelity@d6e97f9.
Unchanged scheduled_route and existing LadderReleasePolicy, same wrapper_v3,
CPU/sticky0/repeat4/twelve native startup NOOPs. Fresh seeds100001707/708
consumed: both return0, guard-censored at20,000 decisions/80,012 frames each;
total160,024 native frames. All20,000 actions/public objects/recorded native
fields/rewards/positions identical between variants. Each dies once against
the start-room skull at70, recovers, then remains on the right ladder.
At337 the inherited stage watchdog sets recovery without another death;
NOOP persists through the guard at screen132,155, room4, four native lives.
This is a policy stall; no all-action native-softlock proof. Later floor/arrival
workarounds and laser/snake/room23 issues are not reached. New diagonal-input
ladder priority also requires checking the old DOWNLEFT workaround separately.
Against prior dev:0/0 versus2,900-censored/3,900-natural; policy compatibility
regresses on these conditions, not a blanket ALE-fidelity judgment. Same
interpreter/packages and3,962 common frozen files; all4,112 current frozen files
verified unchanged before/after. No policy repairs, learning, ALE episode or
single-change causal isolation. Results, traces/source hashes and source diff:
eval/montezuma-jax-transfer-20260924@d445070,
research/evaluations/montezuma-fidelity-20261006/RESULT.md; raw artifacts under
.local/jaxatari/evaluations/montezuma-fidelity-20261006/. Ledger/registry updated.

## Frozen Montezuma policies evaluated on JAXAtari dev — 5 October 2026

User requested one unchanged OCAtari scheduled_route and one existing
LadderReleasePolicy episode on JAXAtari dev139774c. Same unchanged wrapper_v3,
CPU/sticky0/repeat4/twelve native startup NOOPs, no mods or new policy repairs.
Fresh reserved seeds100001585/586 consumed: original2,900 at20,000-decision
guard (80,012 frames); adapted3,900 at native game-over after1,180 decisions
(4,730 frames). Total84,742 native frames. Actions/observations/native states
match until the first action difference at883: LEFT stays ladder-bound in
room19; DOWNLEFT releases it. Original later stalls after a fall; adapted
passes the floor, dies twice against snakes then three times against lasers
in room21. Its inherited wait pointX46 overlaps JAX laserX44..47. The former
room23 rope stall is not reached, hence untested. Earlier400-point corridor
stall is absent in both current trajectories; no ALE fidelity proof implied.
All4,111 frozen files and runtime versions unchanged before/after. One
deterministic episode per variant, original censored; historical packages
also differ, so the old/new comparison is not a source-only causal ablation.
Evidence: eval/montezuma-jax-transfer-20260924@86a4148,
research/evaluations/montezuma-dev-20261005/RESULT.md. Raw traces/source:
.local/jaxatari/evaluations/montezuma-dev-20261005/. Registry and ledger updated.

## v4.1.2-20M final runtime and Frostbite deadlock audit — 5 October 2026

Coordinator investigation on unchanged be90484/upstream c805a3d. Snapshot18:20:39
Berlin: Kangaroo7/20 jobs ended (6 frame guards,1 policy timeout), Frostbite14/20
(8 natural,5 two-hour timeouts,1 policy timeout); Seaquest20 natural finals
completed in214s. All60 final seeds consumed at original evaluation starts;
Kangaroo/Frostbite panels remain incomplete. Kangaroo20M-frame episodes took
88–119min; 20 episodes permit400M frames, with two workers per run.
Kangaroo reset ignores its seed: deterministic sticky0/no-NOOP repeats do not
provide20 independent trajectories. Do not interpret horizon returns as natural
complete-episode returns or exclude operational failures without an explicit scope.

Already-consumed Frostbite seed100001449 reproduces bear-capture plus igloo-entry
latches: position7,54, controls blocked, temperature paused, no death/level exit.
All18 actions preserve the stall; a synthetic diagnostic clearing only the bear
latch reaches the next level. Proven for this seed, not every timeout. Short CPU
profiling also identifies action boxing, object decode and synchronous JSON/IPC;
JIT kernels are reused, not recompiled each decision. Runtime selected4285-file
closure matches all original hashes. Extra106352 diagnostic native frames:
30000 reusable development seed0 frames plus76352 deliberate consumed-seed
replay/causal-probe frames. No fresh final panel, learner, active-run/runtime/policy
changes or result replacement. Existing run identities retain their original scope.
Evidence on analysis/v412-20m-evaluator-20261005@5b85d4b:
research/jaxatari/analyses/v412-20m-evaluator-20261005/REPORT.md and JSON evidence.
Performance attribution under concurrent load is partial; policy timeout causes
remain unknown. Any simulator fix requires a newly pinned source/evaluation.

## Two additional A3.2 Sol6.1 learners started — 5 October 2026

User requested parallel Seaquest and Frostbite runs with GPT-6.1-Sol/xhigh,
leaving the earlier three runs intact. New independent six-file capsules pin
unchanged A3.2@c51f7ad;7200s/1M learning frames, CPU/sticky0/repeat4 and original
final200000-decision/7200s limits retained. Model/effort selected in per-run export
before reservation/config hashes froze; no source/default/runtime edits and no
inherited policies, findings or conversation. Separate final panels100001545–564
and100001565–584 allocated atomically in the authoritative shared registry.
Standard runtime/auth/source preflight gates retained; no extra test suite,
diagnostic gameplay, restarts, cancellations or intervention in old runs.
Both new learners began17:03:30 Berlin, deadlines19:03:30, with supervisor-owned
freeze/final evaluation afterward. One startup snapshot found both learning,
all four new supervisor/learner processes alive, no CLI errors. Earlier Kangaroo
and Seaquest now report completed; earlier Frostbite reports evaluating.
Live status/config/launch identity and exact reservations remain in the shared
registry and each run's private records. New IDs:
`jaxatari-seaquest-a32-sol61-xhigh-20261005-01`,
`jaxatari-frostbite-a32-sol61-xhigh-20261005-01`.
Snapshot: `.local/jaxatari/diagnostics/a32-sol61-additions-20261005/startup-audit.json`.
Old completion aggregates were not audited in this startup task.

## Three A3.2 learners started — 5 October 2026

User-authorized fresh Kangaroo, Seaquest and Frostbite runs pin unchanged
jaxatari-baseline-A3.2@c51f7ad. Original A3 budgets7200s/1M learning frames,
CPU/sticky0/repeat4, six-file sanitized capsules and final200000-decision/7200s
caps retained. Defaults: Kangaroo GPT-6.1-Sol/xhigh, Seaquest GPT-5.6-Sol/xhigh,
Frostbite GPT-5.6-Sol/high. No inherited policy/findings/conversation.
Fresh final panels100001485–504 /100001505–524 /100001525–544 reserved atomically
in the shared register after checking its next namespace against main's ledger;
no overlap found. Existing source/runtime/auth/catalog preflight gates passed.
No additional tests or diagnostic gameplay were run. The three learners began
at15:34:28 Berlin, deadlines17:34:28; supervisor-owned freeze/final evaluation
follow. One startup check found all three learning and all six supervisor/learner
processes alive, with no CLI errors. Panel status remains reserved-unused.
The authoritative shared `.local/jaxatari/run-registry.json` and each run's
config/launch/private/status records contain exact identities and live status.
Run IDs: `jaxatari-kangaroo-a32-sol61-xhigh-20261005-01`,
`jaxatari-seaquest-a32-sol56-xhigh-20261005-01`,
`jaxatari-frostbite-a32-sol56-high-20261005-01`.
Startup snapshot: `.local/jaxatari/diagnostics/a32-three-games-20261005/startup-audit.json`.

## A3.2 prepared — 5 October 2026

User-requested direct copy of A3@570687a with reduced Codex learner startup.
A3's7200s/1M learning budget, six-file capsules, manuals/sensors, repeat4/sticky0
and development/final protocols retained; A3.1's20M budget is not adopted.
Per-run private CODEX_HOME imports only optional file authentication; CLI0.159.2
and both original default model records are pinned. Only multi_agent_version is
changed to null; general instructions/model_instructions_file remain unchanged.
Skills/plugins/delegation, goals and synchronous input excluded. No sleep_tool
or view_image disabling switch. GPT-6.1-Sol retains both tools; GPT-5.6-Sol's
native request has view_image but no clock.sleep. Seven tests, six fresh exports
and two locally intercepted requests passed; four real Python sandbox commands
verified source/catalog denials. No inference, game frames, reservation, training
or final evaluation. Authentication/second requests/learning quality untested.
Evidence on `jaxatari-baseline-A3.2@c51f7ad`:
`research/jaxatari/scaffolds/BASELINE_A3_2.md` and `baseline_a3_2_checks/RESULT.md`.

## A3.1 startup-context cleanup diagnosed — 5 October 2026

Eight locally intercepted first requests on CLI0.159.2, GPT-6.1-Sol/xhigh.
skills.include_instructions=false removes the injected catalog; fresh CODEX_HOME
alone retains four bundled skills. Both multi-agent disabling flags retain v2
collaboration. A diagnostic model catalog changing only multi_agent_version to
null removes six delegation tools and both multi-agent instruction blocks;
general model instructions/model slug unchanged and hashes verified.
Restricted control53780→smallest diagnostic35580 measured characters (33.84%);
not token measurements. Goals/sleep/view-image and synchronous input also removed;
asynchronous input and core tools remain. No model_instructions_file, frozen
learner implementation, active runs, policies or accounts changed; no inference,
game frames, reservations or evaluation. Internal switches/catalog metadata
require version pinning and request validation before future scaffold adoption.
Evidence on `jaxatari-baseline-A3.1@0561471`:
`research/jaxatari/analyses/a31-context-cleanup-20261005/RESULT.md` and `summary.json`.
The 4 October audit remains a historical snapshot of its original flags/scope.

## Dashboard-owned video storage — 5 October 2026

Standalone dashboard main@f7d679d now serves videos and export evidence from
`~/dev/dashboard-atari-learner/.local/videos/` (ignored by Git). All55 verified
recordings and818 files were moved unchanged; every file SHA256 matched before
and after. The former Foundry .local/run-dashboard-media path is only a
compatibility symlink, retaining historical absolute references without a
duplicate media copy. Original replay verification snapshots remain scoped.

Foundry `feat/run-dashboard-20261001@5ef21f5` sets the exporter default output
to the neighbouring dashboard project's .local/videos/; source/default repo
is resolved via Foundry's Git common directory. Existing --media remains usable.
Replay code, original runtime dependencies and reservations remain Foundry-owned.
30 dashboard Python tests, both JS suites and5 exporter tests passed.
The same local dashboard URL serves all55 clips with verified206 range reads.
Only the dashboard process restarted. No new replays, game frames, panels,
learner launches or runtime/policy/result changes occurred.

## Dashboard moved to a standalone project — 5 October 2026

The dashboard now belongs to `~/dev/dashboard-atari-learner`, a standalone
local Git repository on main at001f2de. Start/maintenance instructions are in
its README.md; its IMPORT.json pins the extracted Foundry snapshot2367304.
Foundry branch `feat/run-dashboard-20261001@721ca90` removes migrated UI/server
files and retains the frozen replay exporter, selection tests and a redirect
README. Historical dashboard reports below retain their original scope.

The standalone server defaults to this Foundry repository as its data source.
Run paths/keys, registry, launch manifests and video files remain unchanged;
preferences were copied into standalone .local and are now owned there.
No interface redesign, integration protocol or dependencies were introduced.
Live URL remains http://127.0.0.1:8765; process/log metadata now lives in
standalone .local/server.json (historical Foundry pointer also updated).
29 synthetic Python tests and both JS suites passed. Handover preserved85
visible run keys and9 scaffold games; GIF reads and206 video seeking passed.
No learners/supervisors changed, no game frames or panel consumption.

## Three fresh v4.1.2-20M learners started — 5 October 2026

User authorised immediate Kangaroo, Frostbite and Seaquest training after the
4 October cancellation. Fresh independent runs pin unchanged be90484,
GPT-6.1-Sol/xhigh, CPU,7200s/20M charged learning frames; final max5M decisions
at repeat4 (20M frames per episode), timeout7200s. Original15-file capsules,
sticky0, zero startup actions and reusable development0–23 remain unchanged.
Previous cancelled capsules/logs/reservations retained; no inherited policy,
findings or history exported. New panels100001425–444 /100001445–464 /
100001465–484 reserved before execution after783 metadata/branch checks,
no recorded overlap. Source/config/capsule/launcher and4285 runtime files pinned.
No extra test suite or diagnostic gameplay; standard isolation gates retained.
Evidence: `research/jaxatari/coordination/v412-20m-three-games-20261005/`.
All three learners started around 10:52:11 Berlin, deadlines around 12:52:11;
automatic freeze and final evaluation follow. All three report learning and
all twelve learner/supervisor/wrapper/awake processes are alive. Actual status
and budgets are recorded in startup-audit.json.

## A3.1 startup-context audit — 4 October 2026

Frostbite preview on unchanged implementation0e04715; CLI0.159.2.
Compared existing startup with user-proposed extension-disabling flags using
both prompt-input dumps and real exec requests captured by a local receiver.
No model inference, game frames, final reservations/evaluation or active-run changes.
Captured text plus canonical tool definitions fell59093→53693 characters (9.14%).
All11 skills and6 delegation tools remained; plugin recommendations and4 nested
MCP/plugin helpers disappeared. Flags do not prove full context isolation.
Local provider/isolated CODEX_HOME limit production equivalence; no second request
or training-quality claim. Evidence on `jaxatari-baseline-A3.1@fe5ccb7`:
`research/jaxatari/analyses/a31-start-context-20261004/RESULT.md` and `summary.json`.

## Three v4.1.2-20M runs stopped by user — 4 October 2026

User withdrew immediate execution and requested later training. Stopped only
Kangaroo, Frostbite and Seaquest v4.1.2-20M runs from the preceding record;
A3.1 processes were not touched. All three learner/supervisor/wrapper/awake
lifecycles are absent and launchd jobs removed. No automatic restart/schedule.
These learners had already started: last periodic reports charged1840 /224 /14470
native frames respectively; these are last reports, not complete accounting.
No final evaluation occurred; reserved panels remain recorded and retained.
Source scaffold be90484 and interrupted capsules/logs are preserved. Later
independent launches must use fresh run IDs/capsules; do not replay this start.
Evidence: `research/jaxatari/coordination/v412-20m-three-games-20261004/cancellation-verification.json`.

## v4.1.2-20M prepared; three learners started — 4 October 2026

User requested matching20M v4.1.2 variant followed by fresh Kangaroo, Frostbite
and Seaquest training. `jaxatari-scaffold-v4.1.2-20M@be90484` copies shared
v4.1.2@48319d1 with the existing Seaquest binding@3582b96. Version/frame caps
and current bundled CLI path updated; original15-file capsules, tools, sensors,
manuals, sticky0/repeat4/no startup actions and reusable development0–23 retained.
Each run uses GPT-6.1-Sol/xhigh, CPU,7200s/20M charged learning frames; final
max5M decisions at repeat4 (20M frames), timeout7200s. Fresh capsules contain
no previous policies/findings/conversation. No extra test suite or diagnostic
frames; syntax, three exports, controls/budgets checked and4285 runtime files pinned.
Fresh panels100001365–384 /100001385–404 /100001405–424 reserved before
execution after770 canonical/branch/retained metadata checks, no recorded overlap.
Evidence: `research/jaxatari/coordination/v412-20m-three-games-20261004/`.
All three learners started around19:55:56 Berlin, deadlines around21:55:56;
automatic freeze and final evaluation follow. Startup reports learning for all
three, and all twelve learner/supervisor/wrapper/awake processes are alive.
Actual budgets and status are preserved in startup-audit.json.
Contract on the new source branch: `research/jaxatari/scaffolds/V4_1_2_20M.md`.

## Three fresh A3.1 learners started — 4 October 2026

User requested immediate Kangaroo, Frostbite and Seaquest runs without further
test suites. All pin A3.1@0e04715, GPT-6.1-Sol/xhigh, CPU, sticky0/repeat4,
no startup NOOP, 7200 seconds /20M charged learning frames. Final episodes
allow5M decisions (20M frames), timeout7200s. Fresh six-file capsules and original
protected A/B development folds; no inherited policy/findings/conversation.
Panels100001305–324 /100001325–344 /100001345–364 reserved before execution;
754 canonical/branch/retained metadata records checked, no recorded overlap.
No further test suite or diagnostic gameplay. Standard source/isolation gates
retained;4251 selected runtime files pinned. One-shot launchd wrappers own
learning, freeze, finals, awake protection and token collection.
Evidence: `research/jaxatari/coordination/a31-three-games-20261004/`.
All three learners started18:51:36 Berlin; learning deadline20:51:36 Berlin,
then automatic final evaluation. Startup status reports learning and all twelve
learner/supervisor/wrapper/awake processes are alive; startup-audit.json records
the actual status and budgets.

## A3.1 scaffold prepared — 4 October 2026

User-requested copy of A3@570687a on `jaxatari-baseline-A3.1@0e04715`.
All six supported games now allow 20M charged learning frames and 20M native
frames per final episode (5M decisions at repeat4). The 7200-second learning
and episode timeouts, sticky0, sensors, manuals, folds and six-file exports
remain unchanged. Supervisor budget validation and Broker defaults match.
Eight existing synthetic baseline tests passed; zero game frames or final seeds
reserved/consumed, no learner launched. Historical A3 snapshots retain their scope.
Contract: `research/jaxatari/scaffolds/BASELINE_A3_1.md` on the new branch.

## Fresh King Kong A3 learner started — 4 October 2026

User authorised the missing King Kong A3 GPT-6.1-Sol/xhigh run.
Run `jaxatari-kingkong-a3-sol61-xhigh-20261004-01` pins unchanged A3 source570687a:
CPU,7200 seconds /1M native learning frames,sticky0,repeat4,no startup NOOP,
original seed split and protected A/B development folds. Fresh six-file capsule;
no previous policies/findings/conversation or memory/model/repair directives.
Final seeds100001285–100001304 reserved before execution after749 canonical,
branch and retained/source-repository metadata checks, no recorded overlap.
Eight targeted A3 tests passed with zero game frames. King Kong manual, schema
and sensor match the existing A2 source; no policy or runtime integration.
Selected4251 runtime files plus interpreter/package metadata and current app CLI
pinned; not a complete OS/dependency proof. Historical inherited retention-test
fixture incompatibility remains documented in the earlier A3 record.
One-shot launchd owns learner/freeze/finals, awake protection and token collection;
no automatic retry or model substitution. Raw returns; no King Kong HNS reference
invented. One independent learner, distinct panels, versioned CLI and control
contracts limit comparisons to descriptive results; censors remain explicit.
Evidence: `research/jaxatari/coordination/kingkong-a3-gpt61-20261004/`.
Learner started17:53:44 Berlin on4 October; deadline19:53:44 Berlin, followed
by automatic final evaluation. Actual python/python3 sandbox denials passed, all
4251 selected files match supervisor/prepared freezes and all four lifecycle
processes are alive. Startup audit records1520 charged native game frames and
no CLI errors. Startup evidence: `startup-audit.json` in the above record.


## Three fresh A3 learners started — 2 October 2026

User authorised Seaquest, Frostbite and Ms. Pac-Man A3 runs. All use unchanged
A3 source570687a, GPT-6.1-Sol/xhigh, CPU, 7200 seconds / 1M learning frames,
sticky0, repeat4, no startup NOOP, original seed split and protected A/B folds.
Each receives only a newly exported six-file capsule, no historical policy,
findings, conversation, memory/model/repair directives or restore interface.
Fresh final panels100001225–244 / 100001245–264 / 100001265–284 were reserved
before execution after732 canonical/branch/retained source metadata checks;
no recorded overlap. Eight targeted A3 tests passed with zero game frames.
The additional inherited retention suite has four fixture-import errors because
its mocked runtime lacks A3 constants; two mailbox tests pass. Frozen source
unchanged; actual isolated Python denial checks precede learning in supervisor.
Selected4251 runtime files, interpreter/package identities and current app CLI
are pinned. This is a selected closure, not a complete OS/dependency proof.
One-shot launchd wrappers own learning/freeze/finals, awake protection and token
collection; no automatic retry/model substitution. Three independent final
panels, one learner per game, concurrent CPU contention and versioned CLI/control
contracts limit comparisons to descriptive results. Policy censors stay explicit.
Evidence: `research/jaxatari/coordination/a3-three-games-20261002/`.
All three learners started23:20:22 Berlin on2 October; learning deadline
01:20:22 Berlin on3 October, then automatic final evaluation. Actual python/python3
sandbox denials passed; all4251 selected files match prepared and supervisor
snapshots. All learner/supervisor/wrapper/awake processes alive; successful native
commands recorded for each game. Startup evidence: `startup-audit.json` above.


## King Kong v4.1.2 GPT-6.1-Sol/xhigh learner started — 2 October 2026

User requested a fresh independent King Kong v4.1.2 GPT-6.1-Sol/xhigh learner.
New adapter branch kingkong-v4.1.2-20261002 pins source 59d9c15,
based on shared v4.1.2@48319d1. Only the unchanged King Kong sensor, manual,
schema and compact action mapping were imported from bf18096; no policy,
findings or history. Original v4.1.2 templates/broker/evaluator/supervisor retained.
Run `jaxatari-kingkong-v412-gpt61-sol-xhigh-20261002-01` receives a fresh 15-file capsule,
empty MEMORY.md, 7,200 seconds / 1M learning frames, CPU, sticky0, repeat4,
v4-split-first, no startup NOOP, reusable development pool 0–23 and original
memory/model/repair/instrument tools. Final seeds 100001205–100001224 are
reserved unused after 325 retained metadata/branch records checked.
35 tests: 32 passed, 3 optional isolation tests skipped. Bounded compatibility
smoke: 72 diagnostic frames on public seed 0; no policy search or final episodes.
Selected 4279 files, interpreter, package versions and app CLI pinned;
this is a selected runtime snapshot, not a complete OS/dependency proof.
One-shot launchd owns learning/final evaluation, awake protection and token
collection. Failures preserved without automatic retry/model substitution.
Separate panels and one learner per scaffold; A2 sticky/fold differences and
concurrent CPU contention prevent causal scaffold ranking. King Kong reports
raw returns; no normalization reference invented.
Learner started 15:57:06 Berlin; deadline 17:57:06 Berlin,
followed by automatic final evaluation. Actual python/python3 sandbox denials
passed, all pinned files unchanged; 4 completed native CLI commands.
Startup evidence: `research/jaxatari/coordination/kingkong-v412-gpt61-20261002/startup-audit.json`.
Evidence: `research/jaxatari/coordination/kingkong-v412-gpt61-20261002/`.

## King Kong A2 GPT-6.1-Sol/xhigh learner started — 2 October 2026

User requested a fresh King Kong A2 learner with GPT-6.1-Sol/xhigh.
Run `jaxatari-kingkong-a2-gpt61-sol-xhigh-20261002-01` pins the same A2 source ae47b81 as the completed
5.6-Sol/xhigh King Kong run; no policy, findings or conversation inherited.
Fresh six-file capsule; 7,200 seconds / 1M learning frames, CPU, sticky .25,
repeat four, no startup NOOP and protected A/B folds retained.
Fresh final seeds 100001185–100001204 reserved unused after 320
retained metadata/branch records checked. Twelve synthetic checks passed,
zero diagnostic frames. Selected runtime includes 4247 pinned
files, interpreter and package versions; app CLI identity pinned separately.
One-shot launchd wrapper owns learning/finals, awake protection and tokens.
Raw returns and null HNS retained for unavailable King Kong reference.
New failure is preserved without automatic retry. Distinct panels, one learner
per model and the newer CLI limit model comparisons to descriptive results.
Learner started 14:17:50 Berlin; deadline 16:17:50 Berlin,
followed by automatic final evaluation. Actual python/python3 sandbox denials
passed, all pinned files unchanged; 10 completed native CLI commands.
Startup evidence: `research/jaxatari/coordination/kingkong-a2-gpt61-20261002/startup-audit.json`.
Evidence: `research/jaxatari/coordination/kingkong-a2-gpt61-20261002/`.

## Local Focus dashboard implemented — 1 October 2026

User selected the Focus interface and requested a minimal read-only dashboard.
Implementation `feat/run-dashboard-20261001@2367304` adds a Python standard-library
HTTP server and static UI; no build, packages or dashboard database. Start and
maintenance instructions: `tools/run_dashboard/README.md` on that branch;
validation: `research/maintenance/run-dashboard-20261001/RESULT.md`.
Implementation worktree: canonical repo `.local/run-dashboard/`.
Local session server: `http://127.0.0.1:8765`, with process/log pointers in
`.local/run-dashboard-server.json`. It is not a login service.
Existing JAX/OCAtari run files provide phase, learning budgets, available tests,
final progress and events. Fifteen synthetic checks and desktop/mobile browser
inspection passed; discovery found 95 runs. Sample RSS ~17 MiB, warm requests
~2–30 ms; not a performance guarantee. Large compressed histories stay closed,
so archived development scores can be unavailable. Tokens/game images deferred.
Zero simulator steps, learner launches, seed reservations or panel consumption;
no frozen run/runtime modifications. Main ledger records maintenance only.

Continuation on 2 October adds a local multiword run search with no extra
requests or dependencies; search/focus survives polling, archived matches
expand automatically. Browser checks at 1100/360px passed; 95 runs detected,
none active at this observation. Original validation scope remains below.

Later on 2 October, user requested a conceptual learning-first Focus view and
small permanently looping game previews. Bundled 52 unchanged upstream docs
GIFs with license; only selected game's non-clickable image animates, cached
for one day. All nine known games covered. Sixteen synthetic tests and normal
desktop/mobile browser checks passed. Observed 96 runs, one active King Kong;
earlier counts retain their historical scope. Only dashboard server restarted.
Analysis `research/maintenance/run-dashboard-20261001/LEARNING_VIEW.md` defines
tested policy chronology and score distributions, best/failure/final upper-median
videos, successful historical comparisons and future scaffold composition.
Learning-view redesign and policy replay export are proposed, not implemented;
documentation GIFs are illustrative, not learned-policy recordings. Zero new
game frames, learner launches, reservations or panel consumption.


Read-only feasibility audit on 2 October, dashboard branch@6a55957:
`research/maintenance/run-dashboard-20261001/FEASIBILITY.md` checks current
King Kong A2 and retained Seaquest A2/Frostbite v4.1.2/OC Donkey Kong metadata.
Existing King Kong scores were hidden by a dashboard status-format mismatch;
18/18 sampled completed tests join to candidate identities. Score distributions,
test chronology and successful historical comparisons need dashboard adapters,
not new learner runs. JAX development object/action histories support schematic
views; checked final workers retain summaries but no images/actions. True videos
need bounded capture or a separately declared replay. Broker episode reports,
optional learner selection/case labels and supervisor final capture are proposed
for future runs. No runtime/dashboard code changed, no simulator steps, no
archive inflation, no policy changes and no panel consumption in this audit.


Sidebar continuation on 2 October: dashboard code@22c1c06 adds 38x50px looping
GIFs to visible expanded run rows; cached image nodes are reused across polling,
search and scroll, rather than eagerly animating all discovered runs. Backend
unchanged; only browser reload required. Sixteen synthetic checks passed and
browser verification covered animated previews, search/run switching, five/six
mounted desktop images among 96 runs, and a 360px layout without page overflow.
Evidence and design preferences: dashboard branch@6b49861,
`research/maintenance/run-dashboard-20261001/RESULT.md` and `LEARNING_VIEW.md`.
User selected Kurvenfokus: best comparable test median prominent, latest smaller;
historical views prioritize same-model scaffold/baseline comparison, same-scaffold
model comparison, and optional matched baseline-relative scaffold effect per model.
Updated conversation mockups use illustrative values; learning-view adapters and
true policy videos remain proposed. No new frames, runs, runtime changes or panel
consumption. A later browser snapshot observed no active runs; prior snapshots
keep their original scope.

Learning-first implementation on 2 October: dashboard branch@4719eac now shows
comparable development-test curves, best/latest medians and recorded policy hashes.
All three historical views are embedded responsively, with the current run bold:
same-model scaffold comparison, same-scaffold model comparison, and matched
baseline-relative scaffold effects per model. Successful complete final panels
only; missing/unequal documented contracts never produce percentage comparisons.
Failed learners/finals remain red for acknowledgement, accepted/budget stops stay
eligible. Focus removal writes only local dashboard preferences; run files remain
unchanged. Three older interrupted entries hidden at user request; newest three
Ms. Pac-Man entries remain for testing. Orange learning, green completion, red
interruption/failure. All 25 synthetic tests and JS/desktop/mobile checks passed.
Evidence: dashboard branch RESULT.md, LEARNING_VIEW.md and tools README above.
No chart dependencies/build, simulator frames, new learners, seed reservations,
panel consumption or frozen-runtime changes. Policy videos/tokens remain deferred.
Earlier proposed-only and run-count snapshots retain their historical scope.

English interface continuation on 2 October: dashboard branch@e2110b0 translates
all visible/accessible copy and generated event/error messages. British English
number/date formatting, explicit Berlin time retained. Identifiers and original
logs remain verbatim. 25 existing tests and desktop/360px browser checks passed;
no dependencies, learner/runtime changes, game frames or panel consumption.
Evidence: dashboard branch RESULT.md and tools/run_dashboard/README.md.

Game catalog continuation on 2 October: dashboard branch@0365fac adds Recent
runs / Games, all 54 registered JAXAtari games, name/latest ordering, all-game
Focus and game analysis. Contract-separated matrices/history, three comparisons,
initial Agent57/ALE and retained ESBM/JAXAtari references, further-method
placeholders and run tiles. Missing references remain missing; different
environments/limits preclude matched paper ratios. 26 tests plus JS/desktop/
360px browser checks passed. Summary-only polling for games; no dependencies,
learner/runtime changes, frames, reservations or panel consumption. Evidence:
dashboard RESULT.md, catalog.json and tools/run_dashboard/README.md.

Scaffold-only overview correction on 2 October: dashboard branch@b7196f8 limits
Games to the nine verified scaffold games, retaining prepared games without visible
runs. Full catalog remains reference data; discovered runs also establish scaffold
availability before dismissal filtering. 26 tests, JS and live browser verification
passed. Dashboard-only restart; zero frames, learners, reservations, panel consumption
or frozen runtime changes. Evidence: dashboard RESULT.md and README.md.

Polling/video UI continuation on 4 October: dashboard branch@4328cc8 retains
window/sidebar coordinates on telemetry redraws. Explicit game/run selection
still reveals its heading. Browser verified stable page/list positions across
polls. Completed-run replay status/player reads a cached bounded local manifest;
ready fixed-path MP4s stream with seek ranges, no preload or HTTP simulation.
Playing final panel stays attached: actual FrostbiteA3.1 playback0.628→47.928s
and page y804 persisted across updates. 28 backend plus JS checks passed.
Dashboard-only restarts; UI maintenance consumed zero frames/panels and changed
no frozen learners. Separately user-authorised video export is still in progress
under canonical dashboard_video_viewing_20261004 reservation; current manifest
in .local/run-dashboard-media/ records actual readiness, failures and identity
limitations, not a claim that all historical runs have videos. Evidence: dashboard
RESULT.md, README.md and media manifest.

Video export continuation on 5 October: dashboard branch@e82863e adds the bounded
resumable offline exporter and four representative-selection checks.37 complete
videos are verified at this snapshot;18 reconstructible entries are still queued
or rendering, including long original guard-censored episodes.25 older entries
are unavailable:22 historical interpreters removed/changed,3 source/asset pins
changed. These are declared viewing replays of already-consumed upper-middle
final seeds, never original footage or fresh performance results. Exact recorded
returns, decisions/native frames and outcomes must match for JAX; OCAtari matches
its retained steps/outcome/deaths and explicitly lacks historical native-frame
parity. Pin checks run before/after playback. Single worker,nice19,immutable
observer snapshot,original guards,7200s wall cap,20GiB total/512MiB per video.
No learner/supervisor changes; media local under .local/run-dashboard-media.
Initial observer metadata/import/publication failures retained; successful pending
encodings recovered without repeating gameplay.32 Python tests and existing JS
checks passed. Evidence: dashboard research/maintenance/run-dashboard-20261001/
VIDEO_EXPORT.md and media manifest. These counts are a historical progress
snapshot; consult manifest for actual completion. Deliberate seed reuse was
reserved on main44bf339 before any gameplay.

Final video audit on 5 October: dashboard branch@2367304 finished all80 initial
entries:55 complete verified H.264 viewing replays,25 exact historical runtimes
unavailable (22 removed/changed interpreters,3 source/asset hash drift). Zero
queued/running/failed video jobs remain. All available raw counter parity fields,
media hashes/sizes and encoded frame counts passed;304,562,567 video bytes total.
Both full200,000-decision capped episodes,all3 OCAtari finals and both supplemental
JAX evaluations are represented. Actual viewing reuse:4,221,111 exact JAX native
frames; OCAtari ending native frame counters sum20,712,reported separately because
historical native counts were absent. Original results/panels/policies unchanged,
no new learner or fresh evaluation; unmatched runtimes never silently substituted.
Source-import retries used zero game frames;2 early completed encodings recovered
without repeating gameplay.32 Python tests and JS checks passed. Complete per-run
scope/hash/censor/unavailable evidence: dashboard branch
research/maintenance/run-dashboard-20261001/VIDEO_EXPORT_AUDIT.json and VIDEO_EXPORT.md.
Media/raw replay evidence remain local in .local/run-dashboard-media/.

## Seaquest Sol policies audited offline — 1 October 2026

User treats completed gameplay as successful even when a result-summary/HNS
lookup fails. Audit selects both completed GPT-6.1-Sol runs and fresh 5.6-Sol
A2 from 1 October (matching A2 source 0bc4302). Frozen policy hashes and sixty
natural final summaries verified; means 287,933.5 / 85,403 / 4,265. Archived
public histories for those exact policies: four A2-6.1, ten v4.1.2-6.1 and
twelve A2-5.6 development episodes, with guards explicit. A2-6.1 combines
moving-diver interception, torpedo-aware collision costs and patrol forecasts;
v4.1.2-6.1 has verified surface repairs but an unsolved bobbing-shark case;
5.6 is largely reactive. Behavioral counts are development-only, not finals.
Zero new native frames, simulator calls, reservations or panel consumption.
Policies unchanged; distinct panels/control/development protocols preclude
causal ranking. Evidence, copied policies and reproducible offline extractor:
`research/jaxatari/analyses/seaquest-sol-policies-20261001/`.

## Fresh Frostbite v4.1.2 GPT-6.1-Sol/xhigh replacement learner started — 1 October 2026

User explicitly requested a new independent replacement for the model-capacity
failure in `jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-01`. That attempt,
its eligible policy, twenty consumed finals (mean 5,611) and error remain preserved.
New run `jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-02` uses the same
frozen v4.1.2 source 48319d1 and app CLI, 7,200 seconds / 1M learning frames,
fresh 15-file capsule, empty initial memory and no inherited policy/findings.
Original sticky0, repeat4, development pool0–23, v4-split-first and no startup
NOOP retained. New final panel 100001165–100001184 reserved unused after
314 retained metadata files checked. All 4,273 pinned files still match the prior
runtime snapshot; 31 prior synthetic checks reused on the unchanged source.
One-shot launchd lifecycle, awake protection and token collection retained.
A new failure is preserved without an automatic retry or model substitution.
Learner started 16:24:18 UTC (18:24:18 Berlin); deadline 18:24:18 UTC
(20:24:18 Berlin), followed by automatic final evaluation. Actual python/python3
sandbox proofs passed; all 4,273 pinned files unchanged. Native commands succeed.
Startup evidence: `research/jaxatari/coordination/v412-frostbite-replacement-20261001/startup-audit.json`.
Evidence: `research/jaxatari/coordination/v412-frostbite-replacement-20261001/`.

## Four-game A2/v4.1.2 GPT-6.1-Sol/xhigh final snapshot — 1 October 2026

All eight 20-seed final panels completed and are consumed; no associated learner,
supervisor or awake process remains. Last v4.1.2 final finished 17:20:53 Berlin.
A2 / v4.1.2 raw means: Donkey Kong 23,785 / 66,200; Seaquest 287,933.5 / 85,403;
Kangaroo 121,100 / 716,600; Frostbite 156,474.5 / 5,611. Kangaroo v4.1.2 is censored
on all 20 episodes and has no complete-episode mean; A2 Frostbite has six censors.
Frostbite v4.1.2 learner exited 1 after 329,259 frames due model-capacity failure;
its eligible frozen policy still completed 20 natural finals. No complete token
usage event exists for that attempt; other learners exited 0 and tokens reported.
All selected pinned runtime files match post-run snapshots and frozen policies
are unchanged. Distinct panels, single learners, sticky/projection/seed/development
protocol differences and CPU contention prevent causal scaffold ranking.
Complete metrics, failures, runtime scope, usage and source identities:
`research/jaxatari/coordination/v412-gpt61-four-games-20261001/FINAL.md` and
`research/jaxatari/coordination/v412-gpt61-four-games-20261001/final-report.json`.
Older launch/live snapshots below retain their historical scope.
## New Donkey Kong v4.1.2 GPT-5.6-Sol/xhigh replicate cancelled — 1 October 2026

User noticed the existing completed 28 September GPT-5.6-Sol/xhigh Donkey Kong
v4.1.2 result (mean 82,100, twenty natural finals) and explicitly requested aborting
only the newly started replicate. New run jaxatari-donkeykong-v412-sol-xhigh-20261001-01
started 18:12:49 Berlin and was stopped at 18:22:27 Berlin after 31,040 charged
native frames. Its launchd job is unloaded and all captured descendants are gone.
No final evaluation/result was produced. Original capsule, private events and
pre-cancellation status snapshots remain preserved. Final seeds 100001145–164
remain reserved unused and must not be reused. Existing completed runs are intact.
Evidence: `research/jaxatari/coordination/v412-donkeykong-sol56-20261001/cancellation.json`.

## Four fresh v4.1.2 GPT-6.1-Sol/xhigh learners started — 1 October 2026

User authorized Kangaroo, Donkey Kong, Frostbite and Seaquest. Each receives
7,200 seconds / 1M native learning frames and only a fresh sanitized 15-file
capsule. Pinned sources: 48319d1 (Kangaroo/Frostbite), 0cafd39 (Donkey Kong),
3582b96 (Seaquest). Current v4.1.2 development pool 0–23, sticky zero, repeat4,
v4-split-first seed mapping and no startup NOOP retained. Fresh 20-seed panels:
100001065–84 / 100001085–104 / 100001105–124 / 100001125–144, respectively.
294 retained metadata files were checked before reservation; panels are unused.
All runnable synthetic checks passed (31/31 core, 33/33 Seaquest); three optional
isolated checks per source skipped. Actual sandbox checks run before learning.
launchd-owned one-shot wrappers supply awake protection and token collection.
All four started 13:44:28 UTC (15:44 Berlin); deadline 15:44:28 UTC
(17:44 Berlin), then automatic final evaluation. Actual python/python3 sandbox
denials passed; all 4,273–4,278 pinned files per run are unchanged. Live learners
and launchd-owned supervisor/awake processes verified; native commands succeed.
Startup evidence: `research/jaxatari/coordination/v412-gpt61-four-games-20261001/startup-audit.json`.
Historical Frostbite v4.1.2 used earlier protected folds; this run uses the current
shared development pool. A2 comparisons also differ in sticky actions and public
observation/seed contracts; independent panels and CPU contention are explicit.
Evidence and authoritative live-status paths:
`research/jaxatari/coordination/v412-gpt61-four-games-20261001/`.

## A2 live outcome snapshot — 1 October 2026, 15:36 Berlin

Both new 5.6-Sol/xhigh runs completed 20 natural finals: Frostbite mean 4,465;
Seaquest 4,265. Of the four 6.1-Sol/xhigh A2 runs started manually at 14:26 Berlin,
Seaquest completed 20 natural finals, mean 287,933.5. Frostbite completed its
20-seed panel, mean 156,474.5 including six decision-guard censored episodes;
14 natural episodes have conditional mean 158,108.57. All completed runs report
unchanged frozen runtime/policy and zero failed episodes. Donkey Kong still
learns (~507.5K frames; deadline 16:26 Berlin). Kangaroo completed 20
natural finals with mean 121,100; its runtime and policy are unchanged.
Token manifest format was repaired; retained CLI usage now collected successfully.
Original collector failure logs/lifecycle remain preserved; game results unaffected.
These are single-run descriptive model comparisons on distinct panels, not causal
estimates. Live status and consumed-panel details:
`research/jaxatari/coordination/a2-gpt61-four-games-20261001/current-status-20261001.json`.

## Four A2 GPT-6.1-Sol/xhigh learners started manually — 1 October 2026

The scheduled 13:55:52 Berlin start did not occur. User explicitly requested
immediate manual dispatch and deletion of that heartbeat; deletion is confirmed.
Seaquest, Frostbite, Donkey Kong and Kangaroo fresh A2 learners all started at
12:26:33 UTC (14:26:33 Berlin); learning deadline 14:26:33 UTC (16:26:33 Berlin).
Each receives 7,200 seconds / 1M native learning frames, a sanitized six-file
capsule and its previously reserved 20-seed panel (100000925–100001004 across
four disjoint panels). Original A2 sticky .25, repeat four and A/B folds retained;
no inherited policy/findings or memory instrumentation. Source 0bc4302 remains
pinned for Seaquest/Frostbite/Kangaroo; Donkey Kong uses matching A2 99dd673.
All four actual python/python3 sandbox denials passed and all 4,243 / 4,251
pinned runtime files remain unchanged. Model tool commands execute successfully.
One-shot launchd supervisors own learning, freeze/final evaluation, awake
protection and token collection. Panels remain reserved unused until evaluation.
Concurrent CPU runs may contend with the existing A3 Donkey Kong learner.
Exact startup status, frames, proofs and process IDs are in
`research/jaxatari/coordination/a2-gpt61-four-games-20261001/manual-start-audit.json`.

## A3 baseline: Kangaroo and Donkey Kong learning — 1 October 2026

User-requested A3 is A2 with sticky probability zero; repeat4, initial seed split,
zero startup actions, six-file public capsule, history, fold protocol and final
policy interface remain unchanged. No memory/model/repair directives or restore.
GPT-6.1-Sol/xhigh implementation agent committed `jaxatari-baseline-A3@570687a`;
eight targeted synthetic tests passed, zero native game frames. Fresh Kangaroo
and Donkey Kong learners use GPT-6.1-Sol/xhigh, 7200 seconds / 1M frames, each
with a separate 20-seed final panel (100001005–24 and 100001025–44).
Both learners passed sandbox preflight and started at 11:16:31 UTC; learning
deadline 13:16:31 UTC (15:16 Berlin), then automatic final evaluation.
One-shot launchd supervisors own learning/freeze/final evaluation. Design,
reservations and authoritative live-status paths:
`research/jaxatari/coordination/a3-kangaroo-donkeykong-20261001/`.
Source base is Donkey Kong A2 99dd673; earlier model and panel differences mean
comparisons with existing A2 results are descriptive, not a paired ablation.


## Fresh A2 Frostbite and Seaquest started — 1 October 2026

User authorized GPT-5.6-Sol/xhigh for both games, 7,200 seconds / 1M native
learning frames each, frozen original A2 source 0bc4302. Fresh six-file capsules,
no policy/findings or memory instrumentation. Separate 20-seed final panels:
Frostbite 100000885–100000904; Seaquest 100000905–100000924. Original sticky .25,
repeat four and A/B validation folds retained. Ten synthetic checks passed,
no diagnostic game frames; actual sandbox preflight occurs before learning.
Both fresh learners started 11:08:17 UTC (13:08 Berlin), deadline 13:08:17 UTC
(15:08 Berlin). Actual python/python3 sandbox denials passed; all 4,243 pinned
files per run remain unchanged. Model tool commands completed without errors.
One-shot launchd supervisors own freeze/final evaluation and awake protection.
Preferred future model is GPT-6.1-Sol/xhigh; later runs are not dispatched here.
Evidence: `research/jaxatari/coordination/a2-frostbite-seaquest-20261001/`.

## All JAXAtari A2 outcomes reconciled — 1 October 2026

Fourteen A2 attempts: nine completed summaries, one Seaquest evaluation with 20
natural episodes but a failed HNS lookup, and four failures before final evaluation.
No A2 learner remains active. All ten evaluated panels are consumed; four failed
final reservations remain unused and cannot be reused. Older launch/preparation
snapshots below retain their original scope; the shared registry is reconciled.
Raw means include Frostbite 5,548.5; Seaquest 4,485.5 (reconstructed from retained
episode records); Kangaroo 7,320; King Kong 736.25; Donkey Kong 35,170 (5.6-Sol)
and 7,590 (6-Sol); Ms. Pac-Man 4,429.5 (5.6-Sol), 8,779.5 (6.1-Sol/xhigh),
7,244.5 (6.1-Sol/medium) and 2,646.5 (6-Luna/max). Ten attempts have complete
CLI usage events; four lack numeric token totals. Frostbite was memory-instrumented;
source/game/CLI and distinct-panel differences preclude causal model comparisons.
Seaquest has no original result.json or retained unchanged-runtime summary assertion.
Complete run IDs, raw/median/IQM/HNS, frames, token/cache/reasoning totals and
source paths: `research/jaxatari/analyses/a2-all-runs-20261001/report.json`. No new gameplay.

## Ms. Pac-Man v4.1.2 matrix restarted — 30 September 2026

All three replacement runs completed with 20 natural final episodes each and
no guard censors. Raw means / HNS: GPT-6.1-Sol/xhigh 12,712.5 / 186.70%;
GPT-6.1-Sol/medium 8,348 / 121.02%; GPT-6-Luna/max 2,338 / 30.56%.
Frozen policies are unchanged. Medium and Luna report full CLI token totals;
xhigh was terminated at its learning time budget (exit -15), leaving an
eligible policy but no complete CLI usage event, so its numeric token total
is unavailable. Separate panels and one learner per setting permit descriptive
comparison only. Interrupted earlier attempts remain preserved. Evidence:
`research/jaxatari/runs/gpt6-v412-restart-20260930/STATUS.md`.

## Ms. Pac-Man v4.1.2 model matrix — 30 September 2026

Three independent learners started on frozen v4.1.2 source:
GPT-6.1-Sol/xhigh, GPT-6.1-Sol/medium and GPT-6-Luna/max. All three
supervisor and learner processes subsequently disappeared without final results;
the raw status files remain stale at "learning". Last charged learning frames:
242,491 / 491,605 / 47,095 respectively. Panels remain reserved unused, and
no complete CLI token usage event was emitted. No final score or model
comparison is available from these attempts. Evidence, run IDs and paths:
`research/jaxatari/runs/gpt6-v412-matrix-20260930/INTERRUPTION.json`.

## Ms. Pac-Man A2 model matrix and Kangaroo v4.1.2 — 30 September 2026

Three Ms. Pac-Man A2 model runs completed, each with 20 natural final
episodes. Raw final means: GPT-6.1-Sol/xhigh 8,779.5; GPT-6.1-Sol/medium
7,244.5; GPT-6-Luna/max 2,646.5. Kangaroo v4.1.2 GPT-6-Luna/max also
completed: 20 natural episodes, raw mean 4,100 and no guard censors. Each run
has 7,200 seconds / 1M learning frames and its own 20-seed panel. CLI token
totals are reported for all four completed runs. Two initial GPT-6.1-Sol attempts failed at zero game
frames owing to CLI model authorization; no usage event was emitted, and their
reserved panels remain unused. The replacement Sol runs used app-bundled CLI
0.159.2, Luna used standalone CLI 0.157.1; comparison is descriptive.
Evidence and token details: `research/jaxatari/runs/gpt6-model-matrix-20260930/STATUS.md`.

## Kangaroo and Ms. Pac-Man v4.1.2 GPT-6-Sol results — 30 September 2026

Both fresh independent runs completed with learner exit code 0 and unchanged
frozen policies. Ms. Pac-Man used 949,450 charged learning frames; all 20
final episodes ended naturally, with raw mean 3,967, median 3,205 and IQM
3,426. Kangaroo used 983,878 frames; all 20 final episodes reached the
200,000-decision guard. Its repeated 945,200 recorded return is censored,
so no complete-episode final score is available. Each run used its own
reserved 20-seed panel, JAXAtari semantic-object observations, sticky 0 and
repeat 4. No ALE-equivalence or cross-game score comparison is claimed.
Evidence: `research/jaxatari/runs/gpt6-v412-pair-20260930/RESULT.md`.

## Donkey Kong GPT-6-Sol pair — 29 September 2026

Fresh A2 and v4.1.2 learners launched with gpt-6-sol/xhigh, 1M frames / 7200s.
Deadlines 13:24 UTC; separate twenty-seed final panels. A2 sticky .25, v4.1.2
sticky 0. Clean capsules, original source versions and isolation checks retained.
Evidence: `research/donkeykong/gpt6-sol-launch-20260929/`. Results pending.

## Donkey Kong v4 zero-sticky reevaluation — 29 September 2026

Frozen v4 policy reevaluation launched on twenty fresh seeds, sticky .25 -> 0.
No learning; original sensor, repeat, seed mapping and episode guards retained.
Reservation, adapter and live evidence pointer:
`research/donkeykong/v4-no-sticky-20260929/README.md`. Results pending.

## Five-paper Atari score and HNS audit — 28 September 2026

Subagent extraction of NUDGE, SCoBots, BlendRL, GRAIL and ESBM records 252
explicit numerical observations across 47 games/variants, with source versions,
pages, uncertainty and provenance. 31 differing-score groups retain protocol
and variant distinctions. External references cover 29 DQN, 25 PPO and 28 human
values; 27 complete human/random pairs permit 151 paper-score HNS calculations.
JAXAtari, modified environments and GRAIL reward/stage comparisons are explicitly
nominal; missing references and unlabelled graph values are not invented.
Workbook formulas passed 728 numeric checks. Literature only: no simulations,
learning runs or panel consumption. Report/data/builders:
`research/atari-paper-scores-20260928/README.md`; workbook:
`outputs/atari-paper-scores-20260928/Atari_Paper_Scores.xlsx`.

## JAXAtari CPU execution verified — 28 September 2026

Standalone fork `c805a3d` with the Application Support assets: all 54 registered
games exercised for reset/step/render/JIT/vmap/scan. 52 strict probes passed;
Beam Rider's timed-out scan passed in isolation; Berzerk's tiny float difference
passes rtol=1e-6/atol=1e-5 (not bit-identical). All eight primary games passed
object/pixel training-wrapper transforms, explicit time limits, and one natural
terminal episode each (57,862 native transitions). Completed upstream suites:
136 passed, 10 skipped, zero failures; larger Frostbite/Montezuma lanes timed out,
but their isolated Gymnasium checkers passed. No blanket full-suite/fidelity claim.

Two API defects remain: ignored `mode`/`difficulty` and incorrect Gymnasium action
labels (Pong reports 18 names for six actions). No upstream source modifications.
4,277 source/asset files and interpreter/harness hashes unchanged. Reused CPU
diagnostics, no policy learning or held-out panels; total frames across pytest
are not fully instrumented. Evidence, harnesses, failed/partial attempts and limits:
`maintenance/jaxatari-system-assets-20260928@a5a6f76`,
`research/jaxatari/maintenance/execution-verification-20260928/RESULT.md`.


## Donkey Kong four independent runs — 28 September 2026

Fresh OCAtari-v0, JAX baseline-A2, v4 and v4.1.2 runs are learning with
GPT-5.6-Sol/xhigh, user-supplied Nintendo manual and separate final panels.
Learning deadlines 18:18–18:19 UTC (20:18–20:19 Berlin); automatic final
validation follows subject to each version's original eligibility gates.
Each has 7200 seconds; JAX additionally 1M native frames, OCAtari no central
frame quota. JAX arms share the new public sensor; v4.1.2 retains sticky=0,
A2/v4 sticky=.25. OCAtari's installed RAM detector has narrower object coverage;
this is not a matched-sensor/simulator comparison. Targeted smoke consumed
128 public-seed diagnostic frames. Four source commits, runtime hashes, exact
reservations and live status paths: `research/donkeykong/launch-20260928/`.


## Reward alignment static audit — 28 September 2026

Two-agent manual/source review covers 13 scaffold games, 10 implemented in used
JAXAtari c805a3d and local origin/dev 0c28283 (25 September; no fetch). Event tables,
source hashes and provenance are retained. Strong findings: Montezuma sword,
amulet and enemy-kill amounts disagree with retained manual; King Kong completion
bonus absent. No fixes to those reward amounts in local dev. Montezuma/Kangaroo
score-triggered lives absent statically; Kangaroo thrown-projectile award and
Frostbite rollover require focused verification. Torch manual contradicts itself;
Bank Heist/Venture lack numeric reference tables. No new ALE parity claim.
All 20 live open upstream issues reviewed; no explicit reward-alignment duplicate,
related physics/interface issues linked. No gameplay, panel consumption, upstream
issues or PRs. Report: `research/jaxatari/analysis/reward-alignment-20260928/README.md`.


## JAXAtari system asset installation — 28 September 2026

Installed a hash-verified copy of the existing local sprites, states and marker
at `~/Library/Application Support/jaxatari` (3,951 files, 105,014,464 bytes).
Standalone JAXAtari `c805a3d` already resolves this location. Maintenance branch
`maintenance/jaxatari-system-assets-20260928` at `6cea6ce` updates both foundry
runtime entrypoints and the supervisor asset fingerprint to use platformdirs.
Eight game constructors passed; no stepping, learning or evaluation was run.
Original local assets and historical experiment branches remain unchanged.
This is a new runtime identity, not a validation of historical freezes or ALE
fidelity. Details and full hash manifest: `research/jaxatari/ASSET_LOCATION.md`
and `research/jaxatari/maintenance/system-assets-20260928/` on that branch.


## Cross-game OCAtari fidelity audit — 26 September 2026

Read-only review covers eight JAX-trained games (Montezuma, Frostbite,
Ms. Pac-Man, Kangaroo, Seaquest, Pong, Asterix, King Kong), plus five games
with ALE/imported-only evidence. Separates replacement assets from original-like
assets; neither is simply rendering on/off. Montezuma's old collision map is
asset-dependent, while later reward/control differences survive original-like
assets. Other games mostly have sensor/action caveats, not controlled physics
or asset A/B evidence. Score differences and censors cannot establish parity.
Proposed next work: isolated pinned asset roots, short event-aligned probes,
RGB/object/native telemetry together, minimal first-divergence regressions.
No new gameplay for this audit. Separate live-viewing replay is not evaluation.
Report/source hashes: research/jaxatari/analysis/ocatari-fidelity-20260926/.

## Montezuma transfer diagnosed and adapted — 24 September 2026

Instrumented replay confirms life loss during death animation triggers premature
recovery near (72,74), then permanent waiting after corridor respawn at (4,74).
Separate public-observation subclass repairs recovery, recognizes stable floor
arrival, and uses diagonal DOWNLEFT/DOWNRIGHT to release at ladder bottoms.
Matched native clone tests isolate the latch; a privileged latch-clearing arm
was diagnostic only and never used in evaluated policy. Original policy and
JAX c805a3d source/assets unchanged. Sensor v3 adds omitted visible inventory HUD.

Selected variant reaches **4,000 on each of three fresh final seeds 9240060–62**,
all censored at 20,000 decisions, identical trajectories; remaining rope stall
at (68,96). Earlier stable-arrival final 9240050–52: 2,800, all censored, retained.
Sticky0/repeat4/12-native-frame startup; no completed-episode score estimate.
JAX sword reward 1,000 vs ALE 100 prevents direct raw-score equivalence.
Eight synthetic checks and frozen hashes pass. Development/diagnosis 90,952
frames (including 928 ALE), two final panels 480,072; total 571,024 native frames.
Reusable development seeds 9240040/41 consumed; 9240042–49 remain reserved-unused.
Coordinator/privileged diagnosis, not independent discovery or full portability.
Evidence: eval/montezuma-jax-transfer-20260924,
research/evaluations/montezuma-jax-diagnosis-20260924/RESULT.md.

## Montezuma JAXAtari transfer diagnostic — 24 September 2026

Frozen scheduled_route runs through a new OCAtari-shaped semantic adapter on
JAXAtari c805a3d with current original-like assets, sticky zero/repeat 4 and
12 native startup NOOP frames. Corrected sensor v2 scored **400**, collected
first key/opened right door and entered next room, then stalled at (4,74).
Seed 9240030 guard-censored at 20,000 decisions/80,012 frames; no completed
score estimate. Sensor v1's three zero-return censors retained (9240020–22,
240,036 frames); bounding-envelope defect corrected before fresh v2 trial.
Total 320,048 frames. Three synthetic sensor tests pass; policy/source/assets
hashes unchanged. Approximate geometry and detector semantics remain; failure
not isolated to physics versus sensor. No policy learning or native changes.
Branch eval/montezuma-jax-transfer-20260924; evidence and reusable wrapper:
research/evaluations/montezuma-jax-transfer-20260924/RESULT.md.

## Montezuma no-sticky with 12 startup NOOP frames — 24 September 2026

Same frozen scheduled_route scored **38,400 in all three natural episodes**,
matching zero-delay return. Exactly 12 native NOOP frames (3 repeat-4 decisions)
before first policy action; public clock includes startup. Both sticky layers
asserted zero. Seeds 9240010–9240012 consumed; 67,926 native frames total;
no errors/censors. Identical deterministic replicates, not broad start robustness.
Policy/runtime/ROM hashes verified unchanged. Evidence on
 eval/montezuma-no-sticky-20260924 at
research/evaluations/montezuma-no-sticky-noop12-20260924/RESULT.md.

## King Kong v4 launched — 24 September 2026

Independent method arm bf18096 on kingkong-v4 restores original v4 prompts,
full tools and research/STOP gates, with exact STOP field names disclosed.
Sensor/manual/dynamics identical to A2 ae47b81; Sol/xhigh, 7200s/1M frames.
Fresh final panel 100000180–199 reserved, supervisor PID 7186. No inherited
policy or findings. Four fold tests/export parity pass; no diagnostic frames.
Evidence: research/jaxatari/coordination/kingkong-v4-20260924/.

## Montezuma OCAtari no-sticky evaluation — 24 September 2026

Unchanged frozen scheduled-route incumbent (source 793a94c; entry 8d3ffe2360fc)
scored **38,400 in each of three natural episodes**, no censors/errors.
Wrapper and native ALE sticky probability asserted zero; action repeat 4,
no randomized starts. Seeds 9240000–9240002 consumed; 68,694 native frames.
All trajectories identical: deterministic reproducibility, not independent
robustness samples or a paired sticky-on effect. Current installed runtime and
ROM hashes retained; policy dependencies verified unchanged. No learning.
Result branch: eval/montezuma-no-sticky-20260924;
research/evaluations/montezuma-no-sticky-20260924/RESULT.md.

## King Kong A2 launched — 24 September 2026

Prepared ae47b81 capsule started at 11:10:09 UTC after standard preflight.
Supervisor 5166, learner 5177; Sol/xhigh, 7200s/1M frames, deadline 13:10:09 UTC.
Panel 100000160–179 reserved-unused at launch; no memory instrumentation.
Supervisor owns automatic final evaluation. Source and capsule unchanged.
Evidence: research/jaxatari/coordination/kingkong-a2-20260924/launch.json.

## King Kong A2 prepared — 24 September 2026

Source ae47b81 adds public King Kong sensor with platforms/ladders, supplied
manual and documented compact actions. Fresh Sol/xhigh capsule, 7200s/1M frames,
not launched. Final panel 100000160–179 reserved-unused. Six synthetic tests and
600 diagnostic frames on public seed 0 pass; actual sandbox preflight at launch.
Raw-return-only reporting supported without HNS lookup failure.
Evidence: research/jaxatari/coordination/kingkong-a2-20260924/.

## Fresh A2 restarts — 24 September 2026

Ms. Pac-Man/Kangaroo fresh Sol/xhigh restarts dispatched from 0bc4302,
7200s/1M frames, no inherited policy or memory instrumentation. Panels
100000120–139 / 100000140–159 reserved. Prior failed runs retained.
Source fixes missing Seaquest/Kangaroo HNS entries before launch; learner
contract and validation gates unchanged. Supervisor PIDs 2081/2088.
Evidence: research/jaxatari/coordination/baseline-a2-restarts-20260924/.

## Seaquest, Kangaroo and Ms. Pac-Man baseline-A2 launched — 23 September 2026

User-authorized fresh Sol/xhigh runs, each 7200s/1M frames. Seaquest/Kangaroo
source 192d70c; Ms. Pac-Man retains prepared 1116e2a. No memory instrumentation.
Panels 100000080–100000099 / 100000100–100000119 / 100000040–100000059.
Seaquest/Kangaroo learning began 18:13:44 UTC; supervisor-owned automatic final.
Six targeted synthetic tests passed, no coordinator gameplay. Concurrent CPU use
is a limitation. Frostbite A2 separately completed with memory instrumentation.
Evidence: research/jaxatari/coordination/baseline-a2-three-launches-20260923/.

## jaxatari-baseline-A2 prepared — 23 September 2026

Frozen implementation 1116e2a on jaxatari-baseline-A2 adds read-only public
trajectory inspection to baseline-A; checkpoint/restore and method helpers remain
blocked. Prompt and 7200s/1M-frame contract unchanged. Fresh Ms. Pac-Man Sol/xhigh
and Frostbite Sol/high capsules prepared, not launched. Final panels
100000040–100000059 / 100000060–100000079 reserved-unused in shared registry.
Six targeted synthetic tests and capsule hashes pass; zero game frames or model
calls. Runtime preflight remains part of later supervisor launch. A runs untouched.
Evidence/start commands: research/jaxatari/coordination/baseline-a2-20260923/.

## jaxatari-baseline-A Ms. Pac-Man and Frostbite launched — 23 September 2026

User-requested implementation b53e682 on jaxatari-baseline-A, derived from
original v4. Six-file neutral English capsules, no inherited policy/findings;
method prompts and public clone/restore/history/replay/prediction tools removed.
Original sensor/dynamics, 7200s/1M frames, single-file policy and A/B folds retained;
research-file/STOP gates disabled. 63 synthetic + five real isolation tests pass,
plus actual Python/source-denial checks for both exports, with zero diagnostic frames.
Fresh Sol/xhigh Ms. Pac-Man and Sol/high Frostbite learners began at 16:00:15 /
16:00:18 UTC; learning deadlines 18:00:15 / 18:00:18 UTC. Supervisor PIDs
15796 / 15834 own budgets, freeze, final evaluation and caffeinate. Separate final
panels 100000000–100000019 / 100000020–100000039 reserved atomically in the shared
registry; unused at startup. No runtime changes or learner guidance after launch.
Package ablation; historical comparisons differ in CLI, panels and stop contract;
concurrent CPU use is a limitation. No independent v4 control launched.
Evidence: research/jaxatari/coordination/baseline-a-20260923/.

## jaxatari-baseline-A design — 23 September 2026

Generic package ablation of original v4: neutral task instructions, no required
memory/world-model/repair/tool-building workflow or research templates; no public
clone/restore, history retrieval, memory replay or prediction scorer. Keep v4
sensor/dynamics, budgets, single-file policy and development-fold access, with
neutral A/B labels. Broker research gates and STOP certification are separated
from the learner scaffold; the proposed matched v4 arm shares a neutral stop rule.
Design and German learner templates only, not an implemented or verified export.
No learner/model calls, game frames, reservations or panel consumption; historical
sources and runs unchanged. Main is the design location, not the runtime base.
Pointer: research/jaxatari/ablations/jaxatari-baseline-A/README.md.

## Full counterexample research manuscript — 21 September 2026

German 17-page manuscript at `jaxatari-scaffold-v4.1.4@53237af`, under
`research/jaxatari/analysis/counterexamples-20260921/paper/`.
Includes operational counterexample definition, CEGIS connection, historical
scaffold/context contracts, three audited cases, HNS tables, three figures,
limitations, proposed controlled follow-up, references and provenance appendix.
Editable Markdown, vector PDF and portable report/evidence bundle retained.
All 17 pages visually checked; 28 copied-source hashes and original block quotes
verified. Selected retrospective evidence, no causal method-effect estimate or
new simulator execution. No learner runs, frames or panel consumption.
Pointer: research/jaxatari/coordination/counterexamples-presentation-20260921/README.md.

## Counterexample case studies prepared for presentation — 21 September 2026

Read-only evidence audit and 10-slide presentation at `jaxatari-scaffold-v4.1.4@64514ec`.
Seaquest's explicit prediction is contradicted; its broad panel includes two
censored candidate episodes. Ms. Pac-Man shows a bundled early repair and a
later mean improvement with the early life loss retained (different trajectories).
Original events, source hashes and selected histories accompany the slides.
Qualitative selected cases, no causal method-effect claim. Zero additional
frames/model calls/panel use; historical runs and shared registry untouched.
Pointer: research/jaxatari/coordination/counterexamples-presentation-20260921/README.md.

## Seaquest continuation completed — 16 September 2026

Final mean **30367 (72.16% HNS)**; 20/20 natural episodes, no errors/censoring.
Panel 2930000–2930019 consumed. Frozen policy 880c6003835d verified unchanged;
no fallback. Voluntary early stop, exit 0; approximately 73m28s including archival.
15,742,451 new frames + 11,205,043 parent = 26,947,494 / 100M cumulative.
New time allowance was 7200s; about 46m32s remained. Artifact continuation, not
an independent replication. No extra evaluation or automatic restart.
Evidence: research/jaxatari/coordination/seaquest-v414-continuation-20260916/RESULTS.md
(on run branch: research/jaxatari/runs/jaxatari-seaquest-v414-cont-sol-xhigh-20260916-01/RESULTS.md).

## Simple JAXAtari launcher and status entry — 16 September 2026

Implementation: `jaxatari-scaffold-v4.1.4` commit `2d418ba`.
Use `python3 research/jaxatari/scaffolds/prepare.py start|continue|status`
from that checkout; its README documents the three commands. Runtime parameters
are separate from cached source snapshots; existing frozen runs stay unchanged.
Shared `.local/jaxatari/run-registry.json` now owns standard-launch reservations
in the exclusive namespace >=100000000 under a file lock. Bootstrap added only
51 legacy path references after consulting the ledger and 176 retained configs/
reservations; no report migration, new panel reservation or game execution.
Ledger contains the permanent routing pointer. Routine starts use the register;
reconcile only external/new imports, never recreate an empty missing register.
Supervisor-bound caffeinate covers new runs through final evaluation. Existing
scaled history quota and minimal isolated load/reset check remain; no connection
retry or process-resume machinery. Compact status reports raw/HNS separately for
development/final, frames, deadlines, disk and process-tree RSS. The current
15-minute monitor now uses that entry and reads details only when actionable.
Two existing contract checks and temporary concurrency/continuation/failure/status
smokes passed; caffeinate lifetime checked. No new permanent tests or learners.
Full real-learner launch was intentionally not exercised without a new-run request.

## Seaquest artifact continuation started — 16 September 2026

Started 2026-09-16T11:24:45.186151+00:00; new learning deadline 2026-09-16T13:24:45.186151+00:00.
Sol/xhigh, 88,794,957 remaining frames plus 11,205,043 parent frames (100M cumulative).
Own development artifacts only; initial confirmed candidate explicitly installed and isolated-load/reset checked.
Private immutable initial fallback exists; final load failure is preserved and fallback use labeled.
Live broker call and actual source-denial checks verified, new context 01a0a9f6-5edd-7f03-9af5-3db3b3b6daa3.
Supervisor 16414, learner 16432; final panel 2930000–2930019 reserved/unused.
Existing 15-minute chat monitor reactivated; host/app delays can postpone checks.
Evidence: research/jaxatari/coordination/seaquest-v414-continuation-20260916/launch.json.

## Seaquest artifact continuation reserved — 16 September 2026

User-authorized continuation of attempt-03: 88,794,957 remaining native frames
after 11,205,043; new 7200-second window, Sol/xhigh. Same own development artifacts only;
no final data, other runs or opaque checkpoint state transferred. Initial candidate 4ddd92d72cb0
selected from prior adaptive development; not an independent run. Verified initial fallback retained
if final packaging/loading fails. Fresh panel 2930000–2930019 reserved and unused.
Source 4e54e44, prepared 2265d36; six focused checks plus actual isolated policy preflight passed.
Evidence: research/jaxatari/coordination/seaquest-v414-continuation-20260916/.

## Seaquest 100M attempt-03 ended without a valid final score — 16 September 2026

11,205,043 learning frames; connection/request timeouts, supervisor SIGTERM/deadline.
All 20 final attempts failed loading policy.py: baseline import absent from frozen bundle.
No final returns/HNS. Panel 2920000–2920019 retained as attempted/failed before reset,
not silently made fresh. Separate adaptive 24-seed candidate: 21695 (51.51% HNS),
24 natural episodes, not selected final. No quota failure or new gameplay for audit.
Delayed monitoring/shutdown times recorded; cause remains unresolved. No further automatic restart.
Evidence: research/jaxatari/coordination/seaquest-v414-100m-restart-20260916/attempt-03-RESULTS.md.

## Seaquest v4.1.4 100M learner started — 16 September 2026

Fresh Sol/xhigh learner started at 2026-09-16T02:44:43.135118+00:00; learning deadline 2026-09-16T04:44:43.135118+00:00.
Broker confirms 100,000,000 native learning frames; unchanged 7200-second ceiling.
History quota now scales to 50 GiB. Chat heartbeat every 15 minutes: seaquest-100m-neustart-kontrollieren.
Actual sandbox/source-denial proof and successful learner broker call verified.
Supervisor 11603 owns freeze and hidden final evaluation; panel 2920000–2920019
is reserved and unused at launch. Source fa885d2, fresh context 01a0a81a-392a-7982-9276-e251c8e9f6c8.
No previous learned policy/findings supplied. Initial progress does not guarantee completion.
Evidence: research/jaxatari/coordination/seaquest-v414-100m-restart-20260916/attempt-03-launch.json.

## Seaquest 100M attempt-02 interrupted; one replacement reserved

Model capacity failure ended learning with exit 1 at 2026-09-16T02:35:30.133924+00:00;
7,293,411 frames used. Last saved experimental candidate: 5119.5 (12.03% HNS),
20 natural final episodes. This is not a learner-selected final policy; panel 2910000–2910019 consumed.
History cap did not stop learning. One fresh attempt-03 reserved with identical source/model/budgets
and capsule manifest; final panel 2920000–2920019. No learned artifact transfer.
Evidence: research/jaxatari/coordination/seaquest-v414-100m-restart-20260916/attempt-03-plan.json.

## Seaquest v4.1.4 100M learner started — 16 September 2026

Fresh Sol/xhigh learner started at 2026-09-16T01:51:59.780865+00:00; learning deadline 2026-09-16T03:51:59.780865+00:00.
Broker confirms 100,000,000 native learning frames; unchanged 7200-second ceiling.
History quota now scales to 50 GiB. Chat heartbeat every 15 minutes: seaquest-100m-neustart-kontrollieren.
Actual sandbox/source-denial proof and successful learner broker call verified.
Supervisor 9337 owns freeze and hidden final evaluation; panel 2910000–2910019
is reserved and unused at launch. Source fa885d2, fresh context 01a0a7e9-f461-74e3-a922-4f18933f8ce0.
No previous learned policy/findings supplied. Initial progress does not guarantee completion.
Evidence: research/jaxatari/coordination/seaquest-v414-100m-restart-20260916/launch.json.

## Seaquest v4.1.4 100M run reserved — 16 September 2026

User-authorized fresh learner: 100M native learning frames, unchanged Sol/xhigh
and 7200-second time limit, development 0–23. New fresh final panel 2910000–2910019
reserved and unused. Source fa885d2, prepared e129f8b; branch
seaquest-v4.1.4-100m-restart. Frame budget 100M; history quota 50 GiB; prior runs remain frozen.
No previous learned artifacts supplied. Evidence: research/jaxatari/coordination/seaquest-v414-100m-restart-20260916/.

## Seaquest v4.1.4 100M learner started — 16 September 2026

Fresh Sol/xhigh learner started at 02:26:40 Berlin, learning deadline 04:26:40.
Broker confirms 100,000,000 native learning frames; unchanged 7200-second ceiling.
Actual sandbox/source-denial proof and successful learner broker call verified.
Supervisor 6940 owns freeze and hidden final evaluation; panel 2900000–2900019
is reserved and unused at launch. Source bd36498, fresh context 01a0a79b-d872-7b22-b7be-21d82d03cfb8.
No previous learned policy/findings supplied. Initial progress does not guarantee completion.
Evidence: research/jaxatari/coordination/seaquest-v414-100m-20260916/launch.json.

## Seaquest v4.1.4 100M run reserved — 16 September 2026

User-authorized fresh learner: 100M native learning frames, unchanged Sol/xhigh
and 7200-second time limit, development 0–23. Fresh final panel 2900000–2900019
reserved and unused. Source bd36498, prepared c4fb2ac; branch
seaquest-v4.1.4-100m. Only frame budget changed; prior runs remain frozen.
No previous learned artifacts supplied. Evidence: research/jaxatari/coordination/seaquest-v414-100m-20260916/.

## v4.1.4 completed: mixed results — 16 September 2026

Both learners and all 20 final episodes/game completed naturally. Frostbite mean
7292 (169.27% HNS), slightly above v4.1.2 7041.5 (163.40%); Seaquest mean 2484.5
(5.75% HNS), below v4.1.2 10163 (24.04%) and v4.1.3 11156.5 (26.41%). Final panels
2700000–2700019 and 2800000–2800019 are consumed. No new evaluation for this report.
Both stopped with roughly 18–19% learning frames unused: Frostbite 39.7 minutes,
Seaquest 18.7 minutes. Intended active-hypothesis workflow only partly evidenced;
no general or causal scaffold improvement established from one learner per variant.
Results/evidence: research/jaxatari/coordination/v414-hypotheses-20260915/RESULTS.md.
Earlier launch/status sections below retain their historical scope.


## Seaquest and Frostbite v4.1.4 learning — 15 September 2026

Two fresh independent Sol/xhigh learners started: Seaquest 21:07:13,
Frostbite 21:07:13 Berlin; learning deadlines 23:07:13 and
23:07:13. Each 7200 seconds/1M native frames, reusable development 0–23.
Actual sandbox/source-denial checks and successful learner broker calls verified.
Source 03b765b; no prior policies, findings or coordinator context supplied.
Supervisor PIDs 3880 (Seaquest), 3881 (Frostbite)
own freeze and the independent final panels. Those panels remain unused at launch.
Initial progress does not guarantee continuation; concurrent CPU limits comparison.
Verified launch identities: research/jaxatari/coordination/v414-hypotheses-20260915/.


## v4.1.4 prepared and two independent runs reserved — 15 September 2026

Source 03b765b builds on v4.1.2: executable pre-observation model forecasts,
closed-loop alternative tests, bounded disagreement search from checkpoints, and
reproducible model cases. Existing broker, learning budget and final isolation remain.
39 tests including real isolated workers and six sandbox exports passed. Fresh
Seaquest and Frostbite Sol/xhigh learners reserved: 7200s/1M frames each; development
0–23; hidden final panels Seaquest 2800000–2800019, Frostbite 2700000–2700019.
No learner started at this preparation commit. No previous policy/findings supplied.
Run sources/capsules frozen. Evidence: research/jaxatari/coordination/v414-hypotheses-20260915/.


## Seaquest v4.1.2/v4.1.3 fresh restarts active — 15 September 2026

User requested both failed attempts restart from scratch. Attempt-02 learners
started at 12:53:54 Berlin; deadlines 14:53:54. Sol/xhigh, 7200s/1M frames each,
unchanged v4.1.2/v4.1.3 runtime and identical sanitized export manifests.
New contexts and run directories; no prior findings/code/history transferred.
Actual sandbox checks and initial public broker status passed. Supervisors
30106 (v4.1.2) and 30107 (v4.1.3) own freeze and final evaluation.
Attempt-01 failures retained: 1120/780 learning frames, no final policy or final
evaluation. Their unconsumed panels are explicitly transferred to attempt-02.
Both old streams logged idle timeouts; underlying cause remains unresolved.
Initial launch checks do not establish continued progress; concurrent CPU limits
comparisons. Old scheduled-start automation remains paused.
Evidence: research/jaxatari/coordination/seaquest-v41-family-20260915/restart-plan-02.json
and v4.1.2/restart-02-launch.json, v4.1.3/restart-02-launch.json.


## Seaquest v4.1.2 and v4.1.3 catch-up started — 15 September 2026

Both user-authorized independent Sol/xhigh runs started at 03:42:13 Berlin,
after the 03:00 scheduled launch did not occur. Learning deadlines 05:42:13;
each 7200s / 1M native frames, reusable development seeds 0–23. Actual sandbox
preflights and fresh learner public broker calls succeeded. Supervisors 28887
(v4.1.2) and 28888 (v4.1.3) own learning, freeze and final evaluation. Same reserved
final panels remain unused at launch; sources/capsules/budgets unchanged.
Old start automation PAUSED; original plan retained, catchup-plan.json records
new authorization. No previous findings injected; concurrent CPU limitation.
Evidence: research/jaxatari/coordination/seaquest-v41-family-20260915/v4.1.2/launch.json
and v4.1.3/launch.json. Scheduler failure cause not established.


## v4.1-family adaptive development pool consolidated — 15 September 2026

Current sources v4.1-ocatari bb5c432, v4.1.2 48319d1, v4.1.3 7ac3a5e share
one reusable pool 0–23, explicit evaluation seeds, paired descriptive results and
no fold consumption/stop semantics. Final hidden evaluation unchanged. Shared
code hashes match; 36 full-suite tests including real isolation pass, plus variant
integration/export checks. No new learners, Atari frames or panel consumption.
Already-started Frostbite variants and Seaquest v4.1 retain their frozen protocol.
Unstarted Seaquest v4.1.2/v4.1.3 preparations were regenerated with this same change;
03:00 Berlin launch plan and existing final reservations preserved. Comparisons
with old runs combine increased active seed access and changed selection protocol.
Evidence: research/jaxatari/coordination/development-pool-20260915/.
Launch identities: research/jaxatari/coordination/seaquest-v41-family-20260915/.


## Seaquest v4.1 active; v4.1.2/v4.1.3 scheduled — 15 September 2026

Fresh Seaquest v4.1 Sol/xhigh learner started at 00:17:12 Berlin; deadline
02:17:12. Supervisor PID 22008, learner context
01a0a1fe-f285-7031-b18d-f6d46e628468. Actual sandbox and broker calls verified.
33 tests and shared binding smoke passed (112 reserved diagnostic frames);
no prior policy/findings transferred. Final panel 2600000–2600019 unused.
Seaquest v4.1.2/v4.1.3 have fresh 15/17-file capsules, source-denial checks
and disjoint final panels. Active one-shot heartbeat
`seaquest-v4-1-2-und-v4-1-3-um-03-uhr-starten` starts both at 03:00 Berlin
on 15 September. Each Sol/xhigh, 7200s/1M frames. Host/app must stay on;
CPU contention limits comparisons. Frostbite runs remain unchanged.
Records: research/jaxatari/coordination/seaquest-v41-family-20260915/.

## Seaquest v4.1 family reserved — 15 September 2026

User requests Seaquest v4.1 now and v4.1.2/v4.1.3 at 03:00 Berlin.
Public binding/projection/manual from seaquest-v4.2 ported without policies or
findings; scaffold tools remain version-specific. Fresh Sol/xhigh, 7200s/1M
frames each. Final panels 2600000–2600019, 2610000–2610019, 2620000–2620019
reserved before execution. Fixed-action diagnostic seed 2630000, max 256 frames.
No learner started yet. Family identities/preparation:
research/jaxatari/coordination/seaquest-v41-family-20260915/family.json.

## Frostbite v4.1.2 and v4.1.3 started immediately — 15 September 2026

User superseded the 03:00 plan. Both independent Sol/xhigh learners started
14 September 22:09:47 UTC (15 September 00:09:47 Berlin); deadlines
15 September 00:09:47 UTC (02:09:47 Berlin). Each has 7200s/1M frames.
Both actual sandbox preflights and fresh learner public broker calls passed.
Supervisor PIDs 21033 (v4.1.2), 21034 (v4.1.3). The 03:00 automation is PAUSED.
Reserved final panels remain unused; no gameplay guidance or findings inherited.
Both supervisors own freeze and final evaluation. Concurrent CPU contention
remains a comparison limitation. Launch records and source identities:
research/jaxatari/coordination/frostbite-v412-v413-20260915/v4.1.2/launch.json
and v4.1.3/launch.json in the same directory.

## Frostbite v4.1.2 and v4.1.3 scheduled for 03:00 — 14 September 2026

v4.1.2 `59f55b6` implements I-02 executable case regression and I-05 model
alternative ranking. v4.1.3 `06540db` builds on it with I-01 transparent
utility/cost case selection and I-03 strategy/coverage exploration. No broker
changes; 132 + 118 new public Python lines. 33/33 and 35/35 tests plus five
actual sandbox exports per variant passed with zero game frames/model calls.
Fresh Frostbite run branches `frostbite-v4.1.2@af84b4c` and
`frostbite-v4.1.3@5290b77` reserve final panels 2500000–2500019 and
2510000–2510019. Both Sol/xhigh, 7200s/1M frames, intended start
15 September 03:00 Europe/Berlin. No inherited policies/findings.
The existing v4.1 learner is unchanged. Pair shares CPU; not a per-idea causal
study. Prepared launch plan and duplicate-safe dispatcher:
research/jaxatari/coordination/frostbite-v412-v413-20260915/README.md.
Active one-shot heartbeat `frostbite-v4-1-2-und-v4-1-3-um-03-uhr-starten`
confirmed; dispatch --check passes. Host/app must remain running.
Neither new learner has started; no final panel consumed.

## OCAtari adoption and open repair ideas rechecked — 14 September 2026

Documentation-only assessment `jaxatari-scaffold-v4.1-ocatari@2c4db1f`
checks runtime 32e89a9 against OCAtari f366745. All selected general tool families
exist; I-02 executable cases and I-05 decision-ranking tests have primitives,
not integrated procedures. I-01/I-03/I-04 selection/exploration/portfolio and
I-06 controlled attribution remain open. I-07 has bounded tools, but CLI omitted
counts and measured context effects remain; I-09 is a later ablation.
No-Restore remains outside scope. Window policy provenance is caller-managed.
Runtime, prompts and the active Frostbite run unchanged; zero additional frames
or panels. Updated assessment/catalogue: research/jaxatari/coordination/ocatari-aligned-v41-20260914/.

## Frostbite JAXAtari v4.1 learning — 14 September 2026

`jaxatari-frostbite-v41-sol-xhigh-20260914-01` started 2026-09-14T21:00:36.813142+00:00; deadline
2026-09-14T23:00:36.813142+00:00 (15 September 01:00 Berlin). Fresh Sol/xhigh,
7200s/1M frames, consolidated scaffold 32e89a9, clean prepared runtime 0fce6f4.
Actual sandbox preflight passed and learner broker status succeeded.
Supervisor 17338 owns freeze and final 20-seed evaluation; panel remains
reserved-unused. Learner context `01a0a1b8-e5dc-7a32-b60c-4a04ba15db7b`; no injected findings.
Run records: `frostbite-v4.1@2b67acd`, research/jaxatari/runs/jaxatari-frostbite-v41-sol-xhigh-20260914-01/.
Main pointer: research/jaxatari/coordination/frostbite-v41-20260914/launch.json.

## Frostbite JAXAtari v4.1 reserved — 14 September 2026

`jaxatari-frostbite-v41-sol-xhigh-20260914-01` is reserved on `frostbite-v4.1@0fce6f4` from consolidated
scaffold `32e89a9`. Fresh Sol/xhigh, CPU, 7200s/1M learning frames; final
seeds 2400000–2400019 reserved, not consumed. No policy/findings inheritance.
Supervisor owns isolated launch, freeze and final evaluation.
Pointers: research/jaxatari/coordination/frostbite-v41-20260914/README.md.

## Balanced JAXAtari v4.1 consolidation — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@32e89a9` unifies default configuration,
public RPC/limit/result/history vocabulary and completed-job storage. Legacy
continuation and repeated installation manifests removed for development;
Git/config identity, policy freeze, reservation and sandbox protections remain.
31/31 tests and five sandboxed exports pass. Synthetic job workloads preserve
histories/accounting with about −1%/+3% median throughput change; no Atari claim.
Production Python 2760→2669, tests/fixtures 1392→878, config 219→33 lines;
286 obsolete check-script lines removed. No games, learners or panels consumed.
Current details: research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.


## Latest harness instructions reviewed — 14 September 2026

Read-only source comparison of Codex 0.154.0, OpenCode 1.18.31 and Pi 0.85.1.
Sol/Luna share an identical bundled base template; catalog defaults and conditional
message blocks differ. OpenCode ships customize-opencode; Pi standard skill loading
is discovery based. Tool descriptions encode behavioral guidance as well as schemas.
Parallel/cancel recommendations preserve external broker authority; no implementation,
model/game calls, panel consumption or live run changes.
Evidence: [source audit and interpretation](research/harness-analysis/2026-09-14/README.md).

## JAXAtari v4.1 unified before freeze — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@4a3b03f` is the current JAXAtari v4.1
development state; no separate .1/.2 version is needed before learner freeze.
One evaluation backend, client-composed probes, prediction helpers in instruments,
four single-use validation folds and optional STOP notes replace duplicate paths
and research gates. Seeds, budgets, public access, restore and isolation remain.
The detailed initial context stays; major shortening is future ablation I-09.
66/66 tests and five sandboxed exports pass; production Python 2993→2760 lines.
No Atari frames, learner calls or panel consumption. Current pointers:
research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.


## Remaining v4.1 design audited — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@c3e4bb0` records a static review of .2 at
8fb4f0b. Main candidates: duplicate evaluation/probe paths, compulsory reference
context and STOP/fold ceremony. Restore, isolation and evidence/accounting remain
justified. Report on that branch: research/jaxatari/scaffolds/DESIGN_AUDIT.md.
Recommendations only; runtime/prompts unchanged, no new tests, learners or panels.


## v4.1 simplified after minimality review — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@8fb4f0b` (4.1-ocatari.2) retains the public tools
with instruments.py reduced 441→211 lines, tests 283→145 lines/21→8 methods and
reference 177→101 lines. Four dataclasses, EventIndex inheritance and duplicate
storage/API/orchestration wrappers removed; ordinary dicts and shared functions.
All 84 tests and five actual sandboxed capsule checks pass. Restore, observation,
budgets and isolation unchanged; no games, learners or panel consumption.
Current pointer: research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.


## Public experiment instruments implemented in v4.1 — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@f82ed4b` (4.1-ocatari.1) implements the adopted
public state search, local contracts/handoffs, matched policy/action and arrival
comparisons, merged event windows and compact pageable evidence with save/load.
Unreached prediction horizons are unknown; helpers use the existing public broker
and charge all steps. Thirteen fresh public files; instrument reference on demand.
All 97 tests passed, plus five actual CLI-sandboxed capsule import/source-denial
checks. No Atari frames, learner calls or panels; failed initial checks retained.
The user clarifies restore is deliberately supplied as an abstraction for
experimentation through simulated world models. This supersedes the earlier
assessment's suggested requirement to avoid reliance on restore. Privileged
diagnosis remains excluded; controls, observation, budgets and final isolation
stay fixed. Automatic case ranking/regression/exploration remain catalogue ideas.
Contract, tools and evidence: research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.


## Public event windows and generalizable repair ideas — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@1d31ac3` records the user's requested adoption
of public event windows (marked, not implemented) and a new repair idea catalogue.
Assessment distinguishes generic find-until-predicate, prediction/contract tests
and bounded evidence views from Atari-specific controllers and death heuristics.
Generality requires separating the core method from object sensors, action sets,
NOOP and exact restore; Atari evidence alone does not establish domain transfer.
Actual CLI/history output paths inspected for context growth; no new token-use
measurement claimed. Runtime/capsule and historical tests unchanged; zero new
learners, native frames or panels. Privileged diagnosis remains excluded.
Documents: research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.


## OCAtari-aligned v4.1 preparation and repair-research assessment — 14 September 2026

`jaxatari-scaffold-v4.1-ocatari@b08e9d3` adds captured multi-file Python
policies, make_policy() factories, action names and source-complete freeze while
retaining the policy sandbox. RUN.md is reduced to 182 words; MODEL/FRONTIERS
are optional. All 76 synthetic/real-worker tests passed, including five fresh
exports; no game frames, learner calls or panels. Based on v4.2 179d639;
historical v4.1 f9a970f is preserved. Public diagnostics, zero sticky actions,
original budget/folds/STOP remain unchanged. Privileged diagnosis and diagnostic-access ablations are excluded at the user's
request. Public instrument ports, perturbations and repair-study design remain
separate work.
The assessment separates empirical counterexample repair, model refinement,
oracle information and full CEGIS; recommends independent learning comparisons
with feedback selection varied at fixed public information access.
The later Seaquest binding and OpenCode/storage changes are not imported.
Coordinator pointers and report: research/jaxatari/coordination/ocatari-aligned-v41-20260914/README.md.

## Frostbite/Seaquest v4.2 predecessor comparison — 14 September 2026

Read-only comparison reaggregates 140 retained final records across seven JAX
panels (139 natural, one guard censor). Frostbite v4.2 mean 5406.5 / HNS 125.10%
exceeds earlier JAX results, including v4's post-hoc 19-natural subset
3703.16 / HNS 85.21%; the historical all-record v4 mean includes one censor.
Seaquest v4.2 mean 24886.5 / HNS 59.11% is 83.72% below the original JAX run
152897.5 / HNS 364.00%. That predecessor used Astra/high; v4.2 uses Sol/xhigh.
Sticky control, budgets, prompts, panels and runtime/asset identities differ.
Version coverage is incomplete; no interpolation or causal scaffold ranking.
No new games, reservations, learners or full runtime audit. Source snapshots,
means/medians/IQMs in points and HNS, and limitations: research/jaxatari/analyses/frostbite-seaquest-predecessors-20260914/BERICHT.md.

## Storage cleanup completed; future retention implemented — 14 September 2026

User-authorized cleanup reduced project .local allocated file blocks from 12.55
to 5.20 GiB (7.36 GiB / 58.6%); APFS-exclusive reclaimed space may differ.
26 npm caches removed, 26 identical dependency installations shared, 2,191 large
artifacts losslessly archived across 28 terminal run roots. SHA256 round trips and
unchanged final policies/freezes/status/results verified. Four nonterminal legacy
records excluded from archiving; worktrees, branches and unrelated changes retained.

New OpenCode/reimagined implementation base: storage-retention-20260914@590c506.
Fresh preparation uses shared pinned packages, exact reconstructible request/plugin
records, one copy per public response, verified terminal archives and central run
storage defaults. Historical frozen runtime sources remain unchanged; do not silently
upgrade existing configs. Other scaffold versions need an explicit forward port or
historical storage choice. For archived paths use .retention/manifest.json and the
new archive/evidence readers; raw-file absence never establishes seed freshness.

251-request storage replay: 188.21 MB ->14.41 MB, 92.34% less logical data, all
original body hashes matched. 79 common tests (5 skipped), 15 integration tests,
JS tests and actual native catalogue/isolation checks passed. Zero models/frames,
no new evaluation, no panel consumption; Wave2 and automation remain paused.
[Cleanup, implementation routing and evidence](research/jaxatari/coordination/storage-retention-20260914/README.md).

## Storage audit and retention proposal — 14 September 2026

Read-only inventory: .local has 12.55 GiB allocated file blocks (du rounds to 13G),
including 9.4 GiB under worktrees; .git only about 11 MiB. Main avoidable groups:
26 npm download caches 2.362 GiB, installed dependency copies 1.555 GiB, repeated
plugin logs 1.204 GiB and full request bodies 0.919 GiB. No files deleted, no
historical runtime changed, no new models/games/seeds. APFS actual reclaimability
may differ from st_blocks totals. Two dirty worktrees were preserved.
Lossless in-memory gzip probe: all 716 JSON/JSONL files of two old capsules,
2.112 GB logical ->33.94 MB. One-run normalized request dedup probe:
188.24 MB across 253 requests ->6.72 MB unique objects, before index overhead;
not an implemented byte-exact archive. Future priorities: shared pinned packages,
reconstructible request dedup, complete host/capsule/private archiving, unchanged
public information rights. Historical runtime/archive readers need coordinated
migration. Read-only inventory utility and detailed evidence:
[Storage audit](research/jaxatari/coordination/storage-audit-20260914/REPORT.md).
Process snapshot found no active research processes; both recovery status files
report completed/accepted with 20 finals. This is not a new final-result audit.

## Pi harness source review — 13 September 2026

Reviewed Pi v0.85.1 (d981de1) and distinguished newer main from the supported
release. Pi is a promising directly embeddable backend for explicit research
state/context/tool control; no score, token or reliability advantage is measured.
OpenCode also has SDK/plugins/session controls. The pause-budget defect belongs
to our supervisor/broker and would not be cured automatically by migration.
Recommendation: pinned Pi SDK adapter against the same broker/tools before any
separate methodological redesign; retain OpenCode reference. No installation,
Pi requests, game frames, run changes or new run authorization.
[Assessment](research/jaxatari/coordination/pi-review-20260913/ASSESSMENT.md).

## Both reconstructed Sol continuations started — 13 September 2026

Both started at 16:23:47 UTC (18:23 MESZ), learning deadlines 17:58:41 UTC
(19:58 MESZ), with exactly 5694 new seconds and 921091/full or 900826/compact
remaining frames. Effective Sol/xhigh model requests and native tool calls verified.
Live broker budgets, inherited protected-fold counts, and exact inherited journal
prefix verified. The pinned 4262-file runtime and both adapter manifests match.
Implementation freeze: opencode-sol-recovery-20260913@2bd9e89.
Supervisors 89356/89359 own learning, freeze and reserved final evaluation.
No hidden model state/old conversation or opaque history is restored; these are
reconstructed continuations, not uninterrupted or independent runs.
Wave2 and its automation remain paused. No new recovery automation created.
Evidence: research/jaxatari/recovery-20260913/{launches.json,startup-audit.json,
restoration-verification.json,README.md} on the recovery branch.

## Two Sol recovery continuations reserved — 13 September 2026

User authorized reconstruction from saved learning artifacts with remaining budgets.
Sol/full: 5694 seconds, 921091 frames; Sol/compact: 5694 seconds, 900826 frames.
Consumed protected folds and pre-pause journal provenance carry forward; no parent
finals, opaque checkpoints or broker history database enter the new capsules.
Fresh paired final panel 1620000–1620019 reserved once per continued policy, after
378 retained metadata files and mirror/source reachable histories checked clear.
Implementation branch opencode-sol-recovery-20260913; preparation ongoing.
These are reconstructed fresh-context continuations, not independent replicates.
Original runs and wave2 remain unchanged; wave2 remains paused.
Contract: research/jaxatari/coordination/opencode-sol-recovery-20260913/contract.json.

## Wave1 complete; pause/resume budget handling was incorrect — 13 September 2026

User clarified that pausing must preserve remaining learning time. The coordinator
incorrectly resumed absolute-deadline supervisors after expiry, causing premature
Sol termination instead of restoring roughly 94m55s per learner. Both Sol processes
are now gone; editing timestamps cannot restore them. This is an operator error,
not voluntary model stopping. No reconstruction or new learner launched.
All 80 wave1 final episodes completed naturally: Sol/full mean 1355.5 (median 1340),
Sol/compact 708.5 (610), Terra/compact 925 (855), Luna/compact 457 (420).
Sol artifacts are unaccepted, interrupted intermediate policies; no fair completed
scaffold ranking follows. All four original paired applications are consumed.
Runtime/policy/arithmetic audit passed; wave2 and automation remain paused.
Evidence on opencode-scaffold-optimization-20260912:
research/jaxatari/optimization-20260912/WAVE1_RESULT.md and wave1-completion-audit.json.

## Existing OpenCode processes resumed — 13 September 2026

At 16:04:11 UTC (18:04 MESZ), user-authorized SIGCONT resumed the two Sol r1
supervisors. Original deadlines expired during 64015.6 seconds of suspension;
learners stopped under the unchanged contract and supervisors now evaluate the
last saved candidates descriptively, without accepted research submissions.
Label these discoveries externally interrupted; do not report elapsed suspension
as active learning or pool them as uninterrupted full-budget runs. Runtime and
adapter hashes passed the pre-resume audit (4261 selected files).
The two original Sol applications of panel 1600000–1600019 are now reserved
as consumed before evaluation; no new panel or learner was created.
Wave2 launch gate and automation remain PAUSED. Automatic approval review
allowed existing-process resume but rejected additional wave2 activation as
not clearly authorized; explicit user clarification is pending for that action.
Evidence on opencode-scaffold-optimization-20260912:
research/jaxatari/optimization-20260912/RESUMED.json and pre-resume-audit.json.
This supersedes only the existing-process suspension in the older entry.

## User paused all active OpenCode runs — 13 September 2026

At 22:17:16 UTC (00:17 MESZ), both remaining Sol learners and their supervisor
process trees were suspended with SIGSTOP: six processes verified T/Ts, none
executing. Terra and Luna were already completed. Automation
`opencode-ablationen-auswerten-und-zweite-welle-starten` is PAUSED; wave2 is
suspended, and the coordinator launcher now refuses launch while pause.json
is set. This user instruction supersedes earlier scheduled-run authorization.
No automatic resume or new evaluations. Artifacts and process memory retained.
Absolute deadlines and provider-side in-flight requests are not frozen; no
budget-preserving resume is promised. A future continuation needs a new decision.
Evidence on `opencode-scaffold-optimization-20260912`:
`research/jaxatari/optimization-20260912/PAUSED.json`.
Terra had completed its 20 reserved natural finals (reported mean 925); Luna's
20 finals were already recorded. Sol final applications and all wave2
applications remain unused; completed-policy final applications remain consumed.

## OpenCode interim: Luna first replicate completed — 13 September 2026

At 22:04:10 UTC (00:04 MESZ), Luna/compact r1 completed all 20 natural final
episodes: mean 457, median 420, IQM 427; no final errors or censors. Accepted
submission after 10m24s and 40984 charged / 40472 completed learning frames,
with about 109m36s and 959016 frames left. Supervisor SIGTERM after acceptance
is intentional. This weak early-stop result is not evidence of general model
inferiority from one discovery; the stopping rule deserves separate analysis.
Both Sol variants and Terra still learn; no final comparisons yet.
Luna's reserved application of panel 1600000–1600019 is consumed. The other
three predeclared applications remain available solely to their frozen runs.
Wave2 remains scheduled no earlier than 00:52:02 UTC after wave1 termination.
Interim audit on `opencode-scaffold-optimization-20260912`:
`research/jaxatari/optimization-20260912/interim-20260913-0005.json`.
No learner feedback, policy repair or extra execution in this status check.

## OpenCode optimization wave 1 started; wave 2 scheduled — 12 September 2026

Four fresh learners started at 21:52:11 UTC: Sol/full, Sol/compact, Terra/compact,
Luna/compact, all xhigh and 7200 seconds / 1M frames. Implementation b420e2b,
prepared capsules/runtime a45498c on `opencode-scaffold-optimization-20260912`.
Effective model/tool calls and positive game-frame consumption verified in all
four; 4261 selected runtime files and adapter manifests unchanged. Initial
charged frames: 628 / 3469 / 3409 / 4557, timestamped in the startup audit.
No final policy scores yet; both jointly reserved final panels remain unused.

The four unchanged repeats are prepared for not before 2026-09-13 00:52:02 UTC,
waiting for all wave1 learners/evaluators to finish. Active 30-minute heartbeat
`opencode-ablationen-auswerten-und-zweite-welle-starten` owns follow-up, bounded
wave2 dispatch, verification and result archival; no automatic replacement runs.
[Study overview and evidence](research/jaxatari/coordination/opencode-optimization-20260912/README.md).

Technical diagnosis already measured: changing system context destroyed prefix
reuse in the synthetic control; stable instructions restored cache hits in Sol,
Terra and Luna. Sol uncached input 29826 ->15948(full) ->11917(compact) across
five-request fixtures; no gameplay or general latency/cost claim. 25 diagnostic
OAuth requests, zero diagnostic game frames. Original experiments stay unchanged.

## OpenCode optimization and model ablations reserved — 12 September 2026

User authorizes autonomous improvements, runs and a later scheduled wave.
Eight fresh learners: Sol full/compact, Terra compact and Luna compact, twice.
Each has xhigh, 7200 seconds / 1M learning frames; same v4 game contract.
Two jointly reserved 20-seed panels: 1600000–1600019 for all four wave1 policies,
1610000–1610019 for all four wave2 policies. This predeclared paired use is
intentional; no results or policies enter independent capsules. All unused.
[Contract](research/jaxatari/coordination/opencode-optimization-20260912/contract.json).
339 metadata records and retained source/mirror histories checked before reservation.
Up to 30 separately bounded game-free diagnostic requests; no game diagnostics.
Preparation is ongoing; no new learner started. Wave2 follows about three hours
after wave1 dispatch and waits for wave1 termination. Two replicates per condition
remain exploratory; no automatic replacement or adaptive cross-wave changes.

## All three OpenCode experiments completed — 12 September 2026

[Post-hoc policy and method comparison](research/jaxatari/coordination/opencode-three-arm-20260912/INTERPRETATION.md) links the arm 3 gain to a
successfully tuned, observation-timed ghost pursuit policy and documents 15
structured hypothesis/result cycles. One-line cutoff variants on reused
exploration seeds support a local policy effect, not causal harness superiority.
Arms 1/2 also tested their exact final policies on both protected fold types.
Read-only analysis; no additional game/model calls or panel consumption.

Read-only status check at approximately20:13UTC found all three runs completed.
All60 final episodes ended naturally: zero final failures/censors. Their three
reserved final panels1500000–1500019 /1510000–1510019 /1520000–1520019 are consumed.

| Arm | Final mean | Median | IQM | Charged learning frames | Learning time |
|---|---:|---:|---:|---:|---|
| v4 translation |2780|2300|2442|432780|79m35s|
| native integration |2606|2680|2570|244383|78m10s|
| reimagined method |5708.5|4275|4418|580530|60m33s|

Arms1/2 ended voluntarily with valid required STOP certificates. Arm3's explicit
submission was accepted; learner SIGTERM(-15) was the declared supervisor action
after acceptance, not an unexplained infrastructure crash. None exhausted its
7200s/1M allowance. Arm2 completed244327 of244383 charged learning frames; the
56-frame difference is retained. Final completions:19:48:32 /19:52:10 /19:31:48UTC.

[Completion snapshot](research/jaxatari/coordination/opencode-three-arm-20260912/completion-status.json)
checks all60 individual final episode files, seed identities, mean/median/IQM
and frozen policy hashes. Runtime unchanged is also reported by each supervisor;
this status check did not repeat a full runtime/dependency or complete trace audit.
Raw artifacts remain at their recorded locations; full branch archival is not
claimed here. No new game/model calls, restarts, policy repairs or learner feedback.

Arm3 is descriptively strongest in this pilot, with three final returns above
10000; arm2 does not improve the mean over arm1. One discovery per arm, disjoint
final panels and methodological/integration differences do not establish general
causal superiority. No automatic replacement run or further evaluations.


## All three OpenCode Ms. Pac-Man learners started — 12 September 2026

All three requested arms are now verified learning in fresh isolated sessions,
using OpenCode 1.18.30 / OpenAI OAuth / `gpt-5.6-sol` with xhigh. Each has
7200 seconds / 1M learning frames, original v4 sticky .25 / repeat four / no NOOPs,
unchanged public game rights and separately reserved 20-seed final panels.

| Arm | Runtime freeze | Launch record | Learning UTC | Supervisor / learner |
|---|---|---|---|---|
| v4 translation | `984fd9a` | `5d9ba0d` | 18:26:39–20:26:39 | 15031 / 15052 |
| native integration | `055f307` | `9f7292a` | 18:31:26–20:31:26 | 16770 / 16846 |
| reimagined method | `642b2ad` | `73f2f88` | 18:27:56–20:27:56 | 15570 / 15609 |

[Central contract, evidence and read-only status scripts](research/jaxatari/coordination/opencode-three-arm-20260912/README.md).
Actual production requests and completed tools verified for all three; exact
model, xhigh and declared tool catalogs (1 / 8 / 7) observed at the OAuth endpoint.
An independent coordinator startup audit rehashed every selected runtime file
and all adapter manifests, with no changes. These are startup checks, not final
results. Six separately budgeted game-free diagnostic model requests completed;
no diagnostic game frames. Diagnostic seeds remain reserved-unused.

Supervisors own hard budgets, freeze and final evaluation under each declared
completion gate. No learner feedback or post-start runtime changes. Idle-sleep
prevention is tied to running supervisors. Arm1 raw run is under the shared root
`.local/jaxatari/runs`; arms2/3 under their own worktree `.local/jaxatari/runs`.
Exact paths and sessions are in the central records; do not move live artifacts.

Arm3 replaces document gates with structured evidence and exact-candidate
protected-fold acceptance; eligible nonaccepted artifacts may receive a labeled
descriptive final evaluation. Arm2 also pins its native Python invocation with
-I/-S/-B; arm3 had already started with the earlier still-OS-isolated invocation
and was retained unchanged. This additional implementation difference is recorded.
One independent discovery per arm and shared CPU/subscription effects limit causal
claims. Final panels 1500000–1500019 / 1510000–1510019 / 1520000–1520019 remain
reserved-unused at startup, inaccessible to learners. No automatic replacement run.


## Three OpenCode Ms. Pac-Man experiments reserved — 12 September 2026

User authorized preparation and launch of three independent arms: faithful v4
translation, native integration, and a methodological reinterpretation. Each
receives Sol/xhigh via OpenAI OAuth, 7200 seconds / 1M learning frames, original
v4 sticky .25, repeat four, no startup NOOPs, same sensor/broker/folds/evaluator.
Separate implementation branches start from original prepared v4 `93f07da`.

Final panels reserved: v4 translation 1500000–1500019; integrated 1510000–1510019;
reimagined 1520000–1520019. Diagnostic-only seeds 1530000/1/2, each capped at
2048 native frames. A read-only audit checked 297 local records and reachable
mirror/two retained source histories, with no recorded matches. All panels are
currently reserved-unused. OpenCode 1.18.30 is installed; OAuth and Sol catalog
entry are present, but inference and isolation acceptance are still pending.

Contract, preflight limits and three-arm status:
[research/jaxatari/coordination/opencode-three-arm-20260912/contract.json](research/jaxatari/coordination/opencode-three-arm-20260912/contract.json).
Fresh learners receive only sanitized English capsules, never this coordination
context or historical policies. One discovery per arm is an exploratory comparison;
method/context and shared-host/provider effects remain explicit. No run has started
at this reservation. Implementation subagents own separate branches; coordinator
owns this ledger.


## Codex/OpenCode harness source audit — 12 September 2026

User-requested critical source analysis with three subagents is at
[research/harness-analysis/2026-09-12/README.md](research/harness-analysis/2026-09-12/README.md).
It covers Codex 0.144.3, stable 0.154.0, the practical 0.153.4 residual delta,
separately labeled alpha 0.155.0-alpha.3.10, OpenCode 1.18.30, four scaffold
source snapshots and an implementation/experimental design. No new game/model
runs, runtime upgrades, seed reservations or production-scaffold changes.

Important provenance correction: PATH Codex is standalone 0.144.3, but all 24
located historical learner-launch records explicitly use the desktop app binary.
Nineteen September 7–8 starts record SHA a30ec314…7629 (version unresolved);
five September 10–11 starts record c147aa90…edd9, exactly matching the current
app binary that reports 0.153.4. Do not describe all historical runs as using
the standalone 0.144.3 build. Full paths/hashes are in binary-provenance.json.
Different builds/signatures can share a semantic version; unmatched hashes alone
do not identify older version numbers. Strong and weak results exist within each
hash group, so this is not a causal explanation of policy performance.

The current ignore-config/rules/ephemeral flags do not by themselves pin effective
model instructions, catalog, tools or host-loaded skill metadata. This is a source-
supported exposure/reproducibility limitation, not demonstrated contamination.
Recommended next work is instrumentation and a broker-preserving native-tool
adapter, then separately controlled context/method changes. OpenCode permissions
are not a substitute for the existing OS isolation. All implementation steps and
future comparisons are proposals, not launched studies or adopted run contracts.
Coordinator findings must not be exported to independent discovery capsules.

## German research synthesis — 12 September 2026

The user-requested illustrated scientific overview is at
[research/synthesis/2026-09-12/BERICHT.md](research/synthesis/2026-09-12/BERICHT.md),
with two PNG/SVG figures, reproducible read-only aggregation, metrics and 27
hash-addressed source copies. It separates capabilities, independent discovery,
cumulative continuation and controlled execution effects; historical defects,
censors, post-hoc v4 finalization and unequal contracts remain explicit.
260 retained Ms. Pac-Man final episodes were reaggregated; 40 Frostbite/Seaquest
v4.2 rows and 100 local Montezuma-v5 rows were additionally checked. No new games,
learners, evaluations or reservations; no full runtime audit repeated.

The local Montezuma-v5 result, previously absent from the compact branch archive,
records 100 natural final episodes on 960000–960099, all return 100. The source
file is copied and hashed in the synthesis; this is a result-record observation,
not a new complete runtime/policy audit. It does not supersede the different
v3.0.1 build's collision diagnosis. Local September 8 intermediate statuses for
Kangaroo v5/v5.1 and Montezuma v5.1 are not presented as live or complete runs.
These coordinator findings must not enter independent learner capsules.

## Both v4.2 runs completed and archived — 11 September 2026

Frostbite `jaxatari-frostbite-v42-sol-xhigh-20260911-01` completed 16:49:03 UTC and is archived
on `frostbite-v4.2@2f9aa025ce638a9378c774a3ac1be6ae4595d5ed`. Final seeds 1400000–1400019 consumed:
20 natural game overs, zero final censors/failures. Mean 5406.5 / HNS 125.10%,
median 5450 / 126.12%, IQM 5075 / 117.34%. Learning: 702911 frames,
4274.475568 seconds, exit 0, required original STOP accepted. One model-validation
and one promotion fold used the exact final policy e3fec688…49a23a; both all-natural.
All 4244 selected runtime files, 55 packages, Python and policy freeze verified.
Three learning Mailbox FileNotFoundErrors and four development guard censors remain
preserved, separate from the natural-only final result. Actual CLI usage:
23671718 input (23020288 cached), 121070 output tokens. Report on that branch:
research/jaxatari/runs/jaxatari-frostbite-v42-sol-xhigh-20260911-01/RESULT.md.

Seaquest remains archived at `seaquest-v4.2@b665953`: 20 natural final episodes,
mean 24886.5 / HNS 59.11%, median 19280 / 45.76%, IQM 22166 / 52.63%.
Both final panels are consumed. No new game execution or learner intervention
during archival. HNS is a descriptive original-Atari reference scale, not equal
JAX/ALE conditions; one independent run per game, no causal cross-run claim.
Both arms are terminal and archived; the existing observation heartbeat is PAUSED.
No automatic restart, extra evaluations or return messages to the original task.
Historical snapshots below retain their timestamped scope.


## Seaquest v4.2 completed; Frostbite remains learning — 11 September 2026

`seaquest-v4.2@b665953f5edd20942328d25766b0b35c9fbbfe98` archives `jaxatari-seaquest-v42-sol-xhigh-20260911-01`, completed
16:08:25 UTC. Final seeds 1410000–1410019 consumed: all 20 natural, zero
censors/failures; mean 24886.5 (HNS 59.11%), median 19280 (45.76%),
IQM 22166 (52.63%), range 5210–56810. HNS uses the descriptive original-Atari
reference random 68.4 / human 42054.7; no equal-condition claim.
Learning used 974126 frames / 1828.785932s, exit 0; one model-validation and
one promotion fold consumed. Exact selected policy ceaa5c79…e69b39 tested in
both folds; promotion had three natural episodes (mean 7353.33) plus one
23170-point guard censor, which must not enter a natural-episode mean.
All 4247 selected runtime files, 55 packages, Python and policy freeze verified.
STOP not required below 10% remaining frames; original false-valid flag is
not a rejection. Actual CLI: 10754273 input (10541568 cached), 63401 output.
Report: research/jaxatari/runs/jaxatari-seaquest-v42-sol-xhigh-20260911-01/RESULT.md
on seaquest-v4.2. Single JAX-specific independent discovery; no ALE equivalence
or causal comparison. No new game execution during audit/archival.

Frostbite remains learning at the 16:14 UTC observation (412065 frames;
latest eight-seed exploration mean 7527.5, all natural; no protected folds yet).
Continue only Frostbite observation and terminal archival; Seaquest is archived
and must not be rerun. Existing heartbeat remains active until both are archived.


## Frostbite and Seaquest v4.2 learning — 11 September 2026

Verified launch records: frostbite-v4.2@f563645 and seaquest-v4.2@4442e02.

Prepared/frozen capsules: frostbite-v4.2@793e2eb (production 84ac7a9) and
seaquest-v4.2@e62f59b (production 8f71c96). Both have ten fresh files, empty
memory and no policy. 67/69 tests passed (five opt-in platform tests skipped);
actual policy isolation, all 18 actions and exact native replay passed in
176 diagnostic frames each. Seaquest's public dictionaries matched the legacy
Seaquest sensor exactly at the checked native arrival. Runtime identities
4244/4247 files remained unchanged. Actual learner Python/source-denial checks passed. Both learners started at
15:36:29 UTC; their learning deadlines are 17:36:29 UTC (19:36 CEST).
New observer task 01a09119-2b35-7543-93b9-a274f56f3b97 is ready; its five-minute heartbeat
is active and targets only that new task. Original task must receive no scheduled reports.

## Frostbite and Seaquest v4.2 requested and reserved — 11 September 2026

Two fresh independent English Sol/xhigh runs are being prepared on separate
frostbite-v4.2 and seaquest-v4.2 branches from scaffold 179d639. Each receives
7200 seconds / 1M learning frames, no sticky actions or NOOP starts, repeat four,
v4 native seed mapping, original development folds and 20 fresh final seeds.
Frostbite final 1400000–1400019; Seaquest final 1410000–1410019. Diagnostic-only
seeds 1420000 / 1420001 are reserved with 2048-frame caps each before execution.
Seaquest requires a binding of the retained public-only Seaquest observation;
no historical policy/findings transfer. Frostbite keeps its qualified v4 manual.

The user requests scheduled observations in a NEW task. This original task
will receive no further scheduled progress; the user will transfer final results.
Handoff: research/jaxatari/coordination/frostbite-seaquest-v42-20260911/MONITOR.md.
Live external registry is specified there. Launch coordinator owns preparation;
new task owns observation and eventual terminal archival after confirmed launch.

## Three weak Ms. Pac-Man v5.x discoveries identified — 11 September 2026

Read-only coordinator comparison identifies completed independent v5.1/xhigh,
v5.1.2/high and v5.2/high runs (all 8 September), final means 1394.9 / 1744.5 /
1517.5, all 100 / 20 / 20 final episodes natural. Plain v5 was preparation only.
All used 45min/500K allowances and no-sticky 0–120-native-frame NOOP starts;
actual learning was 39m05.5s / 33m53.9s / 26m24.6s. None exhausted frames.
The selected policies share fragile wall-derived pixel routing with local danger
and stall heuristics; isolated high ghost chains did not become reliable maze
progression. v5.1.2 selected its final recovery fix after protected folds tested
a precursor. v5.2's reduced documentation burden did not yield a strong policy.
All 140 individual final records and aggregates plus frozen policy hashes were
checked, without new game frames or a repeat full runtime audit. Archived source,
frozen notes, results and report: research/jaxatari/analyses/mspacman-v5x-20260911/.
These coordinator findings are never independent-discovery capsule inputs.

## Fixed v4 policies remain strong without sticky actions — 11 September 2026

User-requested paired evaluation completed at 14:02:11 UTC and is archived on
`mspacman-v4-sticky-ablation-20260911@94313d0`. Both exact frozen v4 policies
were tested with zero and 0.25 sticky probability on shared fresh seeds
1300000–1300019: all 80 episodes natural, no failures/censors/retries, 313394
native frames in 337.84 seconds. No learning or policy modifications.

First v4: mean 4901 without sticky versus 5389 with sticky (-9.1%); no-sticky
median 4725, IQM 4847. New v4: 5523 versus 5560.5 (-0.7%); no-sticky median
5840, IQM 5598. Paired wins/losses without sticky are 9/11 and 12/8.
Both descriptive paired bootstrap 95% mean-difference intervals include zero
([-1368.5,369.0] and [-936.5,794.5]); no established advantage or equivalence.

4244 selected runtime files per condition, 55 packages and both policy hashes
verified unchanged; all individual scores/aggregates independently checked.
Same game source/native seed mapping, sensor, four-frame repeat and no NOOPs.
This demonstrates strong no-sticky execution of both learned v4 policies and
weakens a necessary-sticky-timing explanation for v4.2's weak scores. Why
independent discovery diverges remains unresolved; training-time stochasticity
could still matter. v4.2's earlier panels are unpaired reference values only.
No further episodes or learner restarts authorized by this completed evaluation.
Report: research/jaxatari/runs/jaxatari-mspacman-v4-sticky-ablation-20260911/RESULT.md.

## Historical reservation: fixed v4 policies sticky-action ablation — 11 September 2026

User requested testing both learned v4 policies without sticky actions.
Branch `mspacman-v4-sticky-ablation-20260911@e288e54` freezes exact policies
5c6422f5…8272c and 3f0e52f6…4c59d53. Fresh shared seeds 1300000–1300019
are reserved for both policies in both no-sticky and original 0.25-sticky
conditions (80 predeclared episodes). No learning, policy edits, retries or
adaptive selection. Same native seed mapping, game source, sensor, four-frame
repeat, zero startup NOOPs and unchanged clone-free sandboxed final evaluator.
Actual policy sandbox load/reset and runtime freeze passed without game frames.
Report/contract: research/jaxatari/runs/jaxatari-mspacman-v4-sticky-ablation-20260911/.
This user-requested fixed-policy evaluation is separate from the two completed
learning runs below. It tests execution-time control effects, not discovery.

## Both requested Ms. Pac-Man runs completed — 11 September 2026

Original-v4 replicate `mspacman-v4-replicate-20260911@7c0d394`, run
`jaxatari-mspacman-v4-sol-xhigh-20260911-02`, completed 12:36:09 UTC.
All final seeds 1210000–1210019 consumed: 20 natural endings, zero censors or
failures; mean 6062, median 6025, IQM 5887, range 3220–9800. Learning used
586183 native frames in 3633.65s (60m33.65s), exit 0, required STOP validated.
Final policy 3f0e52f6…4c59d53 and 4244 selected runtime files verified unchanged.
Actual CLI usage: 21543404 input (21285504 cached), 99280 output tokens.
Protected folds tested ancestors; exact final selection occurred afterwards.
Against first v4's different panel: mean -7.7%, median +22.0%, IQM +7.1%.
No causal sticky-action conclusion. Original production source 93f07da unchanged;
only exact STOP schema disclosed in RUN.md before launch. Report and full compact
evidence on that branch: research/jaxatari/runs/jaxatari-mspacman-v4-sol-xhigh-20260911-02/RESULT.md.

The v4.2 continuation is already archived at mspacman-v42-cont-20260911@f0928a8
(final mean 2378, median 2125, IQM 2239; seeds 1200000–1200019 consumed).
Both user-requested arms are terminal and archived. No additional games, source
changes or coordinator gameplay hints. Pause heartbeat ms-pac-man-v4-2-beobachten
after reporting this completion; no automatic restart. Historical snapshots
below retain their timestamped original scope.

## Historical 12:34 UTC snapshot: continuation completed, replicate learning — 11 September 2026

`mspacman-v42-cont-20260911@f0928a8` archives
`jaxatari-mspacman-v42-sol-xhigh-20260911-02-cont`, completed 12:26:02 UTC.
All final seeds 1200000–1200019 consumed: 20 natural endings, no final censors
or failures; mean 2378, median 2125, IQM 2239. This is +28.5% mean versus the
parent's different panel, not a paired causal estimate. New learning used
570771 charged / 570575 completed frames in 3024.57s. Parent plus continuation:
1472372 charged frames / 7935.24 actual seconds from 2M-frame / 14400s allowances.
Voluntary stop with required valid STOP; all protected folds exhausted. No maze
clear or bonus life demonstrated; one recovered PolicyError remains recorded.
Policy 0e478b14…5c1926, inherited baseline and 4244 runtime files verified.
Report/policy/usage/audit: research/jaxatari/runs/jaxatari-mspacman-v42-sol-xhigh-20260911-02-cont/RESULT.md.

Do not reopen or rearchive this completed arm automatically. Original-v4 run
`jaxatari-mspacman-v4-sol-xhigh-20260911-02` remains learning at the 12:31 UTC
snapshot (586183 frames, best eight-seed explore mean 7917.5; no final result).
Heartbeat ms-pac-man-v4-2-beobachten continues for that remaining arm only;
pause it after the v4 final result/failure has also been archived and reported.
Historical reservations/launches below retain their original scope.

## Historical launch of both Ms. Pac-Man learners — 11 September 2026

Both starts passed actual Python/source-denial isolation and entered learning at
11:33:31 UTC; deadlines 13:33:31 UTC (15:33 CEST). v4.2 continuation supervisor
77678 / learner 77703, context 01a0903e-9478-7d11-b287-9f559478a13e;
original-v4 replicate supervisor 77679 / learner 77704, context
01a0903e-9559-7d93-922d-81b9a9812823. Actual start records and preflight proofs
are committed on each run branch under its research/jaxatari/runs directory.
Heartbeat ms-pac-man-v4-2-beobachten was reactivated for both arms, every five
minutes, quiet unless results/progress/failure are meaningful. No changes or
hints to either learner. After each terminal result, archive on its branch and
update main's consumption ledger; pause observation after both are archived.

## Ms. Pac-Man continuation and original-v4 replicate reserved — 11 September 2026

User requested continued v4.2 learning and a completely new original-v4 run.
Both use fresh isolated Sol/xhigh contexts, CPU, 7200 seconds / 1M NEW frames.
`mspacman-v42-cont-20260911@2b463aa` inherits only the pre-evaluation policy
53e71a1d…e75a486 and sanitized public learning notes from the completed v4.2
parent. Parent final scores/private histories/opaque handles are excluded.
Fresh protected development seeds 1220000–1220015; final 1200000–1200019.
`mspacman-v4-replicate-20260911@ebba692` starts from original source 93f07da,
with sticky probability 0.25 and original 0..23 development folds. Fresh final
1210000–1210019, empty memory/no policy or findings. Only the existing exact
STOP schema is disclosed in exported RUN.md; all original production code and
other nine capsule inputs are unchanged. Neither arm adds automatic NOOP starts.

Both final panels and the continuation's new protected folds were checked against
canonical/reachable/retained records before reservation. Suites passed: 67 and
62 tests respectively, each skipping five unchanged real Seatbelt checks; actual
supervisor preflights must pass before learning. 4244 parent runtime files still
match. Supervisors own freeze/evaluation; coordinator must not inject gameplay
hints. Concurrent CPU runs can reduce wall-time throughput. These arms differ in
ancestry and control, and are not a paired causal comparison.

## Ms. Pac-Man v4.2 completed — 10 September 2026

`mspacman-v4.2@296473f` archives independent run
`jaxatari-mspacman-v42-sol-xhigh-20260910-01`, completed at 03:38:23 UTC.
All 20 reserved seeds 1100000–1100019 are consumed: mean 1850.5, median 1670,
IQM 1601; 20 natural game overs, zero censors/failures. Learning used 901601
frames in 4910.67 seconds (81m50.67s), exit 0, both protected stages exhausted.
Actual usage: 26230620 input (25722112 cached), 87345 output tokens.
Policy `53e71a1d…e75a486`, 4244 selected runtime files, interpreter and package
metadata verified unchanged. Original-v4 architecture/allowance/native seed
mapping, no sticky actions and no NOOP startup. The STOP certificate was not
required because fewer than 10% of frames remained; this was not a rejection.

Final mean is 71.8% below v4 (6565.5) on a different panel. Development learned
useful power cycles and local routing but never demonstrated a maze clear or
bonus life; no causal sticky-action effect can be inferred from independent
policies/runs. Report/policy/usage/audit on the result branch:
`research/jaxatari/runs/jaxatari-mspacman-v42-sol-xhigh-20260910-01/RESULT.md`.
No extra game execution or learner intervention. This completion supersedes
active/reserved wording below for this run only; historical snapshots retain
their original scope. Chat monitoring is being closed after archival.

## Historical Ms. Pac-Man v4.2 launch — 10 September 2026

`jaxatari-mspacman-v42-sol-xhigh-20260910-01` started 02:14:35 UTC; deadline
04:14:35 UTC. Run branch `mspacman-v4.2@4285202`, production source `141bfcd`.
Actual Python 3.12/source-denial preflight passed before the clock. Independent
English Sol/xhigh, CPU, 7200s/1M frames, no sticky actions or NOOP startup.
Supervisor PID 47372, learner PID 47390, isolated context
`01a08918-7fcd-79e0-b092-f5faf37f5c5e`. The supervisor owns freeze and final
panel 1100000–1100019; no game-specific intervention. Chat heartbeat
`ms-pac-man-v4-2-beobachten` checks every five minutes for meaningful results
and terminal archival. Raw artifacts and compact launch/monitor instructions
are recorded in the run branch's `research/jaxatari/runs/` directory.


## Ms. Pac-Man v4.2 reserved — 10 September 2026

Fresh independent run `jaxatari-mspacman-v42-sol-xhigh-20260910-01` is reserved
on `mspacman-v4.2@ab0791b`, production source `141bfcd`, scaffold `179d639`.
English original-v4 prompt adapted only for exact continuations and STOP
preflight; GPT-5.6-Sol/xhigh, CPU, 7200s/1M frames, zero sticky probability,
no NOOP startup, original v4 native seed mapping. Final seeds 1100000–1100019
reserved after canonical/ref/retained-source review; hidden until freeze.
Fresh ten-file capsule, empty memory/no policy. Supervisor will own preflight,
learning, freeze and final evaluation. No diagnostic frames used. Evidence:
`research/jaxatari/runs/jaxatari-mspacman-v42-sol-xhigh-20260910-01/` on that branch.


## Original-v4 control ablation prepared — 10 September 2026

`jaxatari-scaffold-v4.2@179d639` is the user-requested alternative built directly
from original v4 `9857797`, preserving its architecture, 7200-second / 1M-frame
allowance, MODEL/FRONTIERS workflow, development folds and 20-seed final evaluator.
Sticky actions are removed; reset performs no NOOP startup. The native seed
mapping is exactly v4's first split key, rather than v5's direct-key mapping.
Native game randomness, manuals, sensors and isolation remain unchanged. The
known STOP-schema issue has a documented local preflight, without v4.1's budget
reduction. No v5 capability-search redesign or learned policy is imported.

All 67 tests passed, including five real Seatbelt checks and synthetic CPU-JAX
control tests. Five clean ten-file game exports passed; no learner, Atari frames
or held-out seeds were used. The root profile defaults to Ms. Pac-Man but remains
disabled/unreserved. This is scaffold readiness, not a performance result.
Entry on that branch: `research/jaxatari/scaffolds/V4_2.md`; reproducible audit and
manifests: `research/jaxatari/scaffolds/revision_v4_2_checks/`.


## Ms. Pac-Man v5.1 comparison — 9 September 2026

Coordinator analysis on `mspacman-v5.1@8856d86` confirms the independent run
completed 100 natural final episodes on 8 September at 22:07:28 UTC: mean
1394.9, median 1160, IQM 1167.2, no censors. Seeds 1030000–1030099 are consumed.
Learning used 138815 frames in about 39 minutes (45min/500K allowance).
The user-authorized post-hoc v4 final at `mspacman-v4@889495c` consumed seeds
930000–930019: mean 6565.5, median 4940, IQM 5496, 20 natural episodes.
This supersedes older reserved-unused statements only for those completed panels;
the historical v4 supervisor/schema failure remains preserved.

v5.1 learned local routing/avoidance but did not demonstrate v4's maze progression,
risk-weighted corridor routing or reliable high-value ghost chains. Different
policies, budgets, seeds and new 0–30 repeated NOOP starts (up to 120 native
frames) prevent causal attribution to sticky-action removal. Analysis used no
new game frames or panel seeds. Report on the result branch:
`research/jaxatari/runs/jaxatari-mspacman-v51-sol-xhigh-20260908-01/COMPARISON_V4.md`.


Updated 8 September 2026. This is the coordinator's overview, not input for an
independent discovery agent. `main` is the canonical coordination branch in
`atari_policy_foundry_mirror`. Implementations and experiments remain separate.

## Research direction

JAXAtari backend decision: continue on **CPU**. Metal experimentation has been
retired at the user’s request; local Metal diagnostics/patch artifacts and Metal
notes at all JAXAtari branch tips have been removed. See the cleanup report.

Build a small repeatable loop that inspects failures and missed opportunities,
revises perception, temporal state, dynamics and policy code, tests candidates
cheaply, retains cumulative improvements, and validates the final policy
end-to-end. Structural repairs are in scope; policy-parameter tuning alone is
insufficient. Compare independent discovery runs under a common budget before
investing in another general framework.

Independent runs begin from identical sanitized inputs in fresh contexts.
Cumulative successors inherit prior work and record that ancestry; they are a
different measurement. Keep Montezuma and Kangaroo as focused capability
experiments. Student/teacher runs have no active priority; resume compression
or distillation only after a qualified teacher demonstrates behavior worth
preserving under the intended contract.

The prepared general successor is `jaxatari-scaffold-v5.2@6b16431`. It keeps
v5 natural control and the 45-minute / 500,000-frame fresh budget, but makes
capability search primary: 16 reusable discovery seeds, one optional protected
eight-seed promotion panel and 20 reserved final seeds. MODEL/FRONTIERS/STOP
are no longer exported or required; compact predictive representations remain
learner-chosen tools. Supervisor termination now reaches all separately
sessioned children. No learner, Atari frame or held-out seed was used while
preparing or testing v5.2. Details are in `research/jaxatari/scaffolds/V5_2.md`
on that branch.

The next scaffold arm is system-identification v4 at
`jaxatari-scaffold-v4@9857797`. It keeps v3.0.2 sensor/dynamics/budgets but adds
public multi-horizon prediction scoring, one-way model-validation/promotion,
explicit model/capability artifacts and justified early stopping. It is an
implemented, tested contract only: no learner, Atari frames or panel result yet.

Fresh English game-selected v4 runs are recorded at `mspacman-v4@0c7027d` and
`frostbite-v4@874e67d`; production sources remain `93f07da` and `ccd77a0`.
Both export a ten-file capsule with empty memory, clean model/frontier registers
and no policy. Ms. Pac-Man retains its qualified v3.0.1 manual and sensor inputs
byte-for-byte. Frostbite restores the qualified v3 manual prompt and provenance,
excluding an older electronic editorial correction that had reappeared through
the v4 base ancestry. Static exports and 62-test suites passed on both branches
(five unchanged real-Seatbelt tests skipped in these branch-local reruns; they
passed on the common v4 base). Both isolated learners started after real
zero-frame interpreter/source-denial preflights. Ms. Pac-Man deadline is 13:28:03
UTC and Frostbite 13:28:17 UTC. Fresh final panels 930000..930019 and
940000..940019 remain hidden until freeze.

## Where to work

The selected Seaquest/artifact retirement now applies to all ten JAXAtari branches.
Current source trees: base 59 files, scaffold-v2 45, scaffold-v3 54; exact heads
in the cleanup report. Branch-specific code, inputs and final results remain
unchanged; 37 additional capsule exports passed without game execution.

Base `jaxatari@8f3d70f` now has 59 tracked files: the bespoke Seaquest launcher,
selected historical summaries, local benchmark artifacts and Metal environments
were explicitly retired. Seaquest results remain historical at `f8a98e1` /
pre-removal `02e8040`; the current multi-game scaffold is not a Seaquest replacement.

All ten JAXAtari branch tips were cleaned on 7 September: base 379→79 files,
v3 549→73; executable code, inputs and canonical final policies/results retained.
Original measurement commits remain authoritative; raw artifacts are retrieved
through each branch’s ARCHIVE.md. [Cleanup heads and scope](research/jaxatari/cleanup_2026-09-07/REPORT.md).

| Purpose | Branch | Evidence or entrypoint on that branch |
|---|---|---|
| Frostbite v3 Sol/high completed, user-ended | `jaxatari-frostbite-v3-sol-high-20260907-01` | `bf0aabb`; source e098616, 35m07s / 444,627 frames. Final mean 2,884.5 / median 2,835 / IQM 2,864; 20 natural episodes. Tokens unavailable after interruption. |
| Fresh Frostbite v3 preparation | `jaxatari-frostbite-v3` | Exact e098616, currently not checked out; no learner policy, results or inherited memory. |
| Frostbite v3 continuation archived, final evaluation cancelled | `jaxatari-frostbite-v3-sol-high-20260907-01` | `391158b`; 344,466 recorded frames / 22m35s. Development mean 3,645 / median 3,040, n=8 natural. No continuation held-out result; panel 880000–880019 cancelled-unused. |
| JAXAtari Frostbite v2 conservative run completed | `jaxatari-v2-frostbite` | `037011b`; Sol/high, 30min/500K caps, actual 26m16s/126,313 frames; mean 3,173 / median 3,000 / IQM 3,023, 20 natural final episodes |
| JAXAtari programmable public scaffold v3 | `jaxatari-scaffold-v3` | `d5c586a`, source `ff3890d`; simplified shared experiment engine, indexed histories, compact retention; 42 tests, four capsule profiles, 672 new diagnostic frames. Combined v2/v3 report: `research/jaxatari/scaffold_v3_2026-09-07/REPORT.md` on main |
| JAXAtari system-identification scaffold v4 | `jaxatari-scaffold-v4` | `9857797`, based on v3.0.2 production source `dfdeb05`; prediction scoring, structured model/frontiers, one-way development folds and stop certificate. 62 tests including real Seatbelt isolation and five clean exports; no learner/game frames/panel. `research/jaxatari/scaffolds/V4.md` on that branch. |
| Active Ms. Pac-Man v4 run | `mspacman-v4` | `0c7027d`, production source `93f07da`; GPT-5.6-Sol/xhigh English fresh run started 11:28:03 UTC, deadline 13:28:03. Final seeds 930000–930019 reserved and hidden. |
| Active Frostbite v4 run | `frostbite-v4` | `874e67d`, production source `ccd77a0`; GPT-5.6-Sol/high English fresh run started 11:28:17 UTC, deadline 13:28:17. Final seeds 940000–940019 reserved and hidden. |
| JAXAtari next-run scaffold fixes | `jaxatari-scaffold-v2` | `0a4315b`; bounded output, tested learner Python, zero-frame policy preflight. 22 tests + focused regression, four capsule profiles; no learner started |
| Historical JAXAtari Seaquest learning | `jaxatari` history | Read `f8a98e1:research/jaxatari/learning_2026-09-07/completed/` via Git; old launcher/results removed from current tip at user request. Design review remains in `scaffold_design_2026-09-07/` |
| JAXAtari Pong Sol/high completed | `jaxatari-pong` | `290a8b0`; `research/jaxatari/runs/jaxatari-pong-sol-high-20260907-01/RESULT.md`; median 18.5, 20 natural wins |
| JAXAtari Frostbite Sol/high completed | `jaxatari-frostbite` | `964df03`; interrupted own-history continuation, mean 2,591 / median 2,800 / IQM 2,750; 20 natural final episodes. `research/jaxatari/runs/jaxatari-frostbite-sol-high-20260907-01/RESULT.md` |
| JAXAtari Kangaroo Sol/high completed | `jaxatari-kangaroo-sol-high` | `6f0e005`; mean 10,640 / median 11,300 / IQM 10,900, 20 natural endings; frozen policy cycles three layouts in development traces |
| OCAtari Kangaroo Sol/high stopped during learning | `run/kangaroo/2026-09-07-object-policy` | `aeddc98` (policies `b7dcf64`, generic timing fix `ff5439d`); about 29,204 probe frames, best single-seed return 2,000, level 3 reached. No freeze, development fold or held-out episode; seeds 21000–21019 cancelled-unused. |
| JAXAtari Asterix Sol/high completed | `jaxatari-asterix-v2` | `6629c1e`; mean 4,126,085 / median 4,493,300 / IQM 4,493,620; 2 natural endings, 18 censors at 200,000 decisions; local action-decoding correction |
| JAXAtari Kangaroo fresh scaffold | `jaxatari-kangaroo` | `JAXATARI.md`, `JAXATARI_EXPERIMENT.json`; prepared, CPU checks passed, no learner started |
| JAXAtari Montezuma fresh scaffold | `jaxatari-montezumarevenge` | `JAXATARI.md`, `JAXATARI_EXPERIMENT.json`; prepared, CPU checks passed, no learner started |
| Montezuma v3.0.1 Sol/xhigh interrupted | `montezuma-v3.0.1` | Result `d9b8c80`; fresh seven-file manual-only capsule. Learning ended normally at 520,228 frames / about 39m15s with best development return 0. User stopped final evaluation: four complete zero-return guards plus two partial zero-return episodes; no valid aggregate. Six seeds exposed/consumed. Post-stop diagnosis found an impassable start-room collision boundary in the pinned runtime. |
| Coordination and current ledger | `main` | This file; `consolidation/CONSUMED_PANELS.json` |
| Independent discovery preparation | `research/reproducible-discovery-2026-09-07` | `research/discovery/OPERATIONS.md`, `PROTOCOL.md`; checked kit at `e31bc53` |
| Validated Seaquest object planner | `validate/seaquest-planner-2026-09-07` | `envs/seaquest/validation_2026-09-07/RESULT.md`; `3dca878` |
| Other foundry's cumulative implementation | `source/seaquest-framework/main` | Preserved source tip `0d95aaf` |
| Mirror Bank Heist continuation | `run/bankheist/2026-08-30` | `envs/bankheist/JOURNAL.md`; `567bb8d` |
| Montezuma capability | `run/montezumarevenge/2026-08-30` | Its journal and freezes; `793a94c` |
| Kangaroo capability | `run/kangaroo/2026-08-30` | Its journal and evidence; `7e17952` |
| Private Eye capability | `run/privateeye/2026-08-30` | Its journal and evidence; `d1142b3` |
| Original Asterix RGB discovery | `source/asterix/pixels-only-discovery` | `MEMORY.md`; `d9bd756` |
| Original Asterix privileged alternative | `source/asterix/privileged-oracle` | `MEMORY.md`; `f541d66` |

The [complete branch map](consolidation/README.md) also identifies the other
foundry's completed Bank Heist, Frostbite, Kangaroo and Venture runs. Its
[ref mapping](consolidation/IMPORTED_REFS.json) preserves exact import provenance.
`consolidation/canonical-foundry-2026-09-07` retains the earlier coordination
snapshot; update current coordination on `main` going forward.

Use `git worktree list` before creating or switching checkouts. Coordinators
can inspect another branch without switching, for example:

```sh
git show validate/seaquest-planner-2026-09-07:envs/seaquest/validation_2026-09-07/RESULT.md
git show research/reproducible-discovery-2026-09-07:research/discovery/OPERATIONS.md
```

On the current host, implementation worktrees are under
`/Users/mikaelhailu/dev/_atari_foundry_worktrees/{discovery,seaquest-validation}`.
The `canonical` sibling is the older coordination snapshot. Branch names and
Git-relative paths above remain usable if these local directories move.
Older experiment branches do not automatically gain main's onboarding files;
carry the selected session instructions when entering them.

## Established results and limits

- **JAXAtari Montezuma v3.0.1 Sol/xhigh interrupted:** result `d9b8c80` on
  `montezuma-v3.0.1`, source `da07803`, unchanged scaffold/runtime commit
  `c805a3d`. The fresh manual-only learner ended normally after 520,228
  charged/executed native frames and about 39m15s with best development return
  0; all eight 500-decision development checks returned 0. The user explicitly
  stopped the zero-return final evaluation. Seeds 890000–890003 completed at
  the 200,000-decision guard with return 0; 890004–890005 were interrupted at
  47,000 decisions with return 0. Six exposed seeds are consumed; fourteen
  unstarted seeds retain cancelled reservation history without automatic reuse
  authorization. No complete-panel aggregate exists. Post-stop coordinator
  diagnosis on development seed 0 found the pinned start-room collision map
  makes the center-ladder/conveyor exit laterally impassable, so positive reward
  is unreachable in this build under the supplied action interface. Learner
  tokens: 7,082,387 input (6,921,216 cached), 47,527 output (28,136 reasoning).
  Prepared manual, prompt, sensor and scaffold were unchanged. Any repair and
  replacement run needs a new versioned contract and fresh final panel.
  Result: `research/jaxatari/runs/jaxatari-montezuma-v301-sol-xhigh-20260908-01/RESULT.md`
  on the result branch.

- **OCAtari Kangaroo Sol/high stopped during learning:** branch
  `run/kangaroo/2026-09-07-object-policy`, commits `b7dcf64` and `aeddc98`,
  from empty scaffold `f366745` plus generic evaluation-timing fix `ff5439d`.
  The fresh agent used public OCAtari RAM objects and probe seed 20000. About
  29,204 emulated frames produced seven policy iterations; `ladder_route_v4.py`
  was the single-seed incumbent at **2,000** and reached level 3. The user
  stopped the run after v6 regressed to 800. Nothing was frozen, no development
  fold was run, and no held-out episode was started. Seeds 21000–21019 remain
  recorded as cancelled-unused without automatic reuse authorization. Token
  usage is unavailable because the CLI turn was interrupted. These adaptive
  probe returns are learning evidence, not a validated performance estimate.
- **Scaffold v3 simplified:** `jaxatari-scaffold-v3@d5c586a`, source `ff3890d`, on original v3 `093297b` and v2 `0a4315b`. One learning engine/checkpoint registry, indexed batched histories, compact logs and lossless archives; manuals, balanced briefing and public/final isolation retained. 42 tests, four actual capsule profiles, four CPU games passed (672 newly reserved diagnostic frames; 4,200 pinned files unchanged). No learner or held-out panel. Ten production files remain, 55 fewer lines; no throughput/learning-score claim. Original v2/v3 checks remain historical evidence. [Combined report](research/jaxatari/scaffold_v3_2026-09-07/REPORT.md). Existing runs unchanged.
- **Frostbite v2 conservative run completed at 16:58:26 UTC:** `037011b` on
  `jaxatari-v2-frostbite`, source `2c97df3`, scaffold-v2 base `0a4315b`.
  Final seeds 860000–860019 consumed: mean **3,173**, median **3,000**,
  IQM **3,023**, range 2,450–5,480; all 20 naturally ended, no guard censors.
  Sol/high learner ended itself after 26m16s with 126,313 charged/executed
  frames, 47 development episodes, six clone probes; neither 30min nor 500K
  limit exhausted. One unknown-checkpoint request retained, no interventions.
  All 4,258 pinned files, policy, panel rows and statistics verified unchanged.
  Input tokens 7,360,987 (cached subset 7,203,968); output 39,420 (reasoning
  subset 17,146); complete CLI counter. Fresh manual-only context, same v2
  Frostbite sensor/broker/prompts, no inherited findings or proposed redesign.
  Original JAX median 2,800 versus v2 3,000; OCAtari median 7,390. Different
  budgets, original interruption, engine/model/prior differences and one
  discovery per condition prevent causal scaffold attribution.
  Archive: `research/jaxatari/runs/jaxatari-v2-frostbite-sol-high-20260907-01/RESULT.md`;
  coordinator copy `sol_pair_2026-09-07/frostbite-v2-completed/` on `jaxatari`.
  Former Kangaroo worktree retains directory name `jaxatari-pong`; old Kangaroo
  result remains preserved on branch `jaxatari-kangaroo-sol-high` at `6f0e005`.
- **JAXAtari Kangaroo Sol/high:** completed `6f0e005`; 20 reserved seeds
  840000–840019 consumed, all naturally ended. Mean **10,640**, median **11,300**,
  IQM **10,900**. 810,220 charged/executed frames, 102 development episodes and
  16 probes; 74m49s learning. All 4,209 pinned files and frozen policy verified.
  The frozen policy shows repeated three-layout cycles in public development
  traces; the final panel does not independently count rescues. Historical
  OCAtari router mean/median 30,600 farmed monkeys without solving screen 2;
  separate navigation policy mean 2,250. Different engines/models/priors prevent
  causal ranking. Tokens: input 28,478,318 (cached 28,235,136), output 89,855.
- **JAXAtari Asterix Sol/high:** completed at 16:48:07 UTC, archive `6629c1e`
  on `jaxatari-asterix-v2`. Reserved seeds 850000–850019 consumed: mean
  **4,126,085**, median **4,493,300**, IQM **4,493,620**. Two natural endings;
  **18 episodes censored at 200,000 decisions**. These aggregates include
  censored returns, not complete natural-game returns. 970,039 charged/executed
  learning frames, 26 development episodes, zero clone probes or interventions;
  about 18m45s learning. All 4,261 pinned files, frozen policy, episode records
  and summary statistics independently verified. Tokens: input 2,167,316
  (cached 2,026,752), output 22,165 (reasoning subset 8,601); complete CLI counter.
  Fresh manual-only scaffold-v2 plus Asterix binding and documented instance-local
  action decoder correction; shared upstream unchanged. No new redesign or
  inherited Asterix findings. Historical RGB Asterix used five episodes at
  27,000 decisions with a different engine/sensor: no direct score ratio or HNS.
  Result: `research/jaxatari/runs/jaxatari-asterix-sol-high-20260907-01/RESULT.md`;
  coordinator copy `sol_pair_2026-09-07/asterix-completed/` on `jaxatari`.
- **JAXAtari Frostbite Sol/high:** completed at 15:34:55 UTC, result commit
  `964df03` on `jaxatari-frostbite`. Final reserved seeds 830000–830019 consumed:
  mean **2,591**, median **2,800**, IQM **2,750**, range 1,080–3,470; all 20
  naturally terminated, no guard censors. 890,428 charged/executed learning
  frames, 304 development episodes, seven probe requests. All 4,208 pinned files,
  supplemental recovery driver and frozen policy verified unchanged. Original
  fresh context was interrupted by full disk at 366,050 frames and continued
  with its own history under the original budget/deadline. First segment token
  usage is unavailable; continuation reports input 13,628,858 (cached 13,442,816),
  output 54,773. Below OCAtari median 7,390/IQM 7,347, but engine, model, prior
  knowledge and interruption differ; no controlled scaffold attribution.
- **JAXAtari Pong Sol/high:** completed fresh learning/evaluation, result commit
  `290a8b0` on `jaxatari-pong`. About 17 minutes, 999,604 native learning frames,
  36 development episodes and one clone-probe request; no meta intervention.
  Held-out seeds 820000–820019 all ended naturally and all were wins: mean 18.6,
  median 18.5, IQM 18.6, range 15–21. Longest episode 21,182 decisions. Policy
  and 4,208 pinned files independently rechecked unchanged. Panel consumed.
  User-reported OCAtari reference median 13.5 (~96% HNS) has no located raw
  artifact: median difference +5 is descriptive, not a controlled replication
  or a measured JAX human-normalized score.
- **Four minimal JAXAtari scaffolds prepared:** shared source `9e865ac` on
  `jaxatari`; selected game branches `jaxatari-pong` (`4927c72`),
  `jaxatari-frostbite` (`349742a`), `jaxatari-kangaroo` (`e7528ca`) and
  `jaxatari-montezumarevenge` (`923f376`). Entrypoint `JAXATARI.md`; shared
  contract/exporter/evidence under `research/jaxatari/scaffolds/`. Fresh exports
  contain only six public files: minimal generic prompt, adapted manual,
  interface/access help, client and empty memory; no inherited policy/findings.
  CPU, frameskip4/sticky0.25, semantic objects, learning-only opaque clones;
  raw native diagnosis disabled. Own learning tools are extensible; final
  policy transport currently requires one standard-library Python file.
  All four final substrate checks passed, including exact replay, accounting,
  policy reset, denied source reads and clone-free final execution. Total
  diagnostic work 1,488 native frames including one retained nested-sandbox
  failure; no learned policy, final panel or long-episode claim. At that preparation snapshot, model/effort
  and held-out seeds were unassigned; subsequent launches are listed above. Budget defaults are two hours/1M frames.
  The supervisor refuses unreserved preparation configs. Sensor v1 adds current
  render-related semantics, not pixel-exact OCAtari parity: Montezuma still lacks
  static background floors/walls and lasers. See SENSOR.md for all limits.
  Worktrees are under the original checkout's ignored
  `.local/jaxatari/worktrees/jaxatari-<game>/`, sharing its pinned installation.
  Never use a worktree's full history as an independent learner capsule.
- **JAXAtari fresh Seaquest learning:** completed 7 September 2026. Fresh
  GPT-6 Astra/high context, CPU, no inherited policy, public JAX objects and
  learning-only opaque clone probes. Learning took about 48 minutes and used
  999,655 charged native frames (997,655 executed). Frozen V14 completed all
  20 reserved held-out seeds 810000–810019 naturally: mean **152,897.5**,
  median **161,695**, IQM **158,394**, range 70,150–223,970, no guard censoring.
  Policy and pinned file hashes were independently rechecked. Result/archive
  commit `f8a98e1`, `research/jaxatari/learning_2026-09-07/completed/` on
  `jaxatari`; runtime source `e110c9b`. Panel consumed. V14 had only one
  guard-limited development episode before freeze; the full final evaluation
  supplies the completed-episode evidence. This is one JAX capability result,
  not an ALE-equivalent sensor or a controlled scaffold comparison.
- **Minimal scaffold design review:** historical Montezuma/Kangaroo startup and
  tools reconstructed in `research/jaxatari/scaffold_design_2026-09-07/`
  (`jaxatari`, `f8a98e1`). Montezuma branch began with an imported 2,500-point
  policy and mechanics; strongest Kangaroo arm received a substantive briefing.
  Neither is a clean manual-only prompt ablation. Proposed next-run design:
  minimal generic principles + game manual, empty run memory, extensible agent
  tools, fixed observation/budget/evaluation boundary, explicit distinction
  between public learning and privileged state diagnosis. Prompt draft only;
  the review itself changed no runtime or learning run. Its minimal design is now
  implemented in the four initial prepared branches; subsequent launches are listed above. Historical evidence is
  coordinator-only and must not enter fresh capsules.
- **JAXAtari installation:** branch `jaxatari` runs Seaquest on this M1 host
  in an isolated Python 3.12.13 / JAX 0.11.1 CPU environment. Reset, 256 native
  fixed-action steps, object observations, RGB rendering, exact 16-step state
  replay and four-way vectorization passed. Replacement sprites, frame skip 1,
  no sticky actions or learned policy: this is installation evidence, not a
  reproduction of the ALE result. Metal is installed separately: plugin 0.1.1 with JAX 0.4.34 and 0.4.38
  recognizes `METAL:0` and runs JIT arithmetic/reset, but the first Seaquest
  step fails with `Unable to serialize MPS module` on both. Version 0.4.34
  also passes initial rendering and four-way reset; initial RGB matches CPU
  exactly. This does not validate Metal trajectories or gameplay throughput.
  See `research/jaxatari/metal_2026-09-07/RESULT.md`. Diagnostic seed
  `20260907` is recorded in a separate JAXAtari namespace and reusable only
  as development evidence; see the branch result and `research/jaxatari/METAL.md`.
- **Seaquest:** unchanged object planner, frozen evaluation on seeds 1000–1019;
  all 20 naturally terminated, median 96,560, IQM 96,623, mean 98,845.5.
  Seven substrate tests passed and all 2,886 pinned files matched before/after.
  This is a warm capability result, not independent RGB discovery. The panel
  is consumed. External runtime files were hashed in place, not bundled.
- **Discovery comparison:** a clean pre-solution Asterix capsule and neutral
  evaluator/coordinator are prepared and checked. No independent comparison has
  been launched. Profiles are two 30-minute feasibility runs or three two-hour
  runs, with a separate 20-seed final panel. Budget enforcement is supervised;
  unavailable CPU/token telemetry must remain unknown.
- **Historical Asterix RGB:** reported fresh five-seed mean 763,900 at the native
  27,000-decision horizon. Useful capability evidence, not a controlled new
  comparison. Do not pass historical findings or scores to new replicates.
- **Montezuma:** reusable-panel median 34,300 versus held-out 9,100, with half
  the held-out episodes guard-censored. The later dependency freeze added no
  new held-out result; robust generalization is unresolved.
- **Kangaroo:** the other foundry's 30,600 result emphasizes scoring through
  monkey punching and timer-limited lives; screen progression is a separate
  capability. Preserve both implementations and their differing contracts.

## Wider work and recovery

The prior archive is indexed at
[/Users/mikaelhailu/dev/_atari_archive_2026-09-07/README.md](/Users/mikaelhailu/dev/_atari_archive_2026-09-07/README.md),
with `RUNS.json` cataloguing 25 named references. It preserves Git history,
working-state archives, compact evidence, manifests and recovery instructions.
It is a local archive, not an off-device backup. Its contents and historical
verification records are snapshots; do not rewrite them to describe new work.

- `atari_discovery_suite` and its donor preserve six RGB game runs plus two
  distinct Seaquest visual implementations, including previously uncommitted work.
- `atari_object_counterexample_suite` is the home for integrated Gravitar/Solaris
  grounding and learning; three unique learning commits were integrated and 40
  existing tests passed. Four separate source clones were archived and retired.
- Road Runner's committed route controller and clone-assisted planner remain
  distinct. The planner's verified seeds 6–14 mean is 41,200; seed 5 remains
  separately reported without a located raw artifact.
- Seaquest/Frostbite distillation arms remain historical snapshots. Original
  Seaquest raw `out/final_report.json` was not found; preserve that limitation.
- NUDGE retains separate legacy research and repair directions. Two detached
  variants were tagged and their worktrees removed; master and archive history
  remain. Its shared Python environment is still used by several repositories.

The original `/Users/mikaelhailu/dev/seaquest_counterexample_distillation`
checkout remains available for Claude Code sessions. Source imports into the
mirror are snapshots; inspect and import subsequent source commits deliberately.

Sol Frostbite/Kangaroo runs finished without further interventions after the user's observation-only instruction. Asterix is likewise monitored without tactical coaching; its fixed supervisor owns learning/freeze/evaluation. Coordinator-only policy comparison and token records live on `jaxatari` under `research/jaxatari/sol_pair_2026-09-07/`; never export that analysis to these learners.

Coordinator-only review of the OCAtari history and proposed scaffold is archived on `jaxatari` at `26f0f44`, `research/jaxatari/sol_pair_2026-09-07/REFLECTION_REVIEW.md`. It distinguishes observed policy improvements from unproven scaffold effects, learning privileges from actor access, and cumulative memory from independent discovery. No simulation, learner message or scaffold change resulted from this review.

Asterix and Frostbite v2 both completed and were independently verified/archived.
Their thread heartbeat
`asterix-sol-high-beobachten` (display name "Asterix und Frostbite v2 beobachten"),
was paused after final verification/archive/token collection and ledger
updates; no learner interventions or replacement runs occurred. Coordinator record: `jaxatari`,
`research/jaxatari/sol_pair_2026-09-07/ASTERIX_MONITOR.json`. The completed
Pong/Frostbite/Kangaroo comparison and token coverage are archived at `9c86ca1`,
`research/jaxatari/sol_pair_2026-09-07/RESULTS.md` on `jaxatari`.

## Result comparison and run names

The six completed JAX runs are displayed as `seaquest-v1`, `pong-v1`,
`frostbite-v1`, `frostbite-v2`, `kangaroo-v1`, and `asterix-v2`, with a
`jaxatari-` prefix in plots. v1/v2 labels distinguish the initial versus
scaffold-v2 series, not successive policy edits. Seaquest-v1 used the earlier
bespoke scaffold and Astra/high. Historical Atari references are explicitly
labeled, including Asterix RGB and both Kangaroo policies.

At the user's request, branch `jaxatari-asterix` was renamed to
`jaxatari-asterix-v2` (metadata `d5d9f6c`). Historical run ID, frozen configs,
result paths and hashes remain unchanged. This is not a new learning run or
panel consumption. Median/mean figures, exact values and limitations are on
`jaxatari` at `research/jaxatari/results_comparison_2026-09-07/README.md`.
No new evaluation was performed; different game scales and Asterix horizons
are explicit, with no HNS or controlled scaffold-effect claim. English interactive views add hover/focus/click statistics, including sample variance from retained episode returns (`interactive-data.json`); missing Pong reference statistics remain unknown.

The subsequent user-requested single grouped chart uses median-based HNS against published DQN Zoo ALE baselines (`hns-data.json`). This is an explicitly labeled ALE-reference normalization, not a measured JAX-native human benchmark; Asterix horizon differences remain. Hover retains mean, IQM and sample variance.

## Next work and validation discipline

1. Select the discovery batch budget and pin the shared inputs/runtime. Review
   the Asterix-specific consumed-seed union; the kit's schema example is not a
   completed inventory. Export capsules and use fresh agent contexts.
2. Run the independent comparison, freeze every candidate before revealing
   validation outcomes, report every replicate, then consider cumulative
   successors. No budget profile has been selected in the recorded preparation.
3. Reconcile shared runtime code only as a separately scoped integration. The
   two foundries' history/branch consolidation is complete; their nine differing
   shared-runtime paths have not been merged. Main retains the older runtime.

Before any evaluation, consult the [canonical panel ledger](consolidation/CONSUMED_PANELS.json)
and newer branch/source records. Reserve before execution and record partial,
failed and censored attempts. Main's legacy promotion command hashes only the
entrypoint and burns after evaluation; it is not the upgraded global gate.
Copying a policy, resetting a branch or importing history does not restore seed
freshness. Preserve observation/clone permissions and horizon/censoring labels
when comparing results.

Frostbite v3 run `jaxatari-frostbite-v3-sol-high-20260907-01` completed final evaluation at 20:39:06 UTC. Learning was ended at the user's explicit request after 35m07.48s and 444,627 charged/executed native frames, before the 7200s/1M caps. The unchanged supervisor froze the last saved policy (learner SIGTERM, exit -15); there was no coordinator candidate reselection or game-specific intervention. Final reserved seeds 870000–870019 are consumed: mean 2,884.5, median 2,835, IQM 2,864; all 20 natural endings, no censors. Four mailbox FileNotFoundError requests retained; no final evaluation errors. All 4,199 pinned files and final policy/episode statistics verified unchanged before raw-artifact relocation. Token usage is unknown because the interrupted ephemeral CLI turn emitted no completed-turn counter.

Result archive: `jaxatari-frostbite-v3-sol-high-20260907-01@bf0aabb`, `research/jaxatari/runs/jaxatari-frostbite-v3-sol-high-20260907-01/RESULT.md`. Bulk artifacts and directly readable compact coordination copy: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/archives/jaxatari-frostbite-v3-sol-high-20260907-01`. Historical absolute paths remain evidence; ARCHIVE_LOCATION.json maps the relocation. The original branch name `jaxatari-frostbite-v3` was recreated at exact prepared e098616 in the same worktree, with previous run artifacts moved out. No replacement learner or extra evaluation was launched. Read-only observer stopped; monitoring heartbeat is paused after canonical commits.

Frostbite continuation `jaxatari-frostbite-v3-sol-high-20260907-02-continuation` is reserved for launch on `jaxatari-frostbite-v3-sol-high-20260907-01`, source d69fcb9, using the existing `.local/jaxatari/worktrees/jaxatari-frostbite-v3` worktree. Fresh Sol/high context, 1800s/500,000 native frames, CPU. This is cumulative learning from parent policy 6b49a89f and public development evidence, not independent discovery. The English user-provided prompt replaces the exported run briefing; inherited-start wording and budget/provenance metadata were adapted. Manual, public observation and tool transport/isolation remain unchanged. New final seeds 880000–880019 reserved after 98-record review. The separate empty branch `jaxatari-frostbite-v3@e098616` remains available but is no longer checked out. No extra worktree retained.

Continuation jaxatari-frostbite-v3-sol-high-20260907-02-continuation launched 2026-09-07T20:49:17.810464+00:00 with deadline 2026-09-07T21:19:17.810464+00:00. Actual Python/source-denial preflight passed. Learner thread `01a07da1-f67f-7a40-950f-6d15796948b1`; supervisor 14442. Coordinator-only `.local/jaxatari/frostbite-v3-continuation-coordination/monitor.py --report` and active heartbeat `frostbite-v3-live-beobachten` report new ~10K-frame milestones and archive the final result. No hints or replacement runs. Interim tokens remain unknown until CLI turn completion.

Frostbite continuation `jaxatari-frostbite-v3-sol-high-20260907-02-continuation` was stopped at the user’s request before final evaluation at 2026-09-07T21:11:52Z. Learner, supervisor and observer stopped. Archived at `391158b` on `jaxatari-frostbite-v3-sol-high-20260907-01`, `research/jaxatari/runs/jaxatari-frostbite-v3-sol-high-20260907-02-continuation/RESULT.md`. The current policy reproduces development mean 3,645 / median 3,040 across eight natural episodes; these are not held-out results. Last recorded native frame budget: 344,466 charged/executed; elapsed 22m34.88s versus caps 1800s/500K. Eleven request errors and unavailable interrupted-turn token totals retained. All 4,199 pinned files unchanged, inherited policy unchanged. No final episode or evaluation reservation file was created; seeds 880000–880019 are cancelled-unused, historical reservation retained, no automatic reuse authorization. Raw artifacts remain ignored in the existing worktree. No branch reset, new worktree, replacement run or extra evaluation. Heartbeat is paused after canonical archival.

## Scaffold v3.0.1 parallel evaluations

`jaxatari-scaffold-v3.0.1@c3175ad` adds bounded asynchronous public policy
evaluations (two global episode workers, shared CPU JIT, independent states,
isolated policy processes, central accounting/history). Existing v3/manuals/
learning prompt and active/historical run implementations are unchanged.
Synthetic tests: 47 passed, five existing opt-in skips; ten targeted tests
passed after a terminal-status fix. Four clean exports. Real CPU check:
98,432 diagnostic frames, exact serial/parallel public trajectories, 4,200
pinned files unchanged. Pong 1.32x throughput and Frostbite 1.09x versus the
old synchronous call; Frostbite two-worker throughput was 7% below the new
single-worker route. Selectable workers=1; no universal speedup claim, no
learner/final panel. [Report](research/jaxatari/scaffold_v3_0_1_2026-09-07/REPORT.md).

## Montezuma v3.0.1 preparation

`montezuma-v3.0.1@dac23e3` is checked out in the existing root worktree, directly based on `jaxatari-scaffold-v3.0.1@c3175ad`. No additional worktree created; previous jaxatari branch preserved. Game binding/configuration and coordinator documents only; manual, generic prompt, sensor, parallel engine and supervisor unchanged. Fresh seven-file preview with empty memory/no policy; actual Python/python3 sandbox checks passed, four source/private reads denied per interpreter and public asynchronous API imports verified. Zero native frames and model calls, no learner/final panel. Defaults 7200s/1M frames, model/reasoning/panel unassigned. Worker count remains selectable with no Montezuma throughput measurement. Existing static-background/laser sensor omissions and short historical manual limitations remain explicit. Entrypoint JAXATARI.md; evidence `research/jaxatari/preparations/montezuma_v3_0_1/RESULT.md` on that branch.

Montezuma preparation follow-up: `montezuma-v3.0.1@da07803` replaces the short
summary with the complete user-supplied HTML manual (punctuation repaired),
visually compared with the original five-page Parker Brothers scan. A separate
manual-derived goal briefing and generic partial-observation/own-memory hint
were added; original torch-reward contradiction retained. Sensor/runtime/API
unchanged. Reserved short CPU check on dac23e3 passed with 1,200 native frames:
exact clone replay, serial/parallel public traces, accounting and isolated final
path; 4,200 pinned files unchanged. No learner/held-out panel. Seven-file preview
at `.local/jaxatari/prepared/montezuma-v301-manual/capsule` in root checkout.
Evidence: `research/jaxatari/preparations/montezuma_v3_0_1/MANUAL_RUNTIME.md` on
that branch. This supersedes only the manual/prompt status in the prior entry.

## Ms. Pac-Man v3.0.1 preparation — 2026-09-08

`mspacman-v3.0.1@585c3d6` is prepared in the existing main-directory worktree,
from `montezuma-v3.0.1@d9b8c80`, scaffold base `c3175ad`. Entry JAXATARI.md;
evidence research/jaxatari/preparations/mspacman_v3_0_1/RESULT.md on that branch.
User's manual preserved verbatim; fresh empty-memory capsule, unchanged generic
prompt, new game binding and current-screen object sensor with rendered maze
walls. CPU smoke earned 200 points using fixed actions; exact clone replay,
serial/parallel parity and actual sandbox checks passed. 2224 diagnostic frames
on public seeds 0/1, no held-out panel or learner. Defaults 7200s/1M frames;
model/reasoning remain unset. No original Atari fidelity, strong policy, full
episode outcome or throughput gain is claimed. Reserve a fresh panel and export
a new capsule before any learning launch.

## Active Ms. Pac-Man run — 2026-09-08

`jaxatari-mspacman-v301-sol-xhigh-20260908-01` started at 2026-09-08T01:09:35.948272+00:00 on `mspacman-v3.0.1`,
prepared source 585c3d6. CPU, GPT-5.6-Sol/xhigh, 7200 seconds / 1M learning
frames. Deadline 2026-09-08T03:09:35.948272+00:00. Actual Python/source-isolation
preflight passed. Fresh capsule exactly matched prepared preview before date
injection; empty memory and no policy. Final seeds 910000–910019 reserved on
main at 5f0f9a0; final evaluation is separate from learning caps.
Learner 01a07e90-45bc-7e21-85df-2b6a1fa9fdc9, supervisor PID 36523.
Compact records: research/jaxatari/runs/jaxatari-mspacman-v301-sol-xhigh-20260908-01/.
Raw run/status: .local/jaxatari/runs/jaxatari-mspacman-v301-sol-xhigh-20260908-01/private/.
Supervisor runs independently of this chat and owns freeze/final evaluation.
Do not change the pinned runtime or inject game-specific guidance.

## Ms. Pac-Man run completed — 2026-09-08

`jaxatari-mspacman-v301-sol-xhigh-20260908-01` completed at 02:06:43 UTC.
Final 20 reserved seeds 910000–910019 consumed, all natural endings: mean
2468.5, median 2470, IQM 2438 (original-Atari HNS 32.53%, 32.55%, 32.07%).
Learning ended normally after 54m22.56s because the 256-MiB public-history quota
blocked the next experiment: 712585 charged / 711333 completed learning frames,
below the 7200s/1M caps. Final evaluation used 66526 additional native frames.
Selected development mean 4013.75 did not transfer to the final panel.
CLI usage: 10989862 input (10795008 cached) + 45166 output tokens. No game-specific
intervention; 4204 runtime files and final policy verified unchanged. Compact
policy/results/usage: research/jaxatari/runs/jaxatari-mspacman-v301-sol-xhigh-20260908-01/.
This completion supersedes the preceding active-run status; see RESULT.md for
quota, generalization and sensor-comparison limitations. No new evaluation run.

## Ms. Pac-Man cumulative continuation reserved — 2026-09-08

`jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02` is reserved on
`mspacman-v3.0.1@dfdeb05`. Fresh isolated GPT-5.6-Sol/xhigh context, CPU,
7200 seconds and 1M **new** native learning frames. It cumulatively inherits only
the exact parent policy `50a8dd…591981`, unchanged manual/interface rules and a
sanitized public-development handoff; parent final-evaluation data, private/native
data and opaque history handles are excluded. Scaffold v3.0.2 raises the lossless
public-history payload limit to 512 MiB after the parent's measured quota failure;
sensor, actions, randomness and row semantics are unchanged, and 53/53 tests
passed without game frames. Final seeds 920000–920019 are reserved here before
execution and remain inaccessible to the learner. Compact pre-run records are at
`research/jaxatari/runs/jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02/`.
Learning started at 2026-09-08T07:59:59.454877+00:00, deadline 09:59:59 UTC.
Actual selected-Python and protected-source denial preflight passed with zero
frames. Learner context `01a08007-fbdb-79c2-872b-7a974302721c`, supervisor PID
43715. Supervisor owns freeze/final evaluation and runs independently.

## Ms. Pac-Man cumulative continuation completed — 2026-09-08

`jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02` completed normally at
09:38:31 UTC on `mspacman-v3.0.1@2d92b6d`. Final seeds 920000–920019 are
consumed: all 20 episodes ended naturally, no censors, mean 3233.5, median 2815,
IQM 3026. Against the parent's different fresh panel this is a descriptive
31.0% / 14.0% / 24.1% increase; it is not a paired comparison.

The narrow public respawn-memory repair reproduced development mean 4237.5
versus exact parent baseline 4013.75; 32 matched post-death branches yielded
7 wins, 25 ties, 0 losses. Learning used 376699 new frames in 5729.12
wall-clock seconds; final evaluation used 74604 separate frames. User-reported
laptop sleep/offline time counted against the deadline but the process resumed
without corruption. History used 139373628 of 536870912 accounted bytes and
passed integrity checks. Learner exit 0; all 4204 runtime files and frozen policy
verified unchanged. Compact result:
`research/jaxatari/runs/jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02/RESULT.md`.

## Shared original-like JAXAtari assets installed — 8 September 2026

At the user's request and after the official ownership/non-distribution
confirmation, the shared asset package was replaced in place. 3,881 sprite
files and 69 state files; 3,353 sprites changed and 36 added versus the old
freeze. Original mode is active. No policy tests or game frames were run; no
second installation, policy changes or Python-package changes. Existing result
identities remain historical. New processes across default JAXAtari worktrees
use these assets; OCAtari is unaffected. See
[installation record](research/jaxatari/assets_original_2026-09-08/REPORT.md).

## System-identification v4 learning runs — 8 September 2026

Fresh English v4 runs completed learning on `mspacman-v4` and `frostbite-v4`
without coordinator gameplay intervention, but both supervisors rejected the
voluntary-stop certificate before freeze. RUN.md/TOOLS.md require experiment
cost, expected information and reason-not-run semantically, while the validator
requires the unpublished exact keys `experiment`, `estimated_native_frames`,
`expected_information` and `reason_not_run`. Both learners independently
used the plausible key `estimated_native_frame_cost`; Frostbite also used
`name`. No final seed was revealed or executed.

Ms. Pac-Man used 753,569 learning frames and all four one-way protected
development folds. Learner-selected policy `5c6422…8272c` scored exploration
mean 9,745 and protected-fold mean 6,539.375; every protected fold used that
same hash. This is approximately 142.04% / 93.80% on the descriptive
original-Atari HNS reference, not a final result. Compact failure archive:
`mspacman-v4@4aabb21`,
`research/jaxatari/runs/jaxatari-mspacman-v4-sol-xhigh-20260908-01/RESULT.md`.
Final seeds 930000..930019 remain reserved-unused with no automatic reuse.

Frostbite used 593,785 learning frames and one model-validation plus one
promotion fold. Learner-selected policy `c6da01…c5ed` scored exploration mean
4,906.25 and protected-fold mean 3,788.75; both protected folds used that same
hash. This is approximately 113.39% / 87.21% on the descriptive conventional
original-Atari HNS reference, not a final result. Compact failure archive:
`frostbite-v4@3dca105`,
`research/jaxatari/runs/jaxatari-frostbite-v4-sol-high-20260908-01/RESULT.md`.
Final seeds 940000..940019 remain reserved-unused with no automatic reuse.

The failure is a v4 scaffold-interface defect, not a policy failure. Before any
new run, publish the exact STOP schema and add a learner-callable validation
preflight. Do not manually repair either retained certificate and retroactively
open its final panel; that would erase the recorded independent failure.

## Scaffold v4.1 prepared — 8 September 2026

`jaxatari-scaffold-v4.1@f9a970f` repairs the v4 STOP interface before any new
run. English `RUN.md` and `TOOLS.md` publish the exact schema; exported learners
can run `python lab.py validate-stop` locally with zero frames, and tests lock
the public and trusted field sets together. New exports default to 2,700 seconds
and 500,000 native learning frames. All 65 scaffold tests, including five real
Seatbelt tests, and five fresh ten-file exports passed. No learner, game frame
or panel was used. Montezuma v4 preparation remains stopped and was not created.

## Natural-control scaffold v5 prepared — 8 September 2026

`jaxatari-scaffold-v5@7e3d819` builds directly on v4.1. Sticky probability is
zero; requested actions execute unchanged with action repeat four. Each native
seed receives a separately derived uniform 0..30 NOOP start whose frames are
charged and reported. Final evaluation requires 100 untouched seeds and only
natural game-over episodes enter raw-return/HNS aggregates; guards and timeouts
are censors. Semantic perception noise and random frame skipping are documented
as later, separate ablations. The 65-test synthetic suite and one clean export
passed with zero Atari frames and no learner or held-out panel.

## Montezuma and Kangaroo v5 runs reserved — 8 September 2026

Fresh independent English capsules are reserved on `montezuma-v5@b46799b` and
`kangaroo-v5@981cf67`, both with `gpt-5.6-sol` at `xhigh`, 45 minutes and
500,000 learning frames. They use the v5 natural-control track and disjoint
100-seed final panels 960000..960099 and 970000..970099. Montezuma uses the
newly installed original-like shared assets directly; the supervisor freezes
the complete runtime and asset identity before learning.

## V5.1 cumulative continuations — 8 September 2026

`jaxatari-scaffold-v5.1@c98f62d` leaves fresh v5 defaults unchanged and adds
an audited cumulative continuation: a parent 45-minute/500,000-frame allowance
plus 75 new minutes/500,000 new frames totals two hours and one million frames.
Only the parent's pre-evaluation frozen policy and public learning artifacts
transfer; final-panel data, opaque checkpoints and private broker history do
not. Two targeted zero-frame tests passed.

Kangaroo continuation `jaxatari-kangaroo-v51-sol-xhigh-20260908-02-continuation`
started on `kangaroo-v5.1@17e1e95` with GPT-5.6-Sol/xhigh and fresh final
seeds 980000..980099. It inherits parent run
`jaxatari-kangaroo-v5-sol-xhigh-20260908-01` at its verified pre-evaluation
freeze; its learning deadline is 16:09:54 UTC. Montezuma's matching continuation
`jaxatari-montezuma-v51-sol-xhigh-20260908-02-continuation` started on
`montezuma-v5.1@a11b776` with fresh final seeds 990000..990099 after its parent
freeze became available; its learning deadline is 16:13:13 UTC.

### Montezuma live viewing replay — 26 September 2026

User-requested simultaneous ALE and JAX human-rendered replays run on already
consumed seeds 9240041/9240060 with sticky=0, repeat=4 and 12 native startup NOOP
frames. ALE uses the original route; JAX uses the repaired LadderReleasePolicy.
These are viewing sessions, not a matched-policy evaluation. Reservation, freeze,
launch failures and live status are retained on `eval/montezuma-jax-transfer-20260924`
at `research/evaluations/montezuma-live-view-20260926/`; canonical ledger records
the deliberate seed reuse. Sessions have a 30-minute wall cap and repeat for viewing.
Viewer launch evidence committed as `0ddf801`; persistent foreground sessions
were verified advancing after display updates. Desktop screenshot inspection was
denied, so independent confirmation of window visibility/placement is unavailable.

## King Kong OCAtari-v0 learning — 28 September 2026

Two independent fresh King Kong runs launched on
`ocatari-kingkong-v0-20260928@8a4f190` with GPT-5.6-Sol/xhigh, two hours each,
original v0 diagnostic tools and object-only evaluated policies. OCAtari vision
grounding replaces the empty installed RAM detector; ladders are included,
custom platforms are not. No central frame quota and no matched-sensor JAX
comparison claim. Learners started at 14:06:36 UTC; learning deadline 16:06:36
UTC, then automatic final evaluation on disjoint reserved 20-seed panels.
Fresh exports, runtime hashes, preflight retry evidence and reservations are
linked in `research/ocatari/kingkong-v0-20260928/`. These are launch snapshots,
not completed results; consult the recorded private status paths.

## Kangaroo A3 supplemental 180K-frame evaluation — 1 October 2026

User requested Kangaroo policy evaluation at a 180,000-native-frame horizon.
Scope clarification offered; initial scope is the completed A3 final policy from
this conversation (current 6.1 A2 learner is still active). Frozen policy c9db2910
and source570687a remain unchanged, sticky0/repeat4. Twenty fresh seeds
100001045..100001064 reserved before execution; one-shot launchd evaluation
PID18290 started13:03 UTC, two workers, decision cap45,000. Original 800K-frame
results remain intact. Runtime files/packages/interpreter and policy checked
before execution and rechecked afterward. Evidence and live path:
`research/jaxatari/evaluations/kangaroo-a3-180k-20261001/`,
`.local/jaxatari/evaluations/kangaroo-a3-180k-20261001/`. No policy adaptation;
report horizon return and natural/horizon terminations separately.

## Run storage redesign handover — 19 October 2026

[Design requirements and session handover](research/jaxatari/coordination/run-storage-redesign-20261019/HANDOVER.md) records the user-selected central `.runs/<game>/<run-id>` layout, complete migration before switching new starts, compact run overview, verified post-completion JSON compression, and worktrees as development tools only. Analysis/documentation scope; no migration, runtime changes, cleanup or new experiments authorized by this handover. Next step is a complete run inventory distinguishing originals, exports and diagnostics.
