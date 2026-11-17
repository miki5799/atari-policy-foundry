# A selectable local A3.2 foundation revision

`jaxatari-baseline-A3.2-foundation.1` combines the accepted bounded-storage and
private-session/recovery implementation at `4827d46` with the accepted bounded
raw-return component at `0e7c8b3`. It is a new source choice for future explicitly
contracted local studies. It does not revise an existing run, the prepared pilot,
a historical result or another Foundry family. Main remains the coordination
entry point; the branch carries its routing in AGENT_START and PROJECT_STATE.

## Composition and execution boundaries

The existing storage component remains `a3.2-bounded-storage.1`, with
`foundry-bounded-storage-v1` profiles, durable broker state
`a3.2-durable-storage-v1`, compressed lossless receipts and explicit quotas. The
storage codec/profile, durable ledger/history, private session and process-tree
implementation are byte-identical to the accepted base (see LINEAGE.json).
The storage source closure now also binds evaluations/result/scoring, because
responses cross that boundary. These are coupled production hashes, not a new
storage codec or an enlarged durability claim.

The scoring helper and legacy result helper are byte-identical to `0e7c8b3`.
The consumer contract remains `jaxatari-bounded-raw-return-v1`: unmodified raw
return through natural termination or the entire common frame horizon. Natural
and horizon endings are equally eligible. The complete primary is the mean over
all typed predeclared panel starts. Technical/operational prefixes stay visible
and make it unavailable; they are not deleted or promoted through a fallback.
Reporting/cleanup errors remain separate from valid gameplay. No survival bonus,
automatic restart/retry or restriction on legitimate reward-maximizing sacrifice
is introduced. This removes an eligibility incentive in the evaluation rule; it
does not prove changed learner behavior or improved performance.

Every new export requires both contracts and the exact foundation scaffold name.
Passing `bounded_storage=False`, omitting either contract, changing its semantics
or changing coupled source bytes is rejected. The optional-storage choice on the
older branch stays available only under that older source. The CLI's
`--bounded-storage` spelling remains an accepted compatibility flag; storage is
always selected on this revision.

Config, registry declaration and freeze use one validated `CONTRACT_FIELDS`
composition. The reservation copies config; Supervisor checks both component
contracts and scaffold revision against it before private state/Auth preparation.
The actual start path retains disk admission before Auth, registry mutation and
output creation, a clean source requirement and detached source snapshot.
Runtime-before/after identity contains both components and the trusted runtime,
sensors, policy worker, public capsule templates and game files. A later real
run must still freeze source, CLI/Python/runtime, capsule and its reserved panel.
See CONSUMER_HANDOFF.json for additive fields; no separate result exporter or
Dashboard source is changed by this integration.

Default future configuration is100K learning native frames,7200s operational
safety, four final starts with200K native frames per episode (Kangaroo sticky0
retains its explicit one-start exception). Config supports at most1M learning
frames per learner, at most1M final frames over the declared panel, and no
unstated auto-extension. These are disabled-export defaults, not an authorized
study/allocation or a change to the prepared journal pilot.

## Focused qualification and reproduced outcomes

From this checkout, with system Python and no JAX import:

```sh
python3 research/jaxatari/scaffolds/context_maintenance_checks/check_foundation_revision.py --output research/jaxatari/analyses/foundation-revision-20261015/COMBINED_CHECKS.json
python3 research/jaxatari/scaffolds/common/check_scoring_revision.py --output research/jaxatari/analyses/foundation-revision-20261015/SCORING_CHECKS.json
```

The first check runs the actual sanitized exporter and resource/start gates,
loads the actual Supervisor with explicit synthetic dependencies, and runs the
actual Broker/Experiments/SQLite ledger/receipt/recovery path with an arithmetic
Runtime. It checks:

- Both declarations and hashes survive export. Five malformed config cases and
  three temporary synthetic reservation conflicts fail before Auth or private
  state. Disk denial in the actual start function precedes Auth/allocation.
- The actual registry/freeze code uses the same validated composition. The
  trusted source identity includes both components and detects simulated drift.
  Freeze wiring is checked structurally; the whole learner/freeze lifecycle is
  not executed.
- Natural100 plus full-horizon500 yields primary300. A downstream reporting
  exception preserves300 and is reported separately. Closing twice preserves
  every budget dimension. Recovery and same-ID receipt replay preserve the
  result and fold consumption without additional synthetic steps.
- A reply-encoding quota failure after those two synthetic episodes rolls back
  public history and poisons the process. Recovery retains16 charged,16
  execution-observed,0 completed,16 uncertain and0 public synthetic frames;
  validation-a stays consumed. Its interrupted response has no primary score,
  and replay executes zero synthetic steps.

The second check repeats the narrow scoring counterexamples through actual pure
functions/export and verbatim production adapters with explicit synthetic
substitutes: equal/better horizon performance has equal eligibility to early
natural game-over; a short guard or9000-reward technical prefix is ineligible;
a legitimate600-return sacrifice stays eligible; complete mixed panel300 vs
incomplete primary null; reporting failure retains the complete primary.
The new composition required adding the accepted async stored-result `jobs`
fixture field; the production stored-result path remains intact.

The initial combined fixture used an unresolved macOS temporary path; the broker
correctly rejected its mailbox boundary before execution. The fixture now uses
its resolved path. Neither that fixture correction nor the async fixture
correction changed a production gate. Final passing captures are in the two
JSON files, with exact source byte hashes. Arithmetic counters are synthetic;
all actual game frames, providers, Auth inspections and real reservations are0.

## Preserved evidence and remaining work

The original storage capacity captures, hardkill/session/recovery results and
scoring/consumer captures keep their own source pins and scopes. They are not
rerun or relabeled as qualification of this combined revision. This integration
checks the newly coupled boundaries; it does not repeat the1M capacity test,
real local CLI hardkill fixture or a runtime/game evaluation.

The accepted base still fails closed for an unqualified naturally exited learner
root. The separate O17 natural-cleanup work and the O18 writer are deliberately
absent. Controlled Broker receipt recovery is not automatic production CLI
resume, arbitrary RAM/native checkpointing or lossless recovery of every in-flight
operation. Disk admission is a current free-space check, not a filesystem/global
resource reservation. Quotas and operational safety may stop learning first.

No provider request, credential access/copy, independent learner, new policy,
actual simulator frame, canonical seed reservation, deploy or push occurred.
O20's productive inference qualification, scientifically useful start variation,
independent learner comparison, later O17/O18 integration, and a new predeclared
study/pilot contract remain open. Selecting this source requires Root review;
local composition evidence does not establish scientific or production fitness.
