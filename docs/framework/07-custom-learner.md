# Custom Learner

> Synthetic status. The WebSocket transport, the local account management and
> the shared run path are checked without provider access. A research run
> requires the confirmed assignment to the existing Codex allowance and a
> separately authorized pilot.
> [Access discussion in #10](https://github.com/miki5799/atari-policy-foundry/issues/10#issuecomment-6896144016).

`learner.backend: "custom"` selects an own model and tool loop for autonomous
runs. Capsule, public clients, broker rights, frame accounting, policy freeze
and separate evaluation follow the shared run contract. Codex and OpenCode stay
selectable as backends. The timing and order of experiments require their own
study intervention. The fixed and selectable test horizons are already
configurable through `tests.frames`.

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
`siwc-responses-ws-v3` for the `codex-0.160` profile and `siwc-responses-ws-v2`
for `minimal` (and for earlier contracts). Each round sends one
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
| `context_length_exceeded`, quota and plan-usage codes, `usage_not_included`, policy codes, `invalid_prompt`, `server_is_overloaded`, the SIWC account codes; upgrade or error status 400, 401 (after the one permitted replacement under `codex-0.160`) and 429 | Ends the run with its stop reason |

Stream retries share a budget of five per model request and wait 0.2 s,
doubling with ±10 % jitter, or the server's advice for rate limits ("try again
in 1.5s"). Connection retries have no count limit, as with Codex's default
`unbounded_connection_retries`, and wait 5 s doubling up to 60 s. Every retry
sends the same full logical request on a new connection, because a connection
whose response did not complete is closed. A retry that cannot start before the
wall deadline is not attempted, and the run ends with the failure's stop reason.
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
  `minimal` profile does not retry a 401.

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
default `codex-0.160` gives the custom learner the same instructions, opening
context and shell tools as Codex 0.160 in our Codex runs; `minimal` is the
original short instructions with one `capsule_shell` tool. Contracts without
the field (earlier runs) are `minimal`. The profile is an information-access
condition and is recorded in the contract and `learner-launch.json`.

Under `codex-0.160`:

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
- **Tools** are Codex's unified exec function tools `exec_command` and
  `write_stdin` with Codex's descriptions and parameters, in the `functions`
  namespace as in Codex's Responses Lite form (`unified_exec.py`). A command
  runs as `zsh -lc` under the capsule's Seatbelt profile with Codex's
  environment additions (`NO_COLOR`, `TERM=dumb`, pagers set to `cat`, …). It
  returns once it exits or after `yield_time_ms` (default 10 s, 0.25-30 s); a
  command still running keeps its session, and `write_stdin` polls it or, with
  `tty: true`, writes to its terminal (empty polls wait 5-300 s). At most 64
  sessions exist; the least recently used one is ended first. Output reaches
  the model as Codex's plain-text response (chunk ID, wall time, exit code or
  session ID, original token count) and is middle-truncated at
  `max_output_tokens` (default and cap 10,000 approximate tokens of 4 bytes).
  A session buffers at most 1 MiB per collection, keeping head and tail.
  Invalid arguments, unknown session IDs and requests for escalated
  permissions return Codex's error text to the model; nothing is executed.
  Background sessions keep running and are drained while the model thinks,
  and all of them end at an accepted submission, the wall deadline or the end
  of the run.
- **`apply_patch`** is Codex's freeform tool with its Lark grammar, listed
  after `write_stdin` in the same namespace (`patch_tool.py`). The model sends
  the patch text as a `custom_tool_call`; the result returns as a
  `custom_tool_call_output`. The pinned Codex 0.160 executable applies it
  (`codex --codex-run-as-apply-patch PATCH`, the Codex backend's executable,
  checked by version and SHA-256 at preparation), so parsing, line matching and
  the success text are Codex's own library. It runs in the capsule under the
  capsule's Seatbelt profile, which additionally allows reading that one
  executable. Like Codex, the learner verifies the whole patch before changing
  anything: parse and update errors come from a dry run of the same executable
  on copies of the targeted files in a private scratch directory, and duplicate
  targets and unreadable delete targets are checked directly. A failed
  verification returns `apply_patch verification failed: …` and changes no
  file; a verified patch returns Codex's exec format (`Exit code`, `Wall time`,
  `Output:`) truncated at 10,000 approximate tokens (`apply_patch.py`).
  Remaining differences: with several faulty hunks the reported error can name
  a different hunk than Codex; patches with absolute paths outside the capsule,
  `..` or symbolic links skip the dry run and are applied directly, bounded by
  the sandbox; one application is bounded by 60 s.

Not reproduced: Codex's `code_mode_only` form for this model, in which the
model writes JavaScript for a V8 `exec` tool that calls these tools
(`tools.exec_command(...)`, `apply_patch`) and the `wait` tool. The base
instructions mention only `exec_command`, so the direct tools match them. The tool limits
`learner.limits.tool_seconds` and `tool_output_bytes` exist only for `minimal`.
Codex has no cap on call arguments either, and the profile accepts any size
(a NUL byte, which no process argument can carry, is still refused).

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

Like Codex 0.160, the `codex-0.160` profile has none of these six limits, and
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
run ends there with `learner_stop_reason` `context_window_limit`. Observed Codex
runs have not reached this threshold.

`budget.seconds` additionally bounds the learning run. Tool timeout and output
limit end the respective tool process and produce a marked tool value. A
synchronous policy test that was already admitted can continue afterwards and
is accounted in the broker with the frames actually produced. Model, context,
transcript and time limits end with their own `learner_stop_reason`. After an
interruption an existing valid policy can be secured. The evaluation
distinguishes this status from the accepted submission. The SIWC preview does
not support `max_output_tokens`. Local byte and time limits bound reception and
execution. Provider consumption can be higher.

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
loopback server, the fallback decisions and the 401 replacement. The
[study draft](../../research/jaxatari/studies/custom-harness-horizon/PROTOCOL.md)
describes the next research comparison. Still open live: the quota assignment,
model and tool compatibility, the acceptance on `api.openai.com/v1/responses` of
the route `v3` additions (`client_metadata` and its keys, the Codex upgrade
headers, the `generate: false` warm-up response and the `x-codex-turn-state`
token), the HTTPS transport with the Responses Lite request, whether a refresh
or the 401 replacement is permitted at the moment of a rejection, the cache-hit
rate of the final contract, context capacity and reliable policy generation.
