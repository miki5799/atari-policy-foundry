# Bank Heist grounding pilot

## Decision

Keep the typed-sketch and complete common-seed evaluation machinery. Keep two
pursuit-aware configurations as exploratory frontiers, but do not promote either
over the external source incumbent. Prune the fixed 1,500-step return proxy: it
did not rank complete policies. Also stop spending budget on the `short_escape`
evasion objective unless new counterevidence motivates it.

The next Bank Heist sketch should be structural. It should represent visible
police headings, remembered mine/fuse locations, and non-reversing junction-graph
options. Enlarging the present distance and cadence bounds would not address the
failure shared by every finalist: the bank chain resets before nine while close
pursuit and navigation stalls persist.

## Scope and integrity

The adapter in `bank_heist.py` reads the existing discovery workspace at
`/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/bank_heist`. The policy and
environment source bytes are bound into the evaluator and sketch identities with
a SHA-256 digest (`0df52791eb5e`). The source workspace was not modified.

Policy input remains the public RGB observation plus prior reward and outcome.
The adapter uses no RAM, RNG state, emulator state cloning, internal ALE state,
or episode-seed-conditioned policy behavior.

Fresh, mutually disjoint panels were declared before search:

- diagnostic: 100, 101
- search: 110, 111, 112
- validation: 200–204
- regression: 300–304

Only diagnostic and search panels were used. Validation and regression have zero
episodes in the registry.

## Why this sketch

The source policy already contains two qualitatively different controllers:
immediate visual bank planning and an opt-in pursuit-aware frontier that can
delay a bank, select an evasion target, and constrain mine placement. The pilot
therefore tests a mixed structural/numeric sketch rather than repeating the old
one-dimensional fire-cadence sweep.

The six holes are:

- `strategy`: greedy bank plans or pursuit-aware navigation;
- `frontier_activation_banks`: switch after bank two, three, or four;
- `evasion_preference`: source-balanced, clearance-first, or short escape;
- `police_distance_scale`: calibration of visual maze distance;
- `escape_probe_distance`: forward clearance before mine placement;
- `fire_interval`: cadence inside an already eligible straight escape run.

The small subclass changes only these declared semantics. Everything else is the
source controller. In particular, inactive parameters cannot give the greedy
strategy hidden information or seed-specific behavior.

## Budget and commands

A fresh complete default episode was timed before fixing the budget:

```text
/usr/bin/time -p .venv/bin/python - <<'PY'
from experiments.agentic_policy_lab.bank_heist import BankHeistAdapter, DEFAULT_WORKSPACE
adapter = BankHeistAdapter(DEFAULT_WORKSPACE)
sketch = adapter.sketch()
print(adapter.episode(sketch.materialize(sketch.defaults), 100, None).as_dict())
PY
```

It returned 120 after natural termination at decision 834 and took 11.57 seconds.
The bounded search used 14 candidates, two diagnostic seeds, a 0.375 promotion
fraction, and three complete search seeds: 28 capped episodes plus 18 promoted
complete episodes. The command was:

```text
MPLCONFIGDIR=/tmp/bank-heist-agentic-policy-lab \
  .venv/bin/python -m experiments.agentic_policy_lab.bank_heist \
  --candidates 14 --workers 2
```

An old in-memory `Grounder` instance in the first process did not guarantee that
candidate zero reached the final panel. After the shared promotion invariant was
fixed, the same command was repeated. The registry reused all compatible work
and evaluated the missing default on search seeds 110–112. The final evidence
therefore compares every claim against the source default on an identical panel.

The final registry contains 14 configurations, 21 runs, 49 episodes, and 878
sparse events. The extra three episodes are the mandatory complete default.

## Result

The default and best candidate on the same complete search panel were:

| Policy | Seed 110 | Seed 111 | Seed 112 | Mean | Median | Lower quartile | Robust utility |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Source default | 130 | 290 | 260 | 226.67 | 260 | 195 | 210.83 |
| Best grounded | 290 | 160 | 380 | 276.67 | 290 | 225 | 250.83 |

The best candidate improved mean by 22.1%, minimum by 30 points, and the declared
robust utility by 19.0% on these three exploratory seeds:

```json
{
  "escape_probe_distance": 17,
  "evasion_preference": "clearance_first",
  "fire_interval": 10,
  "frontier_activation_banks": 3,
  "police_distance_scale": 0.891284066438675,
  "strategy": "pursuit_aware"
}
```

A second configuration is almost tied in utility while being visibly less
variable: scores `[220, 260, 290]`, mean 256.67, lower quartile 240, utility
248.33. It uses pursuit-aware clearance-first navigation after bank four, fire
interval 9, escape distance 20, and distance scale 0.979. Retain it as the
robustness frontier rather than collapsing the result to the higher-variance
winner.

These are promising search branches, not validated policies. No held-out score
was measured, and neither candidate was copied into the source workspace.

## Fidelity transfer

The diagnostic stage did not transfer:

- paired finalists: 6;
- utility rank correlation: -0.029;
- diagnostic winner's complete rank: 4 of 6;
- transfer decision: unreliable.

The cap is especially misleading in this game because it mixes natural deaths
with 1,500-step guard stops and cannot distinguish productive survival from a
controller that merely avoids risk while bank progress stalls. Future Bank Heist
search should either use complete episodes directly or use an event-based proxy
whose predictive relationship to complete return is first demonstrated. The
fixed partial-return branch is pruned.

## Branch decisions

Retain:

- pursuit-aware bank/evasion option switching;
- delayed activation after three or four banks;
- clearance-first route choice;
- sparse mine placement as an interaction with navigation, not an isolated
  cadence sweep;
- typed mixed search, source-bound identities, common panels, and exact resume.

Prune or suspend:

- the 1,500-step return proxy;
- `short_escape`, whose promoted candidate scored `[180, 140, 180]` and utility
  163.33, substantially below the default;
- blind widening of distance/cadence bounds;
- promotion of either candidate before an independently justified validation.

Do not overinterpret univariate parameter signal: strategy was strongest (0.658)
but values are confounded by a small adaptive mixed search. This is attention
guidance, not causal attribution.

## Persistent counterexamples and next revision

All three episodes of the best configuration contained each of:

- a bank-chain reset before nine;
- visible close pursuit;
- a navigation stall;
- natural episode termination.

The best observed maximum chain was four banks, still far from the nine-bank
refill/bonus transition. Numeric grounding improved the local frontier but did
not solve the controller class.

The next revision should implement a compact topological option state:

1. infer corridor/junction identity and police headings from RGB frame history;
2. remember own mine position and an uncertainty interval for fuse maturity;
3. choose a non-reversing junction circuit with an explicit termination rule;
4. admit a bank-freeze option only when predicted pursuit arrival time leaves a
   safety margin;
5. evaluate complete episodes first on a tiny common panel, then add a cheaper
   fidelity only if its transfer can be measured.

This is a representation change justified by the counterexamples, not a larger
version of the same parameter search.

## Artifacts

- `out/agentic_policy_lab/bank_heist_v1/result.json`: canonical search result
- `out/agentic_policy_lab/bank_heist_v1/evidence.json`: machine-readable packet
- `out/agentic_policy_lab/bank_heist_v1/EVIDENCE.md`: compact agent-facing packet
- `out/agentic_policy_lab/bank_heist_v1/runs.sqlite3`: resumable run/event memory
