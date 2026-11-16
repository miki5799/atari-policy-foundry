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
`siwc-responses-ws-v1`. Each round sends one `response.create` message over a
WebSocket to `wss://api.openai.com/v1/responses` with `store: false`. Only a
valid `response.completed` permits a tool call. The logical request of each
round is the full history: the original output items in their order, including
encrypted reasoning items, and the tool result as `function_call_output` with
its `call_id`. Provider-side context truncation remains to be qualified because
the SIWC preview does not offer the `truncation` parameter. The client controls
its history without a conversation ID, summary, model switch or automatic retry.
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

### WebSocket worker and incremental continuation

A worker process runs per run in the isolated setup interpreter with a clean
environment (`transport.py`). It holds the access token, one persistent
connection and the connection state. The token never reaches the main process,
transcript, telemetry or logs. The main thread talks to the worker over pipes
and keeps serving the public mailbox while a request is pending. Cancelling a
request, the wall deadline and the end of the run kill the worker and with it
the connection.

The upgrade request carries `Authorization`, `OpenAI-Beta:
responses_websockets=2026-02-06` and `session-id`. The client is a small RFC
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
first request, after the server closed an idle connection, after a token
change, and after any response that was not completed (the connection is then
closed). A request that was dispatched is never repeated. A disconnect, a
protocol violation or a timeout after dispatch ends the run
(`stream_interrupted`, `invalid_stream`, `transport_uncertain`) and no partial
tool call is executed. A connection that cannot be opened is
`transport_unavailable`, an upgrade rejection maps to `account_auth_rejected`,
`http_rejected` or the provider error code. Provider error events map to
`context_limit`, `account_usage_limit`, `account_usage_unavailable`,
`account_permission_missing` and `account_auth_rejected`, otherwise to
`provider_error`. A message that contains the access token ends the run as
`credential_echo`. A race in which the server closes the connection between the
idle check and the send surfaces as an interrupted exchange, not as a retry.

The only model tool is `capsule_shell` in the namespace `capsule`. It accepts
`command: string` (at most 64 KiB) and runs `/bin/sh -c` with an explicit
process environment under macOS Seatbelt. During the model and shell wait the
main thread serves the public mailbox, so asynchronous test jobs keep running.
`python3 finish.py` reports the submission. The broker first closes the active
work of the backend and then captures the selected policy in the private area.

| `learner.limits` | Default | Meaning |
|---|---:|---|
| `requests` | 128 | Number of attempted model requests |
| `request_bytes` | 1 MiB | Serialized logical request including history, not the wire message |
| `response_bytes` | 512 KiB | Received event-message bytes (plus one newline each) up to the terminal event |
| `tool_seconds` | 30 | Runtime per shell call |
| `tool_output_bytes` | 48 KiB | Captured combined shell output |
| `transcript_bytes` | 64 MiB | Private JSONL evidence per run |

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
fragments and pings, disconnects, oversize responses and error events. The
[study draft](../../research/jaxatari/studies/custom-harness-horizon/PROTOCOL.md)
describes the next research comparison. Still open live: the quota assignment,
model and tool compatibility, the acceptance of the `response.create` message
without `stream`, the cache-hit rate of the final contract, context capacity and
reliable policy generation.
