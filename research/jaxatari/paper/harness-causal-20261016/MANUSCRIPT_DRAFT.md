# Feedback and Serial Revision in Code-Generated JAXAtari Policies: An Exploratory Study Protocol

**Working manuscript, 17 October 2026. PROTOCOL / RESULTS PENDING.** The proposed main study has not run. This draft reports no new treatment effects and is not an execution authorization.

## Abstract — protocol, results pending

Coding agents can develop executable game policies, but successful policies do not establish which parts of development contribute to performance. We propose a controlled comparison of independent candidate generation (S), blind serial revision (B), and serial revision with gameplay feedback (R). Four randomized blocks would each contain one search per arm, with four candidate opportunities, common development and selection panels, and eight held-out final starts per selected policy. The primary exploratory contrast, R−B, targets a defined package of short-rollout returns and availability/error statuses beyond serial code continuity. R−S evaluates the combined package; B−S examines serial revision without gameplay feedback. We would report delivery for all assignments, conditional returns with explicit missingness warnings, and observed resources. Historical cohorts motivate the design but do not identify these effects. Main-study outcomes, confirmation, generalization, and an empirical bridge to autonomous development remain pending.

## 1. Introduction

A language model may generate a useful policy from its briefing and prior knowledge. Repeated independent proposals followed by external selection may improve that policy without giving the generator experimental feedback. Serial revision adds another explanation: previous code can guide subsequent proposals even when gameplay measurements are hidden. Attributing a strong final score to an agent's experimentation therefore requires comparisons that separate these processes.

We study executable policies rather than actions generated directly by a language model. A frozen policy can be evaluated independently of its development conversation. This permits a controlled information intervention while retaining a practical output: a program that acts through a declared observation/action interface.

The intended contribution is empirical identification of the incremental value of a specified feedback package under a fixed search protocol. It is not a new claim that code can be optimized from feedback, nor a decomposition of performance into pretraining and learning. A null, negative, or inconclusive observation would still constrain the proposed method.

## 2. Related work and bounded positioning

The closest reviewed work, Kuang et al. [1], already optimizes Python Atari policies using object observations, execution traces, feedback, and optimizer memory. Its human-designed interfaces and feedback differ from our proposed intervention; the reviewed methods do not supply the matched S/B/R comparison. The distinction must ultimately be demonstrated by new evidence, not architecture names.

SWE-agent [2] experimentally studies agent interfaces, while Agentless [3] shows the relevance of structured candidate generation and external validation. These motivate keeping the harness fixed and using a substantial multi-candidate control rather than only one-shot generation. Their software-engineering results do not establish effects in our setting.

Voyager [4], Trace/OptoPrime [5], and Reflexion [6] already combine experience, executable or textual memory, and subsequent improvement, with component studies. Their memory interventions are not interchangeable with an added journal instruction. FunSearch [7], AIDE [8], and AlphaEvolve [9] use evaluated programs and previous outcomes to guide further proposals. S is deliberately independent generation, not a reproduction of these adaptive search methods. Beating S would not establish superiority to them or to fixed adaptive search.

This positioning uses nine previously reviewed primary works and their recorded versions [POSITIONING](POSITIONING.md). It is a bounded comparison, not a systematic novelty search through October 2026. FunSearch's inaccessible full text was supplemented only by the authors' method description; no detailed unverified comparison is asserted.

## 3. Research questions

**RQ1, primary exploratory:** Does R improve delivery and held-out return relative to B under the specified opportunities and gameplay caps?

**RQ2, secondary:** How do the combined R−S contrast and blind-serial B−S contrast compare?

**RQ3, subsequent:** Does the central information contrast transfer to autonomous development? Memory remains a separate question, outside this first tranche.

## 4. Proposed method

The [current proposal](SBR_EXPLORATORY_PROPOSAL.md) contains four blocks and twelve searches. Within each block, three serial execution positions are randomly assigned S/B/R before execution; assignments and order are archived. Each search has K=4 generation opportunities. Fresh generation contexts receive the same sanitized briefing, model route (proposed GPT-6.1-Sol, xhigh), and pinned sensor, action, runtime, and evaluator contracts. Historical policies, findings, and coordination conversations are excluded. The initial setting is proposed King Kong in JAXAtari with semantic object observations; the exact execution contract is not frozen.

| Arm | Information available when generating a candidate |
| --- | --- |
| S | Common briefing only; no previous candidates or gameplay/selection outcomes. |
| B | Own previous code/generation history and fixed checks determined before gameplay; no A/V/F outcomes. |
| R | Same type of own history as B, plus complete A-panel mean or defined availability/error status; no trajectories or V/F outcomes. |

B and R develop their own histories. R−B identifies the effect of access to this A-information package, including its influence on later code, not a pure numeric-reward effect or mediation decomposition. S still belongs to a system with external selection; only its generation is feedback-free.

Each candidate has two reusable A starts and three different reusable V starts, capped at 5,000 native frames per start. Panels are shared across arms within a block, disjoint between blocks, and separated across A/V/F. R receives A between opportunities. S/B receive no gameplay-derived status, and their A measurements occur only after candidate-bank freeze. V runs only after generation ends and remains private. Eligible candidates require a complete valid V panel; selection maximizes V mean, breaking ties by smallest slot index. The policy is then frozen before F. Short evaluation is part of the search method, not an established optimal ranking procedure.

Per search, prefinal maxima are 4×2×5K + 4×3×5K = 100K frames. F uses eight starts, each ending naturally or at 200K native frames, for at most 1.6M additional frames. Across twelve searches, maxima are 1.2M prefinal plus 19.2M final = **20.4M frames**, with 48 generation opportunities. Optional Z would evaluate only the first S candidate in each block, without replacement: at most 6.4M additional frames, 26.8M total, requiring a separate decision. It is neither an independent learner nor a measure of pretraining's share.

Start failures, invalid source, timeouts, and aborts consume opportunities; no extra repair, replacement, resume, or transferred quota is allowed. Charged failure frames remain counted. R can revise at its next regular opportunity. We retain failure stage and available diagnostics; unresolved policy-versus-infrastructure causes remain unknown and are not inferred from raw error labels. Gameplay failures must not reappear as syntax feedback to S/B. Incomplete V makes a candidate ineligible.

A proposed 300-second generation deadline per opportunity and capture/artifact limits still require execution-level qualification. Equal K/time/gameplay caps do not imply equal actual inference. Report observed wall time, charged learning/final frames, native usage and its coverage; unobserved provider requests, retries, total usage, and monetary cost remain unknown. Hard token/request/money caps are not claimed. Technical information, freeze, or accounting violations suspend execution independently of scores.

## 5. Exploratory analysis and required results

The independent experimental unit is a search, paired by block; its eight final episodes are nested measurements. Delivery means an eligible frozen end policy. Delivery and complete-final-panel rates use all four assignments per arm. For a complete panel, the outcome is mean unmodified raw return over eight starts through natural termination or the fixed horizon. A valid horizon prefix is an outcome, not a natural full-game return. A technically missing episode has no score and prevents a complete policy mean; no zero imputation is used.

Report every assignment, candidate status, policy mean, and available paired difference. R−B is primary exploratory; R−S and B−S are secondary. Summarize available paired differences by count, mean, median, and observed spread. If outcomes are missing, these return comparisons are selected/conditional and cannot identify an all-assignment return effect without additional assumptions. Four blocks offer less precision than the historical six-pair proposal; no confirmation, power, equivalence, or reliable small-effect claim is warranted. No effects or confidence intervals are currently available.

| Required output — currently unpopulated | Evidence it must contain |
| --- | --- |
| Table 1: assignment flow and resources | All twelve searches, 48 slots, eligibility/delivery/final completeness, failures, actual costs and coverage. |
| Figure 1: intervention contrasts | All four block outcomes and available R−B, R−S, B−S differences, with missingness visible and episodes kept nested. |
| Table 2: policy endpoints | Frozen hashes, eight episode returns/end classes, panel means, selection provenance; optional Z separate. |
| Figure 2: autonomous bridge | Fresh controlled-versus-autonomous information contrasts; pending a separate study. |

If B improves over S while R−B is small or uncertain, serial continuity becomes a plausible explanation of the package result; similarity is not equivalence. Negative R−B constrains this feedback method. Broad uncertainty leaves the question unresolved. The tranche ends after four blocks regardless of signs, without a score threshold or extension to significance. Subsequent planning uses delivery, variability, and scientific relevance, not a requirement for positive scores.

**Analysis TODO before confirmation:** decide the target estimand and prospective handling of missing end policies/finals. The present delivery-plus-conditional-return report is transparent but does not solve informative missingness. Confirmation requires a justified missingness strategy, relevant effect size, independent replication plan, and fixed inference procedure; no zero-imputed return is silently adopted.

## 6. Historical exploratory evidence and technical feasibility

The [existing-evidence review](EXISTING_EVIDENCE.md) covers four historical cohorts. The four-game A2/v4.1.2 comparison has one learner per game/scaffold cell and confounded sticky dynamics, projections, access, and actual budgets. A3.2 has three learners per game and demonstrates observed between-learner variability. The three “20M” additions consumed less than their nominal caps and do not establish a scaling effect. None supplies S/B/R identification.

The completed journal pilot assigned six learners in three pairs, produced five final panels, and had one telemetry-admission failure. Journal-minus-control differences were +412.5, missing, and −275 raw JAXAtari points. The two-complete-pair mean, 68.75, is selected description, not the unavailable three-pair primary or evidence of journal benefit. Controls could keep notes; assignment does not establish memory use.

One successful non-game native generation diagnosis establishes only a bounded generation/capture/artifact path [REPORT_003](REPORT_003.md). It is not a research result, discovery replicate, or evidence of controller correctness, information isolation, or feedback efficacy. Its output is excluded from the study.

## 7. Empirical bridge and limitations

A fixed four-round controller changes the action space of an autonomous coding agent. To explain historical autonomous performance, a subsequent bridge must compare free development with versus without defined gameplay access, alongside controlled R−B, under common final evaluation and comparable total time/frame caps. Candidate counts in the free harness are measured outcomes, not forced equal K. This bridge remains unperformed; autonomous planning superiority would additionally require a suitable adaptive-search comparison.

Current claims are local to the chosen JAXAtari implementation, semantic sensor, model, horizons, and start distribution. They do not imply ALE or pixel-based results, human-normalized scores, general intelligence, or removal of model priors. Short selection horizons, small replication, missing outcomes, model-service drift, and incomplete cost visibility limit interpretation. Generalization across games/models and independent confirmation remain future empirical requirements. Memory interventions require a separate defined contrast, not additional uncontrolled factors in this tranche.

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
