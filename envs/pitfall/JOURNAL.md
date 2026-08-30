# Journal: pitfall

- env / date / model: pitfall / 2026-08-30 / imported by Codex
- base commit: `4938aa4`
- incumbent: `policies/grounded/vision_route.py` — mechanical object port; original RGB mean 9,536; port unmeasured here
- frozen as: not frozen in this repository
- held-out: untouched (historical evidence used a different run)

## Counterexamples

| # | Failure | Mechanism | Repair | Effect |
|---|---|---|---|---|
| import-1 | see `MECHANICS.md` | inherited hypothesis | imported candidate | requires reproduction here |

## Rejected

| Hypothesis | Result |
|---|---|

## Next step (a hypothesis, not an instruction)

Reproduce the imported capability on probe/search seeds, then let the first
failure decide which mechanic or policy component to repair.
