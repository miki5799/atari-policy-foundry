# Selection and exploration — JAXAtari v4.1.3

These are small public experiment helpers on top of v4.1.2. They supply no game
mechanics, useful state partition, controller or knowledge of an optimal strategy.
Save ordinary JSON reports/coverage and your Python strategy/descriptor sources.

## Select experiments (I-01)

`select_cases(candidates, max_cases=N, max_estimated_steps=B)` selects a subset.
Each candidate is a dictionary with:

- `name`: unique case identifier; `group`: optional error/hypothesis family.
- `hypotheses`: model/hypothesis names mapped to predicted outcome categories.
  Use meaningful categories (e.g. the preferred alternative), not pixel differences.
- `relevance`, `repairability`, `novelty`: your explicit estimates between 0 and 1.
- `estimated_steps`: positive total cost, including reaching/replaying the case
  and all planned comparisons. Include the executable recipe or its file reference.

The deterministic greedy rule is:
`relevance * repairability * (disagreement + novelty) / estimated_steps`.
Disagreement is the fraction of distinct hypothesis pairs predicting different
categories. After selecting a case, priorities in its group are divided by
`1 + number already selected in that group`. This discourages redundant families.
Input order breaks ties. Zero-utility or unaffordable cases remain unselected;
reports include the full estimates and selection rule. `print(report)` is compact.

This is a transparent heuristic for estimated experiment value, not measured
information gain or an optimal budget allocation. The budget is for planning;
only the broker enforces actual interaction costs. Misestimated cost can overshoot
this planned allowance. Preserve estimates to compare them to realized cost/value.
Keep successful and non-event cases eligible, and evaluate transfer on unused cases.
Use v4.1.2 run_cases on the selected recipes; do not replace its regression archive
with only newly selected failures.

## Explore competing strategies (I-03)

```python
from discovery import explore
coverage = {"version": "my-state-partition-v1", "states": {}}
report = explore(env, {"a": StrategyA, "b": StrategyB}, seed=seed,
    versions={"a": "a1", "b": "b1"}, describe=my_public_descriptor,
    representation_version=coverage["version"], coverage=coverage, max_steps=400)
print(report)
# Persist coverage with json; inspect report['candidates'] through page().
```

Factories create fresh policies. Each starts from the same public exploration
seed; total max_steps is split equally (input order gets remainder). Natural end
can leave part of that allocation unused. There is no reset teleportation to
unknown states or guaranteed discovery; write genuinely competing drivers, which
may use your own models. Repeated calls/seeds can extend the same coverage map.

`describe(observation)` returns a stable abstract state string. Design it from
public task-relevant features/history encoded in the observation; the same
observation should receive the same descriptor across strategies. Do not include
frame number, random noise or arbitrary IDs merely to manufacture novelty.
Change representation_version and start a fresh coverage map when semantics change.
Version mismatch is rejected. New abstraction bins are not proven new capabilities.

The map records visits and best cumulative return per bin. Candidates are public
arrivals at new bins, improved return in a bin, or positive-reward events. Comparisons
of cumulative return are meaningful only for comparable tasks, starts and budgets;
use separate maps otherwise. No score threshold or game-specific reward target is supplied.

Each candidate links seed, strategy/version and a fixed public history. Convert an
arrival into an executable case using `record_case(env, history=arrival['history'],
seed=arrival['seed'], ...)`, then supply your test/hypotheses. A new arrival is an
opportunity, not yet a counterexample. Candidates may inform select_cases estimates;
novelty/relevance are not automatically treated as proven repair value.

Memory is bounded by max_features=256 and max_candidates=64 per call. Reports
explicitly count untracked observations and omitted candidates at those limits;
raw public histories remain available. Coverage updates in place, including the
observed prefix if a callback fails. Save it regularly. Histories need conversion
to recipes/public evidence before the broker ends; their handles are not durable.
Full-episode evaluation remains necessary; more abstract bins alone is no gain.
