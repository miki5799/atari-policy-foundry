# A3.2 Foundation bounded telemetry adoption

This opt-in revision combines the unchanged Foundation storage/scoring semantics
with the accepted O18 metadata component. `--instrumented` selects
`jaxatari-baseline-A3.2-foundation-telemetry.1`; default export still selects
`jaxatari-baseline-A3.2-foundation.1`. No O17 production resume/natural completion,
Pi live adapter, policy or scientific scoring change is included.

Four additive fields (`telemetry_revision`, `telemetry_contract`,
`telemetry_contract_sha256`, `telemetry_source_closure`) travel with all18 existing
composition fields through config, registry/reservation and freeze. The private
writer, observer, native capture and hook sources are byte-bound before auth or
allocation, again before launch, and by the existing runtime/freeze comparison.
Exactly six public capsule files are exported, with the resource contract declared
in TOOLS.md; private streams remain outside the capsule.

The separate private quota charges conservative16KiB event slots before work;
actual metadata events cannot exceed16KiB or the physical log ceiling. Both slot
and byte ceilings bind independently. Stream creation and slot admission are
persisted monotonically with flock and atomic fsynced state replacement. Lost or
unused leases are never refunded, including reopen. Three lifecycle slots are
reserved at writer creation. A mailbox request reserves five dispatch slots and
all possible per-chunk budget-settlement slots before its receipt/fold claim.
Committed request replay needs no new settlement slots. Background jobs retain
only their pre-admitted settlement capacity. Budget settlement still precedes
its telemetry record; failures preserve known charge and observed work.

Default metadata ceiling:1GiB/65,536 conservative slots through100K learningframes,
4GiB/262,144 above100K through1M; at most32 streams. Explicit lower/higher bounded
ceilings are selectable and frozen; this is no promise that1M frames fit. Native
stdout and stderr have independent256MiB/16MiB byte ceilings, drain from pipes,
and latch errors. Broker/action/async gates check the same latched cause before
further work, including within a synchronous action chunk. Exact ceiling with EOF is complete; any overflow retains only
a marked incomplete prefix and stops the run. No prefix is promoted to complete
CLI/SDK/provider traffic, usage or turn evidence. Native raw output remains
private. The selected revision disables its parallel historical
training-events.jsonl raw diagnostic writer; typed bounded hooks replace this
observability path. Historical per-candidate/per-episode diagnostic metadata
are not translated into v2 or promised complete; public history and budget
ledger remain separate authoritative evidence. The unselected Foundation keeps
its historical writer.
Native CLI session state, learner-final.txt, policy/capsule artifacts and the
rest of private runtime state are outside this named telemetry file quota; this
is not a quota or byte closure for all private files. HTTP observer is still opt-in and not a native transport hook.

Read-only disk admission before auth/allocation and again before growth accounts
for the declared remaining DB quota, existing DB checkpoint/response headroom,
remaining metadata/native bytes, control files and conservative archival headroom.
This checks current free space; it does not reserve host disk exclusively across
concurrent runs. Storage/scoring bytes are not borrowed or their quotas changed.
Sink, quota or drain failure stops instrumented work with the original cause;
cleanup failures are secondary. Known budget/history/fold effects remain, and
missing telemetry never means no effect or complete recovery.

Acceptance is focused local0-frame evidence: disabled exports and identity drift,
quota admission before a protected claim, committed replay and fatal post-effect
write failure with real SQLite/FakeRuntime, actual local bounded native-byte
capture, and error preservation. No real learner/model/provider/auth/game frames,
canonical reservation, broad suite, Pi adoption or production study is qualified.
