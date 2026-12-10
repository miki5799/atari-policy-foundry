# How an experiment works

In one learning run, a coding agent sees a game manual and an observation schema,
tries policies under a frame and time budget, and produces Python code. A second
experiment evaluates the frozen program. This separation lets a researcher ask
two questions independently. What could the learner discover with the tools it
had? How well does the program it wrote play on new starts?

## Define the learning condition

Start with a run configuration. For example, the following commands show the
resolved conditions for Seaquest and export the initial learner workspace
(the *capsule*) to a new directory. Neither command reserves seeds or calls a
model. Run them from the checkout after [setup](../SETUP.md).

```sh
.venv/bin/python tools/run.py inspect configs/runs/seaquest-free.json
.venv/bin/python tools/run.py export configs/runs/seaquest-free.json /tmp/seaquest-capsule
```

The launcher reads committed local `main` by default. To inspect another
committed version, put `--commit REF` before the subcommand. The compiler
expands defaults, checks combinations and records the resulting contract in
`recipe.json`. The same contract determines the learner's instructions and
the operations the broker permits. [Configuration compiler](../../src/jaxatari_harness/configuration.py)
and [source selection](../RUN_STORAGE.md#sources).

| Recipe field | What the researcher chooses |
|---|---|
| `task` | Game ID, simulator, startup NOOPs and sticky-action probability. New runs default to `jaxtari-v1`, randomized startup and zero stickiness. |
| `tools`, `feedback` | Which interactions are possible and how much of a policy test the learner sees. |
| `instructions`, `journal` | Free development, model building, repair or hypothesis testing. The journal can be off, request notes or provide structured declarations and results. |
| `starts` | Reusable Train starts and one-use Validation panels, or fresh Train starts throughout learning. |
| `tests` | Synchronous or asynchronous execution and the length of a policy test. By default the learner chooses a decision count for each test. A fixed length is specified in native frames, in multiples of four. |
| `objective` | Return to the end of the episode (`episode_return`) or to a declared frame horizon (`horizon_return` with `frames`). |
| `budget` | Total native learning frames and wall time. Defaults are 1,000,000 frames and 7,200 seconds. |
| `learner` | Backend, model, reasoning effort and backend-specific settings. Codex is the default. OpenCode and Radix offer other tool interfaces. |

For a feedback comparison, keep the game, learner, budget, starts, test
length and tool access fixed. With `tools: "policy-tests"`, blind feedback
reports the test and source identity, scalar adds episode outcomes and returns,
and trajectory also makes public histories available. Interactive sessions
expose observations directly and require trajectory feedback. To compare
policy tests against interactive access, choose synchronous tests on both
sides. [Runnable configurations](../../configs/runs/) and [worked examples](examples/).

## What the learner can do

| Tool offer | Access during learning |
|---|---|
| `none` | Submission only for the L0 prior baseline. |
| `policy-tests` | Test complete policies synchronously on allowed starts. |
| `free` | Also open sessions, act and read observation histories. Tests default to asynchronous jobs. |
| `classic` | Save and restore checkpoints to compare actions from the same game state. |
| `instruments` | Classic access with Python helpers to find states, compare decisions and replay failure cases. |
| `hypotheses` | Instrument access plus helpers to test competing predictions. |
| `interactive` | Sessions, checkpoints and broker-side policy rollouts, used in study profiles C and D. |

In a shell capsule, `GAME.md` describes the game and `SCHEMA.md` describes what
the policy observes. A minimal `policy.py` looks like this:

```python
class Policy:
    def act(self, observation):
        return "NOOP"
```

The harness accepts a `Policy` class or a `make_policy()` factory. A policy can
keep memory across decisions and implement `reset()` for a new episode. In the
default Seaquest capsule, `lab.test(train=[0], decisions=3000)` tests the code
as it exists at the time of the request. The broker binds the source and starts
to a job and charges the frames it executes. The capsule's `TOOLS.md` explains
how to retrieve the result and read a history. A checkpoint restores simulator
state. When branching with a stateful policy, its memory at the branch point
matters too. [Game manuals](../../configs/games/README.md) and
[capsule tools](../../configs/scaffolds/templates/).

With the default Codex backend, the learner submits with `python finish.py`.
It can provide a single `policy.py` or a Python package under `policy/`. The
freeze records the selected source and its hash. The Radix study profiles use
a single file and define how the host handles submission or the last tested
candidate. L0 gives one tool-free reply, L1 receives host-run test reports,
and A–D vary shell access and interactive game access. [Radix profiles and
selection rules](07-radix-learner.md#learner-profiles-and-tools).

The external-search controller provides a different experiment. Four tool-free
generations produce candidates. In revision mode the generator sees its earlier
code and its score on the development A panel. Independent generations receive
no such feedback. After generation, the controller selects a candidate on a
private V panel and freezes it for evaluation. [King Kong configuration](../../configs/runs/kingkong-search.json)
and [search contract](../../src/jaxatari_harness/controllers/search_contracts.py).

## Starts and frame accounting

The default fixed development pool has eight reusable Train starts and four
Validation panels of four starts each. A validation request consumes the next
panel. In fresh mode the broker draws new Train starts from the installation's
registry and there are no Validation panels. A fresh evaluation makes a
separate reservation. Each installation owns its seed history.
[Run registry](../RUN_STORAGE.md#registry-and-directory).

On reset the game receives its configured activation action, if any, followed
by zero to thirty startup NOOP frames by default. Startup matters even for a
deterministic policy because it can change what the policy sees at its first
decision. The policy's action normally lasts four native frames. Startup and
policy frames both consume the learning budget. Scoring counts reward after
handoff to the policy. A short policy test therefore measures a prefix even
when the learner's objective is full episode return. [Game runtime](../../src/jaxatari_harness/environments/runtime.py).

## Evaluate and read a result

A completed learning run normally triggers a separate evaluation in the
background. To evaluate the same policy under another condition, supply the
completed learning directory and an evaluation config. Set `LEARNING_RUN`
to that directory. The first command inspects the configuration. The second
reserves and plays a fresh panel locally.

```sh
.venv/bin/python tools/evaluate.py inspect configs/evaluations/fresh.json
.venv/bin/python tools/evaluate.py start configs/evaluations/fresh.json --run "$LEARNING_RUN"
```

The default evaluation plays
20 fresh starts on the learner's simulator and caps each episode at 800,000
policy frames. A policy that reaches the cap receives its return up to that
point. An operational timeout can leave only a partial return. Evaluation can
also use a fixed horizon, a development diagnostic, an explicit held-out panel,
or a different simulator or game modification. Record those choices when
comparing scores. [Evaluation settings](../SETUP.md#evaluation-environment)
and [illustrated game modifications](../mods/README.md).

Read `scoring.primary_mean` together with `planned_denominator`, `valid_n`
and `episode_end_counts`. The primary mean requires one eligible episode per
planned held-out start. An incomplete panel can have an `available_case_mean`
and partial episodes can have an `observed_prefix_return`. Development scores
and evaluations of learners that failed or hit the wall deadline are diagnostic. For episode caps above 108,000
frames, `checkpoint_means` can also give the mean at that shorter cap.
[Scoring](../../src/jaxatari_harness/scoring.py) and
[official score selection](../../src/jaxatari_harness/assessments.py).

Twenty episodes evaluate one policy. To estimate the effect of a learning
condition, repeat the learning run independently and report how many attempts
produced eligible policies. Use each run's recorded contract, policy hash,
evaluation panel and simulator when interpreting historical results.
[Research records](../../research/README.md).
