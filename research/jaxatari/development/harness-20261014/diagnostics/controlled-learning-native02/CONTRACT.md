# Foundation controlled learning resume with cumulative telemetry

This is a new opt-in composition, proposed revision
`jaxatari-baseline-A3.2-foundation-controlled-learning.1`, based exactly on
Foundation telemetry source `9e4afc0452305f2cf712a25a36833309c4c8a6ac`.
`--controlled-resume` additionally requires explicit instrumentation. Existing
unselected Foundation and instrumented Foundation contracts stay available.
There is no automatic final-evaluation transition in this composition.

## Selected source and conflicts

The accepted O17 reference is native-qualified `db09e70`, plus separately tested
`a690521` (absolute deadline after broker restore, immediately before Popen) and
`920dda5` (exceptional cleanup retains the ownership tracker after root exit).
Only `production_resume.py`, its `natural_exit.py` dependency and the narrow
supervisor/prepare adapters are selected. No broad branch merge/cherry-pick,
Foundry family, Pi adapter or policy is imported.

The reference coordinator predates Foundation scoring and O18. Its raw append/w
native log handles and Broker factory omit telemetry quotas, so they cannot be
adopted unchanged. Foundation Broker/storage/durable/scoring behavior must remain;
its explicit telemetry arguments and bounded capture replace these legacy I/O
points. `learner_session.py`, `learner_runtime.py`, `process_tree.py`, storage and
durable source bytes match the selected reference and need no semantic port.

## Invariants

- Resume requires the original canonical run/config/reservation/register relation,
  exact frozen runtime/source/model/catalog/profile, private home and explicit UUID.
  Session receipt bytes, canonical native-history path and stopped-history hash/
  size remain pinned. No `--last`, session search, replacement home or copied auth.
- The predecessor must be the caller's original still-live owned Coordinator
  Popen, stopped through the qualified controlled tree protocol. Generation/owner
  hash CAS admits exactly one replacement before Broker/Popen. Previously observed
  identities are checked closed; arbitrary found dead owners/unknown orphans are
  refused. Natural completion does not authorize final evaluation.
- Original absolute wall deadline, learning-frame ledger, protected fold claims,
  public history and uncertainty survive. No fresh budgets, frames or allocation;
  downtime counts. Deadline is checked again after restore and file admission,
  immediately before native Popen. Ledger-known but uncheckpointed work remains
  uncertain and cannot be replayed as a success or automatically repeated.
- The same run identity keeps its telemetry budget.json, admitted slots, stream
  count and actual metadata bytes. New streams consume the original stream/event/
  byte ceilings and never refund lost leases. Native stdout/stderr append to their
  original canonical files with cumulative byte counters initialized from existing
  sizes, never truncation or a reset quota. Exhausted native output refuses start.
- Controlled stop seals metadata budget/log and native stdout/stderr prefix bytes
  with the old generation/session/authority. The next owner verifies that seal
  before CAS/work; original output cannot silently rotate, reset or be replaced.
  A coordinator hardkill can lose undrained pipe bytes or leave a partial JSON line;
  the old capture prefix remains explicitly interrupted/incomplete. Per-generation
  offsets separate newly observed bytes. No full native/provider trace is inferred.
- Capture/writer/quota errors poison broker/action/async gates; original cause and
  already known charge/history/folds remain. Cleanup never replaces a primary
  error. Partial admission/restore/start failures never mint a new eligible owner.
- Config, reservation, pre-auth/start, runtime and freeze closures bind the selected
  resume/ownership/capture/telemetry/hook sources. The learning-only branch returns
  for coordinator review and does not claim/reuse any final panel.

## Local qualification and boundaries

First perform source-gated Toy/SQLite/metadata/error checks: composition drift;
quota/byte cumulative reopen, exhausted quotas and changed prefixes before native
start; CAS winner/loser; absolute deadline after restore; same UUID/home/session
seal and protected-fold replay/uncertainty; sink/capture failure and exceptional
cleanup after root exit. No model, auth import, provider, game runtime, gameframe
or real reservation is needed for those checks.

Any new actual native CLI probe needs a committed source pin and bounded probe
plan sent to Root first. Only an authenticated-free loopback Fake model and
FakeRuntime can be proposed. Historic native evidence keeps its original source;
it is not automatically a proof of this new composition.

Disk admission is still a current-space check, not exclusive multi-run disk
reservation. Native session state, capsule/policy/final-answer artifacts remain
separate resources outside the named telemetry quotas. No total private-byte
closure, general orphan/natural process closure, complete provider usage or
lossless remaining-budget claim is made. O17 remains open beyond the concrete
local criteria actually evidenced.

Stopped metadata/native log and session-history seals use bounded 64KiB streaming
reads with file identity/length checks. Only telemetry files receive their
already declared ceilings; native session history has no new quota here. Small
budget JSON is read within its control ceiling and parsed/hashed from the same
bytes. Existing unresolved predecessor temporary files are preserved on EEXIST.
