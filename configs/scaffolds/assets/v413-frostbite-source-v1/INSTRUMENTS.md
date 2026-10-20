# Public instruments — JAXAtari v4.1.3

Import functions from `instruments`. They use the existing public Environment;
all executed steps cost the same budget. Restore is deliberately supplied for
matched simulation experiments. No game rules, controller or death oracle is added.

## Search and local tests

`find_state(env, predicate, driver=policy, max_steps=N)` plays until the public
observation satisfies your predicate. It checks the initial and last allowed
observation. The result dict contains `status`, `steps`, `history`, `checkpoint`.
Statuses: found, not_found_within_budget, terminated, truncated. Not found does
not imply impossible. The driver advances in place; a policy's instance memory
is copied into a found checkpoint. Arbitrary callable closure state is not copied.

Define a local contract with ordinary keyword arguments:

```python
from instruments import run_contract, compare_policies
contract = dict(success=lambda c: my_goal(c["observation"]), max_steps=100,
                violation=my_public_violation, handoff_steps=20)
trial = run_contract(env, policy, **contract)
report = compare_policies(env, cp, {"baseline": old_at_cp, "candidate": new_at_cp},
    memory_provenance={"baseline": "copied at arrival", "candidate": "prefix-conditioned"}, baseline="baseline",
    **contract)
print(report)  # compact summary; report["trials"] contains the results
```

Callbacks receive a dict: observation, previous_observation, transition, step,
cumulative_reward. Initially step=0 and transition=None. They should be pure;
separate input copies prevent callback mutations from changing public evidence.

A test **passes** when success and the requested handoff complete. It **fails**
on an observed violation, or natural termination before its declared goal.
Guard, horizon exhaustion and termination before completing a handoff are
**unknown**. Success on the last horizon step still receives its full handoff.
Violation takes precedence. These are local tests, not universal survival rules.
Results include outcome/reason, success_step, steps, native_frames, return
and start/final history references. Errors propagate; executed history remains.

Comparison deep-copies all policies before restoring the same checkpoint for
each branch. Supply compatible memory and describe its origin. No implicit reset,
source verification or policy promotion occurs. Globals/RNGs outside the policy
instance are not copied. Prefix conditioning does not prove natural reachability.
Local returns may cover different durations; validate whole episodes as well.

Multiple natural arrivals need no separate API. Repeat the same comparison:

```python
for arrival in my_natural_arrivals:
    cp, policies, provenance = prepare_arrival(env, arrival)
    try:
        report = compare_policies(env, cp, policies, memory_provenance=provenance, **contract)
        save_result(arrival, report)
    finally:
        cp.release()
```

`compare_actions(env, cp, {name: actions, ...}, baseline=name, measure=callback)`
compares finite equal-length sequences. Choose the baseline; NOOP is not presumed
neutral. Optional `measure(initial, rows)` returns your JSON-compatible public
measurements. Short branches/comparisons are unknown; inspect lengths and flags.
Use `test_predictions(env, checkpoint, actions, predictions, measure=...)`
from instruments for declared multi-horizon predictions:
unreached horizons are unknown, with no scoring/custom callback on shorter prefixes.

## Events and bounded evidence

```python
from instruments import index_events, page, history_page
index = index_events(env, before=8, after=8, history=completed_history)
print(index)                     # counts and scan status
print(page(index["windows"]))   # bounded index page
w = index["windows"][0]
print(history_page(env, history=index["history"], start=w["start"], stop=w["stop"]))
```

Built-in events are reward, terminated and truncated; these do not identify causes.
Custom `predicates={name: callback}` receive public history rows and require your
`detector_version`. Reset rows use initial_observation; steps use observation and
next_observation. Retain predicate code. Windows merge, with tag counts and explicit
pre/post coverage. The index keeps references, not copies of raw trajectories.

Scan bounds: start, exclusive stop, max_rows=10000, max_windows=512. A limited scan
returns scan_complete=False and the first unprocessed next_start. Resume against
its same history; separately saved chunks can have overlapping boundary windows.
post_complete describes scanned coverage, not inferred future events. A fixed
history reference never acquires later transitions. Quiet intervals remain readable.

`page(records, start=0, limit=8, max_bytes=8192)` and
`history_page(env, history=..., start=0, stop=None, fields=None, limit=16, max_bytes=8192)`
bound complete JSON output by UTF-8 bytes. Follow next_start; complete describes
this view, not test success. An oversized row remains at blocked_index/next_start:
select fields or raise max_bytes. No records are silently skipped. Direct full
history printing bypasses these helpers; byte limits are not measured token savings.

Reports are ordinary JSON-compatible dicts with compact printing. Save/load with
`json.dumps(report)` / `json.loads(text)` and standard file operations; use
`Report(loaded_dict)` if you want compact printing after reload. Search checkpoints
are live handles, not JSON data. Histories/checkpoints expire with the learning
broker: save selected public rows for durable evidence. Automatic scientific case
ranking, regression and strategy discovery remain outside these instruments.

All execution limits use max_steps (one step is one policy decision). Trial summaries
use steps and return. Policy and action comparisons both accept baseline=name and
identify trials by name. Scientific outcomes (pass/fail/unknown) remain distinct
from job execution status. Use history=cp.history consistently for saved windows
and policy-memory replay; checkpoints still need explicit release because they
hold live simulator state. Completed evaluation results are saved automatically.

## Whole-policy evaluation comparisons

`compare_evaluations(baseline, candidate)` summarizes two finished evaluation results
on the same explicit seeds and step limit, pairing by seed rather than row order.
The `Report` prints gains, losses, ties, incomplete pairs and the mean return delta
of complete pairs only. `report["rows"]` retains each seed's returns, delta and
outcomes. Missing, failed, cancelled and decision-limited episodes are incomplete;
their observed returns remain visible but do not count as wins. Even complete pairs
are adaptive development evidence. This is descriptive, with no promotion rule,
extra environment calls or independent-evidence claim.
