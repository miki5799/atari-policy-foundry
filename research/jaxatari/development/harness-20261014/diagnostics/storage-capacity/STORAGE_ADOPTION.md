# A3.2 bounded storage adoption — local engineering

Separate integration base35d043b; shared storage source8d58811 and actual offline
capacity evidence11bce4f stay labeled with their original scopes. Source comparison
before implementation found exactly four A3.2 job-field adaptations in the common
durable module: max_decisions/fold and decisions replace the operations family's
max_steps/steps. Those A3.2 fields are retained. No broad scaffold merge occurred.

The new opt-in `--bounded-storage` export declares
`storage_revision=a3.2-bounded-storage.1`, the exact foundry-bounded-storage-v1
profile, its hash and six storage implementation hashes. Ordinary exports remain
on their prior storage contract. Public TOOLS explicitly declares changed
technical limits; only its512MiB quota wording changes for the1M profile. Public
methods, observations, protected-fold consumption, action repeat4/sticky0/noop0,
model instructions/catalog, runtime and native policy isolation are preserved.
No public restore/checkpoint/probe capability is introduced.

Profiles bound history bytes/rows/branches, compressed durable receipt bytes and
counts, reservation counts, individual uncompressed records, private checkpoint
bytes and broker-database admission capacity. They are independent technical
quotas that can bind before the learning frame ceiling. The exact same profiles
and lossless codec as the measured operations component are adopted; arbitrary
future observation/annotation shapes and full per-request throughput remain
unproven. The retained1M proof is actual bulk SQLite capacity/readback of a fixed
historical corpus, not an A3.2 learner run. It is not rerun or relabeled here.

Preparation validates selected implementation bytes and a disk staging reserve
before auth access, registry lock/allocation or output creation. Supervisor
revalidates selection, hashes and reservation fields before creating private
state, and includes storage_contract.py in its existing production source
manifest. Only selected configs enable the private durable broker, with the
actual source/config/context/interpreter identity. Freeze records the selection.
No automatic production CLI/session resume is added by this integration.

The previous close implementation left closed SQLite objects behind. Status
after close could raise and repeated close could checkpoint a closed history.
Close is now idempotent, retains the full final ledger dimensions and fold state,
closes both databases and preserves the first shutdown exception. A targeted
countercase retains charged12/completed4/uncertain8 after close and a second close,
then reopens the same broker and replays the saved effect without another charge
or protected-fold claim. These are synthetic accounting units, not game frames.

An injected compressed-response failure rolls the transaction back, restores
public-history accounting to its committed prefix and refuses further pumping.
Recovery retains observed/charged4, completed0, uncertain4 and public0; the
protected fold remains consumed and the original request gets a fixed interrupted
receipt. Cleanup failure during rollback does not replace the original error.
RAM native/session objects are deliberately unavailable for further requests in
the poisoned process; recovery reconstructs the committed state. This is not an
arbitrary native-game or background-worker losslessness claim.

Disk checking is admission plus staging reserve, not a filesystem reservation or
atomic global physical ceiling. Concurrent writers, SQLite/journal growth, CLI
history, logs and capsule files remain outside this component guarantee. Full
disk or oversized new records can still terminate a run and retain uncertainty.
Natural-root process closure and automatic production resume remain separate
O17 work. This revision does not authorize frames, models, provider/account
access or panel reservations. Qualification uses only metadata, disabled exports
and FakeRuntime/PolicyProcess; the captured evidence records exact sources.
