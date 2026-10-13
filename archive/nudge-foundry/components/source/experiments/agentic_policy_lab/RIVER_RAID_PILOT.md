# River Raid grounding pilot

## Why River Raid was selected

River Raid was the highest-value first real test because it is difficult enough
to expose framework weaknesses while retaining an executable visual policy and
a bounded causal parameter space. The incumbent already embodied substantial
agent-generated semantics: river geometry, player perception, continuous fire,
enemy engagement, evasion, and sticky-action-aware temporal behavior.

The experiment therefore asked two falsifiable questions:

1. Can automatic joint grounding recover or improve the manually tuned region?
2. Does cheap partial-episode evidence predict complete target behavior well
   enough for multi-fidelity pruning?

The policy receives only RGB frames and its own transition history. The adapter
uses no RAM, clone/restore, emulator RNG, object labels, or seed input.

## Environment portfolio

The recommended sequence after this pilot is:

1. **River Raid:** parameter grounding, sticky actions, robust ranking, and
   fidelity transfer.
2. **Bank Heist:** visual topology, pursuit, delayed bank risk, junction-level
   closed-loop options, and structural escalation.
3. **Venture:** brittle temporal program holes, room modes, option termination,
   and program-sketch revision.
4. **Seaquest or Beam Rider:** multi-frame threat belief and model-based option
   outcomes under high return variance.
5. **Pitfall:** sparse reward and visual place memory, only after a reusable
   place graph and exploration objective exist.

Pitfall was intentionally not selected first: the present pipeline would mostly
measure the absence of reward signal. H.E.R.O. was not selected because its
nearly deterministic macro incumbent would overstate success on this first
test.

## Frozen exploratory protocol

Source workspace:
`/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/river_raid`

Source digest: `68f9a5c7b8bd`

Target dynamics:

- `ALE/Riverraid-v5`;
- frameskip 4;
- sticky-action probability 0.25;
- complete target episodes bounded only by the environment's 27,000-decision
  safety ceiling.

Six jointly grounded holes:

- distant-enemy engagement enabled;
- per-life slowdown pulse count, 0--4;
- aim-to-dodge transition y, 104--148;
- horizontal threat margin, 8--24;
- escape margin, 6--24;
- maximum engagement deviation from the safe route, 12--48.

Search:

- 14 candidates including the incumbent;
- Sobol coverage through candidate 11;
- ExtraTrees uncertainty proposals for candidates 12--13;
- diagnostic seeds 10 and 11, guarded at 350 decisions;
- five promoted candidates;
- complete search seeds 20, 21, and 22;
- validation seeds 200--204 declared but never touched;
- two independent environments in parallel;
- 43 total episodes, 19 run panels, exact SQLite-backed resume.

## Result

The best complete-search candidate was the first ExtraTrees proposal:

```json
{
  "enemy_aim_max_deviation": 40.289968040573186,
  "enemy_dodge_y": 139,
  "enemy_escape_margin": 9,
  "enemy_threat_margin": 21,
  "engage_enemies": true,
  "life_start_slow_pulses": 0
}
```

Comparison on the same complete search seeds:

| Metric | Incumbent | Candidate | Change |
| --- | ---: | ---: | ---: |
| Scores | 1790, 1840, 3000 | 1810, 2270, 2600 | — |
| Robust utility | 2032.25 | 2142.67 | +110.42 (+5.4%) |
| Mean | 2210.00 | 2226.67 | +16.67 (+0.75%) |
| Median | 1840 | 2270 | +430 |
| Lower quartile | 1815 | 2040 | +225 |
| Minimum | 1790 | 1810 | +20 |
| Maximum | 3000 | 2600 | -400 |
| Sample standard deviation | 684.62 | 396.78 | -287.84 |

This is a promising robustness trade, not an independent improvement claim.
The configuration was proposed after observing search outcomes, used only three
complete seeds, and improves mean score negligibly. It remains an exploratory
frontier and was not installed into the source workspace or run on validation.

## Main meta-level finding: the cheap fidelity failed

Among the five promoted candidates, diagnostic-to-complete utility rank
correlation was `-0.051`. The diagnostic winner ranked fifth on complete
utility. The full-performance winner was not the diagnostic winner.

The likely cause is structural: early River Raid reward is dominated by a
shared opening, while the parameters control later collisions, pursuit, and
route interactions. Truncating at 350 decisions removes much of the causal
effect that matters. More seeds cannot repair a horizon that excludes the
relevant behavior.

The evidence layer now measures fidelity transfer and marks this stage
unreliable. Its generated recommendation blocks further budget on the proxy.
Future River Raid grounding should use complete episodes, targeted start states
only if they are policy-legitimate and predictive, or a diagnostic centered on
actual late collision corridors. A partial return at an arbitrary step should
not be reused.

## What survived the test

- Typed holes made an existing hand-tuned policy jointly searchable without
  changing its readable controller structure.
- The registry and source-bound identities supported exact resume and separated
  diagnostics from complete target outcomes.
- Robust ranking exposed a lower-tail/variance improvement that a mean-only
  search would miss.
- The mixed-space surrogate produced the best full candidate. This is only one
  observation, but it justifies retaining the branch alongside Sobol coverage.
- The framework refused to spend declared validation seeds after a weak,
  selection-biased improvement.

## What needs revision

- Multi-fidelity racing must be conditional on measured transfer. Cheap stages
  are hypotheses, not automatically valid budgets.
- Generic `player_disappearance` and `episode_terminated` clusters occur in every
  complete episode and are too coarse for structural repair. The next adapter
  should distinguish disappearance under a tracked threat, unseen collision,
  bank collision, and fuel/resource loss using policy-visible temporal evidence.
- Univariate parameter signal is useful for attention but cannot explain the
  strong interactions visible here. It must not be treated as causal importance.
- A 14-candidate, six-dimensional search is discovery-scale. The candidate is
  insufficiently strong to justify larger grounding before the late-failure
  representation improves.

## Decision

Retain the core typed-sketch, registry, robust-objective, and adaptive-surrogate
branches. Retain the River Raid configuration only as an exploratory frontier.
Prune the fixed 350-step partial-return fidelity.

The next high-value pipeline should target Bank Heist and expose a small
structural sketch around pursuit mode and closed-loop junction options, rather
than another broad threshold sweep. That test addresses the next limiting layer:
whether counterexamples can drive an agent from numeric grounding to a better
state and action abstraction.
