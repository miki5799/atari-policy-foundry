# Runtime dead-code cleanup — 6 November 2026

Baseline: local main `b2b52ba81f3fba652a30414717c12fe99662410e`.
Implementation: `work/runtime-dead-code-cleanup`, integrated into local main.

## Removed

- `src/jaxatari_harness/public_tools/`: unused second implementation of exported
  environment/instrument/repair/hypothesis clients. Capsules already use the
  shared templates. Behavior tests now import actual exported capsule modules.
- `src/jaxatari_harness/folds.py`: unreferenced duplicate of the panel state
  machine. Production code already uses `contracts/panels.py`; classic parity
  tests read immutable Git source objects, not this duplicate.
- Schema-1 internal finalevaluation branches in `AutonomousRun` and `SearchRun`,
  their evaluator constructor arguments, autonomous final-seed validation and
  search F-fold plumbing. The supported starter already ends learning at freeze
  and uses `assessments` for independent final evaluation. Candidate generation,
  feedback, A/V measurements, private selection and opportunity accounting stay.
- Unused Python context projection and voluntary-journal prompt appender. The
  actual OpenCode JavaScript projection and composed RUN.md resources remain;
  tests exercise those directly against their pinned source.
- Legacy information-config/source-closure wrappers and prompt generator, unused
  native/Pi telemetry importers, a duplicate archive permission helper, a scoring
  presentation wrapper and unused imports. Telemetry reconstruction, archival,
  final scoring and historical result readers remain available.

Removed APIs have no supported launcher/CLI consumers. Historical source
snapshots, manifests, archived implementations and existing result bytes are not
edited or deleted. No backwards-compatibility shim replaces the removed code.

## Preserved completion semantics

The retained common learning-result branch now carries two completion details
that were stranded in its old sibling: verified held finish is `ready_stopped`
rather than a failed learner solely because its owned process was stopped;
journal acceptance evidence and unaccepted-fallback limitations remain visible.
The same learning-result implementation serves all internal assembly fixtures.
No internal learner object owns a final evaluator or allocates final starts.

## Validation

[CHECKS.json](CHECKS.json) records the affected groups. Seventy-two distinct test
cases are covered across focused runs and targeted repairs, rather than claimed
as a single repeated full-suite run. Initial stale fixtures/import expectations
were corrected; a mistakenly removed live `hashlib` import was restored after
information-boundary tests detected it. Every failing case passed on follow-up.

Coverage includes all 105 retained method declarations and 97 original capsule
hash sets, committed-main snapshots and fixed packages, synthetic autonomous and
S/R lifecycles, completion gates, held finish, accepted-policy freeze, generated
public tools, context/prompt parity, common independent evaluation, historical
readers, archival and occupied seed claims. New independent-evaluation tests
reject runtime/policy drift and retain the consumed seed allocations.

Static checks find no unresolved global names or unused top-level imports in
runtime modules (excluding explicit package exports). A conservative import
reachability check from all tools finds only three non-imported executable
modules: the package CLI, exported OpenCode public bridge and subprocess policy
worker; these are entry points, not dead modules. `git diff --check` passes.

Checks use disposable repositories/registries, synthetic environments/learners,
inert CLI/process fixtures and mocked transport. No real model, game, policy
evaluation, seed allocation, upload or active-process change is authorized or
performed by this maintenance. Production registry/index and historical results
are untouched. This is implementation evidence, not scientific qualification.
