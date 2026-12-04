# Project state

Working memory: what is in progress and open. Remove an item once it is resolved.
Rules are in [AGENTS.md](AGENTS.md), settled behaviour in [docs/](docs/), research
directions in [research/DIRECTIONS.md](research/DIRECTIONS.md). All runs so far are
exploratory.

## Where the project stands

One experiment contract per run drives the learner capsule, the broker's
permissions and the run record. Learners are Codex, OpenCode or radix, our own
model and tool loop; radix serves the Codex-like profiles and the six study
profiles L0, L1 and A–D. A run ends with the freeze; `tools/run.py` then starts an
independent evaluation (20 fresh starts, 800,000-frame cap, by default on a GitHub
`ubuntu-24.04` runner) and compression and upload in the background. Defaults:
7,200 s and 1M learning frames. Seventeen games are configured; new learners use
`jaxtari-v1`.

Entry points: [README](README.md), [setup](docs/SETUP.md),
[framework guide](docs/framework/README.md) (German), [run storage](docs/RUN_STORAGE.md),
[contributing](CONTRIBUTING.md).

## Decisions needed (review of 4 December)

Classified as in AGENTS.md. Details and evidence are in the pull request of the
review.

- **Donkey Kong rollout evaluations are one episode (scientific validity, fix
  before using them).** The rollout study's Donkey Kong configs use
  `startup: none` on a game whose starts vary only by NOOP count, so every Train
  start and every evaluation start is the same episode: each of the six
  evaluations has one distinct return across its 20 episodes. The scores
  (91,000–951,900) measure the training episode, not held-out play. Decide whether
  these runs count as anything but diagnostics; future configs for such games need
  `startup: noops` (or sticky actions) and distinct evaluation starts.
- **Repeated and Train-overlapping starts in NOOP-only games (scientific validity,
  state as a limitation or fix before the analysis).** In Breakout, Enduro,
  Kangaroo, Phoenix, Skiing and Venture the six-condition evaluations hold 12–18
  distinct NOOP counts per 20 episodes, and some can equal Train starts (issue #76
  lists the games). Either report it, or draw distinct NOOP counts outside the
  Train ones for these games and re-evaluate the frozen policies (cheap, but an
  evaluation run that needs a mandate).
- **`jaxtari-v1` changed Gravitar, Asteroids and Phoenix under the same name
  (scientific validity).** `0f242740` (4 December) moved the pin to fixes that
  change game rules (Gravitar fuel ends the game, Asteroids' 100k score wrap,
  Phoenix lives). [SETUP](docs/SETUP.md#changing-dependencies) asks for a new name
  in that case. The study's cells learned on the old games and were evaluated on
  both (`-eval`, `-pin16e8-eval`). The old score wrap distorts any Asteroids
  policy that passes 100,000 points, also in the learner's own feedback: Asteroids
  C scores 37.5 on the old game and 1,469,677.5 on the new one, while A and B score
  lower on the new one. Decide: rename (for example `jaxtari-v2` for these
  games) or keep the name and treat the old-game cells as their own cohort. The
  queue's evaluation commit (`41e1d693`) plays these games on the new pin, so any
  further cell of them mixes games unless its evaluation names its learning commit.
- **The study's plan and cell configs are not in Git (provenance).** The
  six-condition and rollout queues read their plans from an untracked directory.
  Run recipes record each run's resolved contract, but not the cell list, the
  replicate target or the evaluation commit. Commit them to
  `research/jaxatari/studies/` once the queue stops (moving them now would break
  the running queue).

## In progress

- **Six-condition study** ([record](research/jaxatari/studies/six-condition-20261128/README.md),
  [#64](https://github.com/miki5799/atari-policy-foundry/issues/64)). A gpt-6.1-sol
  A/B block (27 November, 23 learners) and Montezuma's Revenge L0, L1, C; since
  2 December a TUDA GPT cohort (`gwdg/deepseek-v4.1-flash-1017`, 93 cells over 13
  games, n=1 per cell, r2 in three games) is running from the study queue. The
  analysis plan (normalization across games, the learner as unit) is not yet
  written.
- **Rollout study** (3–4 December, Seaquest and Donkey Kong, n=2 per arm). Radix
  `codex-0.160-v2` (Codex-like, October capsule texts in `TOOLS.md`) with fixed
  100,000-frame tests, with learner-chosen test lengths, and `apf-b-shell`, plus a
  gpt-6.1-terra probe; `policy-tests` on the `jaxatari` simulator with
  `startup: none`. Its question is not written down. Donkey Kong: see above.
- **Provider routes, qualifying.** Radix reaches models through the SIWC route
  (OpenAI models on the plan allowance), Chat Completions for OpenAI-compatible
  gateways (TUDA GPT; the default since 3 December, prompt tokens equal to the
  Responses route on six recorded requests), Gemini Interactions (Flex tier,
  `budget.seconds: 86400`, watched by hand; open: cost per run, effort mapping,
  unpinned wire format; first run: Seaquest B, Hydrogen `xhigh`, 307 turns without
  a submission until the prepaid credit ran out, about $13, last candidate 62,798
  held-out, diagnostic only) and Claude Messages (first run
  `20261201-141016-3ae9b4be`: Seaquest B, Haiku 5.5 `high`, submitted after 64
  requests, held-out mean 1,406, about $0.40; compaction, the missing-summary
  fallback, refusals and 529 retries not exercised live). Whether a gateway honours `learner.reasoning` is not checked per route.
- **New games** on `jaxtari-v1` (Asteroids, Bank Heist, Breakout, Enduro,
  Gravitar, Phoenix, Skiing, Venture, Asterix) passed an offline smoke and have
  learners in the TUDA cohort. Asterix B–D and L1 reach the 800,000-frame cap at
  about 4 million points, roughly 500 times the human reference: check the game
  for a missing difficulty progression before reading Asterix scores.
- **Learner on GitHub Actions** (draft PR #73) and the README story (PR #66).

## Open

- **Not exercised live.** Radix: HTTPS fallback on the SIWC route, 401 recovery,
  reconnecting after a dropped connection, compaction under the study profiles.
  Framework (14 November list): OpenCode, fresh starts, protected Validation with
  scalar feedback, external search, the audit labels on a real run.
- **Evaluation.** One-process evaluation (3 December) and batched evaluation
  (`batch=20`, the default since `fc5e16be`) reproduce exactly on `ubuntu-24.04`:
  four Seaquest rollout policies gave 80 of 80 identical episodes with batch 20 and
  1 (no capped episode among them). Not run on `macos-15` or Colab. Sharding of
  panels longer than one 6 h runner job is open.
- **Known limits of results.** A result reports a mean with per-episode returns,
  no dispersion and no replicate concept; one run's mean is not a condition's score.
  Feedback is a real axis only for `policy-tests`. An evaluation needs an
  environment matching its commit's `uv.lock`.
- **Learner design.** A2, A3 and D3 of the
  [learner-docs plan](research/jaxatari/coordination/learner-docs-plan-20261115/README.md)
  are not recorded as decided; each recommends no change. Deciding them lets the
  plan be deleted.
- **Documents against code.** The German framework guide was last reconciled with
  the code on 15 November; chapters 01, 03, 04 and 06 changed since. Translation
  is issue #13.
- **Residue.** The names `profile` (in `tools/run.py`) and `foundation` (the Codex
  learner context).
- **Paused studies.** The S1/S2 interactive-access study, its radix block one and
  the S1 free-tools games study each list what is open in their README under
  [studies](research/jaxatari/studies/); none has a further block planned.
- **Reruns of case studies.** Earlier exploratory runs are cited on the assumption
  that a rerun in this framework would give similar results; no rerun has been made.
- **GitHub only:** telemetry size per run (#9), replay videos for new runs (#7),
  minor consolidation points (#76), before publication (#50).

## Where to look

- [Research directions](research/DIRECTIONS.md) and
  [lessons from the exploratory runs](research/EXPLORATORY_LESSONS.md).
- [Results](results/README.md) (exploratory, October), [studies](research/jaxatari/studies/),
  [evaluations](research/jaxatari/evaluations/) and [analyses](research/jaxatari/analyses/).
  Consult each only for its question and recorded scope.
- The redesign is on `main` since merge `1a3f035f` (PR #8). The earlier
  chronological overview is at `7592634e:PROJECT_STATE.md`.
