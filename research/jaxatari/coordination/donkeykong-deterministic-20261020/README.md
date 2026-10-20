# Deterministic Donkey Kong successors — 20 October 2026

The installed native Donkey Kong uses position/step-derived random keys for
fire and barrel decisions; its reset seed does not affect gameplay. With
sticky actions and startup NOOPs disabled, seed folds are not generalization.

Three explicit successors preserve the original game/sensor/context and horizons:

- `a32-donkeykong-deterministic-v1` (`donkeykong`)
- `study-experiment-free-donkeykong-deterministic-v1` (`donkeykong-free`)
- `study-experiment-rollout-donkeykong-deterministic-v1` (`donkeykong-rollout`)

Reusable development start `[0]`, no protected or required validation folds,
exactly one final episode, maximum800K native frames. A fresh final registry
seed is an accounting identifier, not an unseen gameplay situation. Results
measure the deterministic start; one episode cannot estimate stochastic policy
variance. These successors are separate contracts, not changes to the original
six-run study cohort.

The separate `donkeykong` installation route admits only these successors.
New core/paper inspect/reserve/start requests for the old Donkey Kong study
IDs select the successors. Execute/status, existing reservations, queue,
continuations and all earlier source pins/results remain unchanged. The
Kangaroo successor route is also retained unchanged. Historical unsupported
APIs remain source selections; new production entry uses the A3.2 successor.
For separately reserved new successors use `donkeykong execute <run-path>`.

Ten targeted synthetic tests pass: three new single-start lifecycles and
capsule exports, no required folds, rejected generalization requests,
synchronous development/asynchronous submission, future-only routing,
source admission, original study contracts, and the existing Kangaroo tests.
No real game frames, model calls or seed reservations. No new experiment is
launched or authorized by this maintenance.

Installed exact pin: `77d383dc566dc5c9ecf59d5932f362ed4658517a`.
[Acceptance evidence](ACCEPTANCE.json). Original study and Kangaroo installed
source admission remains valid; parent profiles/assets are byte-identical.
