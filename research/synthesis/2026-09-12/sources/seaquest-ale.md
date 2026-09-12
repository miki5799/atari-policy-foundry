# Completed primary validation: Seaquest lane planner

The unchanged source planner now has a frozen end-to-end result on all twenty
predeclared, locally unconsumed held-out seeds1000–1019:

| Measure | Result |
|---|---:|
| Median episode return | 96,560 |
| Interquartile mean | 96,623 |
| Mean | 98,845.5 |
| Minimum / maximum | 63,960 / 151,080 |
| Natural terminations | 20/20 |
| Guard-censored / native-truncated episodes | 0 / 0 |
| Mean deaths per episode | 12.55 |
| Total policy decisions | 255,161 |
| Validation wall time including final hash check | 313.98 seconds |

This is a warm-start object-grounded capability result for an inherited planner,
with clone-free execution and sticky actions0.25. It is not an independent RGB
discovery run or evidence for an automatic repair system. No policy or evaluator
source changed, and no candidates were selected using this panel. The panel is
now consumed and cannot be used as fresh validation after a revision.

The original probe/search result (median89,750; IQM101,129) is a different panel.
The older repair IQM104,416 is another historical result. Their numerical
ordering does not establish improvement or regression: this held-out sample's
unpaired detectable-effect diagnostic is11,254.79. Frozen evaluation is the
achievement here, not a claim of beating the search panel.

Freeze source commit: `882085641fdc484dc279f08db6994b1be266dfe1`, branching from
source main `0d95aaf`. Policy SHA256:
`51425a6d3abd1bb7c92149beca3b096ef05a99389d65c6cabcb48dc1ca52c75e`.
The stronger dependency manifest was recorded and the whole panel reserved in
commit `7e2eae8` before results completed. All2886 pinned files still matched at
completion and in the independent final check; the process exited successfully.
All checkpoint rows exactly match the complete ordered aggregate, and median
and IQM were independently recomputed. Neither `artifact_eligible` alone nor a
partial checkpoint is treated as successful validation.

See `PROTOCOL.md`, `dependency-freeze.json`, `episodes.jsonl`, `validation.log`,
`completion.json`, `final-verification.json`, and
`../out/held_out_lane-planner-primary-2026-09-07.summary.json`.
The source Seaquest checkout and active mirror checkout remain unchanged.

Runtime limitations: this is a pinned file manifest and package/runtime record,
not a self-contained OS snapshot. External packages, Python and ROM are hashed
in place; they are not copied. The final verification rehashes the previously
pinned paths, not every possible newly introduced runtime file. Local provenance
cannot exclude unrecorded external seed usage. These limitations do not change
the observed20 complete natural episodes under the recorded runtime.
