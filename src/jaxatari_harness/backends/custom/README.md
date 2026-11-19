# Custom learner

The custom learner is our own Codex 0.160: a model and tool loop that shows the
model what Codex CLI 0.160 shows it and runs its tools as Codex does, except
for the variations a study sets on purpose. It runs autonomous learning runs
under the shared run contract, like the Codex and OpenCode backends. The
method, the contract fields and the remaining differences from Codex are
described in [the custom learner document](../../../../docs/framework/07-custom-learner.md).

## Caveat: no compaction

Codex 0.160 compacts its history at 90 % of the model's context window and goes
on. This learner has no compaction: it stops there with `context_window_limit`,
which counts as a failed run (its saved policy is frozen, labelled `failed`). Compaction is not
implemented because no Codex or custom run has reached the threshold so far
(issue #20); a run that does is the signal to implement it.

## Profiles

`learner.profile` selects what the model sees:

| Profile | Tools |
|---|---|
| `codex-0.160` (default) | Codex 0.160's code mode for gpt-6.1-sol: `exec` (JavaScript in the pinned `codex-code-mode-host`), `wait`, `request_user_input_async`, `clock.sleep` |
| `codex-0.160-direct` | `exec_command`, `write_stdin` and `apply_patch` as direct tools |
| `minimal` | the original short instructions and `capsule_shell` |

## Files

| File | Role |
|---|---|
| `backend.py` | The run loop: prepare (sandbox proof, pinned executables), model requests with Codex's retries, tool calls, stop reasons |
| `context.py` | The logical request, profiles, the contract's tool surface, response validation |
| `codex_context.py` | Codex's base instructions, opening items and context threshold from the pinned catalog |
| `code_mode.py` | The code-mode tool surface: descriptions, grammar, nested tool declarations, result formatting |
| `code_mode_host.py` | The pinned host's identity, its Seatbelt profile and the framed protocol client |
| `code_mode_tools.py` | Nested tool dispatch and the direct tools `wait`, `clock.sleep`, `request_user_input_async` |
| `unified_exec.py` | `exec_command` and `write_stdin`: sessions, buffers, Codex's texts and result objects |
| `apply_patch.py`, `patch_tool.py` | Codex's `apply_patch` definition, verification and application by the pinned executable |
| `arguments.py` | Codex's argument parsing errors |
| `metadata.py` | Codex's request metadata and headers |
| `events.py` | Responses event classification and Codex's retry decisions |
| `transport.py`, `wsclient.py` | The isolated worker process, WebSocket and HTTPS transport |
| `siwc.py`, `siwc-requirements.txt` | The local Sign in with ChatGPT registration and its setup environment |
| `evidence.py` | The private transcript |
| `LICENSE-codex`, `NOTICE` | Apache-2.0 terms of the Codex code copied or ported here |

## Interfaces

Uses, from the rest of the harness:

- `autonomous.LearnerOutcome`; the broker passed to `run` (`deadline`,
  `poll_once`, `before_submission`, `learner_checkpoint`, `mailbox_tool_call`,
  `finish_request`, `_admit_telemetry`, `_telemetry_event`, `poison_telemetry`)
- `broker.write_json`
- `backends/learner_runtime` (`python_identity`, `sha`)
- `backends/sandbox_tools` (`CapsuleCommand`, `sandbox_profile`, `SEATBELT`,
  `tool_environment`) and through `CapsuleCommand` `backends/process_tree`
- `backends/foundation_codex_context` (`PROMPT`, `CATALOG_SHA256`)
- `foundation_telemetry.telemetry.usage`
- `resources` (`SHARED`, `TRUSTED`), which resolve the pinned model catalog in
  `configs/learners/shared`
- outside the repository: the pinned Codex 0.160.0 executables `codex` and
  `codex-code-mode-host` in the installation root's
  `.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/`,
  installed with `scripts/install_codex.sh`

Used by:

- `backends/factory.py` (`CustomBackend`)
- `configuration.py` (custom backend validation, profiles, contract fields)
- `runtime_resources.py` (transcript limit, `context.limit`)
- `preparation.py` (runtime identity in the reservation, `transport.runtime_identity`)
- `runtime_package.py` (packages `tools/siwc.py` and records the SIWC setup
  environment; by path, without importing this package)
- `archival.py` and `foundation_telemetry/telemetry_contract.py` (the transcript
  names `custom-transcript.jsonl` and `.jsonl.gz`)
- `tools/siwc.py`
- `configs/runs/seaquest-custom.json`
- `tests/consolidation/test_custom_*.py` and `test_siwc.py`

## Why it lives here

The custom learner is part of the method: what the model sees and how its tools
behave are experimental conditions, and every run pins this code through its
immutable source snapshot together with the rest of the harness. It stays in
this repository as long as that holds. Extraction would be reconsidered if a
second project reused it, its interface to the harness became small and stable,
its rate of change settled, or it needed separate licensing or publication. It
would then become a versioned package recorded like the other installation
dependencies, not a submodule.
