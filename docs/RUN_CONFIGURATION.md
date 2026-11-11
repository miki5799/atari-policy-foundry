# Runs and evaluations

Research inputs describe the task, learner, experiments, feedback, working rules,
learning distribution, budget and final evaluation. A study is an external
analysis grouping; it is not an execution object.

The compiler in `src/jaxatari_harness/configuration.py` is the only resolver.
`inspect`, capsule export, reservation and start all use it inside the same
selected immutable runtime. There are no profile admissions or game routes.

## Smallest run

```json
{"task": {"game": "frostbite"}}
```

This selects A3.2, Codex with its isolated context, `gpt-6.1-sol` / `xhigh`,
7,200 seconds and 1,000,000 native learning frames. It retains the method's
experimentation and validation rules. Omitted evaluation means learning and
freeze only. An evaluation requires an explicit metric; no method implicitly
selects the scientific objective.
Defaults apply to new runs; they do not rewrite historical runs.

Select another method without copying its files:

```json
{
  "task": {"game": "seaquest"},
  "experiment": {"profile": "rollout"}
}
```

[Supported research conditions](SUPPORTED_CONDITIONS.md) describe the full
method surface. The 22 retained names compose shared tools, instructions, validation and learner
components, without separate launchers. Examples live in `configs/runs/`.

## Fields

| Group | Fields | Meaning and defaults |
|---|---|---|
| `task` | `game` (required), `sticky`, `startup` | Shared game binding/manual; method dynamics unless explicitly overridden. `sticky` is a probability in [0,1]. `startup`: `none` or `natural` (uniform 0–30 repeat-four decisions, direct native seeds). |
| `learner` | `model`, `reasoning`, `backend`, `context`, `transport`, `context_view` | Defaults: Codex `gpt-6.1-sol` / `xhigh`; OpenCode presets use `openai/gpt-5.6-sol` / `xhigh`. Backend derives from the preset. Ordinary Codex contexts: `original` or `isolated`; persistent instrumented contexts remain in their dedicated presets. OpenCode transport must match shell/native preset; context views: `legacy`, `integrated`, `full`, `compact`, subject to its bridge contract. |
| `experiment` | `profile`, `rollout_frames` | Default profile `a32`. Optional rollout horizon, positive and divisible by four, for rollout presets only. Instruments, repair and hypothesis testing remain explicit capabilities of their presets. |
| `feedback` | `mode` | `blind`, `scalar`, `trajectory`, within evaluate-only presets. Their fixed information/panel rules remain intact. |
| `workflow` | `validation` | `method` (default) preserves the preset's protected folds; `none` explicitly removes them where supported. |
| `learning` | `variation`, `breadth` | Method default unless set. `fixed` uses one reusable start; `native` uses the requested number of starts. Games classified without relevant native variation reject explicit `native`. Information and search protocols retain their fixed development panel sizes. |
| `budget` | `seconds`, `frames` | Positive integers; defaults 7,200 / 1,000,000. Native frames include actual startup interaction. A 20M budget is an explicit override, not another scaffold. |
| `evaluation` | protocol below, or `null` | Omitted or `null`: learning and freeze only. Explicit protocol: independent evaluation after freeze. |

Unknown fields are rejected. Unsupported combinations fail before reservation.
These fields do not expose seed numbers, storage quotas, process hierarchy,
technical timeouts, parallelism, source manifests or upload credentials.

## Independent evaluation

```json
{"metric": "horizon_return", "starts": {"fresh": 20}, "frames": 800000}
```

`starts` has exactly one positive count:

- `fresh`: allocate new native seeds from the installation registry.
- `fixed`: repeat environment seed zero; episode identifiers remain uniquely
  allocated and recorded. This fixes environment starts, not LLM generation.
- `development`: use the first N already declared reusable learning starts;
  a diagnostic, with no new exclusive seed allocation.

`metric` is required: `horizon_return` requires an explicit `frames` horizon
divisible by four. `episode_return` runs to natural game-over and forbids a
scoring horizon; the existing wall safety timeout still marks incomplete work.
For example: `{"metric":"episode_return","starts":{"fresh":20}}`. Optional
`sticky` and `startup` override the parent dynamics for this evaluation.
The generated protocol records all effective settings. Evaluation uses the explicit return objective and complete-panel
scoring; a failed or missing episode cannot silently become a complete score.
Former final-scoring contracts remain in the historical inventory, outside active
method declarations; historical results are unchanged.

```sh
python3 tools/evaluate.py inspect configs/evaluations/fresh.json
python3 tools/evaluate.py start configs/evaluations/fresh.json --run /absolute/path/to/.runs/frostbite/RUN_ID
```

This freezes a separate evaluation configuration, reserves its starts, verifies
the parent's frozen policy and simulator identity, and consumes the reservation
before the first episode. There is no implicit retry. Optional `--evaluation-id`
and `--python` override generated ID and selected framework interpreter.

## Effective evidence

Each new learning run retains `recipe.json` (normalized input plus resolved
contract) and `reservation.json` (run owner, source identity, executables and
private allocations). The capsule is generated from these inputs. Public files
receive only allowed game/tool information; private evaluator folds and
installation configuration stay outside it. `CONDITIONS.md` states the effective
budget, dynamics, fold sizes, submission and final protocol. Public
clients import their reusable starts, available folds and rollout horizon from
generated `run_conditions.py`; static templates do not repeat these values.

Status and the shared index are generated views of the same lifecycle.
`config.json` is a reader projection, not a second configuration to edit.
An automatic final evaluation is linked by `evaluation-link.json` and has its
own reservation/status/result. Run summaries and frozen policies stay local;
closed bulk histories can be compressed and remotely archived.

## Presets and explicit parameter variants

A preset is a supported composition, with one level of component references in
`configs/methods/<name>.json`. Its `tools`, `instructions`, `validation` and
`learner` entries select shared JSON components under `configs/methods/components/`.
`parameters` supplies remaining method settings; sparse `game_overrides` supplies
existing game-specific differences. The compiler applies the run's explicit
choices and common defaults afterwards. Components are implementation resources,
not a free-form public mix-and-match language.

Budget/start breadth alone no longer create additional preset names:

```json
{
  "task": {"game": "frostbite"},
  "experiment": {"profile": "free"},
  "workflow": {"validation": "none"},
  "learning": {"variation": "fixed"},
  "evaluation": {"metric": "horizon_return", "starts": {"fixed": 1}, "frames": 800000}
}
```

- Former `a31`: `a3` with `budget.frames: 20000000`. Specify the final horizon
  independently when reproducing the former 20M-frame final protocol.
- Former Free/Rollout `fixed0` and `deterministic`: base `free`/`rollout`, no
  protected validation, fixed learning. `broad8`: breadth eight instead.
- Former A3.2/v4.1.2/v4.1.4 deterministic presets: the corresponding base preset,
  fixed learning, no protected validation, explicit dynamics/final protocol as
  needed. A fixed game and a fixed evaluation are separate choices.

There are no runtime aliases for retired names. The test-only
[preset migration examples](../tests/consolidation/fixtures/preset_migration.json)
record explicit inputs for each former declaration. Evaluate-only information
arms, enforced journal and external S/R search keep their fixed access/validation protocols;
`workflow.validation: none` is rejected for them.
