# Public experiment instruments — v4.1-ocatari.1

Read this reference when needed. `instruments.py` is readable, editable client
code over `Environment`. It provides methods, not game mechanics or a controller.
All observations, event predicates and measurements use the existing public
contract. Callbacks execute in your capsule. Every branch/setup step uses the
same global frame/time budget. Restore does not refund work. Exact replay is a
deliberately available experimental capability; it is not a new independent sample.

## Small outputs, complete evidence

Reports print short summaries. `report.data` explicitly exposes all report data;
`report.page(section="trials", start=0, limit=8)` retrieves details. Use section
`paired`, `arrivals` or `horizons` where appropriate. No report includes the full
trajectory by default: public `history` references identify the supporting rows.
`report.save("out/trial.json")` preserves exact report JSON and returns its hash;
`Report.load("out/trial.json")` reloads it in another Python command.

`env.history_page(history=token, start=0, stop=None, fields=None, limit=16,
max_bytes=8192)` returns a bounded JSON page. History indices include reset at 0;
`stop` is exclusive. `next_start` resumes without skipping a record. `complete`
means this requested view ended, not that an episode or test succeeded.
For an oversized individual row, `blocked_index` and `required_record_bytes`
explain why it was not returned. Select fewer fields, increase the output budget
or process the row in Python. Do not repeatedly request the same blocked page.
Limits: 1..128 rows and 1024..262144 UTF-8 bytes per page, including metadata.
These byte bounds are not exact tokenizer counts. Full histories remain available
through `env.history`; printing all of them bypasses these convenience bounds.

Saved reports/indices contain public references, not live simulator state.
Histories/checkpoints last only for this learning broker. Save selected public
evidence in capsule files for longer retention. A history reference is a fixed
view: it does not acquire later rows when the session continues.

## State search

```python
found = env.find_state(my_observable_condition, driver=policy,
                       max_steps=200, label="my-boundary")
print(found)
if found.status == "found":
    cp = found.checkpoint
    restored_policy = cp.policy_copy()
```

The predicate receives a copy of the current observation and may keep its own
history. Initial and final observations are checked, including a condition reached
on the last permitted step. The driver is required; there is no default NOOP or
navigation heuristic. A policy with `act()` or a callable is accepted. The driver
advances in place and is never automatically reset. Policy instances are copied
into the checkpoint; arbitrary callable/closure state is not snapshotted.

Statuses: `found`, `not_found_within_budget`, `terminated`, `truncated`.
Not found is not a proof of unreachability. Exceptions propagate; executed work
and public history remain charged/retained. No hidden state is searched or edited.
The caller owns checkpoint release. Search selects occurrences of your condition;
it does not select scientifically important cases for you.

## Local contracts and matched policy comparisons

```python
from instruments import SkillContract, compare_policies, run_contract

contract = SkillContract("my-test", success=my_success,
                         violation=my_violation, horizon=100, handoff_steps=20,
                         hypothesis="My declared, falsifiable expectation")
report = compare_policies(env, cp,
    {"incumbent": incumbent_at_cp, "candidate": candidate_at_cp}, contract,
    memory_provenance={"incumbent": "copied at actual arrival",
                       "candidate": "conditioned on recorded observation prefix"})
print(report)
print(report.page(section="paired"))
report.save("out/comparison.json")
```

Success and optional violation callbacks receive `TrialContext`: `observation`,
`previous_observation`, `transition`, local `step`, and `cumulative_reward`.
The initial check has step 0 and transition None. They must define public
properties, not consult native data. Violation takes precedence over success.
Callbacks should be deterministic and side-effect-free; their globals/closures
are not copied. Callback/step errors propagate, not turn into failed hypotheses.

- **pass**: success occurred, and the requested handoff completed without violation.
- **fail**: a violation was observed, or the episode ended naturally before success.
- **unknown**: the search horizon expired without success, a guard interrupted the
  test, or natural termination prevented completion of the requested handoff.

Success may occur at the last horizon step, followed by the full handoff. Horizon
exhaustion is unknown, not a proof that success is impossible. Termination alone
does not mean failure universally; here failure refers to this declared reach-goal
contract. A pure survival test needs an explicit finite-horizon success predicate.
Local returns may cover different durations and never automatically choose the
global incumbent. Complete episodes and fresh arrivals remain necessary.

`run_contract` acts on the current environment and supplied policy memory without
reset. `compare_policies` accepts 2..16 named instances; it deep-copies them before
any branch, then restores the same checkpoint for each. Supply a nonempty
`memory_provenance` description for every candidate. These descriptions and tags
are declarations, not verified source hashes. Archive your candidate source/hash.
Policy globals and global RNGs are not copied; keep all memory/RNG on the instance.

Changed policies require compatible memory. `env.replay_memory` is observation-
prefix conditioning, not proof that a candidate would reach this state itself.
The comparer does not silently manufacture compatible memory. Exact starting RNG
state does not guarantee identical later external events if actions alter RNG use.
The environment remains at the last branch; originals/checkpoint stay intact.

`compare_arrivals(env, arrivals, contract, max_arrivals=N)` processes a generator
sequentially. Each arrival is a dict with `label`, `checkpoint`, `policies` and
`memory_provenance` as above. The caller creates natural arrivals and releases
their checkpoints, for example with try/finally around each generator yield.
Close a generator explicitly when stopping at the arrival limit so its final
pending checkpoint is released.
At most N arrivals are consumed (N <=256); `limit_reached` does not mean the input
was exhausted. Reports retain only results/references. No RNG resampling is added.

## Action effects and predictions

`compare_actions(env, cp, sequences, reference=..., measure=...)` compares 2..16
named finite action lists with equal requested length (1..4096 decisions).
Choose the reference yourself: NOOP is not assumed neutral. Built-in measurements
are local return, termination and truncation. `measure(initial, rows)` can add
public measurements. It receives all completed rows, even for an interrupted
branch; inspect `status`/length before interpreting them. Short branches are
marked unknown. No geometric controller, collision mask or death oracle is supplied.

`from instruments import test_predictions` gives a compact Report around
`env.test_predictions(cp, actions, predictions, measure=..., label=...)`.
Declare predictions at positive horizons before execution; details are in TOOLS.md.
`report.page(section="horizons")` gives measured values/errors. Unreached horizons
are unknown and are not scored on a shorter prefix. Their `observed_prefix`
contains only partial built-in evidence, and custom measurement callbacks are
not invoked for those horizons. Probability errors are scores, not a truth proof.
The test does not decide which model, target or experiment matters for gameplay.

## Event windows

```python
events = env.index_events(before=8, after=8, history=completed_history,
                          policy_tag="candidate-source-tag", max_rows=10000)
print(events)                  # counts, scope and continuation cursor only
print(events.page(limit=8))    # index entries, no observations
events.save("out/events.json")
# In this command or a later one, while the learning broker is still alive:
from instruments import EventIndex
events = EventIndex.load("out/events.json")
print(events.window(env, 0, fields=["action", "reward", "next_observation"],
                    limit=8, max_bytes=8192))
```

Index a completed/fixed history or the current public history. Built-in triggers:
nonzero reward, natural termination and truncation. They are events, not automatic
success/failure/counterexample labels. Optional `predicates={"my-event": callback}`
receive copied public history rows, including reset (`initial_observation`, with
no action/reward). Step rows have `observation` and `next_observation`.
For custom predicates supply an explicit `detector_version` and retain their code.
No life counter, hidden phase, sprite-freeze or nearest-enemy diagnosis is included.

Select `before`/`after` explicitly; there is no Atari death-animation constant.
Overlapping/adjacent windows merge. Entries contain first/last event, counts by
tag, requested range, observed scan coverage and pre/post completeness. Individual
occurrences can be recovered by applying the retained predicates to their raw
rows; the index itself stores counts, not every trigger row. No raw trajectory
is removed or duplicated. A long merged window must still be paged in bounded views.

`start`/exclusive `stop`, `max_rows` (default 10000) and `max_windows` (default 512,
at most 4096) bound a scan. When limited, `scan_complete=False` and `next_start`
identify the first unprocessed row. Resume against the same history and save the
next index separately; windows at a chunk boundary may overlap across indices.
An index's completion applies only to its selected range, not the whole episode.
`post_complete=False` means the requested following context was not covered by
the scan; a window read may access additional rows already in the fixed history.
Use the index coverage plus the requested view when assessing evidence sufficiency.

All ordinary history windows, including quiet/successful intervals, remain
accessible. No ranking of scientific importance, automatic counterexample corpus,
regression scheduler or strategy discovery is provided by these instruments.
