# Six-condition study (from 28 November 2026)

Design and coordination: issue
[#64](https://github.com/miki5799/atari-policy-foundry/issues/64); analysis and
follow-ups: [#60](https://github.com/miki5799/atari-policy-foundry/issues/60).
Implementation: PR #45 (A/B), #56 (study texts), #65 (L0, L1, C, D). The arms are
radix study profiles ([chapter 07](../../../../docs/framework/07-radix-learner.md#learner-profiles-and-tools)).

| Arm | Profile | Trajectory feedback | Policy tools | Interactive game | Shell |
|---|---|---|---|---|---|
| L0 model prior | `apf-l0-prior` | no | no | no | no |
| L1 iterative synthesis | `apf-l1-iterative` | yes (host-run) | no | no | no |
| A native optimizer | `apf-a-native` | yes | yes | no | no |
| B shell optimizer | `apf-b-shell` | yes | yes | no | yes |
| C native explorer | `apf-c-native-game` | yes | yes | yes | no |
| D shell explorer | `apf-d-shell-game` | yes | yes | yes | yes |

Controlled: model and effort, game and sensors, 1M learning frames and 7,200 s,
fixed starts (8 Train, 4 Validation panels of 4; L1 without Validation), the same
compaction threshold (244,800 tokens), independent evaluation on 20 fresh starts
with an 800,000-frame cap.

## Frozen treatment rules (28 November, before any comparative result)

- **L0:** one request, no tools; the last fenced code block is submitted unchanged.
  No retry, repair or best-of-N; a reply without code is `no_evaluable_policy`.
- **L1:** every reply's policy is tested on all 8 Train starts at a fixed length,
  with no Validation. The host answers with the tested source, A's `test_policy`
  result and the rows of the lowest-return episode, backwards from its end up to
  64 KB (the last ~20–70 decisions). `SUBMIT` submits; three malformed replies in a
  row or a budget that no longer pays a full test end learning (learner exits; the
  last tested policy is frozen).
- **C/D:** A's seven tools plus native `game_open`, `reset` (Train starts only),
  `observe`, `step` (≤256 actions), `rollout`, `clone`, `restore`, `release`,
  `close`. D also has B's shell and `environment.py` on the same broker. Every frame
  is charged. Checkpoints are in both C and D, so C−A and D−B measure interactive
  access with checkpoints as one bundle.
- **Same text:** the task specification `M` (task, policy contract, conditions,
  manual, schema) is byte-identical in A–D; L0 states there are no tests, L1 its
  fixed test length and no Validation.

Predeclared contrasts, per game, learner-level outcomes: L1−L0, A−L1, B−A, D−C,
C−A, D−B and the interaction (D−C)−(B−A). L0 and L1 are reference baselines, not
factorial cells. Nonsignificance is reported as nonsignificance; inference cost is
reported per arm without an equal-compute claim.

## Design positions to argue in the write-up (26–27 November)

- B's treatment is computation over data: A reads trajectories in pages (at most
  128 rows, optional fields), B can load whole trajectories into Python. A's page
  size bounds how much of an episode it can see; its choice needs a reason.
- No extra arm between A and B (A plus a structured query tool): code over data
  beating data in context is established (Program-of-Thoughts, PAL, CodeAct). To
  separate data reduction from arbitrary computation, classify what B's shell
  programs do instead.
- The Atari-specific question is A's: object-level observations make a tool-free
  loop over raw symbolic traces feasible at all.
- `game_rollout` runs `policy.py` from the current state, so a game without a shell
  does not cost one model call per frame.
- Text in the learner's context is also in the capsule as files rendered from the
  same source; against the Codex profiles, the study then only keeps the task in
  context across compaction.
- Study texts follow the October capsule (`RUN.md`, `TOOLS.md`), changed only where
  the study needs it (signed off 27 November). B's shell documents October's
  `lab`/`reports` API; `reports.compare_evaluations` is left out because study
  results carry no `starts`/`bounded_return`. B keeps `write_stdin`.
- What A receives before its first action (PR #56, IDs D1–D9 as in the
  tool-interfaces artifact): the request (model and effort from the run, no
  parallel tool calls, server compaction at 90 % of the window, a fresh cache key
  per run, D9); the seven tool schemas (D7); system instructions with October's
  "How you approach this is up to you", no method guidance and no project name
  (D1); the task with the policy contract, observation keys and HUD rule (D4), the
  run conditions without the budget (D8: A reads it from `get_status`), submission
  and fallback stated once (D6), the independent evaluation, `GAME.md` and
  `SCHEMA.md` (D2, D3); a tool appendix with the result and history row keys shared
  with B (D5). Not in context: capsule files, `AGENTS.md`/`RUN.md`/`TOOLS.md`.
- `test_policy` keeps October's name `seeds` for Train start IDs; `get_status`
  keeps `development_folds`. Manuals are trimmed to the game, sources in
  [configs/games/README.md](../../../../configs/games/README.md).

## Cohorts so far

All n=1 per arm and game unless a replicate (`-r2`) is named. Run IDs, recipes and
evaluations are in the run store and `.runs/_studies/<study>/`.

| Cohort | Model | Runs | Notes |
|---|---|---|---|
| `apf-ab-*` (27 November) | gpt-6.1-sol xhigh; probes gpt-6.2-sol, gpt-6-luna, gpt-6.1-terra | 23 A/B learners: Seaquest, Frostbite, King Kong, Ms. Pac-Man (A, B), Montezuma's Revenge (B) | Prompt, tool and recipe hashes identical per arm, game and model across commits `9448c672` and `8184f90f` |
| `apf6-*` (28–30 November) | gpt-6.1-sol xhigh | Montezuma's Revenge L0, L1, C evaluated | First block of the plan; its other cells have no evaluation |
| `apf6t-*` (2–4 December, running) | `gwdg/deepseek-v4.1-flash-1017` xhigh through TUDA GPT | 93 planned cells over 13 games (plus Montezuma's Revenge C, L0, L1 from 28 November), n=1 per arm and game, r2 for Seaquest, Frostbite and King Kong | Learning commits differ between games and, for Seaquest, Gravitar, Enduro, Phoenix, Skiing and Venture, between arms of one game |

## Known limits and open checks

- L1's report covers only the end of the worst episode; A can page through any part
  of any episode.
- Scores span four orders of magnitude between games (Asterix B–D and L1 reach the
  800,000-frame cap at about 4.0–4.5 million, Skiing is negative), so a pooled
  analysis needs a per-game normalization or ranks and a test across games.
- Learning commits within one game differ in provider transport and telemetry, not
  in study texts, tools or games (`git diff` of `study_prompts.py`,
  `capsule_conditions.py`, `apf_tools.py`, `backends/radix/` and `configs/`).
  Gravitar B and C learned on `cdf0c6a4` through the gateway's Responses endpoint,
  its A, D, L0 and L1 through Chat Completions, which sent the same prompt tokens on
  six recorded requests. Compare recorded prompt, tool and recipe hashes across arms
  before pooling.
- Gravitar, Asteroids and Phoenix changed under the simulator name `jaxtari-v1` on
  4 December (`0f242740`). Their cells learned on the old games and have two
  evaluations: `-eval` on the learning simulator, `-pin16e8-eval` on the new one
  (also batched). Which of them is the primary result is an open decision
  ([project state](../../../../PROJECT_STATE.md)); the old Asteroids score wrap
  distorts any policy that passes 100,000 points.
- Games whose starts vary only by NOOP count give about 14 distinct episodes per
  20-start panel and may replay Train starts (see
  [directions](../../../DIRECTIONS.md#constraints-every-study-design-must-respect)).
- The queue's plan and cell configs are not yet in Git.
