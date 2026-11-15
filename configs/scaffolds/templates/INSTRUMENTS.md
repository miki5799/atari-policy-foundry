# Public instruments

Import functions from `instruments`. They use the existing public Environment;
all executed steps cost the same budget. Restore is deliberately supplied for
matched simulation experiments. No game rules, controller or death oracle is added.

## Search and local tests

`find_state(env, predicate, driver=policy, max_steps=N)` plays until the public
observation satisfies your predicate. It checks the initial and last allowed
observation. The result dict contains `status`, `steps`, `history`, `checkpoint`.
The outcome is found, not_found or unknown. The execution status and end reason
are reported separately. The driver advances in place; a policy's instance memory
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

An observed violation takes precedence over simultaneous success. Success
passes immediately by default. An explicit handoff counts toward the same
`max_steps` limit. A horizon, natural end or interruption before a decisive
observation leaves the outcome unknown. Define an explicit violation if natural
termination itself is a failure. Reports give execution status, observed
success step, frames, return and history references.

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
neutral. Optional `measure(initial, rows, context)` returns a dictionary of
determined targets. Context contains the requested and observed decision
counts, frames, status and end reason. Short branches retain measured prefixes.
Use `predictions.test_predictions` for declared multi-horizon targets. At an
unreached horizon, a natural end determines cumulative reward and termination
flags. Exact state targets remain unknown unless determined by your callback.

## Events and bounded evidence

```python
from instruments import index_events
from reports import page, history_page
index = index_events(env, before=8, after=8, history=completed_history)
print(index)                     # counts and scan status
print(page(index["windows"]))   # bounded index page
w = index["windows"][0]
print(history_page(index["history"], start=w["start"], stop=w["stop"]))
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
`history_page(handle, start=0, stop=None, fields=None, limit=16, max_bytes=8192)`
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

`reports.compare_evaluations(baseline, candidate)` pairs finished policy tests
with matching public start conditions and the same return metric and horizon.
The report counts valid and incomplete pairs and gives a mean delta for the valid
pairs. Each row retains both observed returns, lengths and end reasons. A regular
fixed horizon counts for horizon return. Episode return requires natural
termination. Failed and missing measurements leave the paired delta unknown.
