# Custom Learner

> Qualification status (18 November 2026). The backend was first qualified on
> synthetic evidence only: a scripted provider, a loopback WebSocket/HTTPS
> provider and the real Seatbelt tools ([#10](https://github.com/miki5799/atari-policy-foundry/issues/10#issuecomment-6896144016)).
> Live runs have since shown, for the `minimal` profile (exploratory Seaquest
> runs of 15-16 November) and the default `codex-0.160` profile (the custom
> S1/S2 block-one study, from 18 November): the SIWC route on the plan
> allowance, the `v3` request fields and metadata, the `generate: false`
> warm-up, incremental continuation on one WebSocket with 96-98 % cached input,
> a new connection with the full request mid-run (cause not recorded), code mode with nested `exec_command`,
> `write_stdin` and `apply_patch`, accepted submissions and the account usage
> limit stop. Not yet exercised live: model retries, the HTTPS fallback, 401
> recovery, retry after a silently dropped connection, `view_image`, the
> context-window stop, and the outcome rule and tool bounds added on
> 18 November (below), which are qualified on synthetic evidence only.

`learner.backend: "custom"` selects an own model and tool loop for autonomous
runs. Capsule, public clients, broker rights, frame accounting, policy freeze
and separate evaluation follow the shared run contract. Codex and OpenCode stay
selectable as backends. The timing and order of experiments require their own
study intervention. The fixed and selectable test horizons are already
configurable through `tests.frames`. The code is the subpackage
[`backends/custom`](../../src/jaxatari_harness/backends/custom/README.md), whose
README lists its files, its interfaces to the harness and the Apache-2.0
attribution of the Codex code it contains.

## Access on the host machine

The transport uses the local Sign in with ChatGPT registration with the granted
permission `chatgpt.tokens.use.direct`. The default path is
`~/.config/atari-policy-foundry/siwc`. The setup environment and the private
registration files live in this directory, outside the Foundry installation.
Setup uses its own Python environment.

```sh
export FOUNDRY_SIWC_HOME="$HOME/.config/atari-policy-foundry/siwc"
install -d -m 700 "$FOUNDRY_SIWC_HOME"
python3.12 -m venv "$FOUNDRY_SIWC_HOME/venv"
"$FOUNDRY_SIWC_HOME/venv/bin/python" -m pip install -r src/jaxatari_harness/backends/custom/siwc-requirements.txt
"$FOUNDRY_SIWC_HOME/venv/bin/python" -B tools/siwc.py sign-in
```

`sign-in` opens the browser for consent and verifies the returned ID token
against the published signing keys. Setup keeps one registration per
installation directory. A repeated sign-in checks the identity of the already
registered account. The transport renews an expiring token before the model
call and stores a received replacement token atomically in the protected
directory. The same setup commands renew or revoke the session through the
actions `refresh` and `disconnect`. An interrupted token exchange can require a
new sign-in. API keys are not intended for this transport. The pinned package
set of the setup environment is unchanged: the WebSocket client uses only the
standard library.
[Sign-in and registration](https://developers.openai.com/siwc/token-sharing-open-source/sign-in),
[token reference](https://developers.openai.com/siwc/token-sharing-open-source/token-reference).

## Contract and model loop

The [Seaquest recipe](../../configs/runs/seaquest-custom.json) contains an
explicit model identifier and a reasoning setting. `inspect` and `export` work
without a simulator and without credentials. Reserving binds the immutable
package source, the selected Python 3.12 interpreter, Seatbelt, the isolated
setup and TLS runtime, and the model configuration. The start verifies the
identity again. The reservation holds only the random local registration
identifier. Identity and token remain in the private setup.

The first request points to the files of the fresh capsule. The route is
`siwc-responses-ws-v3` for the Codex profiles `codex-0.160` and
`codex-0.160-direct` and `siwc-responses-ws-v2` for `minimal` (and for earlier
contracts). Where this section says `codex-0.160`, it applies to both Codex
profiles. Each round sends one
`response.create` message over a WebSocket to
`wss://api.openai.com/v1/responses` with `store: false`.

### Request fields

The request carries the fields Codex 0.160 sends for this model's pinned
catalog entry (`use_responses_lite: true`, `default_verbosity: low`,
`default_reasoning_summary: none`): `stream: true`, `tool_choice: auto`,
`parallel_tool_calls: false`, `reasoning: {effort, context: all_turns}`,
`include: [reasoning.encrypted_content]`, `text: {verbosity: low}` and
`prompt_cache_key`. As in Codex's Responses Lite form there are no
`instructions` and `tools` fields. The input instead begins with two developer
items: `additional_tools` with the tool list, and a message with the base
instructions. Both IDs (`at_…`, `msg_…`) are UUIDv5 values of the session and
the item's content, so the prefix is identical across the requests of a run and
different between runs, as with Codex's thread ID. Under
`codex-0.160` the request also carries Codex's `client_metadata`, described
under request metadata below; `minimal` sends none. Route
`siwc-responses-ws-v1` sent `instructions` and
`tools` as fields, no `stream`, `text` or `reasoning.context`. A live check on
2026-11-16 found `v1` accepted on this endpoint, and one on 2026-11-17 `v2`.
Only a
valid `response.completed` permits a tool call. The logical request of each
round is the full history: the original output items in their order, including
encrypted reasoning items, and the tool result as `function_call_output` with
its `call_id`. Provider-side context truncation remains to be qualified because
the SIWC preview does not offer the `truncation` parameter. The client controls
its history without a conversation ID, summary or model switch. Failed requests
are retried as Codex 0.160 retries them (contract field `model_retries:
codex-0.160`, below).
[SIWC model transport](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference),
[preview limits](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

### Session and cache affinity

The run creates one random UUID4 at start, independent of the account
identity. Every request of the run carries it as `prompt_cache_key` in the
logical request and as the `session-id` header of the WebSocket upgrade. The ID
is stored in the private `learner-launch.json`. A bounded live probe on this
route found no prompt-cache hits with plain HTTP requests (route
`siwc-responses-sse-v1`) and cache hits with session key and WebSocket
continuation. Route `siwc-responses-sse-v2` added the key and header to HTTP
and is retired together with `v1`.

### Request metadata, warm-up and sticky token (`codex-0.160`)

Codex 0.160 labels each Responses request, and the `codex-0.160` profile
reproduces this (`metadata.py`). The values come from the run, not from the
machine's user:

- `client_metadata` on every request: `x-codex-installation-id` (a one-way hash
  of the local registration identifier), `session_id` and `thread_id` (the run's
  session UUID, which is Codex's root thread), `x-codex-window-id`
  (`<session>:0`), `turn_id` (one random UUID per run, as one run is one turn),
  and `x-codex-turn-metadata`, a JSON object with the same identifiers, the
  window number and context window ID, `request_kind`, `sandbox: seatbelt`,
  `sandbox_mode: workspace-write`, the turn start time, the model and the
  reasoning effort. Codex's Git workspace details, beta-feature list, tool
  inventory and analytics flags are not sent. The worker adds
  `x-codex-ws-stream-request-start-ms` when it sends a message, and the sticky
  token below. `client_metadata` is not part of the continuation comparison
  and is never part of the cached prefix.
- Upgrade headers besides `Authorization`, `OpenAI-Beta` and `session-id`:
  `thread-id` and `x-client-request-id` (the session UUID),
  `x-codex-window-id`, `x-codex-turn-metadata` and
  `x-codex-routing-hint: model=<model>`. The client does not present itself as
  Codex: `originator` is `atari_policy_foundry` and `User-Agent` is
  `atari-policy-foundry-custom-learner/1`.
- Sticky routing: the server's `x-codex-turn-state` token, from the upgrade
  response or a `response.metadata` event, is kept for the run (the first one
  wins, tokens over 16 KiB are ignored) and sent back in `client_metadata` of
  every later request, as Codex does within a turn.
- Warm-up: before the first request the worker sends a `response.create` with
  `generate: false`, the request's fixed prefix (the `additional_tools` and base
  instruction items) as input and `request_kind: prewarm`, and waits for its
  completion, as Codex's startup prewarm does. The first request then continues
  from the warm-up response with only the opening items. It is one attempt of at
  most 15 s (Codex's connect timeout). If it fails in any way, the connection
  and the routing token are discarded and the run goes on: the first request
  connects by itself and sends the full request, which is Codex's behaviour.
  The transcript records the warm-up message and its outcome (`warmup`,
  `warmup_sent_b64`) in the first exchange.

### WebSocket worker and incremental continuation

A worker process runs per run in the isolated setup interpreter with a clean
environment (`transport.py`). It holds the access token, one persistent
connection and the connection state. The token never reaches the main process,
transcript, telemetry or logs. The main thread talks to the worker over pipes
and keeps serving the public mailbox while a request is pending. Cancelling a
request, the wall deadline and the end of the run kill the worker and with it
the connection.

The upgrade request carries `Authorization`, `OpenAI-Beta:
responses_websockets=2026-02-06` and `session-id` (plus the headers above under
`codex-0.160`). The client is a small RFC
6455 implementation (`wsclient.py`) that answers pings, reassembles fragmented
messages and checks the size of every message from its frame header before
reading it. Before each request the worker obtains the access token (renewing it
when it is about to expire) and checks that the open connection is still usable.

The worker sends only the new input items plus `previous_response_id` when all
of the following hold, as the official Codex client does: the connection is the
one that completed the previous response, that response was `completed`, the
non-input fields of the request are unchanged, and the new input equals the
previous input, the previous output items and the new items. Otherwise it
sends the full history without `previous_response_id`. This applies to the
first request (unless the warm-up completed), after the server closed an idle connection, after a token
change, and after any response that was not completed (the connection is then
closed). No partial tool call is ever executed: tools run only after a
completed response.

### Failures and retries

Failure handling is not a research variable, so it follows Codex 0.160
(`codex-rs` `responses_retry.rs`, `CodexErr::retry_delay`, the `codex-api` error
mapping and the provider defaults in `model-provider-info`):

| Failure | Handling |
|---|---|
| Disconnect, reset, protocol violation or timeout after dispatch (`stream_interrupted`, `invalid_stream`, `transport_uncertain`) | Stream retry |
| No event for 300 s while a response is streaming (`stream_idle_timeout`) | Stream retry |
| `response.failed` other than the terminal codes below; `response.incomplete` other than `interrupted`; error events with status 5xx, `websocket_connection_limit_reached`, `previous_response_not_found`; `rate_limit_exceeded` and `slow_down` | Stream retry |
| Connection cannot be opened (`transport_unavailable`); under `codex-0.160` this includes a WebSocket handshake that takes longer than Codex's 15 s connect timeout | Connection retry |
| `context_length_exceeded`, quota and plan-usage codes, `usage_not_included`, policy codes, `invalid_prompt`, `server_is_overloaded`, the SIWC account codes; upgrade or error status 400, 401 (after the one permitted replacement under `codex-0.160`) and 429 | Ends the learner unsuccessfully with its stop reason (run outcome `failed`, below) |

Stream retries share a budget of five per model request and wait 0.2 s,
doubling with ±10 % jitter, or the server's advice for rate limits ("try again
in 1.5s"). Connection retries have no count limit, as with Codex's default
`unbounded_connection_retries`, and wait 5 s doubling up to 60 s. Every retry
sends the same full logical request on a new connection, because a connection
whose response did not complete is closed. A retry that cannot start before the
wall deadline is not attempted: the learner waits until the deadline, as a
Codex process would still be waiting then, and the run ends as a budget stop.
Under `codex-0.160` two further Codex rules apply (`model_retries:
codex-0.160-https-fallback`):

- **HTTPS fallback.** When the five stream retries of a request are exhausted,
  or the upgrade is answered with 426, the rest of the run uses HTTPS, without a
  wait and with a fresh retry budget. Every request is then a stateless
  `POST /v1/responses` of the full logical request (`stream: true`,
  `store: false`, no `previous_response_id`), answered by a server-sent event
  stream with the same events, the same Codex headers and the sticky token as a
  header. The WebSocket state is discarded and not used again. Connection
  failures never trigger the fallback, as in Codex. The `minimal` profile has no
  HTTPS transport.
- **401.** A 401 on the upgrade or the POST is answered once with a replacement
  token and the same request again. A token another process stored in the
  meantime is used; otherwise the token is refreshed, which SIWC permits only
  from the `earliest_refresh_at` of the last token response. Before that time
  the rejection stands and ends the run with `account_auth_rejected`. The
  `minimal` profile does not retry a 401. Over HTTPS the rejected POST was
  already sent: the worker closes that attempt before sending the request again,
  and the exchange records it in `rejected_attempts` (transport, connection,
  status and bytes sent) next to the final attempt. A WebSocket upgrade rejected
  with 401 sent no request and leaves no such record.

The content-filter guidance that Codex adds before retrying a content-filtered
response is not added.

The bounds of this harness stay terminal and have no Codex counterpart:
`response_limit`, `credential_echo`, `transport_protocol_error`. Between
requests the worker answers server pings. A connection that the server or a
middlebox drops silently while idle (observed live after 150-420 s) fails on
the next send and is retried as a stream failure on a new connection.

Each try is recorded: `model_request` and `model_exchange` carry the request
`attempt` and the `try_number`, a `model_retry` record holds the failure, the
kind of retry, the counters and the delay, and telemetry correlates tries by
`attempt`. Usage of an interrupted try is unknown and can have been charged.
Error events map to `context_limit`, `account_usage_limit`,
`account_usage_unavailable`, `account_permission_missing` and
`account_auth_rejected`, otherwise to `provider_error`. An upgrade rejection
maps to `account_auth_rejected`, `http_rejected` or the provider error code.

### Learner profiles

`learner.profile` selects what the model sees and which tools it has. The
profile is an information-access condition and is recorded in the contract and
`learner-launch.json`; for the Codex profiles the contract also records the
tool surface as `learner_tools`.

| Profile | `learner_tools` | Tools the model sees |
|---|---|---|
| `codex-0.160` (default) | `codex-0.160-code-mode-v1` | Codex 0.160's code mode for gpt-6.1-sol: `exec`, `wait`, `request_user_input_async`, `clock.sleep` |
| `codex-0.160-direct` | `codex-0.160-direct-v2` | `exec_command`, `write_stdin` and `apply_patch` as direct tools |
| `minimal` | none | `capsule_shell` |

Contracts without `learner.profile` (earlier runs) are `minimal`. Contracts of
the `codex-0.160` profile without `learner_tools` predate code mode: they had
the direct tools with the first `apply_patch` (`codex-0.160-direct-v1`, below)
and run from their own source snapshot; the current backend refuses to start
them.

Both Codex profiles share the prompt:

- **Base instructions** are the pinned catalog's `instructions_template` for
  the model (21,769 characters for gpt-6.1-sol), the text Codex sent in our
  runs. The catalog file is checked against its pinned SHA-256.
- **Opening items** are a developer message with Codex's `<permissions
  instructions>` (workspace-write, approval policy never, the capsule as
  writable root, the denied reads) and the catalog's default
  `<collaboration_mode>`, a user message with Codex's `<environment_context>`
  (cwd, shell, date, timezone, the file-system entries of the sandbox), and
  the Codex backend's prompt "Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in
  this capsule and carry out RUN.md." Rendered for the capsule of the Codex
  run `s1-b1-seaquest-free-20261116-a02`, these texts equal what Codex sent
  there, except that the shell is `/bin/zsh` instead of Codex's bundled zsh
  and Codex's internal helper path is absent.

#### Code mode (`codex-0.160`)

The catalog gives gpt-6.1-sol `tool_mode: code_mode_only`, so Codex 0.160
offers the model JavaScript instead of shell tools. Under our Codex backend's
configuration it lists, in the `functions` namespace, the freeform tool `exec`
(Lark grammar with an optional first-line `// @exec:` pragma), the function
tools `wait` and `request_user_input_async`, and a `clock` namespace with
`sleep` (`code_mode.py`). A script calls the nested tools `apply_patch`,
`exec_command`, `view_image`, `write_stdin` and `clock__curr_time` on the
global `tools` object; the `exec` description declares them in TypeScript.
`exec_command` has no `login` parameter, because our Codex runs set
`allow_login_shell=false`; commands run as `zsh -c` and `login: true` is
rejected with Codex's message. A unit test runs the pinned Codex 0.160
executable against a loopback provider with the Codex backend's flags (the
network outside localhost denied by Seatbelt, no account) and requires its
listed tools and the nested tool metadata (`ALL_TOOLS`) to equal ours.

Scripts run in Codex's own runtime: the `codex-code-mode-host` executable of
the pinned 0.160.0 release, checked by SHA-256 next to the pinned `codex`
executable (`code_mode_host.py`). Both come from the project's Codex
installation in `.local/codex/` of the installation root, which
`scripts/install_codex.sh` creates with the official installer of that release
(`vendor/codex/install.sh`, unchanged). The learner is the host's client, as Codex
is: it starts one host per run, negotiates protocol version 1 over
length-prefixed JSON frames on the host's stdin and stdout, opens one session
and sends each `exec` call as an execute request with the nested tool
definitions. The host returns the script's output when it completes, fails,
or yields (after `yield_time_ms`, default 30 s, or at `yield_control()`); a
yielded cell keeps running and `wait` (default 10 s) collects more output or,
with `terminate: true`, stops it. Nested tool calls arrive as delegate
requests and run concurrently, also while the model thinks; each is answered
with Codex's code-mode result or rejected with Codex's error text, which the
script receives as a rejected promise. `exec_command` and `write_stdin` return
Codex's result object (`chunk_id`, `wall_time_seconds`, `exit_code` or
`session_id`, `original_token_count`, `output`; output is truncated only when
the call sets `max_output_tokens`), `apply_patch` returns `{}`, `curr_time`
the UTC time. `notify()` adds an extra `exec` output to the history after the
current step, as Codex injects it.

The `exec` and `wait` results reach the model as Codex formats them: a header
`Script completed|failed|terminated` or `Script running with cell ID N`, the
host's wall time and `Output:`, then the script's text items, middle-truncated
together to `max_output_tokens` (default 10,000), `Script error:` with the
error text after a failure, and the history truncation of 12,000 tokens that
Codex applies to every tool output. A pragma or empty-input error returns
Codex's message alone. `clock.sleep` returns `Wall time: … seconds` and `Sleep
completed.` (or `interrupted by new input.` when a notification arrives);
`request_user_input_async` returns `{"accepted":true}` and reaches no one.

Codex starts the host as an unsandboxed child. Here it runs under a
deny-default Seatbelt profile: it may execute and read only its own file, read
the root directory entry, the metadata of `/etc/localtime` (so scripts see the
local time zone, as under Codex) and sysctl values; it has no other file
access, no network and cannot start processes. V8's JIT needs no further
permission. The script reaches the capsule only through the nested tools,
which run under the capsule profile like every tool. The transcript records
each nested call (`nested_tool_result`) with its cell and runtime call IDs.

#### Direct tools (`codex-0.160-direct`)

The unified exec function tools `exec_command` and `write_stdin` with Codex's
descriptions and parameters and the freeform `apply_patch`, in the `functions`
namespace as in Codex's Responses Lite form (`unified_exec.py`,
`patch_tool.py`). This is not what Codex shows gpt-6.1-sol; Codex's own direct
form for this model would also list `request_user_input_async`, `view_image`
and the `clock` tools. The profile keeps the `login` parameter and runs
`zsh -lc` by default, as introduced. A command runs under the capsule's
Seatbelt profile with Codex's environment additions (`NO_COLOR`, `TERM=dumb`,
pagers set to `cat`, …). It returns once it exits or after `yield_time_ms`
(default 10 s, 0.25-30 s); a command still running keeps its session, and
`write_stdin` polls it or, with `tty: true`, writes to its terminal (empty
polls wait 5-300 s). At most 64 sessions exist; the least recently used one is
ended first. Output reaches the model as Codex's plain-text response (chunk
ID, wall time, exit code or session ID, original token count) and is
middle-truncated at `max_output_tokens` (default and cap 10,000 approximate
tokens of 4 bytes). A session buffers at most 1 MiB per collection, keeping
head and tail with Codex's omission marker between them. Invalid arguments
return serde's message as Codex does (``failed to parse function arguments:
missing field `cmd` at line 1 column 2``), unknown session IDs `write_stdin
failed: Unknown process id N`, and requests for escalated permissions Codex's
rejection; nothing is executed. Input for `write_stdin` is queued and written
to the terminal without blocking whenever the learner polls its sessions; the
call's yield time starts once the terminal has taken the input. A process that
never reads its input keeps the call waiting, like any pending call, until the
deadline. Background sessions keep running and are
drained while the model thinks, and all of them end at an accepted
submission, the wall deadline or the end of the run. Code mode uses the same
sessions.

#### `apply_patch` (both Codex profiles)

The pinned Codex 0.160 executable applies patches, invoked under the name
`apply_patch` (its arg0 entry, reading the patch from stdin) under the
capsule's Seatbelt profile, which additionally allows reading that one
executable and its entry link (`apply_patch.py`). Parsing, line matching, the
update errors and the success text are therefore Codex's own library. Like
Codex, the learner verifies the whole patch before changing anything: a parse
error comes from a run of the same executable in an empty private scratch
directory; then every hunk is checked in order against the files as they are
before the patch, and the first failure is reported: a repeated target, an
unreadable delete target, or an update that does not apply, the last from a
run of the executable on a scratch copy of that one file. The copies are read
by a process under the capsule profile, so verification sees exactly what the
model may read and cannot reveal protected files. Like Codex's regular-file
reader it opens without blocking and reads only regular files: a named pipe or
device fails with ``path `…` is not a file``. A failed verification
returns `apply_patch verification failed: …` and changes no file. A verified
patch is applied in the capsule with no time limit of its own. Every process of
`apply_patch` runs in its own process group and is killed at the learning
deadline (for example a patch that adds a file onto a named pipe), which ends
the run as a budget stop; the direct tool returns
Codex's exec format (`Exit code`, `Wall time`, `Output:`), code mode `{}`, and
a nonzero exit becomes the error text. The first `apply_patch`
(`codex-0.160-direct-v1`) instead dry-ran the whole patch at once, checked
repeated targets and delete targets after it, and bounded each run by 60 s;
with several faulty hunks it could name a different hunk than Codex.

#### Remaining differences from Codex 0.160

- History items carry no item IDs; Codex adds IDs to the items it records
  (for example `ctco_…` on tool outputs and `msg_…` on its opening messages).
- `view_image` returns the file as Codex's data URL and the image is not
  resized when it enters the history. A path outside the capsule is refused
  first, with Codex's error text; the file itself is then read by a process
  under the capsule's Seatbelt profile, without blocking and only if it is a
  regular file, so a symlink retargeted after the check reaches no more than
  the learner's own commands.
- serde's messages are restated for the fields of these tools; malformed
  `request_user_input_async` questions and pragmas with invalid JSON use this
  harness's wording after Codex's prefix.
- Unknown-cell and transport failures of the host use Codex's texts where
  they are known; the host's 60 s transport deadline is not applied.

The tool limits `learner.limits.tool_seconds` and `tool_output_bytes` exist
only for `minimal`. Codex has no cap on call arguments either, and the Codex
profiles accept any size (a NUL byte in direct function arguments, which no
process argument can carry, is still refused).

The `minimal` tool is `capsule_shell` in the namespace `capsule`. It accepts
`command: string` (at most 64 KiB) and runs `/bin/sh -c` with an explicit
process environment under macOS Seatbelt. During the model and shell wait the
main thread serves the public mailbox, so asynchronous test jobs keep running.
`python3 finish.py` reports the submission. The broker first closes the active
work of the backend and then captures the selected policy in the private area.

| `learner.limits` | Default | Meaning (all `minimal` only) |
|---|---:|---|
| `requests` | 128 | Number of model requests; retries of one request count once |
| `request_bytes` | 1 MiB | Serialized logical request including history, not the wire message |
| `response_bytes` | 512 KiB | Received event-message bytes (plus one newline each) up to the terminal event |
| `tool_seconds` | 30 | Runtime per shell call |
| `tool_output_bytes` | 48 KiB | Captured combined shell output |
| `transcript_bytes` | 64 MiB | Private JSONL evidence per run |

Like Codex 0.160, the Codex profiles have none of these six limits, and
the contract does not carry them; configuring one is refused. A response of any
size is received. Two bounds remain because they protect the host and not the
model loop. The private transcript is capped at 256 MiB, the ceiling of the
telemetry profile for a learner's event stream (`native_stdout_bytes`), which
is also what bounds a Codex learner's events; reaching it ends the run with
`transcript_limit`. The harness also keeps its own checks that Codex lacks
(`credential_echo`, `transport_protocol_error`, a response or call identifier
of at most 128 characters in `[A-Za-z0-9_-]`). Its context is bounded in tokens as in Codex: before each further
request the learner counts the last response's reported `total_tokens` plus an
estimate of the tool output added since (serialized bytes / 4). Codex compacts
the history once this reaches 90 % of the catalog context window (244,800 of
272,000 tokens for `gpt-6.1-sol`). The custom learner has no compaction, so the
learner ends there with `learner_stop_reason` `context_window_limit`, an
implementation limit and therefore an unsuccessful end (below). Observed Codex
and custom runs have not reached this threshold.

`budget.seconds` additionally bounds the learning run. Tool timeout and output
limit end the respective tool process and produce a marked tool value. A
synchronous policy test that was already admitted can continue afterwards and
is accounted in the broker with the frames actually produced. The SIWC preview
does not support `max_output_tokens`. Local byte and time limits bound
reception and execution. Provider consumption can be higher.

## Run outcomes and the comparison rule

Every learner backend ends a run in one of four classes
(`autonomous.outcome_class`). The custom learner maps its stop reasons onto
them as a Codex process ends:

| Class | Codex / OpenCode | Custom `learner_stop_reason` | Run |
|---|---|---|---|
| `submitted` | accepted `finish` | `accepted_submission` | the submitted policy is frozen |
| `learner_exit` | process exits 0 | `model_stopped` (a response without a tool call) | the saved policy is frozen; result `completed`, learner status `succeeded` |
| `budget_stop` | killed at the deadline | `wall_deadline` | the saved policy is frozen |
| `failed` | process exits nonzero | every other reason: account, provider and transport failures, invalid responses, and the learner's own limits (`context_window_limit`, `transcript_limit`, `request_limit`, `response_limit`, …) | the saved policy is frozen with completion reason `learner_failed`; result `completed_with_limitations`, learner status `failed` |

Every run freezes the policy its learner saved, whatever the class: an hour
of learning cut short by an account or provider failure still yields a policy.
The stop reason stays on record in `learner-status.json` and the completion
evidence. Whether a policy counts is decided at analysis, not by the run: it
can be evaluated, every evaluation result records the parent's
`learner_outcome` (with `diagnostic_only: true` for `failed`), and
`assessments.official_score`, the default inclusion rule for official
comparisons, returns no score for a `failed` parent.

Freeze records are classified from the record alone
(`autonomous.frozen_outcome_class`). Custom runs before 18 November 2026
recorded unsuccessful stops as `learner_interrupted`: `model_stopped` among
them is a learner exit, `wall_deadline` a budget stop, every other reason
`failed`. The pinned S1/S2 scheduler predates this rule and classifies a run
by its lifecycle and freeze, so with this source it would count a failed
learner as frozen.

Analyses keep three quantities apart: the share of attempted runs per class
(attempted-run success, with `failed` runs counted, not dropped); the share of
attempts that froze a valid policy; and evaluation scores, which are
conditional on an eligible frozen policy. A score comparison between backends
or conditions states that condition and the number of attempts behind it.

A failed or incomplete evaluation is a missing official score, not a consumed
panel: `tools/evaluate.py incomplete` lists them with the command that retries
the same reserved seeds, policy and configuration (`tools/evaluate.py execute
DIRECTORY`, with `--remote RUNNER` when it ran remotely). When a remote job
fails, the episodes it uploaded are kept as that attempt's evidence; a subset
mean is never promoted to the panel's score. The evaluation platform is
recorded in each result (`host`); it is not an experimental condition.

## Private evidence and test scope

The private transcript holds, per model exchange, a `model_request` record with
the size and SHA-256 of the logical request, and a `model_exchange` record with
the message actually sent (`sent_b64`: the delta with `previous_response_id`, or
the full request), whether the connection was opened or reused, whether the
send was incremental, and the received event messages as base64
(`response_b64`). The sent messages alone reconstruct the exact wire traffic,
and the transcript grows linearly with the new items per round instead of the
full history. Captured tool output and the output formatted for the model
history are recorded as before. A result reaches a following request only when
that request is actually attempted. After an interrupted transport, provider
consumption can have occurred with unknown values. The bounded telemetry links
model attempts and tool calls. The assignment of mailbox requests to a call
denotes the time of observation. The transcript is part of the shared storage
admission. It stays local on archive upload.

The preflight probe checks access to selected protected files and network
connections through the same Seatbelt launcher. The process group and observed
descendants are terminated. A completely unobserved detached process chain can
keep working in the capsule. After the accepted submission the broker admits no
further effects, and the private policy copy lies outside the write rights of
the tool.

The [synthetic checks](../../tests/consolidation/test_custom_learner.py) use a
scripted provider and a simulator stand-in with the actual Seatbelt shell and
public mailbox. The [WebSocket checks](../../tests/consolidation/test_custom_websocket.py)
run the real worker against a loopback fake provider: upgrade headers,
incremental and full requests, reconnect after an idle close or token change,
fragments and pings, disconnects, oversize responses and error events, Codex
retry classification and delays, retry after a silently dropped idle connection
and after a stalled stream, and for `codex-0.160` the request metadata, the
warm-up and its failure, the sticky token, the HTTPS transport against a
loopback server, the fallback decisions and the 401 replacement over WebSocket
and HTTPS. The [tool bound checks](../../tests/consolidation/test_custom_tool_bounds.py)
cover a terminal that never reads its input, named pipes as patch targets and
image paths, symlinks that escape the capsule or are swapped between check and
read, and a run whose patch blocks until its deadline; the
[outcome checks](../../tests/consolidation/test_learner_outcomes.py) run the
pinned S1/S2 scheduler's classification on custom runs ending in each class. The
[code-mode checks](../../tests/consolidation/test_custom_code_mode.py) run the
pinned host under its Seatbelt profile (framing, concurrent nested calls,
notifications, yield and wait), a scripted run through every code-mode tool,
and the comparison with the pinned Codex executable described above. The
[study draft](../../research/jaxatari/studies/custom-harness-horizon/PROTOCOL.md)
describes the next research comparison. Still open live (see the status at the
top for what has been shown): the HTTPS transport with the Responses Lite
request, whether a refresh or the 401 replacement is permitted at the moment of
a rejection, model retries and the reconnect after a silently dropped
connection, `view_image`, context capacity, and whether `x-codex-turn-state`
tokens are issued on this route.
