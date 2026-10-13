# Seaquest tracking and action-effect source selection

Frozen source: NUDGE tag
`archive/nudge/seaquest-component-variant-2026-08-30`, commit
`4b9bf67e9709eef21e9692dcbb53a2e7ac7af95f`.
The [manifest](SOURCE_MANIFEST.json) records all 12 original files, including
the [MIT license](source/LICENSE), without modifying their bytes.

Start with the [original report](source/experiments/agentic_learning/SEAQUEST_TRACKING_ACTION_REPORT.md)
and [component guide](source/experiments/agentic_learning/README.md).
The variant separates sticky execution from physical action effects and
blocking, models uncertainty in object association, and learns location-conditioned
action effects. The report explicitly distinguishes calibration and prediction
improvements from the preserved behavior of the historical evaluated policy.

| Retained material | Original paths under `experiments/agentic_learning/` |
|---|---|
| Revised generic modules | `dynamics.py`, `tracking.py`, `types.py`, `world_model.py` |
| Diagnostic adapter | [seaquest_diagnostics.py](source/experiments/agentic_learning/seaquest_diagnostics.py) |
| Short diagnostic panel | [before](source/experiments/agentic_learning/seaquest_diagnostics_seed10_14_before.json), [revised](source/experiments/agentic_learning/seaquest_diagnostics_seed10_14.json) |
| Complete behavior panel | [before](source/experiments/agentic_learning/seaquest_end_to_end_seed10_14_before.json), [revised](source/experiments/agentic_learning/seaquest_end_to_end_seed10_14.json) |

The four JSON files retain the original seed-10–14 measurements and their
original before/revised roles. Private detector slots and cloned sticky RNG
state are read only by the diagnostic scorer; the original adapter never
restores a clone. Its external Seaquest environment and policy paths remain
unchanged and are not packaged here.

The selection preserves the modules relevant to this tracking/action-effect
iteration. It omits unrelated substrate differences, tests, external teachers
and controllers, dependencies and large runtime stores. Compare it with the
[separate baseline](../../components/README.md) as a historical source snapshot;
it was not integrated into the current runtime, and the imported code was not run.
