# Current paper scaffold consolidation

19 October 2026. Implemented and installed locally; no scientific runs started.

## Result

Autonomous Blind/Scalar/Trajectory and controlled S/R Best-of-K now share one
Foundation source commit: `393103abec904160477d7af1774167aa7024caa6`. Broker, policy evaluation, scoring,
storage and transport are common. The existing autonomous and controlled search
controllers remain distinct. Standard v4 and the older fixed-C4 search-information
regime remain separately pinned; their behavior was not silently changed.

The common entry is `python3 tools/run_scaffold.py paper --profiles` or
`paper --describe search-revision`. `--recipe FILE --check` is read-only and is
the default. `--start` and autonomous `--reserve` delegate to existing controls.
See [profile and recipe guide](../../../../docs/PAPER_SCAFFOLDS.md).

## Changes and evidence

- Optional InformationBoundary ported from `9269083b` into `b45e7ffe` Foundation;
  no storage-profile downgrade and no replacement of the S/R controller.
- Five explicit current King Kong/Codex GPT-6.1-Sol xhigh profiles. Old game
  defaults retain GPT-5.6 for legacy direct calls; the new paper recipe sets its
  model explicitly, avoiding accidental inheritance.
- Configuration carries resolved autonomous profile/hash; Search writes a
  profile/plan binding before its child starts. JSON-roundtrip and source closure
  validation are covered.
- 17 existing information-boundary tests, 5 profile tests and 6 S/R driver tests
  passed. Existing S/R fixtures needed isolated central-storage routing after
  migration; production path checks were not weakened. No simulator/model calls.
- A separate bounded read-only review found no concrete defect in optional
  integration, admission delegation, profile persistence or unchanged S/R logic.
- Installed `paper --profiles` and foundation/information/search `--help` passed.
  This is interface validation, not a new end-to-end game qualification.

## Completion and limits

Successful completion is reported by Broker/Supervisor or the Search controller.
Archive readiness is separate. The experimental kernel fork guard from
`6dfa3afb` is NOT integrated. No new global process-baseline guard, resume API or
launchd mechanism was added. Automatic compression remains deferred under the
existing operating contract; this consolidation does not claim to have solved
that separate feature limitation. Resume is an internal exceptional recovery
concern, not a method parameter. S/R revision input remains a method distinction.

Historical run data, reservations and scientific results were not changed. New
search plans must bind the new source closure; old executed plans are not edited.
No branches pushed. Shared installed storage/lifecycle helpers are unchanged.

Implementation branch: `work/paper-scaffold-consolidation-20261019`.
Development checkout: `.local/paper-scaffold-consolidation-20261019`.
Installed source: `.local/jaxatari/sources/393103abec904160477d7af1774167aa7024caa6`.
Local routing backup: `.local/jaxatari/paper-consolidation-20261019/routing-before.json`.
