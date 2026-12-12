# Agent instructions

Start with the [README](README.md); [CONTRIBUTING.md](CONTRIBUTING.md) covers the
development workflow. If an untracked `AGENTS.local.md` exists, read it too: it holds
machine-specific rules of the maintainer's installation.

Atari Policy Foundry studies how tools, information, feedback and budget shape a
coding agent's discovery of an executable game policy, and how that policy performs
under independent evaluation. The framework exists for that research question.

- Changes to what a learner can see or do, its budget, or how policies are evaluated
  are research decisions: make them explicit and raise them with the user. Everything
  else is infrastructure.
- Reuse maintained code from others where it fits (for example, game sensors start
  from JAXtari's native observation) and prefer the simplest change that works. Do not
  add checks, records or machinery for hypothetical use.
- Add a test only for behaviour that could break unnoticed and would distort results;
  behaviour exercised in ordinary runs needs none.
- Work happens on `dev` (or short-lived branches from it); `main` only receives
  release merges from `dev`.
- `docs/` describes the current system in present tense.
- A learner receives only its capsule and assigned conditions, never other runs'
  policies, findings or conversations. Never copy credentials into run records.
