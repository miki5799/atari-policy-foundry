# Start a session

Read [AGENTS.md](AGENTS.md) and [PROJECT_STATE.md](PROJECT_STATE.md) first.
A normal session here is a coordinator or a continuation, not an independent
research replicate. Resolve the requested task using the following routes.

| Task | Starting point |
|---|---|
| Overview, planning, consolidation, maintenance | `main`; inspect relevant branches and histories as needed |
| Continue an existing policy | Its implementation branch from PROJECT_STATE.md; pin the base, inherited evidence and observation/clone contract |
| Prepare independent discovery | Coordinator uses `research/reproducible-discovery-2026-09-07` to export sanitized capsules |
| Execute independent discovery | Fresh context in an exported capsule; only its instructions, allowed inputs, seeds and common budget |

For object-policy continuation, read [docs/OBJECT_RUN_GUIDE.md](docs/OBJECT_RUN_GUIDE.md).
For an RGB discovery batch, use the research branch's `research/discovery/OPERATIONS.md`
and `EXECUTION_PROMPT.md`. Do not copy object-policy permissions into RGB runs.

Before any claimed fresh result, consult main's
[panel ledger](consolidation/CONSUMED_PANELS.json) and subsequent reservations,
verify the selected evaluation path, and pin dependencies. The legacy
`arcade.promote` on main hashes only the entrypoint and records use after the
run; its status is branch-local. The Seaquest validation branch has a stronger
isolated wrapper. No global runtime upgrade was implied by consolidation.

Use [RUN_PROMPT.md](RUN_PROMPT.md) for session templates. Do not automatically
branch experiments from main or assume an environment directory is empty.

## Storage routing after 14 September 2026

For new OpenCode/reimagined runs, start from storage-retention-20260914@590c506
and freshly prepare/freeze the capsule and runtime; omit --output to use the central
run store. Read research/jaxatari/coordination/storage-retention-20260914/README.md.
Other versioned scaffolds need an explicit forward port or historical storage choice;
never silently swap the implementation in a previously frozen run. Main remains the
coordination entry point, not the current runtime implementation.

Large legacy artifacts may now be in RUN_ROOT/.retention/manifest.json and its ZIPs.
Use the implementation branch's storage.py/evidence_reader.py, or restore original
paths before running a legacy analysis. Preserve archives with their manifests and
consult the consumed-panel ledger even when an original raw path is absent.

For future deterministic Kangaroo finals without sticky actions and without
random startup NOOPs, use exactly [0] on the updated canonical scaffold heads
listed in research/jaxatari/analyses/kangaroo-final-seed-policy-20261005/branches.json.
This explicitly reserved per-run deterministic-trajectory exception may overlap
the development pool; it does not provide fresh held-out evidence or release any
historical consumed seeds. No scaffold version bump. v5 random-NOOP variants
retain their original panels pending clarification; their seeds vary starts.
