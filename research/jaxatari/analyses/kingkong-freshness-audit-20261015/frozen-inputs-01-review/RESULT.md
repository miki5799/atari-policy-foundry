# Independent frozen-input and allocation-gate review

Decision: no required fix for the exact reviewed inputs and Root allocator.
This is a read-only gate review, not an execution authority or a runtime run.

The freshness/input snapshot is2026-10-16T11:04:07.954390Z through11:04:14.316185Z,
BEFORE Root's actual registry allocation at11:05:35Z. The later byte/source
supplement is separately timed11:05:48Z, after allocation and before authority;
it is not presented as a preallocation check. POST_ALLOCATION_READONLY.json is
another explicitly later read. No frozen input was modified by this reviewer.

The five given config/binding/reservation/manifest/runtime-receipt hashes match.
The six actual public files exactly match the canonical prepare.export snapshot
from5eef312, without extra public files or symlinks. Config paths point to the
actual canonical frozen capsule and an absent execution/broker-private; the
execution directory itself was absent. Config has auth=null, empty final seeds,
no automatic finals/model requests/learner start. Resources are24576 frames,
600 seconds, repeat4,1024 decisions/4096 frame declaration. R/A/B are exactly
100001798/799/800; unused guards are801/802. The frozen reservation's old
reserved_at/state and binding.execution_authorized=true are local contract
markers, not proof of an authoritative registry allocation or Root authority.
The preparation explicitly says so. The actual driver requires these separately.

The existing a30d runtime receipt binds two normal zero-frame Seatbelt workers,
7446 qualifier bytes, the complete12d4 Freeze03 draft,875/5eef source and the
actual runtime/loading manifest hashes. This review did not rerun those workers,
import Runtime or claim complete OS/dlopen/unknown-lineage closure. The separate
source supplement rechecks all ten driver files against875 Git/freeze bytes and
all138 Foundation files against1d7cc0a, plus clean875/5eef checkouts and canonical
paths. No new library tree scan or native probe was performed.

Freshness was revalidated incrementally from f852, rather than rereading every
historical snapshot. Main7446 has ledger SHAca9b2549…70aeb and unchanged
IMPORTED_REFS, with no candidates in its committed ledger. Registry at both ends
of the preallocation read is3cfccc…094,145 runs,next100001798,0 candidate records;
only an existing O_RDONLY LOCK_SH was used. Both retained original repositories
are clean with unchanged refs: Seaquest0d95aaf… and Asterixd9bd756… (mainf541d66…).
Current changed-ref deltas cover291 eligible Git files; neither original has a
changed ref.34 new/changed local files were read in the declared roots. Exact
candidate matches occur only in four files of our prior audit and the three
new frozen config/binding/reservation drafts. None is a new execution or an
authoritative reservation at that earlier snapshot. The eight large histories
skipped here are the same previously excluded files. Selected metadata was
inspected by stat and only new/mtime-new files reread; timestamp-preserving edits,
unrecorded use and unknown external roots remain explicit finite-audit limits.

The read-only allocator review pins exactlya7b70fb…b3e6. It locks the existing
regular registry lock exclusively, requires3cf/145/next798, no run ID or candidate
record, exact committed main7446 ledger bytes/old ledger hash, actual frozen
hashes/public bytes and clean selected sources. It preserves the existing runs,
reserves all five starts, advances next_seed to803, uses exclusive temporary
creation plus fsync/atomic replace/directory fsync, and keeps actual allocation
time distinct from the prepared timestamp. PREPARATION is its reviewed local
hash source; this approval is for the exact0b01…8cf preparation and associated
frozen bytes recorded here. The reviewer did not execute this allocator.

Root subsequently executed that exact script. The later independent shared-lock
read confirms registry3e5745e…6ac6,146 runs,next100001803 and exactly one intended
candidate record. Receipt b5da3e6…a7fa binds all five starts/statusreserved-unused
and the reviewed binding. This is the new real reservation, unlike the prior
draft file. Root reported0 gameframes. Its canonical ledger entry is still a
separate pending commit at this review cut; no authority or execution is claimed.

The necessary remaining sequence is narrow:

1. Root commits the reserved-unused canonical ledger entry binding c08c…27e3,
   the three exploration starts and two unused guards, and brings canonical
   main to that exact commit while preserving unrelated coordination work.
2. Root creates the separate reviewed-frozen authority with exact committed
   ledger path/revision/key, existing canonical registry path, frozen input and
   receipt hashes,875/5eef/12d4 identities, canonical capsule and absent output.
3. The actual driver verify_authority rechecks committed ledger bytes/status,
   all declared hashes, sources, folds and absent private/output paths. It creates
   one exclusive output claim, then CASes the existing registry record from
   reserved-unused to consumed-before-attempt before any Broker/Runtime effect.
   That CAS compares status,binding SHA,source and R/A/B; all-five reservation
   and guard declaration came from the reviewed allocator/committed ledger.
4. The client preflight requires the consumed receipt and committed ledger again.
   Only then may the fixed six-phase route execute, at most24576 total frames,
   with guards unused and no model/auth/learner/finals/retry/replacement/extension.
   Failure after reservation or claim retains it; it does not authorize rerunning
   the allocator, a replacement seed or another execution directory.

No extra hypothetical gate is added. This review supplies evidence for Root's
concrete next commit/authority step, not a second execution approval. Reviewer
activity:0 models/auth/worker/runtime/gameframe/registry writes/reservations.
