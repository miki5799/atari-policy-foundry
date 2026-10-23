# JAXAtari core consolidation — first implementation

Approved decisions (19 October 2026): preserve method contracts as named
profiles, not every historical CLI/layout/continuation; expose qualified named
combinations; keep historical special rules separate from corrected new profiles;
use src/jaxatari_harness with configs/scaffolds and configs/experiments.

Main stays the coordination checkout. This work belongs to
work/jaxatari-core-consolidation-20261019, based on 393103ab. The full inventory is
main:research/jaxatari/coordination/scaffold-porting-matrix-20261019/MATRIX.md.
Latest paper methods have no canonical-method priority. Worktrees are development
infrastructure. Resume and additional-learning continuations are not new method
requirements. No original Foundry is merged or archived.

## Implemented slice

Two first profiles bind Frostbite to A2@ae47b81d815d35fda7899e4dd7ea9b35e62e1ce1
and v4.1.2@8076d878afac0b2b0fd94cd443bf46dfef293943. They use one Broker,
Experiments/history engine, asynchronous Evaluations scheduler, parameterized
Runtime, policy process, capsule exporter and autonomous lifecycle. This is not
a dispatcher to two complete historical implementations.

A2 preserves protected validation-a/b folds, sticky .25, synchronous evaluation,
public history without checkpoint APIs, retained jobs/release and strict
single-file Policy()/integer actions. v4.1.2 preserves its reusable pool, sticky0,
checkpoint/restore, persisted jobs, packed bundles and richer policy interface.
Public tools/docs are exact source exports (6 vs 15 files), including rich
instrument and repair clients. Frozen policy, historical completed-return
aggregation and additional A2 natural/HNS fields remain explicit.

CodexBackend preserves the original tool sandbox launch contract; its preflight
runs before the learning clock. Explicit executables are hashed, no moving
Desktop binary is assumed. Only the owned subprocess group is terminated; this
is not proof that arbitrary detached writers ended. No automatic archival was
added. Selected source/assets/package/interpreter identity is checked at
learning/final boundaries; it is not a complete OS/dependency-file freeze.

## Entry point and current restriction

Read-only:

    python3 tools/run_core.py inspect a2-frostbite-source-v1 --model gpt-6.1-sol --reasoning-effort xhigh
    python3 tools/run_core.py inspect v412-frostbite-source-v1 --model gpt-6.1-sol --reasoning-effort xhigh

The reserve/execute subcommands are wired to the existing central storage and
exclusive registry namespace. They refuse until this exact clean commit is
installed under .local/jaxatari/sources and selected as the common starter's
core route. Missing registries are never initialized. Failed reservations remain
consumed. Existing productive routes were not changed. No command was used to
reserve or execute a real run during this implementation.

Both profiles are marked development-assembly-not-production-qualified. The
first slice is Frostbite; the remaining matrix/game bindings are not claimed
ported. configs/experiments is reserved for later study recipes.

## Targeted evidence

25 focused checks passed across these files, run only when their new behavior
or direct integration changed:

- test_initial_contracts.py (2): immutable recipes and lifecycle ordering.
- test_shared_broker.py (3): public gates/accounting, protected sync history,
  public A2 preflight errors.
- test_evaluation_profiles.py (4): fold claim order, job quota/retention and wire fields.
- test_policy_contracts.py (6): actual Seatbelt workers plus strict/rich freeze.
- test_capsules.py (1): exact pinned prepare exports and capsule isolation.
- test_runtime_profile_dynamics.py (1): synthetic JAX kernel parity with both sources.
- test_autonomous_assembly.py (2): shared full assembly with synthetic backend,
  runtime and final evaluator; final budget after closure settlement.
- test_final_scoring.py (2): guard inclusion and additional conditional A2 metrics.
- test_preparation.py (1): isolated fixture registry, no missing-registry creation,
  no ID reuse, and changed recipe rejection.
- test_final_process_failures.py (1): timeout prefix and absent terminal result.
- test_codex_backend.py (2): mocked launch, deadline/error cleanup, executable change.

No Atari frames or model inferences. Synthetic assembly proves integration of
these interfaces, not productive model/game qualification. Policy tests used
actual sandboxed trivial Python workers; other execution checks used fixtures.
The first test invocation used the wrong directory; two fixture checks initially
used macOS /var aliases and were corrected to canonical paths. Relevant checks
then passed. No broad suite was run.

## Remaining acceptance work

The first two assemblies are implemented; Step 1/2 as a whole is not yet fully
accepted. Before installing a productive successor: review complete launcher /
prepared-run integration and perform
only the minimal real end-to-end qualification needed for changed boundaries.
No large learning series is required. Additional profile dimensions and remaining
matrix variants belong to later ports; not every combination is supported.

The live session plan is /tmp/jaxatari-konsolidierung/ARBEITSPLAN.md. It is a
working aid, not the durable source of verification evidence.

## Declarative catalog follow-up

The catalog now binds local profile filenames to exact historical source pins.
Capsules read their declared public-file sets and retain provenance/hash checks;
the existing exact-export parity check passed after this refactor. Resolution
rejects unimplemented execution contracts and inconsistent API/policy/panel/tool
combinations before any reservation. Two focused catalog/contract checks passed.
Adding an entry alone does not qualify a backend or method. Later agent ports
remain separate until their consumers and named profiles are integrated.

Launcher integration review found and corrected a concrete venv-path defect:
reservation must retain the selected Python path, not replace it with the resolved
base executable. The resolved target and bytes are separately pinned. The focused
fixture reservation test passes with a symlinked interpreter and rejects a changed
target even with identical bytes. This supersedes its earlier fixture evidence.
No real model/game qualification has been performed; production remains unchanged.

## Shared panel and completion contracts

A2 and v4.1.2 now declare panel capacities/prerequisites and completion rules.
The common Broker uses DevelopmentPanels, and AutonomousRun validates declared
research gates before freeze. Final-panel disjointness covers every declared
protected panel. The A2 public capability filter is selected by public_api,
not by whether a method has protected panels. Later classic methods can retain
their richer tools without inheriting A2 restrictions.

The classic contract module preserves the pinned v4/v4.1/v4.2/v5/v5.1/v5.1.2/
v5.2 panel and STOP distinctions; per-source provenance is in contracts/PROVENANCE.json.
Five source-parity/gate checks were performed by the porting agent. Integration
reran nine affected assembly/Broker/evaluation checks, all passing, and one new
check proves missing required folds prevent freeze and final evaluation.
This does not yet qualify or register the remaining classic profiles.

## Six integrated development profiles

The catalog now also contains classic v4/early-v4.1 and v4.1.3 Discovery /
v4.1.4 Hypotheses, each bound to Frostbite and exact source-exported public
assets. All six profiles pass the common synthetic Broker/lifecycle assembly.
Classic source comparison confirms strict Policy()/integer actions, matching
Frostbite dynamics and completed-return scoring. Classic probe, decision wire
fields and optional sticky reseeding preserve the source interfaces. v4.1.4
selects its exact per-million-frame history-capacity rule.

Classic profiles enforce the configured upstream commit before learning, freeze
research artifacts beside the policy, and preserve the historical post-final
identity-drift classification as completed_with_limitations. Source identity and
artifact manifests remain available. Public prediction scoring stays in the
historical capsule client; no invented prediction RPC was added.

New focused evidence: two Discovery/Hypotheses raw/export parity checks; one
classic raw/export parity check; three session/restore/capacity checks (including
pinned-source differential traces); one probe/accounting check; expanded six-
profile assembly including frozen artifacts; one upstream-gate/identity-drift
check. These are synthetic or source-extraction checks, not real model/game
qualification. Earlier first-two-profile sections retain their original scope.

Importable Discovery/Hypotheses client ports and OpenCode shell/native adapters
are preserved with source provenance. OpenCode factory/adapter tests passed
(three/five respectively), but no OpenCode named profile or productive route is
enabled. Journal lifecycle hooks and remaining full-matrix ports remain open.

## Natural control and backend-neutral launch

Ten development profiles are registered: previous six plus v4.2/v5/v5.1.2/v5.2
Frostbite. Declared natural startup preserves direct native seeds, independently
sampled repeat-four NOOPs, discarded startup rewards, partial termination and
policy decision guards. Broker/session/sync/async startup charging reserves before
reset, settles actual work and retains reservations on failure. Natural scoring
keeps distinct v5/v512/v52 IQM predicates and excludes censored guard returns.
Exact source hashes: src/jaxatari_harness/NATURAL_PROVENANCE.json.

Three source-differential runtime/scoring checks, two exact capsule checks,
three startup-accounting checks and one three-profile synthetic lifecycle check
passed. No Atari frames, model calls or authoritative reservations. Productive
routing and full qualification remain pending.

The starter now calls the backend factory. Reservations name backend and learner
executable; --learner accepts --codex as an alias and preserves venv identity.
The updated isolated reservation check passed. No OpenCode profile enabled yet.
Retained evaluation jobs are now independent of protected panels, as required
by v3. One new retained-pool check and four affected existing checks passed;
the first invocation required updating old fixtures for profile/reset_runtime.
Minimal v1/v2 capability ports are source-tested but not enabled profiles yet.
v3 profiles are prepared separately; remaining A-family work is ongoing.

Legacy minimal snapshots are now mixed into the common Runtime; forked runtimes
have independent handle registries. Three agent source-parity checks and one
actual shared-class synthetic fork check passed (no native game constructed).
Minimal capability dispatch/profile integration remains pending. Exact v3/v301/
v302 profiles/capsules are saved but not yet catalog-enabled; their two source-
export checks passed. These prepared components are not complete method ports.

## Minimal/session and A-family integration

Nineteen Frostbite development profiles are now registered. Minimal v1/dense/v2
use their isolated capability dispatch: only status/evaluate/probe, exact bounded
windows and source-specific preflight. Three-profile shared lifecycle and public
API refusal checks passed. Three source/export/sensor checks cover their capsules.
The historical launcher/worker qualifications still require real acceptance.

v3/v301/v302 now share Broker/lifecycle with reusable seeds, source wire fields,
256/256/512 MiB history and explicit sync-only/async capabilities. Two focused
integration checks cover all three assemblies, public limits, no protected-fold
wire metadata, retained async results and explicit release. Exact source-export
checks were already recorded for the prepared components.

A/A3/A31 now share the core. A removes history/history_page recursively and rejects
history requests; A3 retains public history, and A31 retains its20M-frame/5M-final-
decision budgets. A's absent HNS-reference-status field remains absent. The new
three-profile assembly/gate check and changed A2 boundary check passed. Three
source-profile checks cover A-family inputs. A32 assets are prepared but excluded
from the catalog until its exact isolated-context adapter is integrated; recipe
validation rejects any unimplemented learner_context contract.

All checks above use source extraction or synthetic environments. No native game,
learner, seed reservation or production route was used/changed. Full game bindings,
remaining methods/backends/controllers and real qualification remain open.

## A3.2 isolated context

A32 is now the twentieth registered Frostbite development profile. Its explicit
context adapter enforces source CLI0.160.0, exact private model catalog/adapter
hashes, isolated CODEX_HOME and source flags before sandbox preflight. Default
Codex behavior remains unchanged. Three mocked/source-parity adapter checks and
two existing adapter checks passed; the four-profile A-family assembly also
passed after admission. Read-only recipe resolution succeeds without credentials
or model calls. Actual version-dependent execution qualification remains open.
No synthetic check is a native model-launch claim.

### OpenCode profile integration and missing game adapters (19 October)

Two development-only OpenCode profiles (shell/native) now resolve alongside the
20 Codex profiles. They retain their exact original-v4 public capsules and
completion/panel contracts. Native transport checks the actual broker's public
RPC advertisement; journal hooks are absent until implemented. Reservation accepts
an explicitly selected OpenCode authentication file without reading credentials
into metadata. Production routes remain unchanged.

Two focused synthetic integration checks cover both profiles' common lifecycle
and the real native bridge -> shared broker asynchronous evaluation, history and
job release. The initial native fixture used an unresolved macOS temporary-path
alias; resolving that fixture path fixed the check. The affected check then
passed. Existing source profile checks and changed preparation fixture passed.
These checks do not qualify the real OpenCode executable or sandbox.

DonkeyKong and Asterix runtime/projection adapters are ported from exact matrix
sources. Three NumPy-only source/synthetic checks passed (no JAX/JIT/game launch).
Game-profile admission, historical fixed final panels, native backend runtime
qualification, journal/Pi/controllers and final cutover remain pending.

### Enforced journal integration (19 October)

The explicit OpenCode journal capability now receives common broker evaluation
start/completion events and attaches receipts after successful public operations.
Acceptance closes non-research operations; research context remains readable.
The lifecycle freezes verified durable accepted bytes, never the mutable current
policy. Without acceptance it preserves the source's eligible-current-policy
fallback and marks evaluation descriptive_contract_failure/completed_with_limitations,
without adding v4 prose/STOP or exit-code gates. Private ledger/certificate hashes
are retained when present. OpenCode allows the source's 0.5-second response delivery
grace, then stops its owned learner using the existing cleanup path; acceptance
is not labeled a deadline timeout.

Evidence: two synthetic broker/lifecycle checks (actual protected measurements,
receipt hash/order, acceptance closure, mutated current policy, unaccepted nonzero
exit fallback), one mocked OpenCode acceptance/cleanup check, and the affected
single-file byte-preservation check passed. Four source/pure journal component
checks had already passed. No game, SDK or model was launched. Empty journal
activity need not produce a ledger file, matching the source.

Journal profiles/context variants are not yet catalog-admitted; full source
profile and integrated-context port work remains underway. This component wave
is not production qualification or completion of the full consolidation matrix.

### Source-specific game bindings (19 October)

The catalog now contains99 development profiles:77 additional exporter-supported
fresh-panel bindings join22 Frostbite parents. All84 generated bindings have exact
source assets/configuration and source-export comparison evidence in
configs/scaffolds/bindings/game-profile-bindings-20261019.json. Seven Kangaroo
historical fixed-[0] bindings are retained but explicitly rejected by the resolver
until reservation support exists. Eleven source game configs excluded by their
own exporter are not invented as supported combinations. Asterix belongs to a
later source branch and is not inserted into these earlier families.

Both agent source/export tests passed. Root checked resolution of all77 newly
admitted profiles and rejection of all7 fixed-panel profiles. Existing bounded
sensor/source evidence is reused; there was no repeated game/JAX/model execution.
The profile count is not matrix completion: later game-specific source branches,
Foundation/resource variants, Pi/journal/controllers and productive qualification
still require integration. Production routing remains unchanged.

### Three journal context treatments admitted (19 October)

OpenCode integrated-journal, full and compact profiles are registered separately
(102 development profiles total). Integrated reproduces the original dynamic
system-context refresh after tools and before compaction; full/compact retain the
later immutable tool-result snapshots. The resolver requires the exact enforced
journal RPC/completion/failure composition and native transport. It does not turn
legacy OpenCode or voluntary Foundation instructions into enforced journals.
Original source hashes remain in provenance; integrated-context source/ported
hashes are appended as a separate delta.

Source profile checks and pure Node/mocked context checks passed. Root exercised
all three registered recipes through the shared synthetic lifecycle, both accepted
and unaccepted, checked actual broker journal advertisement and exact frozen bytes.
No native backend/model/game qualification is implied. Foundation voluntary journal
and Pi profiles remain prepared pending their resource/storage/scoring and capsule
integration; productive routing remains unchanged.

### Pi reservation and backend factory (19 October)

The Pi adapter port, three prepared profiles (v1/events-v2/Foundation), explicit
SDK/sandbox/auth selections and common backend factory are connected. Reservation
inspects runtime/model identity before allocating seeds and stores it in private
reservation metadata, not in the reusable static profile. Prepare repeats the
identity comparison; conflicting inline identity is rejected. The sandbox binary
hash is pinned and checked when loading the reservation. Credentials are only an
explicit private source path; no implicit provider environment is imported.

A fixture registry check proved inspection failure leaves the registry unchanged
and successful selection reaches the factory. The affected mocked Pi lifecycle
check passed with identity supplied through reservation rather than the profile.
Agent source/metadata checks cover SDK/event pins and explicit private credential
provisioning. No actual SDK/provider/model/game was started. Pi profiles remain
unregistered pending capsule/default admission and Foundation composition support.

### Pi method admission and Foundation export/scoring boundaries (19 October)

Pi-v1 and events-v2 now resolve and complete the shared synthetic assembly with
actual broker hook checks (104 registered development profiles). Runtime/source
pins are verified before SDK metadata inspection and seed allocation; both a
wrong pin and incompatible inspected model leave the fixture registry unchanged.
Foundation Pi remains unregistered pending durable resource/termination support.

The shared capsule renderer is source-byte exact for Pi v1/events-v2 (15 files
each), Pi Foundation and voluntary-journal Foundation (6 files each), including
history/final tokens and storage/telemetry/journal appendices. Missing/ambiguous
export declarations fail before capsule creation. Four focused source/boundary
checks passed. No SDK inspection or real model/game was performed.

Foundation scoring now has exact pure source functions and an explicit common
evaluator connection. It receives the full reserved seed panel, never only rows
that returned. Post-evaluation runtime/policy identity is included before exposing
scoring.primary_mean. Missing starts or changed identity cannot yield the primary
mean; learner/reporting status stays separate. Six pure source-differential tests
and a common-evaluator boundary check passed; source learner status labels are
succeeded/failed/deadline_interrupted. Foundation profiles remain unadmitted;
these checks do not qualify their complete runtime/storage composition.

## Current research integration — 20 October 2026

The current transfer gate is a usable research environment, not historical matrix
completion. The shared resolver now includes autonomous Blind/Scalar/Trajectory
and independent/revision K4 search for King Kong, pinned to GPT-6.1-Sol/xhigh.
`tools/run_core.py inspect PROFILE --model gpt-6.1-sol --reasoning-effort xhigh`
is read-only. Reserve/execute remain blocked unless this exact clean source is
installed and deliberately routed; this is not yet a productive main cutover.

Current autonomous profiles use the common durable Broker with enforced
information projection, held finish and unchanged current-policy freeze. Source
learning/final limits remain distinct; verified owned stop is `ready_stopped`
while the actual process exit code remains recorded. Search reserves A2/V3/F2
atomically through the existing central registry, stores all four generation
slots under the central run, and selects only complete V panels with source tie
rules. Failed generation slots are not replaced.

Reader metadata is published after owned closure; bulk terminal JSON/JSONL is
streamed to gzip, restored logical bytes are verified, then originals removed.
Small control files stay plain. Reporting/archival errors do not rewrite the
scientific result. No host-wide process watcher is used. Historical data access
uses existing readers; historical replay and dormant backend/context variants
are not requirements for current adoption.

Focused evidence is in `tests/consolidation/test_current_*`,
`test_run_metadata.py`, `test_terminal.py`, and `test_terminal_archival.py`.
These use fixtures/mocked processes and do not establish native model/game
qualification. Existing real reader samples cover completed, failed/missing-result
and unavailable historical records without changing the authoritative registry.
**Completed on 20 October 2026:** three small real path checks, a denied-tool
failure case, common production routing and end-to-end readback. See
[acceptance evidence](../research/jaxatari/coordination/core-qualification-20261020/README.md).
No scientific cohort was restarted for this integration.

## Follow-up: runtime packaging and operational source ownership — 23 October 2026

The adopted research core remains available. The separately scoped
[implementation plan](../research/jaxatari/coordination/runtime-packaging-20261023/PLAN.md)
now covers operational source integration, minimal installation/checkout contents
and a historical compatibility assessment. Its [shared status](../research/jaxatari/coordination/runtime-packaging-20261023/STATUS.md)
is authoritative for this follow-up. Checkout cleanup is excluded. Onboarding
instructions are changed only at the final user-agreed documentation stage.
