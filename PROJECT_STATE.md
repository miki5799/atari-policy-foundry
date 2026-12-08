# Project state

Working memory: what is in progress, under discussion and open, and where the
project stands. Maintenance rules are in [AGENTS.md](AGENTS.md). Settled behavior
is documented under [docs/](docs/); evidence stays at its own paths.

## Where the project stands

The framework in this tree runs one experiment contract per run. A grouped
configuration resolves to explicit conditions; the same contract drives the learner
capsule, the broker's permissions and the run record. Five tool offers (policy
tests, free interaction, classic experiments, instruments and repair, hypotheses)
are combined with separate choices for instructions, feedback, journal and backend.
Synchronous and asynchronous policy tests share one job path; learners choose the
length of each test unless a run fixes it. Learning starts are fixed Train and
Validation panels or freshly drawn from the shared seed registry. Both backends,
Codex and OpenCode, use the same accounting and see the same status. External
search runs on the same execution and scoring. Defaults: 7,200 seconds and 1M
native learning frames; a default run needs about 3.8 GiB of free disk.

A run ends with the freeze. Evaluation is a separate step with its own
configuration (`tools/evaluate.py`). After a completed run, `tools/run.py`
starts compression and upload and, by default, a GitHub-runner evaluation in the
background ([run storage](docs/RUN_STORAGE.md#lifecycle-and-closure)); neither
changes the run's state.

Entry points: [framework guide](docs/framework/README.md) (German),
[working together](CONTRIBUTING.md) and [run storage](docs/RUN_STORAGE.md).
New starts use `tools/run.py` on an immutable snapshot of committed local main.

The Seaquest/free/Codex pilot completes learning, freeze and independent
fresh-seed evaluation. See the [14 November qualification record](research/jaxatari/coordination/redesign-live-qualification-20261114/README.md)
for source identities, checks and limits. The later private audit-label fix
(`a8c73450`) is accepted on synthetic evidence: it adds two bounded labels to a
private telemetry event and changes no contract field, accounting or learner
view. The synthetic suite (`tests/consolidation`) passed on `main`
after the 15 November merges. Not live-qualified: the learner-facing text
changed on 15 November (`RUN.md` and `TOOLS.md` of every capsule, the removed
`probe` operation, the journal request for `structured`), the audit labels
themselves (so "every
dispatched operation was permitted" is not yet shown on a real run), OpenCode,
checkpoint offers, fresh starts, protected Validation with scalar feedback,
external search, and the background follow-up of `tools/run.py`. The first real run
that uses each of these qualifies it.

## In progress

- **First study.** The [interactive access contract](research/jaxatari/studies/interactive-access-20261116/README.md)
  fixes S1 at four learners per arm and game in Seaquest and Ms. Pac-Man, with a
  separate S2 feedback comparison after it. Block one of both ran on package
  `s1-s2-20261116`, whose installation is removed. Further blocks use a newer
  package and need a new plan; the study's plan and scheduler no longer run.
  The shared run store records attempts, evaluations and operational holds.
- **Locked environments & dynamic commits.** Development uses `.venv` from
  `uv sync --locked` ([setup](docs/SETUP.md)); dispatched runs use per-`uv.lock`
  environments in `.local/jaxatari/environments/` (`0bc1c10f`, `df46ba3b`).
  `tools/study_queue.py` defaults omitted `commit` to committed local `main` at
  launch time, evaluates on the learner's commit (`07b4be8d`), and resumes
  interrupted radix runs in place when a transcript exists. New learners use
  `jaxtari-v1`, and evaluations default to the parent's.
- **Six-condition study** ([#64](https://github.com/miki5799/atari-policy-foundry/issues/64)):
  baselines L0 (`apf-l0-prior`, one tool-free reply) and L1 (`apf-l1-iterative`,
  host-tested revisions) and the 2×2 factorial A–D (shell × interactive game; C/D
  `apf-c-native-game`/`apf-d-shell-game` with checkpoints and policy rollouts in
  both). L0, L1, C and D are validated on Montezuma's Revenge (`apf6*`, 28–30
  November), and an 8-game `gpt-6.1-sol xhigh` L0 wave completed on 5 December
  (`asterix` 4.87M cap, `seaquest` 22.5k, `frostbite` 7.7k, `kangaroo` 1.7k,
  `mspacman` 1.2k; `donkeykong`/`kingkong`/`montezumarevenge` 0). Since
  `31b3a6a9`, radix study profiles enable serial multi-tool calls and a 60s
  default shell yield. L1's 64 KB report still covers only the last 20–70
  decisions of the worst episode; a limitation to state.
- **Progressive capability study** (PR #45): arms A (native tools) and B (A plus
  shell). One smoke run per arm qualified the pipeline at `f021a012`; later
  learner-visible changes (recoverable unavailable tools, policy error types,
  fallback wording, one test worker, and since 26 November a system prompt without
  method guidance, the observation keys in `M`, the test-result and history-row
  formats in the tool appendix, no budget line, trimmed manuals) are only checked
  offline. Not exercised live: Validation, fallback and compaction. Both arms
  compact with the default method (`server`); a context overflow is repeated once
  ([PR #57](https://github.com/miki5799/atari-policy-foundry/pull/57)). One live
  smoke run per arm on `main` once all study PRs are merged, before the study.
  Design positions to argue in the write-up (26 November, not yet in the code):
  - B's treatment is computation over data. A reads trajectories in pages
    (at most 128 rows, optional field selection); B can load whole trajectories
    into Python. That is the nature of the comparison, not a confound. Limitation
    to state: A's page size bounds how much of an episode A can see, so its
    choice needs a reason.
  - No extra arm between A and B (A plus a structured query tool). Code over data
    beating data in context is established (Program-of-Thoughts, PAL, CodeAct);
    such an arm would most likely land between A and B. To separate data
    reduction from arbitrary computation, classify what B's shell programs do
    (aggregate, fit relationships, search parameters, test hypotheses) instead.
  - The Atari-specific question is A's: object-level observations make a
    tool-free loop over raw symbolic traces feasible at all, which pixel or 3D
    domains do not allow.
  - Superseded by #64: C and D are a factorial (interactive game without and with
    shell), not a linear ladder. C's native `game_step` takes up to 256 actions and
    `game_rollout` runs `policy.py`, so a game without a shell does not cost one
    model call per frame.
  - Text in the learner's context is also in the capsule as files rendered from
    the same source. Against the Codex profiles, the study then only keeps the
    task in context across compaction; one line of limitation.
  - Study texts should follow the October capsule (`RUN.md`, `TOOLS.md`), with
    changes only where the study needs them (signed off 27 November).
  - B's shell documents October's `lab`/`reports` API for what B has and points
    to the native result formats. `lab.py` keeps `main`'s full-JSON output: B
    already gets complete results natively, and the file is shared by all
    scaffolds. `reports.compare_evaluations` is left out: it reads `starts` and
    `bounded_return`, which study results do not carry.
  - B keeps `write_stdin`: without it a shell command that outlasts its wait
    time keeps running with unreachable output, which no standard agent shell
    does. The B smoke run never called it.
  Methods log: what arm A receives before its first action (PR #56).
  The IDs match the annotated view in the tool-interfaces artifact.
  - Request: model and reasoning effort from the run, no parallel tool calls,
    server compaction at 90 % of the context window, a fresh cache key per run
    (D9, the same in every arm). Then four items in this order:
  - Tool schemas of the seven native tools (D7: A is the raw model loop; no
    shell, files or simulator; trajectories in pages of at most 128 rows with
    optional fields).
  - System instructions: goal, October's "How you approach this is up to you",
    an autonomy line; no method guidance, no project name (D1).
  - Task: policy contract with the observation keys and HUD rule (D4), October's
    isolation sentence, the run conditions (start protocol, chosen test length
    and panels, D8, but no budget: A reads it from `get_status`), the submission and fallback rule stated once
    (D6), the independent evaluation, `GAME.md` and `SCHEMA.md`. It stays in
    context across compaction and is also in the capsule as files (D2).
    Deliberate deviations from October: one `policy.py`, submission by tool,
    fallback to the last tested candidate, no simulator (D3).
  - Tool appendix: the seven tools, the `test_policy` result keys and
    `read_history` row keys shared with B (D5), and the line that no shell,
    files or simulator exist.
  - Not in context: the capsule files (unreachable for A), `policy.py` (absent
    until written), `AGENTS.md`/`RUN.md`/`TOOLS.md` and any environment text.
  - Seaquest's `GAME.md` keeps only the game: no provenance note, source link,
    pointer to `CONDITIONS.md` or call to learn the controls by interaction.
    The source is in `configs/games/README.md`. Kept on purpose: "orientation
    is always null" in `SCHEMA.md`, and the nested top-level headings.
  - `test_policy` keeps October's name `seeds` for Train start IDs, now typed
    ("all" or a list of the IDs). `get_status` keeps the shared key
    `development_folds`, which its description names. The other manuals are
    trimmed the same way as Seaquest's.
- **Further models.** The study profiles take `gpt-6.2-sol`, `gpt-5.6-sol`,
  `gpt-6-luna` and `gpt-6.1-terra` with the same 244,800-token compaction
  threshold as `gpt-6.1-sol` ([models](docs/framework/07-radix-learner.md#models));
  each answered one probe request, none has run a learner.
- **Gemini cohort (30 November), qualifying.** Route `gemini-interactions-v1`
  (`learner.provider.api: "gemini-interactions"`, paid key: the free tier lets
  Google train on the data). Interactions API, translated to Responses
  items in `radix/gemini.py`; no thought summaries, as on the OpenAI routes.
  Runs default to the Flex tier (`learner.provider.service_tier`, `"standard"`
  to opt out): half price, calls may take minutes, a 503 is retried for about an
  hour. The wall-clock budget is only a guard, so Gemini configs set it high
  (`budget.seconds: 86400`) and runs are watched by hand.
  Hydrogen (`xhigh`) on Seaquest B ran 307 turns without submitting (prepaid
  credit ran out, HTTP 402, after one resume) for about $13; its last candidate
  scored 62,798 held-out (diagnostic only). Against gpt-6.1-sol on the same arm:
  4x the turns, 2.5-5x the reasoning per turn, 89% vs 99% of input cached.
  Open: cost per run; whether `high` rather than `xhigh` matches sol `xhigh`;
  `thinking_summaries: "none"` not yet sent to the API; the Interactions wire
  format is versioned and not pinned.
- **Claude route (1 December), qualifying.** Route `claude-messages-v1`
  (`learner.provider.api: "claude-messages"`, `ANTHROPIC_API_KEY`), Messages API
  translated in `radix/claude.py`, like the Gemini route. Compaction defaults to
  `server` (Claude's threshold compaction, then the opening and its summary as a
  checkpoint; `opencode` when it writes none). A live probe (Haiku 5.5 `high`, about
  $0.003) showed cached tool turns, one threshold compaction at the 50,000 minimum with
  the task continued afterwards, and the fallback summary request under the enforced
  thinking check. First run `20261201-141016-3ae9b4be` (source `904ac3d6`, Seaquest B at the arm's full
  budget, `configs/runs/seaquest-b-claude.json`, Haiku 5.5 `high`): submitted after 64
  requests and 16 tests, about 10 minutes, 883K of 1M frames; its one policy's held-out
  mean 1,406 over 20 fresh starts (sd 634; gpt-6.1-sol on this arm: 118K-182K), about $0.40, 97% of input
  cached. Context peaked at 153K tokens, so not exercised live: compaction inside a run,
  the missing-summary fallback, refusals and 529 retries.
  Design position (1 December): compaction counts as part of what a provider offers, so a
  route prefers its provider's native compaction and `opencode` is the fallback.
- **New games not yet run** on `jaxtari-v1`: Asteroids, Bank Heist, Breakout,
  Enduro, Phoenix, Skiing and Venture (Gravitar ran in the six-condition study;
  Asterix ran L0 on 5 December). An offline smoke
  (all actions, 3,000 random decisions, projected boxes against the render)
  passed; the first learner run of each qualifies it. Native variation is absent
  in Breakout, Enduro and Skiing and cosmetic in Phoenix, so their starts differ
  only by startup NOOPs. Bank Heist and Gravitar carry a native key, but fixed
  play did not diverge within 1,200 frames.
- **Controlled learner backend** ([issue #10](https://github.com/miki5799/atari-policy-foundry/issues/10),
  [radix harness](docs/framework/07-radix-learner.md)). The default
  `codex-0.160` profile behaves like Codex 0.160 for `gpt-6.1-sol` (code mode
  through the pinned `codex-code-mode-host`, `apply_patch` through the pinned
  Codex, Codex's request format, retries and limits); `codex-0.160-direct`
  offers the direct tools. The
  [radix S1/S2 block-one study](research/jaxatari/studies/custom-s1-s2-20261118/README.md)
  runs the eight block-one cells with it; each frozen policy is evaluated on a
  GitHub Linux runner right after its learner. Not yet exercised live: HTTPS
  fallback, 401 recovery and reconnecting after a dropped connection.
  Open for that study: `s1-b1-mspacman-tests` has no eligible attempt (a01
  and the manual retry a02 both stopped on account failures), and the queue
  will not retry it. The queue resumed on 19 November with package r3
  (`c2b31776`). See the study README.

## Open

- **Venture evaluations are held** (`HELD_GAMES`, SETUP.md). Its slowest policies plan with
  pure-Python pixel search (100–350 ms per decision) and survive indefinitely in the hallway,
  so episodes hit the 2-hour episode timeout before the 800k-frame cap. Undecided: score at
  the 108k checkpoint, a timeout consistent with the cap, and whether learners are told the
  compute budget. A Venture evaluation config then needs `"game": "venture"`.
  `apf6t-venture-l0-s2` was stopped after 65 min locally (15/20 episodes, 5 still running at
  52k decisions) and is marked `cancelled` with a warning: its slowness is a genuine result,
  not a failure, so it is not re-run. Same pattern on Seaquest: `apf6-seaquest-l1-20261207-a01-eval`
  (6-step beam-48 pure-Python planner, ~2 decisions/s per episode) was stopped after ~40 min locally
  with all 20 episodes alive at 5,000 decisions (returns 23,340–52,450, mean 34,254; ~25 h projected
  to the 800k-frame cap) and marked `cancelled` / `blocked` in the evaluation queue.
- **Known limits carried into the first study.** Results report a mean with
  per-episode returns but no dispersion and no replicate concept; a single
  run's mean is not a condition's score. Feedback is a real axis only for
  `policy-tests`; the five offers are three access levels (tests; sessions;
  sessions with checkpoints) plus shipped materials. An
  evaluation needs an environment matching `uv.lock`. The CLI stderr of
  the pilot shows an auxiliary-model metadata warning and one sandbox denial
  whose causes are not established.
- **Learner design.** Test length, evaluation, the offer ladder, the journal
  levels and the capsule text are settled and in the framework guide. Of the
  [learner-docs plan](research/jaxatari/coordination/learner-docs-plan-20261115/README.md),
  A2, A3 and D3 are not recorded as decided; each recommends no change.
- **Documents against code.** A mismatch record of 15 November (in Git history
  before 17 November) listed statements in living documents that did not match
  the code at `23f02191`. Not re-checked since; guide chapters 01, 03 and 06
  changed after it.
- **Residue.** Two always-true telemetry checks outside the broker
  (`capabilities/evaluations.py`, `controllers/search_evaluator.py`), and the
  names `profile` (in `tools/run.py`) and `foundation` (for the Codex learner
  context; no rename decided).
- **Historical runs.** Migration is closed: 127 runs have the current format and
  replay exactly where checked
  ([record and limits](research/jaxatari/coordination/framework-redesign-20261112/REPRODUCTION.md)).
  All other historical runs are kept as they are.
- **Compute.** Learning is local only. Evaluation episodes can run locally or on
  a GitHub-hosted macOS or Linux runner ([SETUP.md](docs/SETUP.md#remote-evaluation-github-actions)),
  with immutable evaluation panels separated from repeatable execution attempts
  (`#21`), automatic reattachment to interrupted remote jobs (`#12`), evaluation-only
  game modifications (`mods`, `#11`), and a dynamic `flock`-protected queue
  (`.runs/_control/evaluation-queue.json`, `tools/evaluate.py enqueue|pull|queue`,
  `#22`) shared across remote runners, idle local time windows (`--local-window`)
  and a provider-neutral bundle adapter for Google Colab (`colab`). All 15
  remaining Frostbite / Ms. Pac-Man mod-transfer evaluations completed through
  this queue on `ubuntu-24.04` with 0 failures, completing all 54/54 groups of the 27 October
  panels and all 18/18 groups of the 16 November follow-up panels
  ([record](research/jaxatari/evaluations/mod-transfer-remote-20261117/README.md)).
  Since 3 December one process plays an evaluation's episodes from one compiled game
  (`f8e9a0fb`), and since 4 December (`fc5e16be`) `SubprocessFinalEvaluator` defaults
  to batched evaluation (`DEFAULT_BATCH = 20`, #78) after paired `ubuntu-24.04`
  validation across 4 Seaquest policies (0.9×–1.5× CPU speedup, 960–986 MiB RSS). Evaluations
  pinned to older commits still use those commits' evaluators.
- **Backlog notes (15 November).**
  - External evaluation compute: GitHub Actions evaluation and interrupted-job
    recovery are on `main` (see SETUP.md); Colab (`--remote colab`) works
    (policies unsandboxed there); sharding of
    single panels larger than one 6 h runner job remains open.
  - Sticky actions: learners have used 0.25 or none and the framework does not
    learn with sticky actions for now. Ms. Pac-Man learner runs showed unintuitive
    results under sticky actions; not yet investigated.
  - Case studies from earlier runs are used on the assumption that a rerun in this
    framework would give similar results; a rerun is to do.
  - Study design beyond the roadmap: the roadmap sets aside autonomous learning
    against external search (twelve differing contract fields) and transfer
    until S1 has policies, and reports return only because behavioural
    measures are not built. Reference policies are not planned anywhere.
  - Tracked as GitHub issues only: telemetry size per run
    ([#9](https://github.com/miki5799/atari-policy-foundry/issues/9)) and a
    replay-video exporter for new runs
    ([#7](https://github.com/miki5799/atari-policy-foundry/issues/7)).
- **Planned runs: native stochasticity during learning vs. mod generalization.**
  Hypothesis: native stochasticity during policy development improves
  generalization to previously unseen game modifications (motivated by sharp
  mod-transfer drops in deterministic Kangaroo vs. smaller drops in stochastic
  Frostbite, Seaquest and Ms. Pac-Man). Planned controlled comparison: train
  games with native stochasticity and mods once on a standard broad panel vs.
  once on a fixed seed (exact configurations open). First exploratory step:
  evaluate the existing `seedbreadth-access-v1` (`seedaccess-*`) policies across
  game modifications (Frostbite and Ms. Pac-Man already have 27 Oct / 17 Nov
  mod-transfer panels; Seaquest is still open except `fixed0-rollout`).
- **Out of scope for now.** A direct LLM transport, further agent backends, new
  search strategies and Pi. Sticky actions during the start prelude are lower
  priority than the rest of the consolidation.

## Research direction

The framework exists to compare conditions under which an agent discovers a
policy: freely interacting versus testing whole policies, how much feedback it
receives, journaling and context, learning from fixed versus freshly drawn starts,
autonomous learning versus externally controlled search, and transfer of frozen
policies to modified games. All existing runs are exploratory and establish no
controlled comparison. Which studies come next, and at what run counts, is not
decided; local compute bounds the number of runs. Studies live outside the
framework and reference its run contracts.

## Where to look

- [Game challenges](research/jaxatari/analyses/game-challenges-20261208/README.md):
  the main learning bottleneck of each game, hypotheses about which capability it
  needs, and a proposed contrast set for the GPT-6.1-sol comparisons (not decided).

- [Lessons from the exploratory runs](research/EXPLORATORY_LESSONS.md).
- [Results](results/README.md) (exploratory, dated), [JAXAtari studies](research/jaxatari/studies/)
  and [analyses](research/jaxatari/analyses/). Consult only for their question and
  recorded scope.
- [Branch map](BRANCHES.md).
- The earlier chronological overview is in Git at
  `7592634e6c79566ac249a192a1e16cd647f3c932:PROJECT_STATE.md`. Its routes and
  launch snapshots are historical.
