# Runs and evaluations

`tools/run.py` uses one compiler inside the selected immutable source package.
Inspect or export a configuration before reserving a run.

```sh
python3 tools/run.py offers
python3 tools/run.py inspect configs/runs/seaquest-free.json
python3 tools/run.py export configs/runs/seaquest-scalar.json /tmp/seaquest-scalar
```

A minimal autonomous run specifies its game and learning objective.

```json
{"task": {"game": "seaquest"}, "objective": {"metric": "episode_return"}}
```

| Field | Values and defaults |
|---|---|
| `task` | Required `game`. Optional `sticky` probability defaults to 0. `startup` defaults to `none`; `natural` selects the existing uniform 0–30 startup NOOP decisions and direct native seed mapping. |
| `learner` | Codex Foundation with `gpt-6.1-sol` and `xhigh` by default. Set `backend: "opencode"` and optionally `transport: "native"` (default `shell`). OpenCode defaults to `openai/gpt-5.6-sol` / `xhigh`. Automatic context is off. |
| `tools` | `free` by default. Also `policy-tests`, `classic`, `instruments`, `hypotheses`. |
| `feedback` | `trajectory` by default. `policy-tests` also supports `scalar` and `blind`. |
| `instructions` | `free` by default. `model` adds model-oriented instructions. `repair` requires instruments or hypotheses. `hypothesis` requires hypotheses. |
| `journal` | `off` by default. `notes` adds optional journaling guidance. `structured` adds evidence tools for interactive conditions. All autonomous runs submit via `python finish.py`. |
| `starts` | `train: 8`, `validation_panels: 4`, `validation_size: 4` by default. Set `validation_panels: 0` to omit Validation. Train tests require explicit IDs or `all`. |
| `tests` | `mode: "async"` by default for interactive tools, or `"sync"`. Policy-test-only conditions use sync. Fixed `frames` defaults to 12,000 interactive or 100,000 policy-test-only. `"chosen"` requires a decision limit at each test. |
| `objective` | Required `metric` for autonomous learning. Use `episode_return` or `horizon_return` with explicit `frames`. Development tests report return to their own declared horizon or earlier natural termination. |
| `budget` | Defaults to `seconds: 7200` and `frames: 1000000`. Native frames include charged startup and experiment work. |
| `evaluation` | Omit for learning and freeze. Supply an explicit metric for automatic independent evaluation after freeze. |
| `search` | Selects the retained tool-free KingKong controller, `independent` or `revision`. Uses its own A2/V3 selection and test conditions. |

Frames for scoring and fixed policy tests must be divisible by four.
The effective `recipe.json` records the resolved experiment. The source
package, learner runtime identity and seed claims live in the reservation.
Public capsules contain game manuals, generated conditions and one shared
client. Their clients use the same public operation table as the broker.

## Independent evaluation

```json
{"metric": "horizon_return", "starts": {"fresh": 20}, "frames": 800000}
```

The metric `horizon_return` scores through the declared native-frame horizon or
earlier natural termination. `episode_return` scores only a naturally ended
episode. Optional `sticky` and `startup` override the learner's dynamics.

`starts` selects one positive count. `fresh` allocates new native seeds and
defaults to 20 episodes. `fixed` repeats environment seed zero with distinct
recorded episode identifiers. `development` takes the first N reusable Train
starts for an explicit diagnostic. A technical interruption yields an incomplete
episode. The primary mean requires a complete declared panel.

```sh
python3 tools/evaluate.py inspect configs/evaluations/fresh.json
python3 tools/evaluate.py start configs/evaluations/fresh.json --run /absolute/path/to/.runs/seaquest/RUN_ID
```

A separate evaluation reservation binds its policy, simulator identity and
start roster. Automatic assessments produce an `evaluation-link.json` in the
learning run. See [run storage](RUN_STORAGE.md) for source and registry rules.
