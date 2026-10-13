# Frostbite temporal-tracking source selection

Frozen source: NUDGE tag
`archive/nudge/frostbite-component-variant-2026-08-30`, commit
`7b8ceef45d3126f4f6ae241e6cb66c3d1c4a1b1c`.
The [manifest](SOURCE_MANIFEST.json) records all nine original files, including
the [MIT license](source/LICENSE), without modifying their bytes.

Start with the [original report](source/experiments/agentic_learning/FROSTBITE_TEMPORAL_REPORT.md)
and [component guide](source/experiments/agentic_learning/README.md).
The variant represents periodic coordinates, support-relative player motion,
factored sticky execution and phase-conditioned object movement. Its generic
modules add no Frostbite category or policy branch. The original report keeps
representation diagnostics separate from the unchanged historical policy return.

| Retained material | Original paths under `experiments/agentic_learning/` |
|---|---|
| Revised generic modules | `belief.py`, `dynamics.py`, `tracking.py`, `types.py`, `world_model.py` |
| Diagnostic adapter | [frostbite_temporal_diagnostic.py](source/experiments/agentic_learning/frostbite_temporal_diagnostic.py) |
| Compact outcome record | [FROSTBITE_TEMPORAL_REPORT.md](source/experiments/agentic_learning/FROSTBITE_TEMPORAL_REPORT.md) |

No standalone JSON measurement file is present under `experiments/agentic_learning/`
at this tagged state. The report is the retained compact measurement record;
no missing per-step data was reconstructed for this selection. The adapter's
external Frostbite environment and policy references remain unchanged and are
not packaged here. Private detector slots, RAM and realized sticky actions
belong to diagnostic scoring; generic policy inputs remain public observations
and requested actions.

The selection preserves the modules relevant to this topology/temporal-motion
iteration. It omits unrelated substrate differences, tests, external teachers
and controllers, dependencies and large runtime stores. Compare it with the
[separate baseline](../../components/README.md) as a historical source snapshot;
it was not integrated into the current runtime, and the imported code was not run.
