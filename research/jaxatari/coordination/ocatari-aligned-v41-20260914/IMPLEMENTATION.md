# v4.1-ocatari: implemented preparation and open research decisions

14 September 2026. Branch `jaxatari-scaffold-v4.1-ocatari`, base v4.2 `179d639`.
The historical `jaxatari-scaffold-v4.1@f9a970f` is unchanged. This parallel variant
is named for the user's requested v4.1 redesign; it is not a historical predecessor
of v4.2 or a full port of the OCAtari runtime.

## Implemented

- A final artifact can be one `policy.py` or a `policy/` source directory with
  root `policy.py`, ordinary modules and nested regular packages.
- OCAtari-style `make_policy()` is accepted; `Policy()` remains compatible.
  `act()` may return an exact uppercase action name or integer 0..17.
- All local Python files are captured without executing the policy. Their hashes,
  original sources and the executable packed source are retained at freeze.
  Capturing the whole directory avoids an incomplete static-import closure,
  including dynamically imported local modules. Subsequent filesystem edits do
  not affect submitted jobs. Evaluation reads no live policy directory.
- The same fail-closed worker evaluates both formats. No simulator, native state,
  repository, network or filesystem privilege is added.
- RUN.md is shorter; MODEL.md and FRONTIERS.md are optional rather than checked
  for mandatory edits. Changes may repair observation history, memory, dynamics,
  reward model, planning or policy architecture. A world model is allowed, not
  compulsory. Existing fold consumption and early-stop certificate remain.
- Both synchronous CLI and asynchronous submissions use the same packer; final
  freeze uses the trusted copy. Final integrity checks cover original sources,
  the manifest and the executable packed policy.

## Deliberate limits and unresolved choices

14 September follow-up: public event windows are **marked for adoption**, not
implemented. The user requests a method applicable beyond Atari. The
[adoption assessment](OCATARI_UEBERNAHMEN.md) separates generic instruments from
Atari controllers/heuristics and documents actual context-output behavior.
The new [idea catalogue](IDEENKATALOG.md) records selection, regression,
exploration, capabilities, decision-relevant models and controlled studies.
Neither document is exported to learners; this follow-up changes no runtime.

Policy packaging is aligned, not binary/source compatibility with every OCAtari
policy. Observations remain JAX dictionaries; OCAtari attribute access requires an
explicit adapter. Only standard-library and captured local Python modules are
available. No external assets/native extensions or third-party packages are
bundled; Python constants can hold static data. At most 128 Python files and
200 KB of packed source are allowed. Nested packages require __init__.py; the
source directory root has no __init__.py. Symlinks, standard-library shadowing
and ambiguous module/package paths are rejected. Multi-file inherited policies
need a separately specified continuation contract; existing inheritance metadata
only accepts the original single-file handoff.

Public diagnostics and exact checkpoints remain the v4.2 baseline. The user has
excluded privileged diagnostic access and a diagnostic-access comparison arm from
this study. No native-state/RAM interface or telemetry oracle will be introduced
as part of this variant. Public probe ports, counterexample selection and
perturbation protocols remain separate design work.
[Research assessment](CE_REPAIR_RESEARCH.md) now focuses on counterexample-guided
repair and executable model refinement under the fixed public observation contract.

This first implementation does not enforce an automated counterexample regression
loop. It supports it and avoids requiring a particular world-model document.
The protected stage called model-validation still tests a policy's episode return;
it is not a trusted verifier of a predictive model. The historical evaluator's
mixed completed-record aggregates remain unchanged; guard-censored observations
must be separated in natural-return/HNS analyses.

Controls, public sensors, game manuals, development folds, 20-final-episode protocol,
7200s/1M budget and STOP semantics remain v4.2. Keeping those unchanged isolates
the requested packaging/briefing change and leaves the noise/diagnosis decision
explicit. Five game profiles export. The later Seaquest binding is not in this
shared base; no Seaquest launch is prepared by these edits. The historical v4.2
storage route is retained; no silent OpenCode/retention integration.

## Verification

`verification.json` records final checks. Tests cover real isolated multi-file
imports and factories, action names, memory reset, filesystem/source denial,
immutable submission, dependency-change hashes, byte-preserving capture,
symlink/path/size rejection, full-source freeze tampering, synchronous and async
clients, existing fold gates, zero-frame preflights and all five clean exports.
The supervisor success fixture leaves MODEL/FRONTIERS unchanged, establishing
that those optional notes no longer block finalization.

No native game frames, learner model calls, evaluations, new reservations, existing
policy changes, history imports or benchmark-performance claims. A launch remains
a separate task with a pinned game, model, source, experiment contract and fresh
panel review.
