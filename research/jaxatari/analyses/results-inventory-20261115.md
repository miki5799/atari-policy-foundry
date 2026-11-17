# Results inventory for figure and analysis work — 15 November 2026

**Dated record, not a living document.** It describes the tree at `main`
`23f02191` on 15 November 2026 and is not updated afterwards; a later inventory is a
new dated file. It adds no result, interprets nothing and changes no existing
record. No link to it was added elsewhere.

## Scope and method

- **Inventoried roots.** `results/`, `research/jaxatari/analyses/`,
  `research/jaxatari/studies/`, `research/jaxatari/evaluations/`. Top-level
  `studies/` and `evaluations/` do not exist; the two roots are the ones under
  `research/jaxatari/`.
- **Not inventoried.** The siblings `research/jaxatari/analysis/` (singular:
  `ocatari-fidelity-20260926`, `reward-alignment-20260928`) and
  `research/jaxatari/runs/`, plus `coordination/`, `development/`, `paper/`,
  `scaffolds/`, `assets_original_2026-09-08/`.
- **Granularity.** One row per record directory (or top-level file, or one
  family with a count). Every immediate child of the four roots has a row.
- **Read-only, partial reading.** The data was not modified or re-derived. For most
  records only the opening, the closing section and the `limits`/`scope` fields of
  their JSON were read. "None stated in the parts read" therefore does not mean the
  record states none. Score values are not copied here; the row names the file to
  read them from.
- **Language.** Many 2026-10-14 to 2026-10-16 records are German; their content
  is paraphrased in English. Quoted file and field names are original.
- **Raw data pointers.** Several records point at raw data in `.runs/...` (e.g.
  `.runs/_studies/...`, `.runs/_diagnostics/...`) or in the local registry. These
  paths are recorded as stated; none exists in this worktree and none was opened.
- **Status is as recorded, not live.** Status words (completed, evaluating,
  running) are those in the record at its own date.
- **"Exploratory" column.** `self` = the record or its parent README says so
  itself. `blanket` = only the project-wide statement in `PROJECT_STATE.md`
  applies ("All existing runs are exploratory and establish no controlled
  comparison"). `n/a` = no outcome data. Where a record calls itself a controlled
  comparison (O13 records), its own wording and own limits are reported as stated.
- **Kind** values: **DATA** measured outcome data; **COST** accounting or
  resource evidence only; **QUAL** synthetic/metadata qualification, zero native
  frames; **REVIEW** source or peer review, zero frames; **PLAN** proposal, plan or
  contract; **LAUNCH** launch/reservation/status snapshot; **EXPORT** curated copy
  of earlier records.
- **Recurring limits.** Across the records read, these statements recur:
  episodes within a run are not independent learner replications; one learner per
  condition; fresh evaluation panels differ per run; consumed development seeds are
  not fresh; native frame horizons differ between records (4,096 / 100K / 800K / 20M).
  They are stated per row only where the row's record says them.

---

## 1. `results/` (exploratory snapshot of 8 October 2026)

`results/README.md` states the whole directory is "exploratory results, provided as
placeholders for a later scientific evaluation protocol" and "do not establish a
benchmark ranking or a causal advantage of one scaffold". Catalog scope: 71 recorded
runs (59 completed, 5 failed, 4 cancelled, 3 active/unknown, as recorded; the 8
October labels are not process checks). Evaluation contract stated: CPU JAXAtari
semantic observations, action repeat 4, sticky 0, no startup NOOPs.

| Path | Kind | Question / contract | Format | Runs / seeds | Expl. | Limits stated in the record |
|---|---|---|---|---|---|---|
| `results/README.md` | DATA (summary) | Six-game cohort: latest completed v4.1.2–20M / GPT-6.1-Sol / xhigh run per game, chosen by date. 2 h / 20M learning-frame cap; final per-episode cap 20M frames / 2 h. Table of final mean, median, natural/horizon counts, learning frames used | Markdown + `assets/results/cohort.png` | One learner per game, 20 evaluation seeds (Kangaroo: 1, see below) | self | Frostbite: unchanged frozen policy re-evaluated after a simulator repair, consumed 20-seed panel deliberately replayed. Kangaroo: single deterministic 20M-frame horizon return after retrospective panel reduction, not a natural game score. Seeds are not learner replications; score scales differ; no ALE parity, no human normalisation; concurrent CPU load and simulator revisions limit comparison |
| `results/selected-cohort.json` | DATA | Complete final score arrays, episode outcomes, frozen-source identities, metadata checksums for the six cohort runs (`schema`, `snapshot_date`, `selection`, `cohort{game→…}`) | JSON | the six cohort runs (run IDs in file); seeds per episode in file | self | "no best-of selection" per `selection` field |
| `results/{frostbite,kangaroo,kingkong,mspacman,donkeykong,seaquest}/` (6 dirs) | DATA | Per-game page: `README.md`, `result.json` (keys: `run_id`, `configuration`, `recorded_status`, `learning_frames_charged/completed`, `episode_outcomes`, `recorded_metrics`, `policy_sha256`, `episodes`, `final_returns`), `policy/` byte-verified copy of the frozen policy | MD + JSON + Python policy | One run per game; run IDs in each `result.json` | self | Per-game READMEs repeat the README limits; Frostbite and Kangaroo carry the two revision caveats above ("No untouched-panel claim"; "not a natural game-over return"). Raw runtime installations not bundled |
| `results/catalog.json` | DATA (metadata) | Complete central-run catalog of 71 recorded runs with all statuses incl. failed/cancelled (`status_counts`, `runs`) | JSON | all 71 recorded runs | self | Central run store only; "Missing fields remain null"; status labels "may be stale"; score summaries "may include horizon-limited episodes" with explicit outcome counts |
| `results/run-artifacts.json` | EXPORT index | Index, exact policy hashes and original-record checksums for `results/runs/` (`counts`, `runs`, `preservation`, `excluded_content`) | JSON | 71 runs | self | Reading/preservation surface, "not a complete execution base" (`runs/README.md`) |
| `results/runs/` (71 run dirs + `README.md`) | DATA / EXPORT | Essential artifacts per recorded run: `README.md`, `artifact.json` (compact configuration, freeze/stop identity, final episode records), `policy/` (60 verified frozen policy sets; 11 runs have none) | MD + JSON + Python | 71 runs, ID pattern `jaxatari-<game>-<scaffold>-<model>-<effort>-<date>-<nn>`; games: donkeykong, frostbite, kangaroo, kingkong, mspacman, seaquest | self | Failed-run episode files kept; Kangaroo's original reduced panel and Frostbite's evaluation revisions kept separate from the effective panels; "Missing fields and episodes are not reconstructed"; raw conversations and development histories stay local |
| `results/context/` (`README.md`, `runs.json`) | DATA | Descriptive context: every completed central-store A3.2 / GPT-6.1-Sol / xhigh run (2 h / 1M frames learning; 800K-frame final horizon) per game, including all repeats | MD + JSON | 9 rows: Donkey Kong ×3, Frostbite ×1, Kangaroo ×1, King Kong ×3, Seaquest ×1 (dates 5–6 Oct) | self | "Descriptive context, not a matched scaffold comparison"; different prompt/tool contracts and budgets prevent ranking; one learner per row; no best replication selected |
| `results/learning-notes/` (23 run dirs + `README.md`) and `results/learning-notes.json` | EXPORT | Frozen learner-authored notes per run (`MODEL.md`, `FRONTIERS.md`, `MEMORY.md`, `LEARNING_REPORT.md`, `STOP.json`; 105 files, 254,740 bytes) | MD + JSON | 23 retained runs | self | "Historical learner-authored outputs, unvalidated and possibly retained templates. Never current rules or independent-discovery input"; hashes verify identity, not findings |

---

## 2. `research/jaxatari/studies/`

All three are 2026-10-20/22 studies with GPT-6.1-Sol/xhigh. Raw data lives under
`.runs/<game>/<run-id>` and `.runs/_studies/...` (not in the tree; not opened).
`fixed-seed0-v1` contains contract/acceptance/launch files only; no result file for
it is in the tree.

| Path | Kind | Question / contract | Format | Runs / seeds | Expl. | Limits stated in the record |
|---|---|---|---|---|---|---|
| `studies/experiment-design-v1/` (`STUDY.md`, `ACCEPTANCE.json`, `LAUNCH.json`, `queue.py`, `analyses/`) | PLAN + LAUNCH | German. "Explorativer A3.2-Vergleich" (title): does freely chosen step-wise interaction help policy development versus completed, pre-bounded policy rollouts only (free vs rollout; 1M frames / 7,200 s; 20 fresh final seeds ≤800K frames per episode). `LAUNCH.json` is a dated launch snapshot ("not live status or scientific results") | MD + JSON + Python | 6 learners (free and rollout × Donkey Kong, Kangaroo, King Kong), e.g. `expdesign-donkeykong-rollout-20261020-01`; 120 reserved starts, seeds 100002032–100002151 | self | "One learner per condition/game, no reliable significance or general-superiority statement"; episodes are not independent repetitions; lower score is no evidence of technical compromise; historical peak values are orientation only |
| `studies/experiment-design-v1/analyses/donkeykong-rollout-20261020/` (`SYNTHESIS.json`, `DEVELOPMENT.json/.svg`, `COMPARISON.json`, `ACCESS.json`, `STRATEGY_AUDIT.json`, `STRATEGY_RECONSTRUCTION.json`, `VALIDATED_HISTORY.json`, `VIEWING_*.json`) | DATA (retrospective) | Retrospective synthesis of the Donkey Kong rollout-arm learner's development; final result fields under `SYNTHESIS.json:result` | JSON + SVG | Run `expdesign-donkeykong-rollout-20261020-01`; 20 final episodes | self | Zero new frames. `scientific_status.not_identified` lists causal benefit of trajectory access, free-vs-rollout effect, robustness to changed dynamics, independence from pretrained knowledge |
| `studies/experiment-design-v1/analyses/startup-noops-20261020/` (`RESERVATION.json`, `RESULTS.json`) | DATA | Two final rollout policies re-run under 20 startup-NOOP delays (1–30), 100,000-frame cap | JSON | 2 policies (Donkey Kong, Kangaroo), one reused native seed per game, 20 NOOP conditions | self | `scope_and_limits`: delays are perturbation conditions, not independent learners or worlds; NOOP 0 reference reused from existing data; no free-arm or old A3.2 policy evaluated; Kangaroo NOOPs are single native frames |
| `studies/experiment-design-v1/analyses/startup-noops-free-20261020/` (same two files) | DATA | Same 20 NOOP conditions applied to two unchanged free-arm final policies | JSON | 2 free policies, 40 new episodes, one reused seed per game | self | Differences "do not identify a causal benefit of experiment access or its restriction"; policies may hold different internal memory; no zero-NOOP baseline added |
| `studies/fixed-seed0-v1/` (`CONTRACT.json`, `ACCEPTANCE.json`, `INSTALLATION.json`, `LAUNCH.json`, `queue.py`) | PLAN + QUAL + LAUNCH | Schema `fixed-development-seed-study-v1`: King Kong development restricted to native seed 0 (free vs rollout), transfer to fresh seeds; free Donkey Kong without mandatory folds. `ACCEPTANCE.json`: 5 synthetic tests, no model calls or episodes | JSON + Python | 3 runs: `fixed0-kingkong-free-20261020-01`, `fixed0-kingkong-rollout-20261020-01`, `nofolds-donkeykong-free-20261020-01`; King Kong 20 fresh finals + seed 0 reported separately | self (contract) | One learner per condition; final seeds not learner replications; vs earlier King Kong cohort, seed breadth and fold obligations change jointly; Donkey Kong uses a successor contract |
| `studies/seedbreadth-access-v1/` top level: `CONTRACT.json`, `STATUS_20261022.json`, `LAUNCH.json`, `INSTALLATION.json`, `ACCEPTANCE.json`, `DISPATCH_REPAIR_20261022.json`, `STORAGE_RECOVERY_20261022.json`, `MSPACMAN_AMENDMENT/ACCEPTANCE/INSTALLATION/LAUNCH.json` | PLAN + LAUNCH (+ status snapshot) | Schema `seedbreadth-access-factorial-v1`: fixed seed 0 vs broad pool of seeds 0–7 × rollout-only vs free, per game (Seaquest, Frostbite, Donkey Kong; amended to Ms. Pac-Man). `STATUS_20261022.json` = snapshot of 22 Oct 13:10 UTC (4 terminal learners, 8 reservations dispatching) | JSON + Python + patches | Planned 172 final episodes (164 exclusive seed IDs, 160 fresh stochastic); one learner per cell | self (contract/limits) | Per cell one learner, no method superiority; fresh panels disjoint not paired; game manuals differ so cross-game differences are not an isolated factor; "No fixed-vs-broad contrast complete for any game"; Frostbite broad/free lacks a complete primary (policy response timeout at one seed; 19-case mean descriptive only); Donkey Kong seeds do not diversify gameplay |
| `studies/seedbreadth-access-v1/analyses/seaquest-fixed0-development-20261022/` (`ANALYSIS.json`, `development_curve.png`, `SELECTED_TRACE_DETAILS.json`, `LEARNER_MESSAGES.json`, `SOURCE_EVIDENCE.json`, `diffs/`, `sources/`, `plot_curve.py`, `trace_analysis.py`, `selected_trace_details.py`) | DATA (retrospective) | Read-only reconstruction of the two completed Seaquest fixed-seed-0 learners (free vs rollout); final panel fields in `ANALYSIS.json:final_fresh_panels` | JSON + PNG + Python | 2 learners; 20 fresh finals each, different disjoint panels; seed 0 development | self | Zero new frames. `limitations`: one learner per access condition; different panels; 800K final horizon vs 100K rollout development vs variable free development; surface-reward split from observed y≤46; one seed, one local code intervention; broad-seed comparisons outside scope |
| `studies/seedbreadth-access-v1/analyses/frostbite-final-repeat-20261022/` (`LAUNCH.json`, `RESERVATION.json`) | LAUNCH | Technical repeat of the incomplete Frostbite broad/free final evaluation; keys include `original_result_preserved`, `automatic_retries` | JSON | New reservation; original primary mean recorded in `RESERVATION.json` | none stated | Per the 27 Oct evaluation README, this repeat is "historical candidate-selection evidence only". No outcome fields in these two files were read |

---

## 3. `research/jaxatari/evaluations/` (frozen-policy evaluations)

| Path | Kind | Question / contract | Format | Runs / seeds | Expl. | Limits stated in the record |
|---|---|---|---|---|---|---|
| `evaluations/kangaroo-a3-180k-20261001/` (`evaluate.py`, `reservation.json`, `status.json`) | LAUNCH | Frozen-policy evaluation script and reservation; `status.json` last read `state: evaluating`, `panel_status: consumed-before-first-episode`, `completed: 2` (1 Oct 13:04 UTC) | JSON + Python | A3.2 Kangaroo policy; seeds in `reservation.json` | blanket | No outcome data in tree. Status is a snapshot, final state not recorded here |
| `evaluations/kangaroo-mod-transfer-20261027/` (`README.md`, `RESULT.md`, `RESULTS.json`, `RESERVATION*.json`, `SETUP_FAILURE_01.json`, `summarize.py`, `figures/` with 3 PNG + 3 SVG + README) | DATA | Four unchanged policies (Free, Rollout, historical A3.2, historical v4.1.2 from the 20M run) on base + six object-visible Kangaroo mods; ≤800K frames per cell; repeat 4, sticky 0, no startup NOOPs. `RESULTS.json` rows carry bounded return, frames, endings, layout transitions, first object-observation difference | MD + JSON + PNG/SVG | 4 policies × 7 conditions = 28 cells, one deterministic trajectory per cell; seeds 100002458–100002478 (first three policies) and 100002479–100002485 (v4.1.2 column); an earlier reservation of 21 IDs retired after a setup failure | self ("descriptive transfer evidence") | One deterministic trajectory per cell and one learner per policy, "no causal method-superiority claim"; raw `rescues` field is not a valid event count (action-repeat-4 sampling); the v4.1.2 base is a new 800K control, the historical 20M result is not an 800K reproduction target; stalled trajectories reaching the cap with zero points are not survival. Raw traces in `.runs/_diagnostics/kangaroo-mod-transfer-20261027-02/` (not opened) |
| `evaluations/frostbite-mspacman-mod-transfer-20261027/` (`README.md`, `LAUNCH.json`, `RESERVATION.json`) | PLAN + LAUNCH (no result in tree) | Six frozen policies per game on base + mods: Frostbite 3 conditions (360 episodes), Ms. Pac-Man 6 conditions (720 episodes); 20 paired fresh seeds per game; ≤800K frames per episode; evaluation max 864M frames | MD + JSON | Planned 1,080 episodes, 44 reserved seeds (+2 qualification seeds per game). `.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01` | self (diagnostic) | Seeds are native replications, not learner replications; `left_igloo` omitted from the sensor; 256-frame qualification prefix can miss later differences. `PROJECT_STATE.md` (not this folder) records the run as stopped after eight of nine cells, Ms. Pac-Man `random_ghost_navigation` unfinished, `queue-status.json` still "running", and a result note still to be written. Frostbite broad8-Free original final is incomplete |

---

## 4. `research/jaxatari/analyses/` (60 directories)

Paths below are relative to `research/jaxatari/analyses/`. The main result carrier
is `RESULT.md`/`REPORT.md` with evidence JSON beside it unless another file is named.
"Expl." is `n/a` for records with no outcome data.

### 4a. Results-bearing analyses (the ones with outcome data)

| Path | Kind | Question / contract | Format | Runs / seeds | Expl. | Limits stated in the record |
|---|---|---|---|---|---|---|
| `mspacman-v5x-20260911/` (`REPORT.md`, `evidence.json`, 3 version dirs with `policy.py`, `result.json`, `freeze.json`, `status.json`, `STOP.json`, memory/model notes) | DATA | Ms. Pac-Man v5.1 / v5.1.2 / v5.2 policy comparison: table of final mean, median, IQM, natural N, learning time, charged frames | MD + JSON | 3 learners (v5.1 Sol/xhigh; v5.1.2 and v5.2 Sol/high), 8 Sept; 140 individual final episode records | blanket | Different final panels and model/reasoning settings "prevent causal ranking"; development claims come from learner reports and static inspection, not replay; runtime-unchanged flags are supervisors' own; coordinator findings must not enter a discovery capsule |
| `seaquest-sol-policies-20261001/` (`findings.json`, `metrics.json`, `analyze.py`, 3 policy copies) | DATA (offline audit) | Coordinator analysis of three successful Seaquest runs (two GPT-6.1 Sol, one GPT-5.6 Sol A2); policy structure, charged frames, synthetic probes | JSON + Python | `jaxatari-seaquest-a2-gpt61-sol-xhigh-20261001-01` and two others (IDs in `metrics.json`) | blanket | Zero new frames; "no policy change and no new evaluation"; limit fields beyond `scope` not read |
| `frostbite-evaluation-stop-20261005/` (`RESULT.md`, `record.json`) | DATA + process record | Frostbite evaluation terminated by user request; preserves 8 natural completed, 9 censored episodes and 1 policy failure | MD + JSON | 18 episode records from 20 originally reserved seeds (e.g. 100001461/462 censored; 463/464 never started) | blanket | `final_panel_incomplete` remains true; partial results excluded from complete-panel comparisons; the known upstream igloo/bear deadlock was established by earlier evidence, not re-profiled; the separate policy timeout is not attributed to it; no new frames |
| `kangaroo-final-seed-policy-20261005/` (`RESULT.md`, `branches.json`) | PLAN / contract change | Final seed policy for non-sticky Kangaroo scaffolds: one final seed 0 | MD + JSON | Nine scaffolds listed in `branches.json`; seed [0] | n/a | 27 synthetic export/contract tests + 8 allocator checks; zero gameplay; no version increment. Explains why `results/kangaroo` reports one episode |
| `baseline-consistency-20261007/` (`RESULT.md`, `evidence.json`) | REVIEW | German. Consistency check of baseline scaffolds A2.x / A3.x (A2@ae47b81, A3@0984344, A3.1@45a5d44, A3.2@5bf7f66) | MD + JSON | none | n/a | "No unabhängige Discovery"; startability, result classification and independent validation not consistently given |
| `harness-open-points-20261014/` (`RESULT.md`, `DEVELOPMENT_PLAN.md`, `audit.json`, `development-plan-index.json`) | PLAN / status | German. Reconciliation of 27 open harness/scaffold items of 13 Oct: 4 done, 12 partly, 11 open | MD + JSON | none | n/a | Status as of 14 Oct, superseded by later audit below |
| `journal-pilot-final-research-closeout-20261016/` (`RESULT.md`, `ASSESSMENT.json`, `HANDOFF.md`, `OBJECTIVES.json`, `evidence/`, 3 py) | DATA | German. Closeout of the unchanged journal pilot: journal vs control in three blocks B1–B3, learner primary values, learning/final frames per slot | MD + JSON | 6 learners (3 pairs); 5 scored; B2 journal failed, final panel missing; 4 nested natural finals per panel, disjoint panels | self ("kleiner beschreibender Pilot") | "Journal effect not fully determinable with this series"; 6 assignments, no 20 independent replicates; the two complete pairs' mean is no study primary (selection warning); primary, min/max, SD, SE remain null; B3 journal MEMORY read only after measurements, so prospective-write content unproven |
| `kingkong-policy-followup-analysis-20261016/` (`RESULT.md`, `RESULT.json`, `analyze.py`, `evidence/`, `RAW_INPUT_REFERENCES.json`, `ANALYSIS_CONTRACT.md`) | DATA (diagnostic) | Original King Kong policy vs fixed chronological replay on two diagnosed starts; first differing action/observation | MD + JSON + Python | Starts 100001799 (A) and 100001800 (B); 8,192 native frames total | self (diagnostic) | Two deliberately reused development paths; the original-vs-replay difference alone does not prove beneficial adaptation or a mechanism; runs at different times; "no fresh-start, independent-learner or final superiority claim" |
| `kingkong-six-phase-analysis-20261016/` (`RESULT.md`, `analysis.json`, `CONTRACT.md`, `PLAN_IMPACT.json`, `evidence/`, `qualify_metadata.py`) | DATA (diagnostic) | Six-phase replay on starts R/A/B: reference reproducibility and public bomb variation (O07) | MD + JSON | Starts 100001798 (R), 799 (A), 800 (B); 6 cases, 24,576 frames, 6,144 decisions; guards 801/802 unused | self | All endings are the 4,096-frame decision guard (bounded returns, "no natural episode returns and no finals"); "Es misst noch keinen Nutzen beobachtungsabhängiger Steuerung"; first chronological policy chosen, no best replication selected |
| `o13-return-actual-analysis-20261016/` (`RESULT.md`, `EVIDENCE.json`, `ANALYSIS_INPUTS.json`, `ANALYSIS_PLAN.md`, `CURATION_AUDIT.json`, `interpretation-correction/`, py) | DATA | O13: Seaquest historical `return_position` planner vs same-x bypass; four pre-declared cases, two pairs | MD + JSON + Python | Starts 100001796 and 100001797 (consumed development starts); 4 cases, 64,425 frames | self (called a controlled local comparison) | Two known starts give "keinen allgemeinen Überlegenheits- oder Generalisierungsnachweis", no independent learner replication, no final performance; mixed pair effects reported; reconstruction from public trace, not private method-call telemetry |
| `o13-native-operations-review-20261016/` (`RESULT.md`, `CALCULATION.json`, `verify_raw.py`) | DATA (raw recount) | Independent recomputation of the four O13 cases from 61 raw files (16,107 transitions) | MD + JSON + Python | Same four cases | self | Local scope; no combined CLI+game claim |
| `seaquest-committed-checkpoint-analysis-20261016/` (`RESULT.md`, `analysis.json`, `evidence/*.gz`, `verify_evidence.py`) | DATA (diagnostic) | Seaquest committed-prefix checkpoint: reference vs resumed arm, one native attempt | MD + JSON + gz | Shared development seed 100001803; 2 arms × 64 frames (128 total), 16 decisions, prefix 32 frames/8 decisions | self | No full O17 acceptance, no native CLI+game continuation, no arbitrary-interruptibility or policy-process restore claim; result/journal files are 46 MB / 70 MB uncompressed, stored gzipped |
| `batched-evaluator-20261027/` (`REPORT.md`, `SINGLE_PROCESS_20261028.md`, `EVIDENCE.json`, `SINGLE_PROCESS_COSTS_20261028.json`, `SINGLE_PROCESS_VERIFICATION_20261028.json`, `summarize_costs.py`) | COST + PLAN | Proposal: one frozen policy across 20 batched seeds in one JAX process; 28 Oct follow-up decomposes single-process cost from recovered CPU/GPU evidence | MD + JSON + Python | Retained diagnostics only | n/a | "Scope and evidence limitations" section: feasibility, not adoption; no 20-environment benchmark run; "neither a 20× speedup nor a reduction in total CPU work is established locally" |
| `external-compute-20261028/` (`REPORT.md`, `EVIDENCE.json`) | PLAN | Feasibility review of external compute for evaluations and Codex learning | MD + JSON | none | n/a | No account accessed, no job submitted; entitlements and remote performance not measured |

### 4b. 2026-10-15/16 O-series work records (construction, qualification and review of harness components)

These are records of building and checking infrastructure for planned diagnostics.
Records here report frames consumed as zero unless a row says otherwise.
Original objective IDs (O01–O27) refer to the 13 Oct chat inventory reconciled in
`harness-open-points-20261014/`.

| Path | Kind | Question / contract | Format | Runs / seeds | Limits stated in the record |
|---|---|---|---|---|---|
| `harness-27-completion-audit-20261016/` | REVIEW | German. Critical audit of the 27 original objectives: 23 bounded closures, 4 open | MD + JSON | none | The 23 are "keine 23 empirischen Modellstudien"; O01/O02/O20 remain deferred by the user |
| `o03-next-contract-work-20261016/` | PLAN | German. Smallest next local contract step for the journal pilot | MD + JSON | none | O03 "teilweise offen" |
| `journal-contract-qualification-20261016/` (3 attempts + `source-snapshot`) | QUAL | German. Local metadata qualification of the journal contract; attempt 01 failed (wrong hard-coded inventory size), attempt 02 storage closure incomplete | MD + JSON + txt/py | zero frames | Failures preserved per attempt |
| `journal-contract-infrastructure-review-20261016/` | REVIEW | German. Independent check of the O03 criteria | MD + JSON | none | Study primary requires all three pairs; missing learners/9000-prefix/legacy means do not become complete results |
| `foundation-pi-preparation-20261016/` | QUAL | German. O15 Foundation-Pi source/metadata preparation | MD + JSON + py | none | Metadata qualification only |
| `foundation-pi-preparation-peer-review-20261016/` | REVIEW | German. Independent source review of the above | MD + JSON | none | Does not run SDK, worker or runtime |
| `foundation-pi-gap-review-20261016/` | REVIEW | German. Remaining technical scope before Foundation integration (O15) | MD + JSON | none | None stated in the parts read |
| `foundation-pi-conformance-20261016/` (115 files; 4 attempts, `ASSEMBLY*.json`) | QUAL + COST | Finite local component assembly (SDK/Faux/Broker/Node/sandbox) | JSON, txt, log, jsonl | 4 attempts; cumulative toy units in `RESULT.md` | Supports "selected local technical parity/error/abort/artifact mechanisms"; not empirical benefit, provider behavior, or full Supervisor operation |
| `game-checkpoint-source-review-20261016/` | REVIEW | Seaquest game-checkpoint source review | MD + JSON | none | Accepted only in the declared committed-prefix diagnostic scope |
| `seaquest-checkpoint-freshness-20261016/` | QUAL | Read-only freshness audit of seeds 100001803–805 | MD + JSON + py | candidates 100001803–805 | "Not a global freshness claim or execution authority" |
| `seaquest-checkpoint-bytefreeze-20261016/` | QUAL | Byte freeze for the Seaquest checkpoint probe | MD + JSON + gz | none | No execution authority |
| `seaquest-checkpoint-preflight-review-20261016/` | REVIEW | Source review of byte freeze and allocation | MD + JSON | none | Metadata/source reading only; one integration gap reported |
| `seaquest-return-skill-20261016/` (`qualification/`, `qualification-faults/`) | QUAL | O13 collector: 11 pure checks (`qualification`), then 3 fault groups (`qualification-faults`) | MD + JSON + py | zero native frames | Canned-collector calls only; "no full-suite rerun or new gameplay comparison" |
| `o13-return-planner-proposal-20261016/` | PLAN | Proposal for the Seaquest `return_position` reuse comparison | MD + JSON | none | A choice of source and experiment, "keine Ausführungsfreigabe" |
| `o13-return-planner-peer-review-20261016/` | REVIEW | Review of that proposal | MD + JSON | none | Suitable, not yet executable or a completion |
| `o13-return-skill-analysis-plan-20261016/` | PLAN | Pre-declared analysis for the four O13 cases | MD + JSON | 4 fixed cases on consumed starts | Written before any new run |
| `o13-return-skill-source-review-20261016/` | REVIEW | Source review of the O13 collector (with `fault-fix/`) | MD + JSON | none | Source preparation alone does not close O13 |
| `o13-four-case-analyzer-20261016/` | QUAL | Source pinned for the four-case analyzer; synthetic qualification | MD + JSON + py | none | "no new native data or benefit measurements" |
| `o13-four-case-analyzer-source-review-20261016/` (+ `follow-up-57c3`, `follow-up-6851`) | REVIEW | Source review; first verdict required two narrow corrections, follow-ups closed them | JSON | none | No full analyzer correctness claim; no O13 empirical completion |
| `o13-controller-source-review-20261016/` | REVIEW | Controller source review | JSON | none | Five groups unexecuted at reviewed source; no universal recovery or powerloss guarantee |
| `o13-outer-preparation-20261016/` | PLAN + QUAL | Root/outer preparation for the four fixed cases (limits 4,096 decisions / 16,384 frames per case, 65,536 total) | MD + JSON + py | cases on starts 100001796/797 | Disabled by default; no new reservation |
| `o13-outer-source-review-20261016/` | REVIEW | Source review of the outer preparation | JSON | none | Prepared cases not executed by the reviewer; O13 comparison remains open at that point |
| `o13-launch-source-review-20261016/` | REVIEW | Final launch source review | MD + JSON | none | No active execution receipts read |
| `o13-publictrace-oracle-20261016/` | QUAL | Independent public-trace oracle (17 input indices) | MD + JSON + py + gz | 2 original traces | Public data only; no private call telemetry |
| `o13-reused-development-consumption-20261016/` | REVIEW | Curated record that development starts were intentionally reused, not fresh | JSON | starts 100001796/797 | Verdict `intentionally-reused-development-not-fresh`; coverage limits in `coverage_limits` |
| `o13-original-criteria-review-20261016/` | REVIEW | Closure check against the unchanged original O13 criterion | MD + JSON + txt | the four cases | States its own findings are "gemischt"; local effect only |
| `kingkong-freshness-audit-20261015/` | QUAL | Read-only candidate freshness audit, seeds 100001798–802 | MD + JSON + py | candidates 100001798–802 | "keine Freshnessfreigabe"; time-bounded |
| `kingkong-raw-alias-freeze-20261015/` | QUAL | One-time byte freeze after a raw-link correction | MD + JSON + py + gz | none | Remains `draft-unreserved`; no execution authority |
| `kingkong-runtime-input-review-20261016/` | REVIEW | Review of prepared inputs | MD + JSON | none | "keine Ausführungsfreigabe" |
| `kingkong-policy-followup-preparation-20261016/` | QUAL + PLAN | O08 two fixed original-policy cases prepared, not executed | MD + JSON | A 100001799, B 100001800 | Max 8,192 frames; diagnostic, already-seen starts |
| `kingkong-followup-root-preparation-20261016/` | QUAL | Additive O08 root adapter, metadata-qualified, not started | MD + JSON | same | Not started |
| `kingkong-followup-root-peer-review-20261016/` | REVIEW | Review of the root adapter | MD + JSON | none | One concrete reporting fix remains at review time |
| `kingkong-followup-error-preservation-20261016/` (+ `initial-claim-fix`) | QUAL | O08 first-error preservation; 8 methods passed, host method had 2 fixture errors | MD + JSON + log | zero frames | Synthetic faults only |
| `kingkong-followup-error-peer-review-20261016/` | REVIEW | Narrow error-path review | MD + JSON | none | Local scope |
| `kingkong-initial-claim-peer-review-20261016/` | REVIEW | Follow-up review of the initial CAS error path | MD + JSON | none | Does not prove real fsync durability or the paired policy comparison |
| `kingkong-followup-prepared-input-peer-review-20261016/` | REVIEW | Readback of prepared O08 inputs | MD + JSON | A/B starts | Remaining start steps belong to Root |
| `o17-completion-review-20261016/` | REVIEW | O17 remaining obligation (interrupt, game state, job identity) | MD + JSON | none stated in the parts read | Criteria met "im endlichen Umfang"; a further joint CLI+game run is not an original obligation |
| `workspace-seal-20261016/` | QUAL | O17 capsule file-seal: 9/10 passed, 1 fixture error fixed, affected case 1/1 | MD + JSON + txt + py | zero native frames | OS ownership, native session, Broker, Popen mocked |
| `o17-workspace-seal-peer-review-20261016/` | REVIEW | Independent review of the seal | MD + JSON | none | Narrow scope |
| `pong-source-export-20261016/` | QUAL | Pong opt-in disabled source/export milestone: 4 targeted checks | MD + JSON + txt | zero frames | No native method called; no JAX import |
| `pong-contract-20261016/` | QUAL | Pong public-semantics contract: 10 targeted checks | MD + JSON + txt | 192 synthetic units, not frames | Native call needs separate authority |
| `pong-contract-peer-review-20261016/` | REVIEW | Read-only review of the Pong contract | MD + JSON | none | No new native/JAX measurement |
| `report009-infrastructure-review-20261016/` (`REVIEW_01/02`) | REVIEW | Infrastructure review of Report009 | MD + JSON | 128 frames (64+64) cited from other evidence | Finite scope |
| `report010-infrastructure-review-20261016/` | REVIEW | Review of Report010 (19 accepted, 8 open items) | MD + JSON | none | 0 new frames booked |
| `report011-infrastructure-review-20261016/` | REVIEW | Review of Report011 (draft 22 goals and final 23/4 versions) | MD + JSON | 8,192 King Kong frames cited once | Draft and final kept separate |
| `report012-operations-review-20261016/` | REVIEW | Operations review of Report012 | JSON | none | Historical artifact coverage attributed to commit 6819, not rerun |

---

## 5. Pointers for figure work (facts only)

- **Per-episode final returns with provenance** are in `results/selected-cohort.json`,
  `results/*/result.json` (`final_returns`, `episodes`) and `results/runs/*/artifact.json`.
  A figure of `results/README.md` already exists at `assets/results/*.png`.
- **Structured transfer rows** are in `evaluations/kangaroo-mod-transfer-20261027/RESULTS.json`
  (28 cells) with three figures in its `figures/`.
- **Study-arm outcomes** are only partly in the tree: per-run results for
  `experiment-design-v1`, `fixed-seed0-v1` and `seedbreadth-access-v1` live under
  `.runs/` and were not opened. The tree holds contracts, analyses and snapshots.
- **Not in this tree (per `PROJECT_STATE.md` and records):** a result note for the
  Frostbite/Ms. Pac-Man mod transfer; `fixed-seed0-v1` outcomes; a complete
  `seedbreadth-access-v1` result.
- Score scales differ by game and horizons differ by record; see each row's limits
  before putting records on one axis.
