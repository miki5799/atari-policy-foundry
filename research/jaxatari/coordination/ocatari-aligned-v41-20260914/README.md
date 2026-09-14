# JAXAtari v4.1 — development, not frozen

Current implementation: `jaxatari-scaffold-v4.1-ocatari@4a3b03f197aaee1b45c4b450fde208a21e627721`.
The branch name records adoption history; this is JAXAtari, not an OCAtari release.
The user wants one v4.1 development version until freeze for an actual learner.
Earlier .1/.2 labels survive only in historical evidence; Git identifies edits.

One background evaluator serves CLI and Python; CLI probes compose public actions.
Prediction tests live in instruments; four once-only validation folds on seeds
8..23 replace named stages. STOP notes and fold consumption impose no final gate.
Source freeze, isolation, exact restore, observation, native controls and budgets
remain. Initial documentation stays detailed (TOOLS 270→261 lines); substantial
shortening is future ablation I-09. No learners or panels were started.

66/66 tests pass, including real isolated workers, plus five actual sandboxed
capsules. Production Python 2993→2760 lines; tests/fixtures 1593→1392 lines,
84→66 tests. Test/evidence files are not exported; capsules still contain 13 files.

[Contract](IMPLEMENTATION.md) · [Instruments](INSTRUMENTS.md) ·
[Verification](verification.json) · [Ideas](IDEENKATALOG.md).
Evidence paths in verification.json resolve under research/jaxatari/scaffolds
on the implementation branch. Original 84-test proof remains at 8fb4f0b, 97-test
proof at f82ed4b and 76-test core snapshot in verification-core.json.
No gameplay, token-saving or throughput improvement is claimed.
