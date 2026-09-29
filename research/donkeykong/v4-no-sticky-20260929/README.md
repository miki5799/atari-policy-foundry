# Frozen Donkey Kong v4 policy, zero-sticky evaluation

User-requested post-hoc evaluation, no learning. Original source f00d4e9,
frozen policy cea7525694c49256652168b26906a3e9d1244a45a85b811af0a5beb07ecc9abf.
Only make_advance sticky_probability changes .25 -> 0.0 through a local adapter;
repeat 4, public sensor, seed mapping, isolation and 200000-decision/7200-second
per-episode guards remain original. Two workers, twenty fresh reserved seeds.
Runtime fingerprint matches original runtime-before.json before execution.

Live evidence: .local/jaxatari/evaluations/donkeykong-v4-no-sticky-20260929/
under repository root (status.json, result.json, per-episode JSON/logs).
Initial base-Python import failure and initial policy-input type failure were
before reset/stepping; retained locally. No learner or original artifact modified.
This is a post-hoc condition change, not an independent discovery replicate.

Second launch also failed before reset because nested sandbox initialization was
blocked. Authorized unsandboxed supervisor PID 3859 now runs the unchanged
isolated policy worker; first episode JSON confirms execution began.
