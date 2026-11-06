# Repair experiments — JAXAtari v4.1.4

These helpers compose Environment and instruments. They use public observations
only and charge every replay/branch through the existing broker. No game model,
controller, success predicate or suggested counterexample is supplied.

## A small executable collection (I-02)

Keep cases as an ordinary JSON list and test definitions in a Python module:

```python
from repair import record_case, run_cases
# After reaching a relevant situation from reset(seed):
case = record_case(env, name="my-case", seed=seed, test="my-goal",
                   test_version="1", versions={"policy": "p1", "model": "m1"})
# json.dumps(case) preserves seed/actions and an exact public-prefix digest.
tests = {"my-goal": {"version": "1", "contract": my_contract}}
# factories return fresh policies. Keep their source versions beside the cases.
for report in run_cases(env, cases, {"old": OldPolicy, "new": NewPolicy}, tests,
                        versions={"old": "p1", "new": "p2"}, baseline="old"):
    append_json_line("regression.jsonl", report)  # your normal file helper
    print(report)
```

`record_case(..., history=ref)` also accepts a completed public history from an
arrival/event. Supply its actual reset seed and, if used, reset `max_steps` guard.
Wrong seeds, changed controls, partial histories and different guard outcomes
cannot silently pass: replay must match the complete public-prefix digest.
This checks observed reproducibility, not equality of inaccessible hidden states.
A recipe is valid only for its recorded environment/controls; keep source/config
versions with your work. No opaque checkpoint or Python object is serialized.

`tests[name]` holds `version` and `contract` (the existing run_contract arguments).
Increment the version when the predicate/contract changes and explicitly rebuild
cases; a version mismatch is unknown. Version labels are your declarations, not
automatically verified source hashes: save the named test/model/policy sources.
The recipe plus that module is the executable case, not the recipe alone.

Each case replays its charged setup once, clones it, then tests fresh policies
conditioned on the same observation prefix. This uses replay_memory and
compare_policies; no new evaluator exists. Policy globals cannot be reconstructed.
Prefix conditioning does not prove that either policy naturally reaches the case.
Test further arrivals and complete episodes separately.

Results retain local return differences, pass/fail/unknown and baseline comparison.
A pass-to-fail regression is reported even if return improves; a return regression
with unchanged pass/fail is visible in local_return_delta. Neither automatically
vetoes a candidate. Incomplete/failed setups yield unknown, never pass; exceptions
are retained per case and later cases can continue. Broker accounting is authoritative;
setup_native_frames is null if setup did not finish, not a claim of zero cost.
Append yielded reports as they arrive to preserve partial suites. Checkpoints are
released automatically. Cases can survive broker shutdown by replaying their setup.

## Decision-relevant model tests (I-05)

```python
from repair import test_decisions
report = test_decisions(env, checkpoint, {"a": actions_a, "b": actions_b},
    {"a": predicted_a, "b": [lower_b, upper_b]}, model_version="m1")
print(report)
```

All action lists have equal lengths. Predictions are supplied **before** execution,
on one common higher-is-better scale: cumulative reward by default, or the scalar
returned by your `measure(initial, rows)` callback. Use a negative cost if needed.
Choose a meaningful horizon and utility; a local ordering is not a long-term value proof.

Pair results compare predicted and observed order (1, -1, 0). Overlapping uncertain
intervals and unreached horizons are unknown. Exact scalar ties use `tolerance`,
which defaults to zero. No custom measurement runs on incomplete branches.
`predicted_choice` maximizes interval midpoint (input order breaks ties);
`observed_regret` is best tested observed utility minus that choice's utility,
and is unknown unless all alternatives were observed. It is not regret relative
to an optimal policy. Intervals are declared uncertainty, not estimated confidence;
repeat on independent arrivals to assess reliability. Missing observations are
never filled with the shorter-prefix score. Save model version, predictions and
reports, then test whether repaired decisions transfer to unused cases.
