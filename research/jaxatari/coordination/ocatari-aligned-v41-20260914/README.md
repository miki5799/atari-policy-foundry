# OCAtari-aligned JAX v4.1 preparation

Implementation: `jaxatari-scaffold-v4.1-ocatari@b08e9d37cf737848088072d8febaa6e7ce4e0a27`, based on v4.2 179d639.
Historical v4.1 f9a970f is unchanged. These are coordinator-only copies; relative
implementation links in copied documents resolve on the source branch.

[Research discussion](FORSCHUNGSFRAGE.md) · [Implemented scope](IMPLEMENTATION.md) ·
[Checks](verification.json). No learner, game frame or new panel.
The user excluded privileged diagnostics and diagnostic-access ablations.
Public observation access remains fixed; further design concerns public tools,
executable model refinement and controlled counterexample-guided repair.


## Generalizable instruments and idea catalogue — 14 September 2026

Documentation follow-up: `jaxatari-scaffold-v4.1-ocatari@1d31ac366f1f2693118d610b0bf445d9d47459ef`.
Public event windows are marked for adoption at the user's request, not yet
implemented. The [adoption assessment](OCATARI_UEBERNAHMEN.md) covers generic
state search, prediction tests, public events, context size and limits to transfer.
The new [idea catalogue](IDEENKATALOG.md) records selection, regression,
exploration, capability portfolios, decision-relevant models and controlled
studies, plus context management and transfer without exact restores.
Runtime, exported prompts and prior verification remain unchanged. No learner,
game frame, panel or new runtime tests. These documents are coordinator-only.
