# O13 return-position reuse: source preparation contract

Revision `seaquest-return-skill-v1` is disabled, unallocated and unauthorized.
This is a continuation of one historical learner-authored skill, not independent
discovery. Current canonical main4900b94/AGENT_START was read when branching
from40786df. The base Runtime/Projection/Broker/evaluator/PolicyProcess/worker
remain unchanged in the v4.1.2 family. Source selection is Research6e0a01cd,
corrected bacdffb; independent proposal review edfc466.

## One factor and fixed question

The original frozen learner policy has exact SHA256 e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3.
The current-x bypass has SHA25648c1d5b2c30fe1431105e848be5fb924b3d7bca997959b92a6f06c394b2462a8.
Only the `return_position` body is replaced with `return x`; every source byte
outside that body, including signature/reset/tracker/action rules, remains exact.
`policy_identity()` derives that replacement using source offsets, not a
portable AST-dump claim, and never compiles or executes either policy.

Question: does the existing learner's patrol-aware return-column planning help
repeated low-oxygen/six-diver returns compared with current-x returning, with
the rest of the controller fixed? It can produce null, negative, inactive or
insufficient-situation findings; there is no outcome-based retuning or selection.
No O14 Shark repair, new harness, journal, generic skill framework, Pi or resume
intervention is included. Existing ability origin/search comes from the original
learner artifacts, not new coordinator discovery.

The only cases are original796, bypass796, bypass797, original797, where the
full seeds are100001796/100001797, already consumed diagnosed development starts.
Each fresh case uses one reset and up to4096 decisions/16384 actual native
frames; all four together at most65536. Repeat4, sticky0, startupNOOP0,
v4-split-first seed mapping, CPU, the selected Seaquest public projection and
the original v4.1.2 Seatbelt PolicyProcess remain fixed. Natural game-over stops
early without refill/restart. Confirmed1..3-frame terminal repeats count as
exact observed cost, not uncertainty. Per-worker request timeout remains2s;
case safety120s and one unchanged600s absolute series deadline are separate
operative bounds. A native call can block the inner timer: the separately
qualified outer Root supervisor remains required, and is not implemented here.

## Public observer, before any new result

Activation is source-reconstructed from the exact original Surface/cache/Lives
order. Player absence returns before HUD/Lives updates; every Lives change
clears Surface/cache; y<=46 clears return cache; y<=46 and oxygen>=63 clears
Surface. No extra stable IDs, velocity, native state or worker telemetry enters
the policy. The public worker still returns actions only.

Each activation observes at most256 already executed transitions, using their
after-States from input d through d+255. Success is public Player.y<=46,
OxygenBar>=63, CollectedDivers==0 before a life decrease. Each public before/
after Lives decrease counts, including a decrease after an earlier bonus.
Lives increase alone is not a loss. Missing Player/x0 hiding remain explicit
warning counts. Loss takes precedence over success in the same after-State.
No successful endpoint within256 means window_expired; open windows at the
case end are right_censored, with natural/horizon/technical reason retained.
Overlapping reconstructed invocations share a grouping identifier and are not
new independent tasks or learners.

Secondary, agreed with Research before its oracle/source pin: within the open
activation window, use only actual after-Samples with Player.y<=46, including
the first success sample, otherwise ending at loss/expiry/casecensor. There is
no additional oxygen or reconstructed Surface predicate. The public horizontal
AABB gap is `max(0, patrol.x-(player.x+player.width), player.x-(patrol.x+patrol.width))`.
Minimum uses visible Player/SurfaceSubmarine pairs only; absent patrol is a
separate sample count and minimum stays null/N/A if never visible. Player
absence is separately counted and contributes no gap. After action divergence,
events describe each own trajectory, not paired identical counterfactuals.

The independent historical oracle2c9979a/ORACLEe13cb551 is a fixed input to pure
checks:8/9 reconstructed activations,13 successes/3 losses/1 expiry. It was
derived without importing this observer/policy. It does not cover bonus,
missing Player or casecensor; synthetic public dictionaries cover those edges.
Historic utility from decision_return.json is not substituted for actual Return.

## Collector effects, errors and resource claims

`collector.py` imports only stdlib and this pure observer. Actual selected
Runtime/PolicyProcess imports are lazy behind explicit frozen-input verification
and an execute-case argument. Default operation is disabled. Root must still
provide actual reservation, canonical ledger, final source/loading/isolation/
outer-supervisor qualification and immutable authority. The collector does not
allocate or validate an actual shared registry/Rootclaim chain itself. Its
read-only listed-file gate must be wrapped by the eventual Root per-case loading
and authority gate; JSON attestation flags are not empirical isolation proofs.
No such binding, allocation, Authority or native execution is part of this work.

Each case exclusively claims its fixed directory. Leaf results always contain
`next_case_allowed=false`: this collector cannot create actual successor
authority. Before each later index, it requires a separate Root case-commit
receipt outside the leaf output, bound to the exact previous result bytes,
case/source/freeze identity, captured write acknowledgement, actual successful
child exit, known worker closure and post-source/loading evidence. Missing,
failed or unknown Root completion blocks a next case before Runtime import.
The external Rootclaim must prevent changing output roots or replaying a case.
Binding/output, source commit/clean checkout, actual original/bypass bytes,
control constants, original absolute deadline, reservation fields and listed
actual source/Python/native bytes are checked before real imports.

Confirmed decisions, frames and reward stay separate from an admitted step
without returned result. A durable before_step carries its maximum additional
repeat4; an unknown outcome remains pending with that conservative ceiling.
No refund, rollback, lossless remaining budget or zero unknown charge is claimed.
`charged_native_frames` stays null because this direct-runtime diagnostic does
not own the external Root ledger; confirmed cost plus pending upper bound and
reservation ceiling are available to its later authoritative accounting.

Only natural completion or exact4096/16384 decision/frame completion is eligible
for a complete bounded return. Short guards/operative prefixes remain incomplete.
A post-return deadline failure preserves observed gameplay but denies operative
eligibility. Once completed gameplay is confirmed within bounds, later observer/
trace/report/worker-close failure does not erase its bounded Return; reporting,
technical failure and closure are separate. Pair estimates require complete
eligible cases; no natural-only denominator or missing-case fill is used.

The first original exception survives explicit trace/progress stream close,
worker-close and result-write errors. Body exceptions are saved before stream
finalization, avoiding implicit context-manager replacement. Pure worker-close
failure is a technical/cleanup failure, not a reporting failure; valid gameplay
and its bounded Return remain separate. Extra error classes/phases are retained
as additional evidence/notes; a broken
result file emits a best-effort outer stderr terminal record with known cost and
pending scope. It cannot guarantee output on a wholly failed filesystem. A failed
or unknown worker close never permits a next case. The unchanged synchronous
PolicyProcess.close/wait boundary is a known worker stop, not a universal host
descendant closure claim. No automatic retry, fallback, replacement, extension,
private guards/finals or additional model/auth route exists.

The leaf final-ack boundary is deliberately narrow: a successful result file is
written as `technical_status=awaiting_root_commit`,
`reporting_status=pending_write_ack`, with no positive successor permission.
Only after the result writer (including close/fsync) returns and those actual
bytes are read back can RAM/stdout carry `leaf_result_write_acknowledged=true`
and their hash. A write/close/readback error leaves no affirmative leaf commit;
the original error is raised and the outer process must fail. A stored result
can remain pending even if its bytes are complete. Root must independently
capture the successful child exit and this ACK, known closure and postfreeze
before publishing its real case receipt. JSON fields/metadata schema checks
inside this leaf do not prove that Root actually did so. A failed/unknown Root
receipt write or exit cannot authorize a successor. No second positive marker
or universal filesystem/power-loss durability promise is introduced.

## First qualification, after a clean source pin

Run only `qualify_pure.py` once with the original pinned Python3.12.14 `-I -B`,
retaining stdout/stderr in a fresh ignored diagnostic directory. Exactly11
focused checks cover exact ablation; independent17-event public oracle readback;
Surface/cache/Lives/missing handling;256th-after success/expiry/casecensor;
bonus-then-loss and gap N/A; confirmed partial-repeat natural end; original
step exception plus close/resultwrite errors; confirmed gameplay plus close
failure/next-case refusal; confirmed gameplay plus observer reporting fault;
short guard and expired admission; fixed-pair null benefit versus missingness
and duplicate identity refusal. Factories are explicit canned JSON callbacks,
not policy execution or a production substitute. No JAX/PolicyProcess/native
module is loaded; module-table absence is checked. No SDK, auth, Registry,
Authority, reservation, native game or model call is authorized.

Independent peerreview and a separate Root decision precede any future actual
worker/native case. This source/pure stage does not satisfy the empirical O13
comparison by itself and does not assert skill utility or broad generalization.

## Narrow correction after the first source's peerreview

The11-case first pass remains on1834bac/evidence67478ec. Peer7539ead found
post-write optimistic-success, technical/cleanup/reporting classification and
implicit stream-close primary-error gaps. The additive corrected source is
pinned before running only `qualify_faults.py`: three affected cases for
after-write error/no successor including synthetic Rootreceipt schema readback
with failed-exit and changed-result-byte refusals; pure worker-close dimensions;
and step primary plus both stream-close errors. No actual authority is created by the
last canned fixture. The first11 checks are not repeated or claimed as a full
suite pass on the corrected source. Original policy/ablation/observer and family
Runtime/Worker bytes remain unchanged across this correction.
