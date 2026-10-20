# Executable hypothesis experiments — JAXAtari v4.1.4

The task is to improve whole-episode return through informative experiments.
These helpers contain no game model, strategy generator or game-specific features.
All reset/replay/search/branch steps use the same charged public environment.
No-counterexample-found is a bounded search result, never a correctness certificate.

## One experiment, with actual model calls

`test_hypotheses(env, checkpoint, models, alternatives, context=..., sources=...,
measure=..., metric=..., max_steps=..., memory_provenance=..., choose=None,
tolerance=0)` runs the following:

1. Snapshot the declared source bundle and copy every alternative's current memory.
2. Call each model on the same JSON context and each named alternative, before any
   alternative is executed. An alternative is a stateful object with act(observation),
   so it can observe and replan during the experiment.
3. Restore the same checkpoint for each alternative and observe its continuation.
4. Compare predicted utility intervals and pairwise rankings with observations.
   If actual decision callbacks were supplied, report regret against the best tested
   alternative. No midpoint rule substitutes for your policy's real choice.

Models have signature `predict(context, alternative_name, max_steps)` and return a
finite utility or ordered [lower, upper] interval. Higher means better. Describe the
alternative semantics in context, alongside public history features and relevant
model parameters. Models must be pure: no simulator calls, future observations,
mutation of alternatives or global state. They may use your own executable models.

`choose` is optionally a dict mapping each model name to
`choose(context, predicted_utilities) -> alternative_name`. Reuse the actual decision
function your policy uses. Without it, no decision regret is claimed; prediction
and ranking errors are still tested. For a development-only model, document how
its correction changes the generated policy rather than claiming runtime use.

`measure(initial_observation, rows)` returns one finite scalar. `metric` identifies
its meaning/version. Declare it, max_steps and tolerance before collecting outcomes.
A natural terminal state ends the continuation normally; a decision-guard truncation,
callback failure or missing continuation is unknown, never a passed prediction.
Intervals describe declared bounds, not calibrated confidence. Local utility and
regret are not full-episode return or global optimality.

`sources` names your capsule-local policy file or directory containing the model,
controller and experiment functions. The existing policy-bundle capture stores all
Python sources and their hashes in the report. Store configuration in context too.
This records declared provenance; it does not prove callback dependency closure or
that later act() calls actually use the model. Reuse imports/functions, avoid stale
loaded modules after edits, and retain the exact candidate you evaluated.

Print the Report for counts; inspect `checks`, `rankings` and `trials` selectively.
Persist it with JSON; don't print the embedded source bundle or full histories.
The checkpoint remains yours; release it after use. Policy objects supplied to the
helper are copied and not advanced by the tests. Module globals/global RNG are not
part of a policy copy: keep memory and RNG on instances.

## Find a useful arrival, including beyond early phases

`find_disagreement(env, models, alternative_names, driver=..., context=...,
horizon=..., max_steps=..., checkpoint=None, choose=None, tolerance=0)` composes
`find_state` with executable forecasts. `context(observation, driver)` constructs
JSON features/parameters from public information. Supply the same definitions of
alternatives, measurement and horizon that you later test.

Search stops at the first observed state with incompatible predicted intervals,
conflicting decisive rankings or different supplied choices. It is deliberately a
simple bounded search, not a weighted subjective priority system. The driver is
copied; a found checkpoint contains its advanced memory. Inspect the status:
`found`, `not_found_within_budget`, `terminated`, or `truncated`.

For late exploration, pass a previously reached checkpoint and a driver with
compatible memory (e.g. checkpoint.policy_copy()). The environment restores that
checkpoint; the search does not reset to the episode start. Other drivers require
an explicit reconstruction/handoff of their own state. replay_memory replays
observations and discards proposed actions; it neither proves natural arrival nor
suits every action-dependent memory model. Verify such handoffs separately.

A found disagreement is a hypothesis-selection result, not a counterexample.
Run test_hypotheses to observe which claims are actually contradicted. If one model
is available, use find_state with your own attack predicate and test it directly.
Agreement between models does not establish correctness: retain exploration of new
mechanisms and opportunities. There is no automatic strategy generation or guaranteed
coverage. The search's checkpoint must be released by its caller.

## Retain and recheck executable evidence

After a found arrival, before branching:

```python
from repair import record_case
from hypotheses import test_hypotheses, run_hypothesis_cases
cp = found["checkpoint"]
recipe = record_case(env, name="mechanism-case", seed=seed, history=cp.history,
                     test="utility-contract", test_version="1",
                     versions={"policy": "p1", "model": "m1"})
# kwargs contains your executable models, conditioned alternative policies,
# found['context'], declared sources/metric/measure/horizon and memory provenance.
experiment = test_hypotheses(env, cp, **kwargs)
case = {"recipe": recipe, "experiment": experiment}
cp.release()
# Append case to your ordinary JSON collection, alongside its executable sources.
```

`run_hypothesis_cases(env, cases, build)` reproduces each case and calls
`build(env, checkpoint, case)` to obtain current test_hypotheses keyword arguments.
Build new public features and compatible alternative memories for the repaired model;
use the retained Python sources/config for reproducing the original model.
The metric identifier, horizon, tolerance and alternative names must remain the same.
If their meaning changes, make a separately identified experiment. Unknown setups
and failures remain explicit. The helper releases its checkpoints and yields one
report per case; persist reports incrementally to retain partial suites.

The same collection can include the triggering case, regression cases and newly
obtained arrivals. Label these roles yourself and freeze the rule for selecting new
arrivals before inspecting their results. Once used to guide repair, they are adaptive
data. A fix on one case is not proof about a whole class; evaluate positive/negative
contexts and natural arrivals, including non-events and opportunities. Full-episode
candidate comparisons and the independent hidden finale retain their existing role.
