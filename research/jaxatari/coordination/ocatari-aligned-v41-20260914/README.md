# JAXAtari v4.1 — unfrozen development

Current: `jaxatari-scaffold-v4.1-ocatari@32e89a9c47de57949afe8f13e614b8b46c7b0e04`.
The branch name records adoption history; this is JAXAtari v4.1, not an OCAtari
release. Git identifies development edits until an actual learner freeze.

One default config, one public RPC response handler and consistent execution/result
vocabulary. Completed jobs share the existing SQLite store; no manual job release.
Git/config identity replaces repeated installation manifests; old cumulative
continuation and obsolete check scripts are removed. Reservations, source freeze,
public access, exact restore, budgets and actual sandbox isolation remain.

31/31 tests pass with real isolated workers; five fresh sandboxed exports pass.
Production Python 2760→2669 lines, tests/fixtures 1392→878, configs 219→33;
286 obsolete check-script lines removed. Three synthetic workloads × five repeats
per version produce identical histories/work counts with roughly −1% to +3%
median throughput change. This is not a measured Atari or learning improvement.
No new Atari frames, learner calls or panel consumption. Detailed starting context
remains; significant shortening is deferred to idea I-09.

[Contract](IMPLEMENTATION.md) · [Instruments](INSTRUMENTS.md) ·
[Consolidation and measurements](CONSOLIDATION.md) · [Verification](verification.json).
Evidence paths resolve on the implementation branch under research/jaxatari/scaffolds.
Previous 66/84/97-test snapshots remain in Git with their original source scopes.
