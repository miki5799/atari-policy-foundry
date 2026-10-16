# Scripted Seaquest checkpoint component v1

This new diagnostic implementation starts from c0866fcca6bcabd02beb4e2d51c352d170c278cc.
All common Runtime/Broker/Experiments/Durable/Folds/Scoring and public API sources
remain unchanged. The failed libproc revision is absent. Main routing was read
again; current authorization permits only 0-gameframe Toy/serializer checks.
The earlier PLAN.md/SOURCE_REVIEW.json are preserved historical read-only plans;
this contract adds the exact implementation interfaces, not retrospective proof.

## Scope and mechanics

One trusted scripted Seaquest pair, <=128 total native frames, 64 per arm,
repeat4/sticky0, two resets, reference16 and interrupted8+8 decisions. Prefix and
suffix are the predeclared arrays in probe.py. Same intentionally reused fresh
exploration seed; nonempty valid validation-a/b stay unused. No models, auth
imports, native CLI, policy subprocess, protected folds or final evaluation.
Max decisions32, original absolute180s per arm including imports/JIT/downtime.
The parent supplies no deadline refresh, reset fallback or automatic repetition.

The real worker uses Broker(durable=True,storage_contract=profile(64)), including
the actual bounded-storage-v3 pickle checkpoint. It wraps only durable.complete
to hold the successful steps reply after its transaction and before mailbox
publication. New Broker(resume=True) must retain session/branch, canonical tree,
ledger/reservations/history and original deadline. The original public Lab
exchange is still waiting; its same request ID must get the committed receipt
without extra effect/charge. The public clone/restore methods stay unavailable.
The suffix activates the restored session through unchanged Experiments.steps.
Private fingerprints include PyTree structure/keypaths/dtype/shape/weak_type/
leaf-byte hashes for the entire capture tuple, including both RNGs, done and
max_decisions. Raw state is not written to the capsule or portable analysis.

Full prefix evidence must be charged/observed/completed/public32, uncertainty0,
8 decisions/9history rows. Replay changes none. Full final evidence is64/16/17;
a natural suffix end may yield fewer frames, with identical trajectories and
actual counters retained. Terminal prefix fails the continuation precondition.
All public game fields (including full histories) compare exactly across arms;
only cross-arm random request/session/branch IDs and wall timings are excluded.
Within the interrupted arm those IDs and receipt contents remain unchanged.

Process loss targets only the exact own Broker-Popen after direct Darwin
PID/UID/PPID/kernel-start checking; no global ps or new kernel enumeration is
used. It establishes no unknown-lineage/natural-exit closure. Each own root is
reaped or its cleanup refusal is retained separately; no foreign process signal.
Direct root kill suffices for this trusted worker with JAX threads and no
PolicyProcess/CLI descendants; it is not a general supervisor replacement.

## Root interface, not an allocator

Absolute script: research/jaxatari/scaffolds/game_checkpoint_checks/probe.py.
`venv/bin/python -I -B <script> --binding <absolute.json> --binding-sha256 <sha>`
only checks source/authority/freeze inputs; add `--execute` only after Root has
reviewed source, declared the repeated-seed pair and reserved it canonically.
No prepare.reserve, registry initialization, seed selection or auth import here.
This trusted coordinator interface binds Root's authorization inputs; it does
not replace Root's semantic ledger/register review.

Binding fields: schema=scripted-seaquest-committed-checkpoint-v1,
execution_authorized=true, game=seaquest, arms=2, frames_per_arm=64,
maximum_actual_native_frames=128, wall_safety_seconds_per_arm=180,
intentional_exploration_seed_reuse=true, prefix/suffix exact arrays, seed uint32,
development_folds (exactly one exploration seed and nonempty disjoint protected
folds), output_root new absolute retained directory, source_commit exact clean
HEAD, source_files=probe.source_files(), runtime_identity nonempty frozen
object, python_invocation the original venv/bin/python path (never resolved for
invocation), python_binary_sha256 over resolved binary, installation_root explicit.
`runtime_freeze`, `main_ledger`, `shared_registry`, `reservation` each contain an
absolute path+sha256. Runtime freeze has execution_scope equal to schema and a
nonempty `files` array of absolute path+sha256. Root remains responsible for
complete chosen package/asset/loader alias closure and canonical reservation
meaning; this component does not silently attest full closure from a short list.
The Root identity and binding must include diagnostic source revision plus
selected c086 runtime/scoring/storage semantics. Raw generated configs/DBs/
private fingerprints/worker stderr remain local; portable evidence is curated.

## Local implementation checks

Four targeted checks answer new questions: (1) canonical fingerprints preserve
pickle values and detect changed RNG/weak_type/guard; (2) absent authorization or
binding drift fails before native imports; (3) changed public/private values are
rejected, not normalized; (4) real Broker+Environment/Lab+SQLite/pickle across
three child processes with JAX-array ToyRuntime proves the diagnostic orchestration,
receipt replay, original deadline and128 synthetic units. That is0 actual game
frames and no actual Seaquest/CLI qualification. Test source is separately pinned.
Real game execution still requires Root's new authorization/freeze/reservation.


Failure cost receipts are exact only after all known own roots ended and the
arm successfully reconciled its accounting with all reservations confirmed
settled and charged=observed. Otherwise ledger observed/charged remain snapshots
with unknown exact actual frames and the64-frame ceiling, even when no reserved
row remains: a runtime failure can occur before hostcounter update. Corrupt or
missing fields in an arm record yield separate reporting evidence and notes on
the original failure; they do not replace it or prevent other arm capture.
