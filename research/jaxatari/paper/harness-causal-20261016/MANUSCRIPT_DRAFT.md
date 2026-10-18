# Provided Gameplay Feedback in Evaluate-Only Policy Development: Exploratory JAXAtari Comparisons

**Working manuscript, 18 October 2026. EXPLORATORY INFORMATION COMPARISONS; CONFIRMATION PENDING.** Two separate six-pair evaluate-only cohorts are complete. Scalar−Blind and Trajectory−Scalar results are descriptive and are not pooled or used to rank three arms. The historical halted S/B/R protocol and supporting diagnostics are retained in Appendix A; its intended contrasts remain unavailable.

## Abstract — separate exploratory cohorts

We examine the incremental contribution of provided gameplay feedback when autonomous coding agents develop executable JAXAtari policies. Two comparisons use a fixed evaluate-only development regime: Scalar versus Blind, and Trajectory versus Scalar. Within each cohort, model, public briefing, policy interface, tools, memory opportunities and declared development caps are shared. Blind receives no provided gameplay outcomes; Scalar receives a defined scalar return/status package; Trajectory additionally receives access to its own evaluation histories. Timing, status and finish availability remain information channels, so Blind does not mean perfect feedback freedom.

Six Blind/Scalar policy-quality pairs had mean Scalar−Blind difference **+187.5 raw points**, with five positive pairs and one tie (range 0 to +475). In a separate six-pair Scalar/Trajectory cohort, the mean Trajectory−Scalar difference was **+314.58**, with four positive and two negative pairs (range −212.5 to +875). Each cohort supplied twelve frozen policies and 24 valid, naturally terminated finals.

Scalar feedback was associated with higher final return in five of six matched comparisons; additional histories produced more variable paired outcomes. These small exploratory cohorts do not establish a general benefit, causal mechanism or three-arm ranking. Independent learner runs are units; final episodes are nested measurements. Delivery and resource provenance accompany raw returns, missing scores are never zero-imputed, and prior probes remain separate. Independent program search and transfer across games, models and budgets remain open.

## 1. Introduction

A coding agent's final game score can reflect its pretrained knowledge, public task description, continuity of its own code, and information obtained through experiments. The current program asks two narrower questions: what a specified scalar feedback package adds beyond blind persistent development, and what access to evaluation trajectories adds beyond that scalar package. A comparison with independent program search remains open; neither current contrast decomposes model pretraining.

We study programs that act through a declared observation/action interface. Evaluate-only development permits policy revision and bounded panel requests while direct environment stepping is closed. The current submitted policy is frozen for separate final evaluation. This retains adaptive code development while varying the information supplied through the evaluator.

The intervention concerns available feedback, not guaranteed use of it. Equal caps do not imply equal actual gameplay, inference or monetary expenditure. Residual information channels and failures limit interpretation, and separate cohorts cannot establish a transitive ranking of Blind, Scalar and Trajectory. The intended contribution remains an empirical account of these specified information packages; confirmatory analysis decisions are prospective (Appendix B), and broader originality and transfer remain unresolved.

## 2. Related work and bounded positioning

The closest reviewed work, Kuang et al. [1], already optimizes Python Atari policies using object observations, execution traces, feedback, and optimizer memory. Its human-designed interfaces and feedback differ from our proposed intervention; the current intervention instead compares specified information packages within evaluate-only development. Novelty must be supported by the experimental distinction, not architecture names.

SWE-agent [2] experimentally studies agent interfaces, while Agentless [3] shows the relevance of structured candidate generation and external validation. These motivate keeping the harness fixed and using a substantial multi-candidate control rather than only one-shot generation. Their software-engineering results do not establish effects in our setting.

Voyager [4], Trace/OptoPrime [5], and Reflexion [6] already combine experience, executable or textual memory, and subsequent improvement, with component studies. Their memory interventions are not interchangeable with an added journal instruction. FunSearch [7], AIDE [8], and AlphaEvolve [9] use evaluated programs and previous outcomes to guide further proposals. The historical S arm denotes independent generation, not a reproduction of these adaptive search methods; its comparison remains unavailable. The completed information cohorts do not compare against these systems or establish planning superiority.

This positioning uses nine previously reviewed primary works and their recorded versions [POSITIONING](POSITIONING.md). It is a bounded comparison, not a systematic novelty search through October 2026. FunSearch's inaccessible full text was supplemented only by the authors' method description; no detailed unverified comparison is asserted.

## 3. Research questions

**RQ1, completed exploratory contrast:** What differences in delivery and held-out raw return arise between Scalar and Blind under the same evaluate-only regime and declared caps?

**RQ2, completed exploratory contrast:** What differences arise when Trajectory additionally receives its own evaluation histories, relative to Scalar under the same regime?

**RQ3, unresolved boundary:** How does feedback-guided development compare with independent program search, and how far do these information contrasts transfer across games and resource regimes? The existing probes do not answer these questions or causally explain historical high scores.

## 4. Evaluate-only information interventions

### 4.1 Shared development and evaluation protocol

Both cohorts used fresh from-scratch GPT-6.1-Sol/xhigh persistent contexts, without historical policies, findings or coordination history. Within each cohort, conditions shared the public King Kong facts, semantic observation/action and policy interfaces, model, tools, memory opportunities and declared caps. Direct reset/observe/step was blocked; learners could edit their own code and request bounded policy evaluations. The interventions changed the supplied response instructions and server-projected information, including replayed responses, rather than removing model priors or code continuity.

Each cohort comprised six independently initialized learner pairs. Assignment/order was randomized before execution, with three orders in each direction. Private validation-a (A4), validation-b (B4) and final (F2) starts were shared within pairs and disjoint between pairs; public exploration starts 0/1 were reused. Shared seeds match RNG initial conditions, not policy-dependent trajectories or guaranteed distinct outcomes.

Each learner had at most three development-evaluation attempts: optional Explore2, followed by required A4 and B4. Each learning episode was capped at 10K native frames; the learner cap was 100K frames and 7,200 seconds. Early episode endings did not create extra attempts. Initialization failure could consume an attempt before a protected-fold claim and leave required validation unmet. The final submission was the current saved policy at native held finish, without best-of-history selection or fallback. Post-B edits were permitted without an additional rollout. Each admitted frozen policy received two private final episodes, each capped at 200K native frames/50,000 decisions, with stopping beginning at 600 seconds. Each cohort's ceiling was 6M frames: 1.2M learning plus 4.8M finals. Equal caps did not impose equal actual proposals, frames, tokens or monetary cost.

### 4.2 Blind versus Scalar

The [frozen plan](diagnostics/blind-scalar-v1/proposal01/SCIENTIFIC_PLAN.json), source `441b6743`, compared the defined scalar feedback package with its omission during otherwise matched persistent development. Scalar received eligible return/end/frame/decision/status information. Blind received neutral service acknowledgements without provided gameplay outcomes or actual-consumption measurements; neither condition had gameplay-history access. A Blind acknowledgement did not establish policy functionality. Timing, remaining wall time, admission/finish availability, attempts and budget-driven termination remained potential information channels. The contrast is provided feedback versus its specified masking, not perfect feedback freedom or a decomposition of pretraining.

### 4.3 Scalar versus Trajectory

The [separate frozen plan](diagnostics/info-replication-v1/proposal01/SCIENTIFIC_PLAN.json), source `73f652fe`, retained the same evaluate-only structure and scalar response package within that cohort. Only Trajectory additionally had access to its own recorded evaluation histories. History access and subsequent analysis were possible, not prescribed. Encoded returns, errors, timing and observation-dependent code behavior remained potential channels. This tests additional provided-history access, not universal information isolation or unrestricted interactive development. The earlier one-pair feasibility pilot was excluded from the six-pair cohort.

### 4.4 One-time service-interruption amendment

A pre-replacement protocol amendment addressed a provider-limit interruption before the first gameplay evaluation, which left no eligible submitted policy. Pair 3 Blind was rerun once in a fresh context with identical source, model, briefing, budgets and unused panels, without old policy/history transfer or score-based choice; Appendix A.5 retains the original draft and complete attempt accounting.

## 5. Descriptive analysis

The unit is a complete independently initialized learner run, paired within its cohort. Its two final episodes are nested measurements. For a complete valid F2 panel, the policy outcome is the mean unmodified raw return; each paired difference is Scalar−Blind or Trajectory−Scalar as preassigned. Report every raw score and all six pair differences, their unweighted mean, empirical sample standard deviation (denominator n−1), and observed range. Signs describe these pairs, not a significance test. No power, equivalence threshold, posthoc success gate or extension until positive was specified.

Delivery and complete-panel accounting retain all assignments and technical failures. Missing or invalid policies and incomplete panels receive no invented zero. A policy failure under functioning evaluation differs from provider/service interruption, operator abort and unknown causes. A valid zero return is an observed outcome; natural and valid horizon endings remain distinguishable. Complete-pair subsets would be selected/descriptive when outcomes are missing; the completed quality panels and the quota amendment are reported explicitly rather than silently treating a service failure as performance.

The two cohorts use different learner realizations and private panels and are neither pooled nor treated as a randomized three-arm design. The earlier information pilot, shared-parent revisions, briefing probes and historical regimes are separate. Measured frames and usage coverage accompany scores; unobserved tokens, provider requests, retries and monetary totals remain unknown. Appendix B retains prospective confirmation options, not a retrospective confirmatory declaration for these data.

## 6. Results — two separate exploratory cohorts

The two six-pair comparisons address different increments of supplied information. Scalar−Blind averaged **+187.5 raw points** (five positive pairs, one tie); Trajectory−Scalar averaged **+314.58** (four positive, two negative). Their Scalar arms are separate cohorts, not a shared control or basis for a three-arm ranking. All 48 quality-panel final episodes were valid and naturally terminated. The earlier feasibility pilot and historical probes are excluded from both summaries (Appendix A).

### 6.1 Provided scalar feedback versus Blind: six quality pairs

The [archived result](diagnostics/blind-scalar-v1/RESULT.json) binds all returns, policy hashes, per-run raw records and response reconciliations. All twelve quality positions have eligible frozen policies and complete F2 panels; Pair 3 Blind uses the single fresh technical replacement described in Section 4.4. Measured zeros below are valid outcomes. Parentheses give two-start policy means; S denotes Scalar and B denotes Blind.

| Pair (preassigned order) | Blind F2 returns (mean) | Scalar F2 returns (mean) | Scalar−Blind |
| --- | --- | --- | ---: |
| 1 (S→B) | 300, 25 (162.5) | 825, 450 (637.5) | +475 |
| 2 (B→S) | 0, 0 (0) | 0, 25 (12.5) | +12.5 |
| 3* (B→S) | 0, 0 (0) | 150, 475 (312.5) | +312.5 |
| 4 (B→S) | 75, 175 (125) | 425, 275 (350) | +225 |
| 5 (S→B) | 0, 0 (0) | 0, 0 (0) | 0 |
| 6 (S→B) | 0, 0 (0) | 50, 150 (100) | +100 |

*Pair 3 uses the fresh Blind replacement under the pre-replacement amendment; original failure remains in Appendix A.5.*

![Six Blind/Scalar policy-quality pairs: policy means and paired differences](figures/blind_scalar.png)

**Figure 1.** Scalar feedback versus blind revision: six policy-quality pairs. **A**, paired policy means, each over two common private final starts. **B**, all six Scalar−Blind differences; the solid line marks zero and the dashed line the descriptive mean, +187.5 raw points. All 24 finals ended naturally within the 200K-frame horizon; episodes are nested within learners. Small vertical offsets separate coincident markers. Pair 3* Blind is a fresh technical replacement after the original zero-frame provider-limit failure, retained separately in delivery accounting and never scored zero. This plot describes delivered-policy quality. No pooling with Scalar/Trajectory; no confidence intervals or significance tests. [SVG](figures/blind_scalar.svg), [reproduction script](figures/plot_blind_scalar.py).

The unweighted arm means were **47.92 Blind** and **235.42 Scalar**. The six pair differences were **+475, +12.5, +312.5, +225, 0 and +100**, with mean **+187.5**, empirical sample SD **186.08**, and observed range **0 to +475**. Scalar scored higher in five matched pairs and tied in one. This pattern is consistent with an incremental contribution of the supplied scalar package in this setting; six pairs do not establish its population magnitude, a guaranteed benefit, or which information caused a code change.

Actual expenditure was **781,083 learning plus 171,042 final frames = 952,125**, below the 6M ceiling. Scalar used 405,552 learning/91,105 final frames; Blind used 375,531/79,937. All twelve quality learners made zero history calls. Reconciliations retain actual scalar/projection response evidence and its coverage; absence of provided outcomes is not proof of absent information. Full native tokens, requests, retries and money remain unknown.

### 6.2 Additional trajectory history: six independent pairs

A [separate frozen plan](diagnostics/info-replication-v1/proposal01/SCIENTIFIC_PLAN.json) assigned twelve fresh GPT-6.1-Sol/xhigh contexts to six Scalar/Trajectory pairs using the pilot's evaluate-only intervention, public facts and runtime source. Preassigned randomized orders were balanced three Scalar→Trajectory and three Trajectory→Scalar. Private A4/B4/F2 starts were shared within each pair and disjoint between pairs; public exploration starts 0/1 remained reused. Each learner had three evaluation opportunities, a 100K-learning-frame/7,200-second cap and F2 capped at 200K frames per episode. The cohort ceiling was 1.2M learning plus 4.8M final frames, totaling 6M. Learner runs are experimental units; final episodes remain nested measurements.

All twelve assignments delivered frozen policies and complete valid final panels: 6/6 delivery and evaluability in each condition, 24/24 valid finals, all naturally terminated. The measured zero returns in pair 3 are valid outcomes. No assignment or episode is missing; no zero imputation or selective complete-pair subset enters the six-pair summary. Parentheses show policy panel means; frame columns list Scalar/Trajectory. Sources are the [native-result synthesis](diagnostics/info-replication-v1/RESULT.json) and its linked per-run records.

| Pair (order) | Scalar F2 returns (mean) | Trajectory F2 returns (mean) | Trajectory−Scalar | Charged learning frames S/T | Reported final frames S/T |
| --- | --- | --- | ---: | --- | --- |
| 1 (T→S) | 425, 600 (512.5) | 250, 575 (412.5) | −100 | 72,126 / 78,063 | 16,992 / 17,619 |
| 2 (S→T) | 275, 300 (287.5) | 550, 125 (337.5) | +50 | 73,813 / 79,906 | 14,196 / 12,599 |
| 3 (T→S) | 0, 0 (0) | 850, 575 (712.5) | +712.5 | 58,772 / 67,195 | 9,964 / 18,794 |
| 4 (S→T) | 600, 1225 (912.5) | 450, 950 (700) | −212.5 | 69,354 / 72,815 | 32,091 / 17,910 |
| 5 (T→S) | 725, 675 (700) | 1775, 750 (1262.5) | +562.5 | 65,259 / 80,874 | 19,132 / 26,500 |
| 6 (S→T) | 275, 125 (200) | 1950, 200 (1075) | +875 | 73,114 / 73,800 | 17,002 / 17,686 |

![Six completed information-access pairs: policy means and paired differences](figures/info_replication.png)

**Figure 2.** Completed information-access replication, **n = 6 learner pairs** (12 fresh runs). **A**, Scalar and Trajectory policy means connected within each preassigned pair. Each mean summarizes two common private final starts (F2); private panels differ between pairs. **B**, all six Trajectory−Scalar differences; the solid line marks zero and the dashed line the unweighted descriptive mean, +314.58 raw points. All 24 finals ended naturally within the 200K-native-frame horizon. Episodes are nested within learner runs, not independent learner replications. The earlier one-pair pilot is excluded; no confidence interval or significance test is shown. [SVG](figures/info_replication.svg), [reproduction script](figures/plot_info_replication.py).

The unweighted arm means were 435.42 for Scalar and 750.00 for Trajectory. The mean of all six paired differences was **+314.58 raw points**, with empirical sample standard deviation **459.04** (denominator six minus one) and observed range **−212.5 to +875**. Four pairs favored Trajectory and two favored Scalar: the positive cohort mean coexists with mixed individual outcomes, so additional information did not guarantee a better final policy. These are descriptive statistics, without a significance decision, equivalence threshold, power claim or generalization beyond this setting. The earlier −300 one-pair pilot is retained separately and is not pooled.

Actual learning expenditure was 412,438 frames for Scalar and 452,653 for Trajectory; finals added 109,377 and 111,108, respectively. Total measured expenditure was **1,085,576 native frames**, comprising 865,091 learning plus 220,485 final frames. Equal caps did not equalize actual frames or inference. Native usage coverage remains incomplete after stopping open turns; full tokens, provider requests, retries and monetary cost remain unknown.

Existing reconciliation records document own-history retrieval in all six Trajectory runs (136–163 calls each), versus none in the six Scalar runs. This supports observed use of the provided access, not a causal explanation of any patch's benefit, the quality of analysis, or mediation of final scores. Current-policy finish permitted post-validation edits without an additional evaluation. Status, encoded returns, errors and timing remain residual information channels; no universal observational-isolation claim follows. One game, a single model/service setting, reused public exploration starts and two final starts per learner limit interpretation; new seed IDs do not guarantee distinct realized trajectories or returns.

## 7. Discussion and limits of the evidence

The two completed contrasts answer complementary, local questions. In the amended Blind/Scalar quality cohort, five of six pairs favored the supplied scalar feedback package and one tied. In the separate Scalar/Trajectory cohort, additional history access accompanied a positive mean but included two negative pairs. The results motivate distinguishing the presence of provided performance feedback from its granularity: richer information is not a guarantee of a better final policy. They do not show that the Trajectory increment is larger than the Scalar increment; different private panels and learner realizations prevent that comparison.

The interventions retain model priors, public task facts, persistent code development and remaining status/timing channels. They therefore do not estimate learning from no prior knowledge or perfect feedback removal. Observed history retrieval establishes use of the offered access, not the quality of analysis, a causal patch benefit or mediation of final performance. Current-policy finish permits an untested final revision; equal caps define opportunities rather than equal actual computation. The one-time quota replacement limits a strict original no-retry interpretation, while retaining all attempts and avoiding score-based replacement.

Three scientific gaps remain central. First, both conditions in each cohort retain their own code continuity: independent program search with external selection remains an untested baseline. Second, this is one King Kong/JAXAtari semantic-observation task, one Sol6.1/xhigh service setting and one resource regime; additional games, model settings and budget contrasts are needed before transfer claims. Reused public exploration starts and only two final starts per learner further bound the tested distribution. Third, six descriptive pairs per contrast, incomplete inference-cost visibility and residual information channels do not support significance, equivalence, robust generalization or an explanation of historical high scores. The historical regime comparison bundles tools, persistence, experiment choice and unequal actual budgets; its larger autonomous score is context, not component identification. Future confirmation requires a new prospective target and missingness assumptions (Appendix B), not reclassification or pooling of these completed cohorts.

## Appendix A. Historical protocols and supporting evidence

The following material preserves the halted S/B/R contract, its intended analysis, diagnostic sequence and earlier contextual cohorts. These are not the methods or additional replicates of the two completed evaluate-only comparisons in Sections 4–6. Historical output plans and unfinished contrasts remain labeled as such.

### A.1 Halted S/B/R protocol

**Historical S/B/R protocol, halted.** The [frozen proposal02 package](freeze-proposal02/READY.md) specifies four blocks and twelve serial searches, K=4 generation opportunities each, with archived randomized assignments/order. This section retains the authorized protocol; the first-block failure and subsequent user halt are reported in Appendix A.3, without retroactively changing its design. GPT-6.1-Sol/xhigh develops King Kong/JAXAtari policies on CPU using public semantic objects, action repeat four, sticky probability zero, and no initial NOOPs. Briefing, interfaces, runtime, evaluator, and search plans are pinned in the [execution contract](STUDY_EXECUTION_CONTRACT_DRAFT.md) and bundle. Historical policies, findings, and coordination conversations are excluded.

| Arm | Information available when generating a candidate |
| --- | --- |
| S | Common briefing only; no previous candidates or gameplay/selection outcomes. |
| B | Own previous code/generation history and fixed checks determined before gameplay; no A/V/F outcomes. |
| R | Same type of own history as B, plus complete A-panel mean or defined availability/error status; no trajectories or V/F outcomes. |

Each opportunity starts a fresh context. First-opportunity user payloads are byte-identical across S/B/R. Neutral opaque working directories remove concrete arm/slot labels; native directory/date metadata can vary. This correction establishes neither identical complete contexts nor OS information isolation.

B and R develop their own histories. R−B targets access to the A-information package, including its influence on later code, not a pure numeric-reward effect or mediation decomposition. S belongs to a system with external selection; only its generation is feedback-free.

Each block has A2/V3/F8: 52 reserved, unused starts across four blocks. Starts are reused across candidates/arms within a block; blocks and A/V/F roles are disjoint. A/V episodes are capped at 5,000 native frames. R receives A between opportunities; S/B receive no gameplay-derived status and measure A after candidate-bank freeze. V follows generation and remains private. Selection requires valid complete V3, maximizes mean return, and breaks ties by smallest slot. The selected source is frozen before F. Short selection is part of the method, not an established optimal ranking procedure.

Each search has one private persistent broker with a **100K charged A/V-frame budget**: 4×2×5K A plus 4×3×5K V. F uses eight starts ending naturally or at 200K native frames, explicitly limited to 50,000 decisions. Twelve-search maxima are **1.2M A/V charged plus 19.2M F frames, totaling 20.4M**, and 48 generation opportunities. A/V charges include accounted failures. F has no charged ledger: reports separate observed frames, exact-supported counts, started 200K episode limits, and unknowns after failures/timeouts. Caps do not imply measured totals. Z is excluded; any later reference study requires a separate decision.

Slots are durably debited before generation; failures, invalid source, timeouts, and aborts consume opportunities. No extra repair, replacement, resume, or transferred quota is allowed. R can revise at its next regular opportunity. We retain failure stage and available diagnostics; unresolved policy-versus-infrastructure causes remain unknown and are not inferred from raw error labels. Gameplay failures must not reappear as syntax feedback to S/B. Incomplete V makes a candidate ineligible.

Generation begins stopping at 300 seconds; the prefinal search window is 7,200 seconds. A/V jobs use 600 seconds plus a 30-second cleanup deadline. F episodes begin stopping at 600 seconds within an outer F8 window of 8×(600+30) seconds; the per-F 30 seconds are planning reserve, not an individually enforced cleanup deadline. Planned serial windows total 40.8 hours, without a hard overall wall-time guarantee. Pinned input/capture/artifact and native storage/telemetry limits are retained; admission may fail terminally without replacement. Concrete unresolved identity, information, accounting, or process-lifetime violations suspend further starts independently of scores.

Equal K/time/frame caps do not imply equal actual inference. Report observed wall time, A/V charges, separate F evidence, native usage and its coverage. Unobserved provider requests, retries, total usage, and monetary cost remain unknown; hard total token/request/money caps are not claimed.

### A.2 Historical S/B/R analysis and deliverable plan

The following analysis specifies the intended full-protocol comparisons. The stopped first-block cut does not supply them. The independent experimental unit is a search, paired by block; its eight final episodes are nested measurements. Delivery means an eligible frozen end policy. Delivery and complete-final-panel rates use all four assignments per arm. For a complete panel, the outcome is mean unmodified raw return over eight starts through natural termination or the fixed horizon. A valid horizon prefix is an outcome, not a natural full-game return. A technically missing episode has no score and prevents a complete policy mean; no zero imputation is used. Eight valid episodes may support a complete mean despite a separate reporting failure; score completeness and reporting status are recorded separately.

Report every assignment, candidate status, policy mean, and available paired difference. R−B is primary exploratory; R−S and B−S are secondary. Summarize available paired differences by count, mean, median, and observed spread. If outcomes are missing, these return comparisons are selected/conditional and cannot identify an all-assignment return effect without additional assumptions. Four blocks offer less precision than the historical six-pair proposal; no confirmation, power, equivalence, or reliable small-effect claim is warranted. The stopped S/B/R series supplies no return contrasts or confidence intervals; Appendix A.3 reports separate descriptive probes.

| Required causal-study output — not yet available | Evidence it must contain |
| --- | --- |
| Table 1: assignment flow and resources | All twelve assignments and 48 planned slots, distinguishing executed, retired and user-held opportunities; eligibility/delivery/final completeness, failures, actual costs and coverage. |
| Figure 1: intervention contrasts | All four block outcomes and available R−B, R−S, B−S differences, with missingness visible and episodes kept nested. |
| Table 2: policy endpoints | Frozen hashes, eight episode returns/end classes, panel means, selection provenance, reporting status; F-frame evidence separate from A/V charges. |
| Figure 2: autonomous information contrast | Separate one-pair pilot and completed six-pair evaluate-only replication, reported descriptively in Section 6; transfer to unrestricted interactive development remains untested. |

If B improves over S while R−B is small or uncertain, serial continuity becomes a plausible explanation of the package result; similarity is not equivalence. Negative R−B constrains this feedback method. Broad uncertainty leaves the question unresolved. The original plan fixed four blocks regardless of signs, without a score threshold or extension to significance; the user subsequently stopped this execution after block 1. Subsequent planning uses delivery, variability, and scientific relevance, not a requirement for positive scores.

### A.3 Supporting historical evidence and diagnostic probes

These separate probes answer different questions; they are not pooled, and none identifies a causal feedback effect.

| Question | Unit and scope | Observed finding | Supported interpretation |
| --- | --- | --- | --- |
| Can the original S/B/R block deliver? | [Stopped block](diagnostics/execution01/BLOCK1_CLOSEOUT.json): nine native starts, no gameplay | Zero policies | Delivery failed; arm performance remains unidentified. |
| Can 900s permit end-to-end delivery? | [One generation](diagnostics/feasibility90001/RESULT.json), then one 5K episode | Admitted policy after 486s; measured return zero | Execution feasible in this case, without useful-performance evidence. |
| Can feedback enter a revision cycle? | [One B/R pair](diagnostics/feedback-feasibility01/RESULT.json); shared parent and two-start 5K panel | Both delivered; R scored above B | Working cycle and local variation; fixed order and one pair limit interpretation. |
| Does the revision finding recur? | [Three fresh B/R context pairs](diagnostics/feedback-reproducibility01/RESULT.json); same parent, one shared two-start panel | All six delivered; mostly zeros, one positive paired gap | Generation variability conditional on this parent/panel; episodes are nested measurements. |
| What changes with fuller public documentation? | [Three from-scratch Short/Full pairs](diagnostics/briefing-ablation01/RESUMED_RESULT.json); one common 200K two-start panel | Five policies, one operator abort; one Full policy scored | Documentation package includes text length; missing partner retained, no robust effect established. |
| What happened in two fixed policies? | [Posthoc replay](diagnostics/briefing-replay01/RESULT.json): two reused episodes, zero new policies | Prior 300 versus zero returns reproduced | Selected temporal case description, not independent replication or action causality. |
| What changes with provided trajectories? | One from-scratch Scalar/Trajectory pair in autonomous evaluate-only development; common F2 | Means 462.5 versus 162.5; all four natural | A local −300 Trajectory−Scalar difference, not a general information effect. |
| Does the information contrast recur across fresh learners? | Six new independent Scalar/Trajectory pairs; private panels shared within pairs | All twelve policies and 24 finals complete; four positive and two negative paired gaps | Descriptive independent replication under fixed caps; separate from the one-pair pilot, without a guaranteed-benefit or generalization claim. |

The [existing-evidence review](EXISTING_EVIDENCE.md) covers four historical cohorts. The four-game A2/v4.1.2 comparison has one learner per game/scaffold cell and confounded sticky dynamics, projections, access, and actual budgets. A3.2 has three learners per game and demonstrates observed between-learner variability. The three “20M” additions consumed less than their nominal caps and do not establish a scaling effect. None supplies S/B/R identification.

The completed journal pilot assigned six learners in three pairs, produced five final panels, and had one telemetry-admission failure. Journal-minus-control differences were +412.5, missing, and −275 raw JAXAtari points. The two-complete-pair mean, 68.75, is selected description, not the unavailable three-pair primary or evidence of journal benefit. Controls could keep notes; assignment does not establish memory use.

The preparation record includes twelve read-only plan matches and an initial 4.66-second trivial non-game generation diagnosis [REPORT_003](REPORT_003.md). Neither was a representative policy-generation trial or evidence of feedback efficacy.

**Attempted study block.** The [confirmed block-1 closeout](diagnostics/execution01/BLOCK1_CLOSEOUT.json) records nine native generation starts: one R attempt ended with stop/drain failure and its other three opportunities remained unstarted; S and B each consumed four timeout opportunities. No study policy, A/V or F episode, gameplay frame, or return was obtained. The user halted blocks 2–4, which never started. The 48 planned opportunities must therefore not be reported as executed; missing policies and returns receive no zero score.

**Separate feasibility observations.** A [single authorized 900-second generation](diagnostics/feasibility90001/RESULT.json) retained the 5738-byte first-slot prompt, schema, and declared native configuration, with a fresh neutral root and longer outer observation limit. It naturally exited after 485.980 seconds with one completed turn and drained capture; the resulting policy passed syntax and load/reset admission. This used the diagnostic route, not the study runner. Its raw `diagnosis_failed`/`task_match=false` label comes from an unrelated `add_one` toy check, not policy failure. The [unchanged policy was then evaluated once](diagnostics/feasibility-game01/RESULT.json) on a separately reserved fresh start: 1,250 decisions, 5,000 native frames, measured JAXAtari raw return **0.0**, horizon/decision-guard ending, exit 0. This valid bounded return is not an imputed failure score. The episode added no model start, repair, or repetition and did not replace a study slot. Generation and one game execution are demonstrated; useful performance, stability, and feedback effects are not.

**Completed B/R feasibility probe.** A [separate frozen probe](diagnostics/feedback-feasibility01/RESULT.json) generated one admitted revision per condition in two fresh GPT-6.1-Sol/xhigh contexts, fixed B→R order, with a common parent and a revised 900-second briefing. Only R additionally received the parent's earlier single-episode `complete/mean_return=0.0` feedback. Both policies were frozen before evaluation on two common fresh starts, each capped at 5K native frames.

| Frozen policy | Revision generation, seconds | Start 1 return | Start 2 return | Mean |
| --- | ---: | ---: | ---: | ---: |
| Parent | Existing source | 0 | 0 | 0 |
| B: blind revision | 609.043 | 0 | 0 | 0 |
| R: feedback revision | 580.289 | 25 | 25 | 25 |

All six episodes were valid, totaling 30K reported native frames; no selection, repair, retry or replacement occurred. These are descriptive JAXAtari raw returns. One revision per condition, a shared parent and fixed generation order cannot identify a causal feedback effect or general performance gain. This King Kong reset fixes visible initial fields; RNG acts later. The two seed episodes are nested measurements, not independent learner replications. The probe demonstrates a functioning revision/evaluation path and an observed outcome difference. It is separate from the stopped S/B/R protocol and does not authorize scaling. The [evidence index](STATUS.md) retains their distinct scopes.

**Completed three-pair reproducibility probe.** The [separate frozen follow-up](diagnostics/feedback-reproducibility01/RESULT.json) admitted all six revisions in drawn orders B→R/B→R/R→B, with the same original parent and per-arm inputs. All six terminal outputs froze before evaluation. Fourteen of fourteen episodes were valid on one common fresh two-start panel, consuming **66,266 native frames** against a 70K upper bound. The parent returned 0/0 and was evaluated once per start, not once per pair.

| Generation pair (order) | B returns | R returns | Difference of two-start means, R−B |
| --- | --- | --- | ---: |
| 1 (B→R) | 0, 0 | 0, 0 | 0 |
| 2 (B→R) | 0, 0 | 100, 0 | 50 |
| 3 (R→B) | 0, 0 | 0, 0 | 0 |

The full-three-pair descriptive mean difference is **16.6667**. It is not pooled with the earlier single-pair 25-versus-0 observation. Nonzero return occurred in one revision on one of its two starts; these data do not establish a robust performance benefit or causal feedback effect. Three generation pairs, a common parent and one shared two-start panel restrict inference; seed episodes remain nested measurements. No repair, retry, selection or expansion occurred. All reported zeros are measured valid bounded returns, not failure imputations.

![Separate completed feedback probes: raw episode returns and paired policy means](figures/feedback_probes.png)

**Figure A1.** Completed feedback probes, kept separate: **A**, one B/R revision pair; **B**, three fresh revision pairs from the same original parent. Hollow circles/triangles show every valid return on the two common starts within each probe (six episodes in A, fourteen in B), through natural termination or 5,000 native frames. Filled diamonds show policy means; lines connect matched B/R means. B is blind revision; R receives scalar gameplay feedback. The parent is measured once per start in each probe, not once per pair. Generation order is shown below each pair. Episodes are nested measurements, not independent learner replications. Mean differences are 25 in A and 0, 50, 0 in B; no pooling, uncertainty bars, or causal-effect claim is implied. [PDF](figures/feedback_probes.pdf), [SVG](figures/feedback_probes.svg), [reproduction script](figures/plot_feedback_probes.py).

**Separate from-scratch briefing ablation.** The [completed result](diagnostics/briefing-ablation01/RESUMED_RESULT.json) records three preassigned Short/Full pairs using GPT-6.1-Sol/xhigh, fresh contexts and a 900-second generation stop limit. Both conditions shared the revised generation/evaluation description; Full additionally received public GAME/SCHEMA documentation. No parent policy or feedback was supplied; no learning gameplay, selection, repair, retry or replacement occurred. Six native starts produced five admitted policies; pair 1 Full was operator-aborted, not a 900-second model timeout.

All five policies froze before one common fresh two-start evaluation, capped at 200K native frames per episode and 600 seconds until stop begins. All ten episodes were valid and ended naturally, totaling **60,012 native frames**.

| Preassigned pair | Full episode returns | Short episode returns | Full−Short panel-mean difference |
| --- | --- | --- | ---: |
| 1 | Missing: operator abort | 0, 0 | Unavailable |
| 2 | 0, 0 | 0, 0 | 0 |
| 3 | 300, 75 | 0, 0 | 187.5 |

The full-three-pair mean difference is unavailable; the missing Full policy is not scored zero. The intervention changes the supplied public-document package including text length, not an isolated fact or token-length effect. Two complete pairs on one shared panel establish neither robust generalization nor a gameplay-feedback effect. These from-scratch results are not pooled with the earlier 5K parent-policy revisions.

**Completed regime pilot (one run per arm).** One independent controlled and one independent autonomous GPT-6.1-Sol/xhigh run used common F2 starts, capped at 200K native frames per episode. All four finals ended naturally.

| Regime | F2 raw returns | Mean | Learning frames | Final frames |
| --- | --- | ---: | ---: | ---: |
| Controlled, C4 | 150, 50 | 100 | 30,000 | 14,624 |
| Autonomous | 475, 725 | 600 | 99,237 | 21,320 |

Controlled A2 returns were C1=0/0, C2=75/125 and C3=0/0 on reused learning starts. This trajectory is nonmonotonic; earlier candidates have no final-panel comparison.

Two measurement/edit sequences document experiment use: a motion probe precedes V2's pose-offset/rightward-jump model; inspection of a boosted jump precedes V5's boost-aware landing logic ([chronology](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/autonomous/private/learner-events.jsonl.gz), [V2](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/autonomous/capsule/policy_v2.py), [V5](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/autonomous/capsule/policy_v5.py)). Temporal correspondence establishes no patch benefit.

The 500-point final gap is descriptive. Frames and tokens are not matched; tools, persistence and selection differ. One run per arm establishes neither component effects nor generalization. Sources: [A2](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/controlled/evaluation/broker-private/study-evaluator/state.json), [controlled F2](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/controlled/final/result.json), [autonomous F2](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-regime-bridge-v1-20261018/autonomous/private/result.json).

**Completed information-access pilot (one pair).** Two fresh GPT-6.1-Sol/xhigh learners developed policies autonomously through evaluation requests, in the pre-randomized order Scalar→Trajectory. Both received scalar outcomes; only Trajectory could retrieve its evaluation histories. Direct reset/observe/step was blocked in both. Each had a 100K-learning-frame/7,200-second cap and three evaluation opportunities: two exploration starts, then two private four-start panels, each episode capped at 10K frames. Current-policy submission used held finish, without external best-candidate selection.

| Information condition | Common F2 raw returns | Mean | Charged learning frames | Reported final frames |
| --- | --- | ---: | ---: | ---: |
| Scalar | 675, 250 | 462.5 | 69,280 | 18,118 |
| Trajectory | 50, 275 | 162.5 | 86,108 | 12,012 |

All four finals ended naturally within the common 200K-frame horizon. Trajectory−Scalar was −625/+25 by start and −300 in panel means. The [Trajectory chronology](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-info-ablation-v1-20261018/runs/d43a0727abe74779adae55c8b5c1bca3/private/learner-events.jsonl.gz) records successful history retrieval and local analyses of positions, actions and jump/landing events: information was used, without demonstrating benefit. One learner per condition, one randomized order realization, common starts and unequal actual frames/inference cannot establish a general trajectory disadvantage or robust information effect. This intervention changes provided-history access, not perfect observational isolation; it is distinct from unrestricted interactive development. Sources: [Scalar raw result](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-info-ablation-v1-20261018/runs/625574119936450eba84e265e22c5b00/private/result.json), [Trajectory raw result](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-info-ablation-v1-20261018/runs/d43a0727abe74779adae55c8b5c1bca3/private/result.json).

### A.4 Historical regime and journal context

The completed fixed-versus-autonomous pilot compares regime packages, not feedback alone. Candidate and experiment counts in free development are outcomes, not forced equal K. The completed evaluate-only pilot and six independent replication pairs narrow the information question descriptively; transfer to unrestricted interactive autonomous development and independent confirmation remain untested. Autonomous planning superiority additionally requires comparison with suitable fixed adaptive search.

The historical KingKong journal pilot provides descriptive context selected for protocol proximity, not score. Its six learner assignments yielded five final policies under Sol6.1/xhigh, native semantic observations, repeat4/sticky0, and 100K learning-frame/7200-second caps. Each final panel used four starts capped at 200K native frames each; all recorded finals ended naturally. Every assignment is retained below; means summarize four episodes within one learner. B2 Journal failed before policy freeze/finals and remains missing.

| Historical pair | Control actual learning frames | Control raw mean | Journal actual learning frames | Journal raw mean |
| --- | ---: | ---: | ---: | ---: |
| B1 | 98,144 | 675 | 99,169 | 1087.5 |
| B2 | 99,756 | 1143.75 | 49,222 | missing |
| B3 | 99,243 | 1331.25 | 98,900 | 1056.25 |

This cohort is closer in budget and final horizon than the historical 20M cohort, but is neither a baseline nor an effect benchmark for the new regime comparison: F2 rather than F4, different seeds, briefing and runtime pins, and unknown inference costs prevent matched interpretation. Controls allowed notes; Journal added an instruction. Sources: [raw result wrappers](../../analyses/journal-pilot-final-research-closeout-20261016/evidence/RECORDS.json) and [historical closeout](../../development/harness-20261014/reports/REPORT_021.md).

The first-block failures occurred before a gameplay-informed revision could be evaluated, so they cannot rank the arms or show that feedback fails. The completed 486–609-second generations indicate that 300 seconds can be too short under these conditions, but do not identify the causes of all nine earlier failures. The changed observation window and diagnostic route prevent treating that policy as a missing study outcome. A single zero-return episode establishes execution, not useful capability.

The B/R probes shared a brief that omitted public manual/schema details ([source review](DECISIONS.md#aktuelle-priorität-isolierte-briefingablation--17-oktober-2026)); this alone does not invalidate their internal contrast, but this does not identify feedback effects within autonomous development or establish causes of low returns. The separate briefing comparison changes the supplied GAME/SCHEMA document package, including text length; it cannot isolate any individual fact. A missing partner cannot supply a paired difference.

Current claims are local to the chosen JAXAtari implementation, semantic sensor, model, horizons, and start distribution. They do not imply ALE or pixel-based results, human-normalized scores, general intelligence, or removal of model priors. Short selection horizons, small replication, missing outcomes, model-service drift, and incomplete cost visibility limit interpretation. Generalization across games/models and independent confirmation remain future empirical requirements. Memory interventions require a separate defined contrast, not additional uncontrolled factors in this tranche.

### A.5 Blind/Scalar attempt accounting and retained technical provenance

The [pre-replacement amendment](diagnostics/blind-scalar-v1/amendment01/AMENDMENT.json) departed once from the original no-replacement rule. The original Pair 3 Blind attempt ended with a provider usage-limit error before gameplay evaluation: zero game frames, an unqualified draft, and no eligible held-finish submission or final panel. Its incomplete historical closure evidence remains unchanged, not retrospectively repaired. One fresh replacement used the same source/model/runtime/brief/budget and previously unused Pair 3 panels, without carrying over code/history or choosing among scores.

Thirteen native attempts produced twelve quality policies; these are not thirteen randomized independent units. Original first-attempt delivery was 11/12 (Blind 5/6; Scalar 6/6); all-attempt delivery was 12/13 (Blind 6/7; Scalar 6/6). The original first-attempt series retains a missing Pair 3 quality outcome and no complete six-pair return mean. The amended six-pair quality analysis explicitly uses the replacement; no failure score was imputed and no further replacement occurred. Per-attempt receipts, original/replacement hashes, timestamps and costs remain linked in the [result archive](diagnostics/blind-scalar-v1/RESULT.json).

Both completed cohorts' delivered-policy wrappers record unchanged runtime/policy bindings, closed held-finish accounting, stopped owned processes/drained captures and zero uncertain learning frames. This qualification excludes the original quota-failed attempt. Per-arm reconciliation coverage, native usage gaps and original failure artifacts remain preserved, without a universal provider-transport or isolation claim.

## Appendix B. Prospective confirmatory analysis — decisions still pending

This retained proposal concerns a future independent confirmation, without amending the stopped exploratory protocol or pooling its diagnostic probes into confirmation. R−B would target access to the defined gameplay-feedback package under otherwise matched briefing, serial-history, candidate, selection, and resource rules. Endogenous differences in later code are consequences of that intervention. Separate delivery/evaluability and raw-return endpoints are the prospective preference; exact endpoints and missingness assumptions still require a future frozen contract, without authorizing another study.

Each independent unit would be a fresh complete search, with one independently initialized R and B search per game/block and randomized execution order. Shared final seeds are nested paired measurements, not learner replications. Panels should be independent between blocks; reused panels would require accounting for their crossed dependence. Replications sharing one parent policy answer a conditional revision question, not the from-scratch question. The game suite and weights must be fixed prospectively; inference initially concerns that finite suite.

**Prospective preference: separate delivery/evaluability and raw return.** For each game, estimate R−B risk differences for eligible frozen-policy delivery and complete valid final panels, using every assigned search as the denominator. Unknown service cases require bounds, not failure recoding. Report paired raw-return differences among complete pairs; with delivery or evaluation failures, this contrast is selected/descriptive, not a confirmatory causal primary. An all-assignment causal return claim requires complete outcome coverage or defensible identifying assumptions/bounds; repair counterfactuals are not observed outcomes.

**Secondary operational option: ordinal net paired advantage.** A secondary win-minus-loss probability could rank complete functional policies above verified scientific failures and compare complete panels by return. This requires an explicit utility decision: even a valid negative-return policy would outrank verified scientific nondelivery. It measures operational preference, not additional points; unresolved service failures are not automatic losses.

Every assignment should distinguish source delivery, interface admission, frozen submission, gameplay functionality, and final-panel completeness. Admission does not establish valid actions. A verified policy exception or invalid action under functioning evaluation is scientific failure; provider/transport interruption, operator abort, evaluator failure, and unresolved capture/process problems are service or observation failures. Error labels alone do not establish attribution. Unknown causes remain unknown. Natural termination and valid horizon termination yield measured outcomes, including genuine zeros; missing scores never become zero.

Unknown service cases leave ordinal comparisons unresolved, supporting worst-case lower/upper bounds over all assignments. Raw-return bounds require externally defensible score limits, not observed sample extrema. Tipping-point analyses should expose assumptions needed to reverse a conclusion. Imputation or weighting requires stated missingness assumptions; randomization does not remove outcome-dependent delivery, selection, or evaluability. A prospectively defined, outcome-blind common outage could motivate a separate service-conditional analysis excluding whole blocks, while retaining all assignments and their bounds in the main accounting.

Report game-specific raw outcomes, paired differences, delivery, and failures. Do not pool incompatible raw scales; any standardized aggregate needs prospectively justified external positive scales and weights. Choose the uncertainty procedure before confirmation, using independent search pairs and including missingness bounds. Episode-only resampling cannot quantify learner uncertainty. Display all pairs and game-specific effects alongside suite summaries; unequal game effects must remain visible.

Define practical relevance δ and target precision before observing confirmation. An interval wholly above δ supports a relevant benefit; one wholly inside a justified equivalence region supports a small effect for that endpoint; coverage of relevant benefits and harms is inconclusive. Apply the same logic to negative effects. Non-significance is not equivalence. The completed cohorts provide single-game descriptive variation; confirmation planning still requires stable estimates across the chosen games, win/tie/loss and scientific-failure rates, service-outage clustering, and learner-versus-seed variation. Three shared-parent pairs on one two-start panel cannot supply these quantities or a power guarantee. Use conservative planning uncertainty, separate pilot and confirmation data, and no extension until significance.

## References — previously reviewed versions only

1. Kuang et al. *Learning Game-Playing Agents with Generative Code Optimization*. [arXiv:2508.19506v1](https://arxiv.org/html/2508.19506v1), 2025.
2. Yang et al. *SWE-agent*. [arXiv:2405.15793v3](https://arxiv.org/html/2405.15793v3), 2024.
3. Xia et al. *Agentless*. [arXiv:2407.01489v2](https://arxiv.org/html/2407.01489v2), 2024.
4. Wang et al. *Voyager*. [arXiv:2305.16291v2](https://arxiv.org/html/2305.16291v2), 2023.
5. Cheng, Nie, and Swaminathan. *Trace is the Next AutoDiff*. [arXiv:2406.16218v2](https://arxiv.org/html/2406.16218v2), 2024.
6. Shinn et al. *Reflexion*. [arXiv:2303.11366v4](https://arxiv.org/html/2303.11366v4), 2023.
7. Romera-Paredes et al. *Mathematical discoveries from program search with large language models*. [Nature](https://www.nature.com/articles/s41586-023-06924-6), online 2023; [authors' method description](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/).
8. Jiang et al. *AIDE*. [arXiv:2502.13138v1](https://arxiv.org/html/2502.13138v1), 2025.
9. Novikov et al. *AlphaEvolve*. [arXiv:2506.13131v1](https://arxiv.org/html/2506.13131v1), 2025.
