# Study roadmap proposal — 15 November 2026

A proposal for the open "Research direction" in
[PROJECT_STATE](../../../../PROJECT_STATE.md): which studies come next and at what
run counts. Nothing here is decided, reserved or started, and this document
authorises no run. Run counts are cost estimates, not a schedule. It is
coordinator knowledge and never input for an independent learner.

**Recommendation in one paragraph.** Run one study first: interactive access
against whole-policy testing (S1), two games, four learning runs per arm and game,
16 runs, at most about 45 hours of serial local machine time (learning caps plus
evaluation at the slow bound, backend preparation not included). Its most reliable
product is not the contrast but the spread between independent runs of one
condition, which no run in this framework has measured and which every later run
count depends on. Build neither the batched evaluator nor external compute first:
evaluation is at most 29% of a run's wall-clock, and neither adds learning runs.
One piece of engineering is needed, a study-side comparison script (Brief 1). No
change under `src/` is needed.

## Basis and limits

- Source: main `23f02191`. Read: the [research model](../../../../docs/framework/01-forschungsmodell.md)
  and guide chapters 02 and 04, [exploratory lessons](../../../../docs/EXPLORATORY_LESSONS.md),
  [optional investigations](../../../../docs/OPTIONAL_INVESTIGATIONS.md), the
  [batched evaluator](../../analyses/batched-evaluator-20261027/REPORT.md) and
  [external compute](../../analyses/external-compute-20261028/REPORT.md) analyses,
  the [crosswalk](../framework-redesign-20261112/README.md), the
  [14 November qualification record](../redesign-live-qualification-20261114/README.md),
  and two documents on other branches: the learner-design plan
  (`work/plan-learner-docs-20261115:research/jaxatari/coordination/learner-docs-plan-20261115/README.md`,
  commit `5c0317a3`) and the mod-transfer result note
  (`work/mod-transfer-note-20261115:research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/RESULT.md`,
  commit `c71b0562`). Neither is on main.
- Evidence produced here: the proposed arm configurations compile, and their
  resolved contracts are compared field by field. [check.py](check.py) repeats
  this and every number below; it imports no simulator and reserves nothing.
  Read-only inspection of the two pilot run directories and of free disk space.
- No default-budget run exists in this framework. The only live run is the
  Seaquest pilot at 600 seconds and 50,000 frames. Every cost below is a cap or
  an extrapolation and is labelled as such.
- All earlier results are exploratory, mostly one learning run per condition.
  They motivate questions and give no effect size.

## What every candidate shares

**Unit.** One learning run: an independent learner in a fresh capsule, ending
with a frozen policy, followed by one separate evaluation. The 20 evaluation
episodes of a run measure that one policy; they are nested in the run and never
count as n. A condition's result is the set of its runs' values.

**Held equal.** Codex backend, `gpt-6.1-sol`, `xhigh`, 7,200 seconds, 1M native
frames, sticky 0, 1–30 startup NOOPs, objective `episode_return`, test length
chosen by the learner. These are the compiler defaults. Arms differ in the one
named field; settings that depart from a default to achieve that are named per
study.

**Evaluation.** `{"metric": "episode_return", "starts": {"fresh": 20}}` through
`tools/evaluate.py`, identical for every run: 20 freshly reserved starts, episode
cap 108,000 policy frames (the default), dynamics inherited from the learning
run. A run's value is `primary_mean`, which exists only for a complete panel.
Three consequences belong in every report:

- The cap counts as a full episode value and can compress differences between
  strong policies. In the 27 October diagnostic, 16 of 20 episodes of one
  Frostbite policy reached an 800,000-frame horizon. Report cap counts per run.
- Each evaluation reserves its own seeds, so panels are unpaired across runs.
  The per-episode returns give each run's evaluation standard error, which
  separates evaluation noise from between-run spread. A shared panel would
  reduce that noise but changes the evaluation path; it is a user decision (U8).
- Return can diverge from intended behaviour (the Kangaroo lesson). Behavioural
  measures are not built; the studies report return and say so.

**Fixed before the first reservation.** n per arm and game, the games, the
primary contrast and test, the failure rule, and the order: complete blocks (one
run of each arm in each game), order randomised within a block. Blocks keep
provider-side model changes and machine state from aligning with an arm. No run
is repeated because of its score. An extension is a new, separately declared
study whose report shows both parts.

**Failure rule (proposed, U6).** A run that ends without a valid frozen policy,
or whose evaluation has no `primary_mean`, stays in the analysis and ranks below
every scored run of its game; the available-case mean appears only in a
sensitivity table. A run lost to a cause outside the contract (machine crash,
provider outage, usage limit) is excluded and repeated in its block, and that
classification is written down before any evaluation of the block is run. A
quota or limit that the contract itself imposes is a property of the condition,
not an outside cause. Failed reservations are preserved and never reused.

**One source.** All learning runs and evaluations of a study use one fixed
`--package` tag, and no installation upgrade falls between them: evaluation
requires the parent run's exact interpreter and packages. Changes to
learner-facing text (decisions D1 and D2 of the learner-design plan change every
autonomous capsule) land before that tag is cut or after the study, never
during.

## Recorded costs

| Quantity | Value | Source and status |
|---|---|---|
| Learning per run | at most 7,200 s and 1M native frames | Contract caps. Which one binds, and how often learners submit early, is not established for this framework. The pilot learner submitted after 354.5 of 600 s with 49,753 of 50,000 frames charged. |
| Evaluation per run | at most 2,160,000 frames (20 × 108,000) | Contract cap; natural game-over ends an episode earlier. |
| Evaluation wall-clock per run | about 7 to 50 minutes when every episode reaches the cap | Slow bound: 725 frames/s, the aggregate of the 27–28 October diagnostic (63,983,831 frames in 24 h 32 min, 982 completed episodes, startup included, other machine load not recorded). Fast bound: warmed 0.28–0.41 ms per decision (6 October blocks) plus 13–28 s per episode, the full duration of the two pilot evaluation episodes. Neither measures a capped 20-episode evaluation in this framework. |
| Disk | 3.8 GiB free required before each default run | Preflight sizing (1.5 GiB database, 2 GiB telemetry). The pilot directory is 38 MiB for 49,753 frames. |
| Free disk | 16 GiB on 15 November 2026 | `df` on the research machine. Between 4 runs (if each keeps 3.5 GiB) and 17 runs (linear extrapolation of the pilot, 0.75 GiB per run) start before the preflight fails. Compression and upload are not live-qualified. |
| Concurrency | one run at a time | `max_parallel_runs` defaults to one; learning and evaluation share the lease. The machine has 8 cores and 8 GiB. |
| Model usage | not established | The pilot's telemetry has token fields but no non-zero value. The planned second pilot learner was not started because of the user's usage limit, so model quota may bind before compute does. |

Evaluation is between 5% and 29% of a run's serial wall-clock. It needs no model
quota and can run unattended after the learning runs.

## What n can and cannot show

The exact two-sided rank test has hard floors that no result can beat:

| Runs per arm, one game | Smallest possible p | Outcome needed for p < 0.05 |
|---:|---:|---|
| 3 | 0.100 | impossible |
| 4 | 0.029 | every run of one arm above every run of the other |
| 5 | 0.008 | at most 2 of 25 cross-arm pairs inverted |
| 6 | 0.002 | at most 5 of 36 |
| 8 | 0.0002 | at most 13 of 64 |

Stratified over two games with four runs per arm and game (16 runs), complete
separation in the same direction in both games gives p = 0.0004, and up to 5 of
the 32 within-game cross-arm pairs may be inverted before p passes 0.05. Two
games with two per arm (8 runs) cannot reach 0.05.

How large a difference this takes depends on the spread between runs, which is
unknown. The tree holds two sets of three runs under one condition (A3.2
contract, [context results](../../../../results/context/README.md)): Donkey Kong
with a coefficient of variation of 0.55 and King Kong with 0.11. They come from
another contract and horizon, and an SD from three runs is uncertain by a factor
of 0.5 to 6. Earlier Seaquest runs under differing contracts and horizons range
from 24,886.5 to 240,838, so the distribution may be heavy-tailed or bimodal (a
mechanic is found or it is not). As a conditional illustration only (two-sample
t-test, two-sided 0.05, power 0.8):

| Runs per arm | Detectable difference in SDs | As a share of the mean at CV 0.11 / 0.55 | Power for a 1-SD difference |
|---:|---:|---:|---:|
| 3 | 3.1 | 34% / 169% | 0.16 |
| 4 | 2.4 | 26% / 131% | 0.22 |
| 5 | 2.0 | 22% / 111% | 0.29 |
| 8 | 1.5 | 17% / 83% | 0.46 |
| 16 | 1.0 | 11% / 56% | 0.78 |

**Can show at 4 to 5 runs per arm:** a difference so large that the arms barely
overlap; whether its direction repeats in a second game; the first measurement
of between-run spread under a fixed contract (with four runs in a cell, the SD
is known within a factor of about 0.6 to 3.7; pooled over four such cells,
0.7 to 1.65); how learners spend their budget in each arm.

**Cannot show:** a moderate effect; the absence of an effect (a non-significant
result at this n is expected for any difference short of near-separation);
a game-by-condition interaction; anything beyond this model, budget and pair of
games; why an arm does better. A study of this size that finds nothing has
measured the spread and bounded the effect, and that is how it is reported.

## Candidate studies

Hash prefixes are the resolved recipes for Seaquest at `23f02191`.

### S1. Interactive access or whole-policy tests

- **Question.** With model, budget, starts, feedback and test mode equal, does a
  learner that can also open interactive sessions freeze a policy with a
  different return on unseen starts than one that can only submit whole policies
  and read the histories of those tests?
- **Difference.** `tools`: `free` (`fdeae501b83c`) against `policy-tests`
  (`249bd1035609`). The resolved contracts differ in `tools` and the `id` that
  mirrors it; the broker admits the session operations in one arm and only
  `history` in the other, and the capsule ships `environment.py` in the `free`
  arm only. Both arms set `tests.mode: sync` and
  `feedback: trajectory`. With the `free` default (`async`) the arms would also
  differ in test mode.
- **Supports or falsifies.** No direction is assumed; earlier single-learner
  cells point both ways (Frostbite one-start Free 147,585.5 against Rollout
  66,278; Ms. Pac-Man eight-start Free 9,378 against Rollout 24,162.5; one
  learner per cell under an earlier contract, from the mod-transfer note).
  "Access changes the outcome at this budget" is supported when the stratified
  exact rank test gives p < 0.05 with the same direction in both games.
  "Interactive access is needed for a strong policy" is contradicted when
  `policy-tests` runs sit at the top of a game's ranking. A non-significant result falsifies nothing; it bounds the
  effect as described above. Opposite directions in the two games are reported
  as such and not tested.
- **Runs and cost.** 2 arms × 2 games × 4 = 16 runs: learning at most 32 h and
  16M frames; evaluation at most 34.56M frames, 2 to 13 h; 34 to 45 h serial.
  Smallest useful form: one game × 5 per arm = 10 runs, 21 to 28 h, with no
  second game to check the direction.
- **Seeds and panels.** Learning uses the recipe's 8 reusable Train starts and
  4 one-use Validation panels of 4 in both arms; no registry seeds. Evaluation
  reserves 20 fresh seeds per run: 320.
- **Evaluation.** The shared design. Descriptive, per arm: charged frames and
  seconds, number and chosen length of tests, frames spent in sessions, and
  whether the run ended by submission or deadline.
- **Not live-qualified.** `free` with synchronous tests, `policy-tests` with
  trajectory feedback, learner-chosen test length, protected Validation, the
  default budget, and any second game. Only Seaquest/`free`/`async` with fixed
  12,000-frame tests at pilot budget has run.
- **Games.** Seaquest (the one live-qualified game) and Ms. Pac-Man (episodes
  end naturally, earlier runs split into strong and weak policies). Not
  Kangaroo: its pinned reset ignores its key, and its score diverged from
  progress. The choice is the user's (U2).

### S2. Scalar results or own test histories

- **Question.** Under whole-policy testing, does reading the public histories of
  one's own tests, beyond their scalar results, change the frozen policy's
  return?
- **Difference.** `feedback`: `trajectory` (`249bd1035609`) against `scalar`
  (`63451d90adfa`). The `trajectory` arm is S1's `policy-tests` arm. Optional
  floor: `blind` (`e924ac8426ee`), which returns no values at all and shows what
  the manual and schema alone yield.
- **Supports or falsifies.** As in S1 for the contrast scalar against trajectory.
  If `blind` runs score like the others, feedback of any kind is not what limits
  policies at this budget; that would redirect the whole programme.
- **Runs and cost.** As a third arm in S1's blocks: 8 more runs (24 in total, 51
  to 68 h). As a later study of its own: 16 runs, because an arm run weeks
  earlier is not a concurrent control. Each further arm (`blind`) is another 8.
  With two planned contrasts the report corrects for two tests.
- **Seeds and panels.** As S1; 160 more evaluation seeds per added arm.
- **Not live-qualified.** Scalar feedback with protected Validation, and `blind`.

### S3. Fixed or fresh learning starts

- **Question.** Does drawing a new start for every Train episode, instead of
  reusing 8 fixed Train starts, change the return on unseen starts?
- **Difference.** `starts.mode`: `fixed` with `validation_panels: 0`
  (`c749228202e8`) against `fresh` (`2fbcc0d10905`), both `free` with default
  asynchronous tests. The resolved contracts differ only in `panels`. The fixed
  arm drops Validation because `fresh` has none; against the default fixed
  recipe the arms would also differ in Validation access.
- **Supports or falsifies.** "Fixed starts cost generalisation" is supported
  when fresh-start runs rank above fixed-start runs on the fresh panel, and
  contradicted by the reverse. For the fixed arm, a second diagnostic evaluation
  on its own Train starts (`starts: {"development": 8}`, reported with
  `held_out: false`) gives each run's development-to-fresh gap.
- **Runs and cost.** One game × 5 per arm = 10 runs, 21 to 28 h; two games × 4 =
  16 runs as in S1.
- **Seeds and panels.** Fresh-arm runs reserve registry seeds in blocks of
  4,096; unused seeds stay occupied. Evaluation: 20 per run. The game needs
  native start variation: on Kangaroo, whose pinned reset ignores its key
  according to the evaluator analysis, the arms would differ only through the
  NOOP count.
- **Not live-qualified.** Fresh starts.

### S4. Transfer of frozen policies to a changed game

- **Question.** Do the frozen policies of S1 keep their return when the game
  changes, and does that depend on the arm they were learned in?
- **Difference.** The evaluation's game revision, for the same frozen policy. No
  new learning; the unit is the policy, compared with itself.
- **Supports or falsifies.** Not specifiable yet. The stopped 27 October
  diagnostic shows why: its control condition, initially identical to the base
  game, differs from base in every policy that has both means (24,162.5 against
  47,001.5 for one policy), so a contrast needs a control that is known to be
  neutral before a changed condition can be read.
- **Runs and cost.** 16 policies × 2 changed conditions = 32 evaluations, at
  most 69.12M frames, 4 to 27 h, no model usage.
- **What is missing.** The framework evaluates against another simulator
  revision (`upstream_commit`) that is already installed. The named changes of
  the 27 October diagnostic live in an adapter on its own branch, not in the
  framework, and base and changed evaluations draw separate seeds. Bringing
  either in changes the evaluation path and is a user decision. No brief is
  written for it.

## Not proposed now

- **Journal** (`off` against `notes` differs in one field). The meaning of the
  levels is an open decision (A4 of the learner-design plan), and no exploratory
  result suggests an effect.
- **Instructions and materials.** `repair` and `hypothesis` need the checkpoint
  offers, none of which has run.
- **Autonomous learning against external search.** A search contract differs
  from an autonomous `policy-tests` contract in twelve fields, among them
  controller, objective, frame budget, test horizon and selection. That is a
  comparison of two systems, not of one named difference. The two search arms
  differ in one thing (`revision_input`) and would make a study of their own,
  at 2,001,000 frames per run and with search not live-qualified.
- **Synchronous against asynchronous tests** under `free` (one field,
  `fdeae501b83c` against `1b4a6a0885e3`). A cheap fourth arm for S1 that ties its
  `free` arm to the default condition; 8 more runs.

## Ranking

1. **S1.** It is the first comparison PROJECT_STATE names and the one earlier
   studies attempted with one learner per cell. Its two offers are the ones the
   crosswalk proposes recipes for (there with fixed test lengths and
   asynchronous `free` tests). Whatever the contrast shows, it yields the
   between-run spread for two conditions and two games.
2. **S2.** Cheapest when added to S1 as a third arm, because it shares an arm.
   Run alone later it costs as much as S1.
3. **S3.** A clean one-field contrast, but it needs fresh starts qualified,
   occupies seeds in blocks, and is better sized once S1's spread is known.
4. **S4.** Costs no model usage, but cannot be specified or run without work on
   the evaluation path. Revisit after S1 has produced policies.

Recommended: S1 alone at 16 runs. If the feedback question is wanted at all,
adding the `scalar` arm now (24 runs) saves 8 runs against running S2 later.

## Batched evaluator and external compute

Neither is worth building before S1 to S3.

- **What limits these studies** is the number of learning runs: up to two hours
  of contract wall-clock each, one at a time, plus model quota. Neither proposal
  touches that.
- **Batched evaluator.** It speeds only the evaluation of frozen policies, which
  is 5% to 29% of a run's serial wall-clock and can run unattended. No speedup
  is measured; the analysis gives a conditional model of 1.4 to 2 times if the
  whole runtime path were 2 to 4 times faster. Halving evaluation would save at
  most 15% of a study's machine time and add no run.
- **External compute.** The analysis recommends offloading evaluations first.
  Only a macOS runner avoids a Linux port of the policy sandbox, and it still
  needs qualification. Offloading evaluation relieves the laptop and adds no
  learning run. Remote learners would add runs, but they are a new resource
  condition, need credentials off the machine, and conflict with the rule that
  execution happens on the designated local machine. That rule is the user's
  to change.
- **When the answer flips.** With an 800,000-frame horizon one evaluation is up
  to 16M frames, about 6 hours per policy at the slow bound, and evaluation
  dominates. S4 with several changed conditions is evaluation only. In either
  case the first step is the small measurement the evaluator analysis already
  describes (one against twenty lanes on saved states), not a build.
- **What would add learning runs locally.** `max_parallel_runs: 2`. Two learners
  on 8 cores and 8 GiB change how many frames fit into the wall-clock budget, so
  concurrency is part of the condition. If used, each parallel pair holds one
  run of each arm (U4).

## Decisions for the user

| # | Decision | Recommendation |
|---|---|---|
| U1 | Which study, and whether S2's `scalar` arm joins it | S1 alone |
| U2 | Games and n per arm and game | Seaquest and Ms. Pac-Man, 4 each (16 runs) |
| U3 | Budget per run | The defaults. Halving it doubles n per hour but is a different condition |
| U4 | Serial or parallel pairs | Serial |
| U5 | How many two-hour `xhigh` learners the model quota allows per day or week | Unknown here; it sets the calendar time |
| U6 | Primary test and failure rule | Stratified exact rank test; failed runs rank lowest; outside causes excluded before evaluation |
| U7 | Evaluation cap | The default 108,000 frames, with cap counts reported |
| U8 | Shared evaluation panel across runs | Not now; it changes the evaluation path |
| U9 | Short technical pilots for arms that have never run (`free`/sync, `policy-tests`, the second game), or let the first study run qualify them | Pilots at the 14 November pilot's size, under their own mandate, so that no study run doubles as a qualification |
| U10 | Disk before the fifth run: free space, or qualify compression on the first completed runs | Qualify compression; it is needed anyway |
| U11 | D1 and D2 of the learner-design plan, before the study's package tag | Decide first; A1, A4 and the translation do not touch S1 to S3 contracts |
| U12 | Whether transfer (S4) is pursued, and with which change mechanism | Defer until S1 has policies |
| U13 | Commission Brief 1 | Yes, once U6 is accepted |

A decided study is written as a contract in its own directory under
`research/jaxatari/studies/`, dated before the first reservation, as
[experiment-design-v1](../../studies/experiment-design-v1/STUDY.md) was.

## Opus-ready briefs

S1 to S3 need no change to the framework: every arm compiles today, runs start
with `tools/run.py`, and evaluations with `tools/evaluate.py`. Starting the runs
in the declared order is a few commands per block and needs no queue. One thing
is missing: the framework reports a mean per run and has no notion of a
condition or of dispersion across runs.

### Brief 1: study comparison script

Needs U6 (and U13). Buildable and testable before any study run exists.

**Goal.** One script that reads a declared set of finished learning runs and
their evaluations, verifies that the arms differ only in the declared field, and
reports per-run and per-arm results with an exact stratified rank test.

**Files.** New only: `research/jaxatari/studies/compare_conditions.py` and
`research/jaxatari/studies/test_compare_conditions.py`. Standard library only.

**Input.** A manifest JSON: `difference` (list of contract field names, for S1
`["tools", "id"]`), `strata` (contract fields that may differ between strata,
for S1 `["game", "startup"]`), `contrast` (the two arm labels to test; other
arms are reported and checked but not tested), and `runs`, each with `arm`,
`block`, `learning` (run directory), `evaluation` (evaluation directory or
null) and optional `excluded` (a written reason).

**Reads, never writes, in run directories.** `recipe.json` (`contract`),
`reservation.json` (`recipe_sha256`, `source_package.manifest_sha256`),
`private/frozen/freeze.json` (`policy_sha256`, `learning_budget`,
`deadline_reached`); in an evaluation directory `reservation.json` (`parent`,
`policy_sha256`, `config_sha256`, `source_package.manifest_sha256`) and
`private/result.json` (`scoring.primary_mean`, `episodes`, `episode_end_counts`,
`held_out`). [Run storage](../../../../docs/RUN_STORAGE.md) states that
configuration, result, status and manifests stay uncompressed; maintenance is
not live-qualified, so this is checked against a maintained run when one exists.

**Behaviour.**

1. Refuse, naming the runs, when: contracts within an arm and stratum differ;
   two arms in a stratum differ in any field outside `difference`; strata differ
   outside `strata` and `difference`; source package manifests differ; an
   evaluation's `policy_sha256` or `parent` does not match its learning run;
   evaluations differ in `config_sha256`; an evaluation has `held_out` false.
2. Per run: `primary_mean` or none, episode count, standard deviation and
   standard error over the `bounded_return` of scoring-eligible episodes, counts
   by `episode_end`, charged frames and seconds used (the contract's
   `learning_seconds` minus `seconds_remaining`).
3. Per arm and stratum: n, every run value, median, minimum, maximum, mean and
   SD (marked with n).
4. Test for the two arms of `contrast`: within each stratum rank their runs
   (midranks for ties); the statistic is one arm's rank sum over all strata; the two-sided p
   is the share of all assignments of arm labels within strata whose statistic
   lies at least as far from its expected value as the observed one. Refuse
   beyond 5,000,000 assignments. A run without `primary_mean` ranks below every
   scored run of its stratum and is listed by name. Runs marked `excluded` are
   left out and listed with their reason.
5. Sensitivity table: the same test without the unscored runs, and their
   available-case means, labelled descriptive.
6. Output: one JSON file and one Markdown table to a given output directory. No
   figures.

**Acceptance checks** (synthetic run directories built in a temporary directory
by the test; no simulator, no `jaxatari_harness` import, no real run directory):

- One stratum, 4 against 4, complete separation: p = 2/70. With one inverted
  pair: p = 4/70.
- Two strata, 4 against 4 each, complete separation in the same direction:
  p = 2/4900. Opposite directions in the two strata: p = 1.
- 5 against 5 with two inverted pairs: p = 8/252.
- A fixture whose arms differ in a second contract field is refused, and the
  message names the field.
- A fixture with one run lacking `primary_mean`: the run ranks lowest, appears
  in the unscored list, and the sensitivity table omits it.
- A fixture with a mismatched `policy_sha256` is refused.
- An `excluded` run changes no rank and appears with its reason.
- `python3 -m unittest research/jaxatari/studies/test_compare_conditions.py`
  passes with the system interpreter.

**Scope guards.** No edit under `src/`, `tools/`, `tests/`, `docs/` or to
`PROJECT_STATE.md`. No write into `.runs/`. No reading of capsules, policy
sources, histories or telemetry. No confidence interval, bootstrap or
normalisation beyond what is listed; no selection of a best run. No run,
reservation or evaluation is started.

**Escalate.** A needed field that is absent or compressed in a real run
directory; a wish to weaken a refusal into a warning; any rule for failed runs
other than the one above.
