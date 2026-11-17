# Three Seaquest checkpoint candidates — finite read-only audit

No actual reservation or use was found for **100001803,100001804,100001805** in
the selected current-reference/public-metadata scope. This is not a global
freshness claim or execution authority. Candidate803 is the intended repeated
exploration seed;804/805 would remain unused protected configuration seeds.
Root still owns atomic EX/CAS recheck and allocation.

Audit source5196752 adapts f852298 without initializing or writing the shared
registry. The preexisting lock was opened O_RDONLY and LOCK_SH. Registry before/
after is d976d8bc87bfce2481f36efb01ef5af1cf34e30870d70d938d237a02f2ff2f26,
146 runrecords, next_seed100001803, no candidate runrecord. Main stayed on
5d193c7e75ff81c8bc1e4d22814aa8debe25f857 and its committed ledger stayed on
1e021d2e40c984b7ed5542ee5990a3643f279be27ff80f53d73508b99a0deacf.
No registry/ledger/seed mutation, runtime/JAX import, auth/model/session read,
model request or actual frame was performed.

Coverage includes488 current refs/162 unique current-ref commits across Mirror,
original Seaquest and original Asterix;4341 unique selected text blobs, plus
15207 local eligible metadata files and32 public original game JSON records.
Original Seaquest HEAD0d95aafc3ed415c65057d0b72097d030ef4105ae and Asterix
HEADd9bd75696330b3f2430235058e97e61af74a92d3 have no candidate matches. Their
current heads/refs are read directly, not assumed synchronized from imports.
An immutable-object recheck confirms every saved ref mapping matches its scanned
commit inventory (488 refs,0 mismatches); it is not another whole audit.

The nine matching Mirror blobs and one matching local record are allocation
pointers after KingKong, the exclusive upper bound in range(100001798,100001803),
quoted copies of that source, and this audit's own target declarations. Python's
exclusive bound is not an allocated803 seed.803/804/805 appear in no selected
actual reservation or game result as used seeds. RESULT.json retains exact
paths/offsets and the bounded numeric contexts for this classification.

The latest KingKong terminal is explicitly included: registry.status is
consumed-terminal, accounting reports24576 charged/observed/completed actual
frames with0 uncertainty and closure_verified=true. Its reserved seedset is
798..802; protected801/802 remain reserved-unused. The old additional registry
state field and committed Mainentry still say reserved-unused (Main0frames).
KINGKONG_TERMINAL_METADATA.json preserves that transition without replacing the
actual terminal accounting or treating any allocated seed as fresh. Root will
reconcile its terminal documentation separately; no candidate overlaps.

Excluded: auth/credentials/private sessions/model request-response/event streams,
node_modules/venv/upstream/package trees, followed symlink directories, archives,
unknown external repositories, non-current historical/unreachable Git objects,
nonselected formats and local files above16MiB (nine listed). The oversized
KingKong detailed result is represented by its separately sealed registry
terminal accounting/seedset, not loaded as raw output. Literal matching cannot
by itself prove absence of arithmetic/generated seed declarations. Original
public game metadata supplements explicit seedsets but does not remove these
limits. All paths, hashes, exclusions and original metadata records are retained
in RESULT.json, ORIGINAL_RECORDS.json and the deterministic compressed AUDIT.
