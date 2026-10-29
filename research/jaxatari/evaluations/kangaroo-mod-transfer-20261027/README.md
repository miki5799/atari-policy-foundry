# Kangaroo frozen-policy transfer — 27 October 2026

Four unchanged policies evaluated on base plus six object-visible layout/hazard
mods at up to 800K native frames per cell: recent Free and Rollout, historical
A3.2, and historical v4.1.2 from the 24,846,100-point / 20M-frame run.

[Matplotlib figures](figures/README.md) provide score retention, duration versus
progression, and hazard input/action comparisons in PNG and editable SVG.

[Four-column report](RESULT.md) and [structured evidence](RESULTS.json) include
scores, frames, progression, endings and actual object-observation differences.
The original 21 cells remain unchanged; v4.1.2 adds seven cells in the same matrix.
[Offline derivation](summarize.py) preserves the original committed rows and derives
only the fourth column from retained traces. No new simulation is used for reporting.

Repeat4, sticky0, no startup NOOPs, native seed mapping v4-split-first. Each policy
uses the same object sensor, mod runtime and Seatbelt worker. Mods change native
state before the unchanged sensor projects objects. Policies receive no mod label
or privileged state. No adaptation, learner/model calls or production-route changes.

## Reservations and frozen source

- [Original reservation](RESERVATION.json), source 7864612c: qualification passed
  with 448 native frames. The outer terminal sandbox then prevented Seatbelt
  initialization before any candidate action/evaluation frame. [Failure retained](SETUP_FAILURE_01.json);
  all 21 IDs remain retired.
- [Three-policy execution](RESERVATION_02.json), frozen source 57b56171, IDs
  100002458–100002478. Coordinator runs outside the outer tool sandbox while
  retaining unchanged Seatbelt policy isolation. Base scores reproduced exactly.
- [v4.1.2 column](RESERVATION_V412.json), frozen source a539784a, IDs
  100002479–100002485. Same qualified bytes and episode evaluator. Its base is a
  new 800K control; the historical 20M result is not an 800K reproduction target.

All recorded qualification bytes were checked before reuse. No qualification
frames were repeated. All selected runtime/asset/policy before/after identities
matched. No completed gameplay cell was retried or replaced. The implementation
branch remains local; frozen commits retain the exact execution source.

Raw reservations, identities, metrics and full gzip public traces live in shared
`.runs/_diagnostics/kangaroo-mod-transfer-20261027-02/` and
`.runs/_diagnostics/kangaroo-mod-transfer-v412-20261027-01/`.

## Interpretation limits

One deterministic trajectory per cell, not independent learner replications or a
causal method comparison. Layout solvability was not independently established.
The original rescue-event counter misses a one-native-frame pulse under repeat4;
use recorded current-level transitions for progression. A horizon ending is not
evidence of survival: the pinned done rule can keep a policy running after repeated
life decrements. Original raw evidence remains intact with these limitations.
