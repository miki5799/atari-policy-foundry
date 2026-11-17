# O13 four-case live Root controller

This is a disabled, trusted coordinator component, not a learner tool or an
allocation service. Current Main routing and local-tests-only restrictions take
precedence over this older v412 family. No execution, reservation or authority is
created by publishing this source. Collector47d, the qualified9353 adapter and
all historical qualification files remain unchanged.

## Selected source and interface

The leaf source is exactly `47dfea900c668865ccde4c707f4f4a5cf0b669a6`.
The adapter has SHA256
`002db924be3ba5226669684d1906fda96ec572ae494fa85cf56d1e8754c5a895`;
its six existing runtime files retain the9353 bytes and0e38 qualification.
The three new runtime files are `controller.py`, `cost_receipt.py` and this
contract. Their actual clean committed HEAD and absolute-path SHA256 map are
`authority.root_controller`; every file also belongs to `runtime_freeze.files`.
Advancing an evidence commit changes the declared HEAD, never silently the
historical qualification scope.

The default invocation reports disabled preparation. The only selected modes
are `--check` and `--execute-series`, with explicit `--binding`, `--reservation`,
`--runtime-freeze`, `--authority`, `--authority-sha256`. Paths are absolute. The
venv Python invocation is retained, with `-I -B`; resolving its binary is a
separate freeze check. `--check` reads bounded metadata and source identities;
it creates no claim and does not assert that the full loading gate ran.

Authority retains the existing adapter schema and adds `root_controller`,
`root_series_record_root` and `root_series_claim_path`. Record and claim parents
must already exist outside the leaf output. Root supplies the original four
case indices, maximum65536 frames, identical output paths and original absolute
`series_started_unix`/`series_deadline_unix = started +600`. The separate Root
must actually verify canonical committed Main/Registry allocation and consume
the declared reused-development reservation before invocation. JSON statements
are not a proof of those operations. No Registry mutation occurs here.

## One live loop

An exclusive, nonreplaceable series claim must finish writing before any child
launch. Its existence prevents a second invocation even if the first process
failed before its first child. There is no per-case execution mode, retry,
restart or recovery from existing positive Root receipts. Claims and all
partial outputs remain terminal evidence; Root does not repair them.

The single live process starts exactly the four fixed adapter children in
order. It waits for the actual owned adapter exit, writes and reads back a
separate cost receipt, requires a verified prefix with zero pending frames,
rereads the actual candidate/Outer/result/Collector-stdout-ACK/postfreeze bytes,
and reapplies the existing positive completion predicate. Only then does the
actual Root writer create the fixed case ROOT_COMMIT and confirm its returned
hash against readback. The next child is reachable only after all these steps
return in this same live loop. An after-write exception prevents a successor
even when positive bytes already exist. No persisted marker authorizes reentry.

The adapter retains its unchanged full raw-loading/alias/source before/after
gates and known evaluator/worker120s supervision. The controller refuses a new
child unless the full120s bound fits the original600s deadline. It adds no
600s kill that could interrupt the in-progress qualified native supervisor.
Post-effect metadata may finish after the wall deadline. A failure or unknown
exit stops the series; a known owned child already started is waited for. This
does not qualify arbitrary detached lineage, a killed Root coordinator, or a
universal I/O guarantee. The Root invocation environment and canonical files
remain the trusted coordinator's responsibility.

## Passive costs and failures

`case-<index>-COST.json` uses `o13-root-case-cost-v1`: index, exact leaf source,
authority hash, `adapter_launch_attempted`, separate `adapter_exit_code` and
`collector_exit_code`, raw references, accounting, elapsed seconds and errors.
The four raw keys are `outer`, `result`, `progress`, `stdout_ack`; a reference is
exactly `{path,sha256,bytes}` or null. The ACK is the entire final Collector JSON
stdout, not a last-line search. Empty stdout is bound as zero bytes and is no
ACK. Known Collector exit is `raw.outer.evaluator_exit_code`; it need not equal
the adapter exit, which may fail later at a metadata boundary.

All four accounting fields are `charged_native_frames`,
`observed_native_frames`, `completed_native_frames`, and
`uncertain_native_frames_upper_bound`:

- `unstarted-no-launch`: Root control flow did not enter Popen; all four zero,
  raw references and exits null. This is no independent OS absence proof.
- `started-verified-prefix`: exact source/case and known PG closure, complete
  newline-terminated alternating before/after progress, consistent optional
  result/ACK. The observed/completed prefix is the after-step total; a final
  admitted but unreturned repeat contributes conservative pending4 to charge
  and uncertainty. Returned steps add1..4, with total<=16384 and<=4096 decisions.
- `started-unverifiable`: conservative16384 charged/uncertain, observed and
  completed null. Partial readable evidence is retained. It is never upgraded
  merely from a producer's declared number. A Popen exception after entry is
  conservatively in this class even when actual child creation is ambiguous.

`OPERATION_COSTS.json` uses `o13-root-operation-costs-v1` with exactly four slots,
each status identical to its hash-bound cost receipt. Optional series timing
references the actual Root terminal receipt's canonical `elapsed_seconds` field
as `series.outer_elapsed_seconds`. Outer elapsed includes setup/JIT,
reporting and closure; it is not skill CPU. A missing or failed cost write is
not padded with zero and is never automatically retried. Prefix cost validity
does not make a failed episode's return eligible.

Original exceptions remain primary; later waits/cost/reporting failures add
notes and retained metadata when writable. A positive terminal file can precede
a later view/flush failure; actual controller exit and writer return remain
necessary, and no Root reentry is allowed. Initial claim-write failure may
leave claim bytes without a terminal report, but cannot start a child. These
are finite operational guarantees, not total host/disk or atomic-FS closure.

## Qualification boundary

New controller tests must be source-pinned before one separately authorized
metadata invocation. The proposed groups use fake Popen/exit handles and
synthetic bounded JSON/files only: four-case ordering and exclusive claim;
after-write Root failure and no successor; actual child failure plus reporting
failure preserving primary; strict prefix/pending/unknown/no-launch accounting;
candidate raw-byte rejection before successor. No real Popen, process snapshot,
Runtime/worker/SDK/CLI/model/auth/Registry/authority or game frames are involved.
Historical9353 five groups and original120s stall qualification are not rerun
or relabeled as a new joint suite. Actual Root freeze/allocation/native use
requires its separate later review and authorization.
