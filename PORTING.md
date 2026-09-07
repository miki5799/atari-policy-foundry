# Imported policy state

This document describes the historical initial import into the mirror, not
the latest best result in each game. See [PROJECT_STATE.md](PROJECT_STATE.md)
for current branches and validation. The original import added six environments
with policies, mechanics and compact evidence from earlier workspaces.

Imported scores describe the original frozen artifact and its original
observation contract. A mechanically adapted policy is not assigned that score
until it is measured again here. Each environment's
`evidence/imported_results.json` states one of:

- `exact`: the artifact already consumed the same public object contract;
- `interface_only`: policy logic is unchanged and only the input container or
  zero-argument factory was adapted;
- `mechanical_object_port`: an RGB-derived controller was translated to
  public objects; it is a candidate, not a reproduced result;
- `reference_only`: useful evidence or a search-time teacher was retained,
  but no deployable artifact was claimed.

Grounded policies live under `policies/grounded/`. These include policies
whose behavior materially depends on searched coordinates, thresholds,
timings, scene counters or route programs. The directory is an epistemic label,
not a quality judgment.

No imported deployable policy reads an environment seed, raw RAM, emulator RNG,
realized sticky actions, telemetry, or clone state. Clone teachers remain
historical/search evidence only. Future reported results need an artifact audit, dependency-complete freeze,
pre-execution panel reservation and the appropriate verified evaluator.
Main's legacy `arcade.promote` alone does not provide these guarantees.

## Environments imported

| Environment | Best original deployable evidence | Port |
|---|---:|---|
| Bank Heist | object temporal IQM 131; RGB mean 152 | object policy exact; RGB planner reference only |
| Pitfall | RGB mean 9,536 / median 9,566 | object pulse exact; grounded route mechanically ported |
| Venture | object IQM 160; RGB median 600; three-room frontier 600 on seed 0 | object repair exact; route mechanically ported |
| H.E.R.O. | object mean 11,480; RGB macro 14,810 | object policy exact; macro adapted to visible score |
| Private Eye | object mean 72,603 / median 72,694 | exact |
| Montezuma's Revenge | object 2,500 on both panels | exact |

The environment-local evidence files contain panels, returns, source commits
and caveats. Consumed seeds remain consumed when a policy or history moves repositories.
Consult main's [canonical ledger](consolidation/CONSUMED_PANELS.json) plus later
reservations and source records; an import or empty branch-local ledger cannot
make a previously inspected panel fresh.
