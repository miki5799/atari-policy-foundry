# Agent handoff probe

1. Use `main` as the canonical entry for coordination and common-core work.
   Read `PROJECT_STATE.md` first, then `AGENT_START.md`. To prepare a supported
   run, select a configuration and use `tools/run.py` to inspect or export
   it. Normal starts use an immutable snapshot of committed local `main`.
   [Onboarding](../AGENTS.md) · [Session workflow](../AGENT_START.md#normal-development) ·
   [Run configuration](RUN_CONFIGURATION.md) · [Run storage](RUN_STORAGE.md)

2. Review, development and coordination can take place in other checkouts.
   Inspecting or exporting a configuration leaves seed allocation, game
   execution and model calls untouched. An actual run requires separate
   authorization and the designated local research machine. The
   `tools/run.py start` command reserves and executes immediately.
   [Local execution](../CONTRIBUTING.md#local-execution) ·
   [Session workflow](../AGENT_START.md#normal-development) ·
   [Run lifecycle](RUN_STORAGE.md#registry-and-directory)

3. Read current project state and research decisions in `PROJECT_STATE.md`
   on `main`. Use historical run records, launch descriptions and exported
   statuses only as dated evidence. Verify process status against current
   local evidence and follow the current authorized workflow for new starts.
   [Current project state](../PROJECT_STATE.md) ·
   [Historical evidence](../AGENT_START.md#research-and-historical-evidence)
