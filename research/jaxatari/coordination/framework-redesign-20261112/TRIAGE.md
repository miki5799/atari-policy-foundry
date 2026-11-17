# Triage summary

Revised 17 November 2026: the six zero-score King Kong information-arm runs
(`paper-blind-scalar-v1-*`, `paper-info-repl-v1-4aeaa61ddc9f`) are kept as
port with attention. Their zero score is a result of the condition, not a
learner failure; dropping them would bias the feedback comparison. The blind run
that failed before freezing a policy stays dropped.

Rows: 251. Read-only triage of the 251 crosswalk rows; no run store writes.

### Verdicts

- drop: 121
- port: 83
- port_with_attention: 47

### Viable policy

- yes: 134
- no: 88
- unknown: 29

### By game (port / port_with_attention / drop)

- None: 0 / 0 / 21
- donkeykong: 10 / 5 / 7
- frostbite: 11 / 5 / 4
- kangaroo: 7 / 4 / 7
- kingkong: 35 / 13 / 75
- mspacman: 9 / 16 / 14
- seaquest: 11 / 4 / 10

### By family (port / port_with_attention / drop)

- 4.0.0: 0 / 3 / 2
- 4.1.2: 0 / 16 / 6
- 4.1.2-20M: 0 / 6 / 3
- 4.1.4: 0 / 2 / 4
- 5.1.0: 0 / 1 / 0
- 5.1.2: 0 / 1 / 0
- 5.2.0: 0 / 1 / 0
- None: 0 / 0 / 21
- controlled-search-B: 0 / 0 / 4
- controlled-search-R: 0 / 2 / 5
- controlled-search-S: 0 / 1 / 5
- jaxatari-baseline-A2: 17 / 0 / 4
- jaxatari-baseline-A3: 6 / 0 / 0
- jaxatari-baseline-A3.1: 3 / 0 / 0
- jaxatari-baseline-A3.2: 11 / 0 / 0
- jaxatari-baseline-A3.2-foundation-telemetry-completion.1: 25 / 7 / 2
- jaxatari-scaffold-v4-donkeykong: 0 / 1 / 0
- jaxatari-scaffold-v4-kingkong: 0 / 1 / 0
- journal-operational-loading-gate: 0 / 0 / 7
- native-controlled-generation: 0 / 0 / 36
- ocatari-v0: 0 / 0 / 3
- opencode-reimagined-recovery-v1: 0 / 2 / 0
- opencode-reimagined-v1: 0 / 3 / 6
- paper-local-briefing-ablation: 0 / 0 / 1
- paper-local-briefing-replay: 0 / 0 / 1
- paper-local-feasibility-game: 0 / 0 / 1
- paper-local-feasibility9: 0 / 0 / 1
- paper-local-feedback-feasibility: 0 / 0 / 1
- paper-local-feedback-reproducibility: 0 / 0 / 1
- qualification-autonomous-trajectory-kingkong-v1: 0 / 0 / 1
- qualification-search-independent-kingkong-v1: 0 / 0 / 1
- qualification-search-revision-kingkong-v1: 0 / 0 / 1
- study-experiment-* (free/rollout seed-access studies): 21 / 0 / 4

### Drop reasons (grouped)

- single generation slot of a search/pilot (parent is the unit): 36
- claim-only registry record (never produced evidence in tree): 12
- search reserved but never started: 10
- failed before a policy was frozen: 9
- evaluation-only/transfer diagnostic: 9
- cancelled before freeze/start: 8
- operational loading gate: 7
- paper-sbr generation pilot/diagnostic: 6
- frozen policy scored 0.0 on all episodes (trivial): 6
- reserved, never started: 5
- deleted by user: 4
- search without eligible policy: 4
- technical qualification (4000 frames): 3
- OCAtari simulator (not JAXAtari): 3
- stuck in learning state, no freeze: 3
- interrupted prefix of an OpenCode run (host suspension), superseded by recovery: 2

### Distinct learner_differences among port_with_attention (counts)

- (22) briefing: historical repair brief (German text, optional MODEL/FRONTIERS/MEMORY templates, STOP.json) only approximates instructions=repair
- (8) briefing: historical model-building brief (MODEL.md/FRONTIERS.md registers, headroom audit, STOP.json stop certificate) only approximates instructions=model
- (5) OpenCode research-loop brief with broker-gated submission (resolved research record plus validation and promotion folds required) vs journal=structured without submission gate
- (5) OpenCode compact/full context variant and transport mapping uncertain
- (3) startup NOOPs: historical uniform 0..30 NOOP decisions vs new noops of 1..30 native frames
- (3) search A/V panel horizon and search frame ceiling (historical 200k ceiling, short panels) differ from kingkong-search.json (100k-frame panels, 2.001M frames)
- (2) briefing: historical hypothesis brief (German text, HYPOTHESES.md helpers, STOP.json) only approximates instructions=hypothesis
- (2) continuation: learner restarted from HANDOFF.md / prior research journal and candidate files of an interrupted run (old conversation not restored); cumulative budget 1M frames / 7200 s of which only the remainder was available to the continuation (see reason)
- (2) generator brief text (KINGKONG_BASE_BRIEF) not expressible in the search config
- (1) generator brief is the regime-bridge brief with extra public facts; not expressible
- (1) briefing: extra shared public task facts (regime-bridge brief) in RUN.md not expressible

### (upstream_commit, policy_format, observation_version) among port/port_with_attention

- 40 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-kingkong-semantic-objects-v1
- 20 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-mspacman-semantic-objects-v1
- 11 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-donkeykong-semantic-objects-v1
- 11 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-frostbite-semantic-objects-v1
- 11 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-seaquest-objects-v1
- 7 x c805a3db961c9d1a503af5791b320965d337b02c | single-file | jaxatari-kangaroo-semantic-objects-v1
- 5 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-mspacman-semantic-objects-v1
- 5 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-frostbite-semantic-objects-v1
- 4 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-seaquest-objects-v1
- 4 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-donkeykong-semantic-objects-v1
- 4 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-kangaroo-semantic-objects-v1
- 2 x c805a3db961c9d1a503af5791b320965d337b02c | python-bundle | jaxatari-kingkong-semantic-objects-v1

### Condition shapes among port/port_with_attention

- 52 x tools=free feedback=trajectory instr=free journal=off
- 22 x tools=instruments feedback=trajectory instr=repair journal=off
- 17 x tools=policy-tests feedback=trajectory instr=free journal=off
- 11 x tools=policy-tests feedback=scalar instr=free journal=off
- 8 x tools=classic feedback=trajectory instr=model journal=off
- 5 x tools=classic feedback=trajectory instr=free journal=structured
- 2 x tools=hypotheses feedback=trajectory instr=hypothesis journal=off
- 2 x kingkong search revision
- 2 x tools=free feedback=trajectory instr=free journal=notes
- 2 x tools=policy-tests feedback=blind instr=free journal=off
- 1 x kingkong search independent

### Learner models/reasoning (autonomous port rows)

- 84 x ('codex', 'gpt-6.1-sol', 'xhigh')
- 17 x ('codex', 'gpt-5.6-sol', 'xhigh')
- 5 x ('opencode', 'openai/gpt-5.6-sol', 'xhigh')
- 4 x ('codex', 'gpt-5.6-sol', 'high')
- 4 x ('codex', 'gpt-6-sol', 'xhigh')
- 3 x ('codex', 'gpt-6-luna', 'max')
- 2 x ('codex', 'gpt-6.1-sol', 'medium')
- 1 x ('opencode', 'openai/gpt-5.6-terra', 'xhigh')
- 1 x ('opencode', 'openai/gpt-5.6-luna', 'xhigh')

### Budgets (frames, seconds)

- 83 x (1000000, 7200)
- 26 x (100000, 7200)
- 9 x (20000000, 7200)
- 3 x (500000, 2700)

### Sticky / startup

- 91 x (0.0, 'none')
- 27 x (0.25, 'none')
- 3 x (0.0, 'noops')

## Method and checks

- Learner-relevant conditions were read from the capsule documents the learner saw (TOOLS.md, RUN.md, GAME.md), config.json, private/status.json and run.json, not from recipe labels. Infrastructure differences (validation-fold structure, freeze format, telemetry, storage layout, source pinning, held-finish protocol, legacy metadata) are listed per row but never count against a run.
- Every `new_config` of every port/port_with_attention row (and the 6 drop rows that keep a config) was passed through `compile_run` (evaluation block through `validate_evaluation`) from the worktree source: 130 of 130 compile (field `compile_check`). This proves the vocabulary fits, not that the conditions are equivalent.
- Every frozen policy entry source was `compile()`d in memory (135 sources, 0 failures). Nothing was imported or executed, no game, model or evaluation was run, and nothing was written under .runs/ or .local/.
- Row keys: 21 claim-only crosswalk rows have `record_id` null; TRIAGE.jsonl uses `rowNNN` (0-based crosswalk line index) for them.
- Learner models in `new_config` (gpt-5.6-sol, gpt-6-sol, gpt-6-luna, gpt-6.1-sol, openai/gpt-5.6-terra/luna) are taken from the run configs; their current availability was not checked and the compiler only requires non-empty strings.

## Uncertain, surprising or needs the owner's decision

1. **Zero-score runs (6 rows), first dropped as "no viable policy", kept since 17 November.** All are King Kong 100k-frame information-arm runs whose frozen policy scored 0.0 on every final episode: 4 of the 6 evaluated blind-arm runs and 2 of the 13 evaluated scalar-arm runs (trajectory arm: 0 of 7): paper-blind-scalar-v1-25b13df0e1d5, -05777f34690a, -5fb27be48426, -b278c9804b30, -b502061a212f and paper-info-repl-v1-4aeaa61ddc9f, all 2026-10-18. Dropping on outcome biases any blind-versus-scalar-versus-trajectory comparison against the low-information arms. Their `new_config` is kept in TRIAGE.jsonl; flipping them to `port` is a one-line change. The 3 technical qualification rows also scored 0 and are dropped for that and for their 4000-frame budget.
2. **Sticky actions differ between A2 and A3.** A2 configs record `sticky_probability` as null, but the capsule TOOLS.md given to the learner states probability 0.25; no structured file confirms it. The same holds for 4.0.0, the v4 donkeykong/kingkong scaffolds and opencode-reimagined (25 rows with 0.25 in new_config; 4.1.x, 5.x and A3.x record 0). A2 (0.25) and A3/A3.1/A3.2 (0) must not be pooled as one condition.
3. **OpenCode recovery rows are port_with_attention, interrupted parents are dropped.** The two `opencode-reimagined-recovery-v1` rows continued from a handoff of the prior journal and candidate files (cumulative 1M frames / 7200 s, only about 5.7k s and 900k frames left); I kept them with that difference named. Their two parents (sol compact/full r1, status completed_with_limitations) ended after about 25 minutes through a host suspension at roughly 8-10 percent of the frame budget and are dropped as superseded prefixes. If the owner prefers whole-run pairs, merge each parent/recovery pair into one row.
4. **Briefing text is the main approximate dimension.** 4.0.0/5.x/v4 (model-building brief with MODEL.md/FRONTIERS.md and a STOP.json stop certificate), 4.1.2 and 4.1.2-20M (German repair brief), 4.1.4 (hypothesis brief) and opencode-reimagined (research-loop brief that gates submission on a resolved research record plus validation and promotion folds) are mapped to the nearest new `instructions`/`journal`; none are text-identical (41 port_with_attention rows). Tool offers were inferred from capsule files and TOOLS.md (clone/restore/predictions mean `classic`, instruments.py/repair.py mean `instruments`, HYPOTHESES.md means `hypotheses`). The task brief calls the second offer `experiments`; the worktree code and docs use `classic`, which I used.
5. **Study free-arm configs.** The crosswalk `target_config` for the study-experiment free runs fixes `tests.frames` 12000 and a horizon objective of 800k frames, while my A2/A3 configs use learner-chosen test length and episode_return (the historical RUN.md says "complete episodes"). The historical free capsule defaults to 3000 decisions (12000 frames) but lets the learner choose, so I treated the crosswalk choice as an infrastructure-level difference and kept it unchanged. The `rollout` study arms correspond to `policy-tests` + trajectory with a fixed 25,000-decision (100,000-frame) test.
6. **Search rows.** The three searches with a final policy are mapped to `configs/runs/kingkong-search.json` (independent/revision) with two named differences: A/V panel horizon and a 200k-frame search ceiling versus the new 100k-frame panels and 2.001M budget, and the historical generator brief (KINGKONG_BASE_BRIEF, or the regime-bridge brief). Their upstream commit is recorded in plan.json; their observation_version is not recorded and is inferred. Arm B has no counterpart (4 rows dropped, 3 unstarted, 1 without eligible policy). The 36 native-controlled-generation rows are single slots of those searches or of paper-sbr pilots and are dropped as units (24 have a received_source.py, viable policy `unknown` because scores exist only at search/pilot level).
7. **Seaquest observation label.** Study seaquest runs record `jaxatari-seaquest-semantic-objects-v1`, a metadata default; the projector (and all older seaquest runs) use `jaxatari-seaquest-objects-v1`. TRIAGE.jsonl normalises to the latter and notes the recorded label in `evaluable_inputs.notes`.
8. **Single upstream commit.** All 124 port/port_with_attention rows carry upstream_commit c805a3db961c9d1a503af5791b320965d337b02c (the same as the new framework's pin); there is no simulator-version split. Policy format is `python-bundle` (policy.py plus policy-manifest.json; the inspected bundles contain only policy.py) for 24 rows (4.1.x runs), single-file policy.py for the other 100; the combination table above differs only by game and format.
9. **Single runs needing a note.** `jaxatari-seaquest-baseline-a2-sol-xhigh-20260923-01` froze a policy but its final evaluation crashed with KeyError 'seaquest' (viable policy `unknown`, re-evaluate; kept as port). `jaxatari-kangaroo-v412-20m-...-20261005-01` was evaluated on a single user-selected episode (mean 24,846,100) and `jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-01` shows learner exit code 1 after 329k frames but a completed result. The 4.1.2-20M Seaquest 20261005 final evaluation was an environment-corrected re-run. 5.1.0 was evaluated on 100 episodes, all others on 20, 4 or 2.
10. **Duplicate run ids.** `jaxatari-seaquest-v412-sol-xhigh-20260915-01` (a retained preparation and a failed run), `paper-search-baseline-v1-s-20261018` and `paper-search-baseline-v1-r-20261018` (a final run and an unstarted/suspended attempt) each appear in two crosswalk rows; they are separate records with separate verdicts.
11. **OpenCode transport.** Transport is inferred from host files (research-plugin.mjs means native, opencode-host only means shell); `learner.context_view` is assumed `off`; the compact/full variants of the reimagined scaffold are not distinguished in the config (named as a learner difference).
12. **Sticky/startup for 4.1.x** are taken from config (sticky 0, no startup NOOPs; TOOLS.md states only that there are no automatic NOOP starts). Learner exit codes -15 and -9 at budget end or held finish are normal and not flagged.
