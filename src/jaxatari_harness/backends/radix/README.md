# Radix harness

The radix harness is our own Codex 0.160: a model and tool loop that shows the
model what Codex CLI 0.160 shows it and runs its tools as Codex does, except
for the variations a study sets on purpose. It runs autonomous learning runs
under the shared run contract, like the Codex and OpenCode backends. The
method, the contract fields and the remaining differences from Codex are
described in [the radix harness document](../../../../docs/framework/07-radix-learner.md).

## Compaction

At 90 % of the model's context window the harness compacts and goes on.
`learner.compaction` selects the method: the OpenAI or Claude server's own, an OpenCode-style
summary or Codex's local summary
([the radix harness document](../../../../docs/framework/07-radix-learner.md#compaction)).

## Profiles

`learner.profile` selects what the model sees:

| Profile | Tools |
|---|---|
| `codex-0.160` (default) | Codex 0.160's code mode for gpt-6.1-sol: `exec` (JavaScript in the pinned `codex-code-mode-host`), `wait`, `request_user_input_async`, `clock.sleep` |
| `codex-0.160-direct` | `exec_command`, `write_stdin` and `apply_patch` as direct tools (SIWC or `learner.provider`) |
| `apf-*` | Study profiles: a caller-supplied tool surface (none for L0/L1, which the surface answers; native policy tools for A–D, game tools for C/D), without or with the shell |

## Files

| File | Role |
|---|---|
| `backend.py` | `Agent`, the run loop: prepare (sandbox proof, pinned executables), model requests with Codex's retries, tool calls, stop reasons |
| `context.py` | `Config`, the logical request, profiles, tool surface, response validation |
| `codex_context.py` | Codex's base instructions, opening items and context threshold from the pinned catalog |
| `compaction.py`, `compaction_opencode.py` | The compaction methods and the OpenCode summary format |
| `code_mode.py` | The code-mode tool surface: descriptions, grammar, nested tool declarations, result formatting |
| `code_mode_host.py` | The pinned host's identity, its Seatbelt profile and the framed protocol client |
| `code_mode_tools.py` | Nested tool dispatch and the direct tools `wait`, `clock.sleep`, `request_user_input_async` |
| `unified_exec.py` | `exec_command` and `write_stdin`: sessions, buffers, Codex's texts and result objects |
| `apply_patch.py`, `patch_tool.py` | Codex's `apply_patch` definition, verification and application by the pinned executable |
| `arguments.py` | Codex's argument parsing errors |
| `metadata.py` | Codex's request metadata and headers |
| `events.py` | Responses event classification and Codex's retry decisions |
| `gemini.py`, `claude.py` | Gemini's Interactions API and Claude's Messages API behind Responses items (`learner.provider.api`) |
| `transport.py`, `wsclient.py` | The isolated worker process: SIWC WebSocket/HTTPS fallback (`ResponsesAPI`) and generic HTTPS SSE with host env-key bearer auth (`HTTPSResponsesAPI`) |
| `siwc.py`, `siwc-requirements.txt` | The local Sign in with ChatGPT registration and its setup environment |
| `evidence.py` | The private transcript |
| `LICENSE-codex`, `LICENSE-opencode`, `NOTICE` | Terms of the Codex (Apache-2.0) and OpenCode (MIT) code copied or ported here |

## Interfaces

The harness knows no recipe, contract or broker. It is run as
`Agent(...).prepare(config, capsule, private)` and `.run(config, capsule, private, caller)`
(`backend.py`), where `config` is a `context.Config` and `caller` supplies `deadline`,
`poll()`, `hooks(before_submission, checkpoint)`, `tool_call`, `submission`, `admit(n)`,
`event(name, **fields)` and `poison(error)` (`Caller` in `backend.py`). `run` returns the
stop reason.

The experiment's side is `backends/radix_backend.py`: `config(contract)` builds the `Config`
(including the defaults of earlier contracts), `BrokerCaller` presents the broker as a
`Caller`, and `RadixBackend` is the `autonomous.LearnerBackend` that maps the stop reason to
`LearnerOutcome`. `backends/factory.py`, `configuration.py` (the option constants of
`context.py`), `runtime_resources.py` (`config(contract).limit`), `preparation.py`
(`transport.runtime_identity`) and `tools/siwc.py` use the harness; `archival.py` and
`foundation_telemetry/telemetry_contract.py` know the transcript names
`radix-transcript.jsonl` and `.jsonl.gz`; `runtime_package.py` packages `tools/siwc.py` and
records the SIWC setup environment, by path.

Still used from the rest of the package, not yet separated:

- `backends/learner_runtime` (`python_identity`, `sha`)
- `backends/sandbox_tools` (`CapsuleCommand`, `sandbox_profile`, `SEATBELT`,
  `tool_environment`) and through `CapsuleCommand` `backends/process_tree`; the Codex and
  OpenCode backends share these
- `backends/foundation_codex_context` (`PROMPT`, `CATALOG_SHA256`) and `resources`
  (`SHARED`, `TRUSTED`), which resolve the pinned model catalog in `configs/learners/shared`
- `foundation_telemetry.telemetry.usage` (the usage record shape), `codex_install.executable`
- outside the repository: the pinned Codex 0.160.0 executables `codex` and
  `codex-code-mode-host` in the installation root's
  `.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/`,
  installed with `scripts/install_codex.sh`

## Direction

- **Separate concerns conceptually.** Radix owns generic coding-agent mechanisms;
  APF owns experimental methodology, game interaction and evaluation. Keep these
  responsibilities distinct where practical.
- **Extract when the boundary is established.** Develop concrete harness
  interventions within APF first. Let these experiments reveal the appropriate
  boundary before moving Radix into its own repository.
- **Keep Radix hackable.** Aim eventually for an approachable Python package with
  a small interface and optional CLI. Researchers can modify internal mechanisms
  and pin experimental revisions rather than needing an elaborate extension framework.
- **Use Codex as the reference implementation.** Before writing or changing Radix
  mechanisms, inspect the corresponding Codex source and prefer reusing its
  Apache-2.0-licensed implementation where it fits. Preserve required notices
  and mark copied or adapted code and its upstream source. Keep the distinction
  between Codex-derived behavior, integration work and original Radix contributions
  visible, without unnecessary rewrites.

### Codex source while working on the harness

The pinned installation in `.local/codex` holds executables only, not source. To read
the Codex source, clone the pinned release into the root of the worktree you work in:

```sh
git clone --depth 1 --branch rust-v0.160.0 https://github.com/openai/codex .codex-src
```

`.codex-src/` is excluded locally through `.git/info/exclude`, which all worktrees share
(add the line `/.codex-src/` once per clone of this repository). It is never committed or
copied into the main checkout, and `git worktree remove` deletes it with its worktree. Do
not search the file system for a Codex checkout.
