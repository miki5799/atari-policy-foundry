# Atari research coordination

`main` is the canonical starting point for a new session. Read
[AGENTS.md](AGENTS.md), then [PROJECT_STATE.md](PROJECT_STATE.md).
Codex and Claude Code share the same onboarding; `CLAUDE.md` points to it.

Our main direction is reproducible agentic discovery: inspect failures and
missed opportunities, revise perception/state/dynamics/policy code, test cheaply,
retain cumulative improvements, and validate the resulting policy end-to-end.
Compare independent runs under a common budget before adding a general framework.

The repository preserves several implementations on separate branches. The
runtime and policies currently present on main are an older snapshot, not a
combined or recommended baseline. Follow the [branch map](consolidation/README.md)
to the appropriate implementation. The original Seaquest checkout remains
available for existing Claude Code sessions.

- [Current results, priorities and next work](PROJECT_STATE.md)
- [Session routing](AGENT_START.md) and [prompt templates](RUN_PROMPT.md)
- [Canonical branch map](consolidation/README.md) and [consumed panels](consolidation/CONSUMED_PANELS.json)
- [Historical port fidelity](PORTING.md) and [object-run guide](docs/OBJECT_RUN_GUIDE.md)

Coordination agents can read the full history. Independent discovery agents
receive only their sanitized starting capsules in fresh contexts.
