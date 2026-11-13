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
| `task` | Required `game`. Optional `sticky` probability defaults to 0. `startup` defaults to `noops`, uniform 1–30 native NOOP frames. Set `startup: "none"` to disable this draw. |
| `learner` | Codex Foundation with `gpt-6.1-sol` and `xhigh` by default. Set `backend: "opencode"` and optionally `transport: "native"` (default `shell`). OpenCode defaults to `openai/gpt-5.6-sol` / `xhigh`. Automatic context defaults to off. Set `context_view: "snapshot"` with native transport to attach a short summary of already observed public results to native tool output. |
| `tools` | `free` by default. Also `policy-tests`, `classic`, `instruments`, `hypotheses`. |
| `feedback` | `trajectory` by default. `policy-tests` also supports `scalar` and `blind`. |
| `instructions` | `free` by default. `model` adds model-oriented instructions. `repair` requires instruments or hypotheses. `hypothesis` requires hypotheses. |
| `journal` | `off` by default. `notes` adds optional journaling guidance. `structured` adds evidence tools for interactive conditions. All autonomous runs submit via `python finish.py`. |
| `starts` | `train: 8`, `validation_panels: 4`, `validation_size: 4` by default. Set `validation_panels: 0` to omit Validation. Train tests require explicit IDs or `all`. To draw new learning episodes instead, set `{"mode":"fresh"}` without fixed counts. |
| `tests` | `mode: "async"` by default for interactive tools, or `"sync"`. Policy-test-only conditions use sync. Fixed `frames` defaults to 12,000 interactive or 100,000 policy-test-only. `"chosen"` requires a decision limit at each test. |
| `objective` | Required `metric` for autonomous learning. Use `episode_return` or `horizon_return` with explicit `frames`. Development tests report return to their own declared horizon or earlier natural termination. |
| `budget` | Defaults to `seconds: 7200` and `frames: 1000000`. Native frames include charged startup and experiment work. |
| `evaluation` | Omit for learning and freeze. Supply an explicit metric for automatic independent evaluation after freeze. |
| `search` | Selects tool-free search, `independent` or `revision`, with the selected game’s public brief. Uses private A2/V3 panels, each episode with a fixed 100,000 policy-frame horizon. |

Frames for scoring and fixed policy tests must be divisible by four.
On reset, Donkey Kong needs one native FIRE frame. Any sampled native NOOP
frames follow that activation. Startup bypasses sticky actions. Policy
decisions begin with sticky memory set to NOOP. Native reset, NOOP count and
sticky actions use separate random streams. Checkpoint restore resumes the
saved simulator and sticky state directly. Life loss is handled by the game
and policy.

Startup frames count against the learning budget and are recorded separately
from policy frames. Startup reward is recorded separately in trajectory
feedback and evaluation evidence. A natural end during startup uses zero
policy decisions and scores zero policy return. A technical failure makes
the episode incomplete. Policy horizons and returns begin at handoff.
The effective `recipe.json` records the resolved experiment. The source
package, learner runtime identity and seed claims live in the reservation.
Public capsules contain game manuals, generated conditions and one shared
client. Their clients use the same public operation table as the broker.


With fresh learning starts, `env.reset()` draws one new Train start and
`lab.test(fresh=N)` draws N. The broker claims blocks of 4,096 from the
installation's seed cursor, shared with independent evaluation. The terminal
`private/learning-starts.json` records how many starts were issued. The registry
retains every claimed seed, including unused block tails. Classic, instruments and hypotheses can use
`env.repeat(start_id)` for a previously observed Train start in that run.
Repeat is billed, records its base history, and consumes no new claim.
Exact checkpoint restore continues the saved state without a reset.

## Independent evaluation

```json
{"metric": "horizon_return", "starts": {"fresh": 20}, "frames": 800000}
```

The metric `horizon_return` scores through the declared native-frame horizon or
earlier natural termination. `episode_return` scores only a naturally ended
episode. Its resolved `cap_frames` defaults to 108,000 native policy frames
and must be a positive multiple of four. An episode still running at the cap
retains its prefix under `cap_reached`. The 7,200-second technical timeout is
recorded separately. Startup and sticky settings inherit from learning.
Use `sticky` or `startup` to override them explicitly. Evaluating a policy
frozen before the current reset protocol requires an explicit `startup`
choice. The exact historical protocol remains in its original source.
For a separate transfer evaluation on a committed game modification, set
`evaluation.upstream_commit` to its full Git hash and install that simulator
revision before reserving. The evaluator pins its actual source and assets.
The policy, Python and dependencies retain their original identities. An
automatic evaluation after learning uses the simulator already installed.

`starts` selects one positive count. `fresh` allocates new native seeds and
defaults to 20 episodes. `development` takes the first N reusable Train starts
for a diagnostic marked `held_out: false`. Its eligible results are descriptive.
The primary mean requires a complete fresh panel.

```sh
python3 tools/evaluate.py inspect configs/evaluations/fresh.json
python3 tools/evaluate.py start configs/evaluations/fresh.json --run /absolute/path/to/.runs/seaquest/RUN_ID
```

A separate evaluation reservation binds its policy, simulator identity and
start roster. Automatic assessments produce an `evaluation-link.json` in the
learning run. See [run storage](RUN_STORAGE.md) for source and registry rules.
