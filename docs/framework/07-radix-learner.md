# Radix

`learner.backend: "radix"` selects our own model and tool loop for autonomous
runs: it shows `gpt-6.1-sol` what Codex CLI 0.160 shows it and runs the tools
as Codex does, except where a study varies this on purpose. Capsule, broker,
frame accounting, freeze and separate evaluation follow the shared run
contract; Codex and OpenCode stay selectable. The code is the subpackage
[`backends/radix`](../../src/jaxatari_harness/backends/radix/README.md), which
lists its files, interfaces and the Apache-2.0 attribution of the Codex code it
contains.

**Shown live** (exploratory Seaquest runs of 15-16 November; the radix S1/S2
block-one study from 18 November): the SIWC route on the plan allowance, the
request fields and metadata, the warm-up, incremental continuation on one
WebSocket with 96-98 % cached input, reconnecting with the full request, code
mode with nested `exec_command`, `write_stdin` and `apply_patch`, accepted
submissions, the account usage limit stop and a stream idle timeout followed by
a retry. **Not yet exercised live:** the HTTPS fallback, 401 recovery,
`view_image` and the context-window stop.

## Access on the host machine

The transport uses the local Sign in with ChatGPT (SIWC) registration with the
permission `chatgpt.tokens.use.direct`, kept outside the Foundry installation
with its own Python environment:

```sh
export FOUNDRY_SIWC_HOME="$HOME/.config/atari-policy-foundry/siwc"
install -d -m 700 "$FOUNDRY_SIWC_HOME"
python3.12 -m venv "$FOUNDRY_SIWC_HOME/venv"
"$FOUNDRY_SIWC_HOME/venv/bin/python" -m pip install -r src/jaxatari_harness/backends/radix/siwc-requirements.txt
"$FOUNDRY_SIWC_HOME/venv/bin/python" -B tools/siwc.py sign-in
```

`sign-in` opens the browser and verifies the returned ID token; `refresh` and
`disconnect` renew or revoke the session. One registration exists per
installation directory. The transport renews an expiring token before a model
call and stores replacements atomically in the protected directory. Tokens never
reach the main process, transcript, telemetry or logs.
[Sign-in](https://developers.openai.com/siwc/token-sharing-open-source/sign-in),
[token reference](https://developers.openai.com/siwc/token-sharing-open-source/token-reference).

## Requests

The [Seaquest recipe](../../configs/runs/seaquest-radix.json) names the model
and reasoning effort explicitly. Reserving binds the source package, the Python
3.12 interpreter, Seatbelt, the isolated SIWC runtime and the model
configuration; the reservation holds only a random local registration
identifier.

Each round sends one `response.create` over a WebSocket to
`wss://api.openai.com/v1/responses` with `store: false` (route
`siwc-responses-ws-v3` for the Codex profiles, `v2` for `minimal`). The request
carries what Codex 0.160 sends for this model's pinned catalog entry
(Responses Lite): `stream: true`, `tool_choice: auto`,
`parallel_tool_calls: false`, `reasoning: {effort, context: all_turns}`,
`include: [reasoning.encrypted_content]`, `text: {verbosity: low}` and
`prompt_cache_key`. Tools and base instructions are the two leading developer
items of the input, with IDs derived from the session so the prefix is stable
within a run. The logical request is the full history, including encrypted
reasoning items; only a valid `response.completed` permits a tool call.

One random session UUID per run is the `prompt_cache_key`, the `session-id`
header and Codex's thread ID. Under the Codex profiles the request also carries
Codex's `client_metadata` (installation hash, session, window and turn IDs,
turn metadata with sandbox, model and effort) and the upgrade carries Codex's
`thread-id`, window, turn-metadata and routing-hint headers (`metadata.py`).
The client identifies itself as `atari_policy_foundry`, not as Codex. The
server's `x-codex-turn-state` token is echoed on later requests. Before the
first request a `generate: false` warm-up with the fixed prefix is sent (one
try of at most 15 s); the first request continues from it, or sends the full
request if the warm-up failed.

A worker process in the isolated SIWC interpreter holds the token and one
persistent connection (`transport.py`, `wsclient.py`); the main thread keeps
serving the public mailbox while a request is pending. The worker sends only
the new items with `previous_response_id` when the connection completed the
previous response and nothing else changed, as Codex does; otherwise the full
history. No partial tool call is ever executed.

### Failures and retries

Failure handling is not a research variable, so it follows Codex 0.160:

| Failure | Handling |
|---|---|
| Disconnect, reset, protocol violation or timeout after dispatch; no event for 300 s while streaming; retryable `response.failed`/error events (5xx, connection limit, `previous_response_not_found`, rate limits) | Stream retry: at most 5 per request, 0.2 s doubling with jitter, or the server's suggested delay |
| Connection cannot be opened (including a handshake over 15 s) | Connection retry: unlimited, 5 s doubling to 60 s |
| Context, quota and plan-usage codes, policy codes, `invalid_prompt`, `server_is_overloaded`, SIWC account codes, status 400, 401 (after one token renewal) and 429 | The learner stops with that stop reason (outcome `failed`, below) |

Every retry resends the full request on a new connection. A retry that cannot
start before the deadline is not attempted; the learner waits until the
deadline and the run ends as a budget stop. Under the Codex profiles, once the
stream retries are exhausted (or the upgrade returns 426) the rest of the run
uses HTTPS (`POST /v1/responses`, full request, server-sent events), and a 401
is answered once with a renewed token. The harness's own terminal bounds are
`response_limit`, `credential_echo` and `transport_protocol_error`. The
content-filter guidance Codex adds before a retry is not added.

## Learner profiles and tools

`learner.profile` is an information-access condition, recorded in the contract
together with the tool surface `learner_tools`:

| Profile | `learner_tools` | Tools the model sees |
|---|---|---|
| `codex-0.160` (default) | `codex-0.160-code-mode-v1` | Codex 0.160's code mode for gpt-6.1-sol: `exec`, `wait`, `request_user_input_async`, `clock.sleep` |
| `codex-0.160-direct` | `codex-0.160-direct-v2` | `exec_command`, `write_stdin` and `apply_patch` as direct tools |
| `minimal` | none | `capsule_shell` |

Contracts without `learner.profile` are `minimal`. Both Codex profiles share
the pinned catalog's base instructions (checked by SHA-256) and Codex's opening
items: the permissions message (workspace-write, no approvals, the capsule as
writable root), the default collaboration mode, `<environment_context>` for the
capsule, and the Codex backend's task prompt. Rendered for a Codex reference
run's capsule they equal what Codex sent, except for the shell path.

**Code mode.** The catalog marks gpt-6.1-sol `code_mode_only`, so Codex offers
JavaScript instead of shell tools. Scripts run in the pinned
`codex-code-mode-host` executable of Codex 0.160.0 (checked by SHA-256, from
the project installation in `.local/codex/`, see `scripts/install_codex.sh`)
and call the nested tools `exec_command`, `write_stdin`, `apply_patch`,
`view_image` and `clock__curr_time`. The learner is the host's client over its
framed stdin/stdout protocol and answers nested calls concurrently, also while
the model thinks. Tool descriptions, result headers (`Script
completed|failed|terminated|running`), output truncation (default 10,000
tokens; 12,000-token history limit), `notify()` and error texts follow Codex.
Unlike Codex, the host runs under a deny-default Seatbelt profile with no file
access beyond itself, no network and no process execution; it reaches the
capsule only through the nested tools. Commands run as `zsh -c`
(`allow_login_shell=false`, as in our Codex runs).

**Unified exec** (`unified_exec.py`, used by both Codex profiles). Commands run
under the capsule's Seatbelt profile with Codex's environment additions and
return after exit or the yield window; running commands keep a session (at
most 64, least recently used ended first; 1 MiB head/tail buffer) that
`write_stdin` polls or writes to. Output and errors use Codex's formats. All
sessions end at an accepted submission, the deadline or the end of the run.
The direct profile keeps the `login` parameter and runs `zsh -lc`.

**`apply_patch`.** The pinned Codex executable applies patches under the
capsule's Seatbelt profile, so parsing, matching and messages are Codex's own.
As in Codex, the whole patch is verified against the files as they were before
anything changes; a failure returns `apply_patch verification failed: …` and
changes nothing. Files are read under the capsule profile (regular files only),
and every patch process is killed at the learning deadline.

**Remaining differences from Codex 0.160.** History items carry no item IDs;
`view_image` does not resize images and reads the file under the capsule
profile; some argument-parsing and host-transport error texts use this
harness's wording; the host's 60 s transport deadline is not applied.

## Limits

The Codex profiles have, like Codex, no request-count, request-size,
response-size or tool-time limits; configuring one is refused. Context is
counted in tokens as Codex counts it (last reported `total_tokens` plus tool
output since, bytes / 4). Like Codex, the harness compacts at 90 % of the catalog
window (244,800 of 272,000 tokens), see below. The private transcript is capped at
256 MiB (`transcript_limit`).

## Compaction

Once the context counts 90 % of the window, the `codex-0.160` profiles replace
their history as Codex 0.160's automatic compaction does (`compaction.py`); it is
not a configuration option. Codex chooses the way by model provider, and so does
radix, by route.

- **Server side** (the Sign in with ChatGPT route). Every request carries
  `context_management: [{type: compaction, compact_threshold: 244,800}]`
  ([OpenAI's compaction guide](https://developers.openai.com/api/docs/guides/compaction)).
  When the rendered context crosses the threshold, the server compacts in that
  response and emits an opaque `compaction` item among its output items. Codex
  asks for the same compaction with a `compaction_trigger` item; this route
  rejects that item (`subscription_sharing_unsupported_capability`) and the
  separate `POST /v1/responses/compact` (401 `hardened_oauth_rule_missing`),
  probed on 20 November, but accepts `context_management`, on the WebSocket too.
- **Local** (any other route, as Codex does for a provider without remote
  compaction; not run live). At the threshold the harness asks the model for a
  summary with Codex's prompt in a request without tools and keeps the reply as a
  user message.

Both keep the opening permissions and environment items and the task prompt and
end with the compaction item or the summary; a server compaction keeps the items
from its last compaction item on (and the call of the response's action if the
item follows it), a later local compaction summarizes an earlier summary again.
Not ported: Codex's token budgets for retained user messages (a capsule has one
short user message), trimming of oversized tool outputs before the request, hooks,
analytics and the model fallback. An output of an `exec` cell started before a
compaction is dropped, as Codex drops outputs without a call. A compaction starts
a new context window (`window_number`, `x-codex-window-id` and `context_window_id`
of the request metadata); a local compaction request carries
`request_kind: compaction`.

The private transcript gets one `compaction` record per compaction: the
implementation, the tokens counted before (a server-side compaction's response
counted the context before it) and the limit, the position (after and before
which request, and for a server compaction where the items lay in the output),
the number and SHA-256 of the history items before, the usage of the response,
the new window, the estimated tokens after and the full replacement history. A
local compaction is a request of its own (`model_request` and `model_exchange`
records, request events, usage; a failure adds `compaction_failed` without the
replacement and ends the run with the request's failure reason). The replaced
items stay in the transcript as the requests that carried them.

Qualified live with the threshold lowered to 17,000 tokens: a run compacted twice
on the server side (19 k tokens counted in the response that compacted, 13 k in
the next request), and it answered with facts read before the first compaction. The local path was qualified once
live in an earlier version (request without tools accepted on this route).

`minimal` keeps its own limits in `learner.limits`:

| `learner.limits` | Default | Meaning |
|---|---:|---|
| `requests` | 128 | Model requests; retries count once |
| `request_bytes` | 1 MiB | Serialized logical request |
| `response_bytes` | 512 KiB | Received event bytes up to the terminal event |
| `tool_seconds` | 30 | Runtime per shell call |
| `tool_output_bytes` | 48 KiB | Captured shell output |
| `transcript_bytes` | 64 MiB | Private transcript |

`budget.seconds` bounds every run. The SIWC preview does not support
`max_output_tokens`, so provider consumption can exceed what local limits bound.

## Run outcomes

Every learner backend ends a run in one of four classes
(`autonomous.outcome_class`):

| Class | Codex / OpenCode | Radix `learner_stop_reason` |
|---|---|---|
| `submitted` | accepted `finish` | `accepted_submission` |
| `learner_exit` | process exits 0 | `model_stopped` (a response without a tool call) |
| `budget_stop` | killed at the deadline | `wall_deadline` |
| `failed` | process exits nonzero | every other reason: account, provider and transport failures, invalid responses, the learner's own limits |

Every run freezes the policy its learner saved, whatever the class; a `failed`
run's freeze has completion reason `learner_failed` and its result is
`completed_with_limitations`. Whether a policy counts is decided at analysis:
each evaluation result records the parent's `learner_outcome`
(`diagnostic_only: true` for `failed`), and `assessments.official_score`, the
default inclusion rule, returns no score for a `failed` parent.
`autonomous.frozen_outcome_class` classifies freeze records, including radix
runs before 18 November 2026 that recorded unsuccessful stops as
`learner_interrupted`.

Report the share of attempts per class, the share that froze a valid policy,
and scores conditional on an eligible policy separately, with the number of
attempts behind each comparison.

A failed or incomplete evaluation is a missing score, not a consumed panel:
`tools/evaluate.py incomplete` lists such evaluations with the command that
plays the same reserved panel again. Each result records its platform (`host`).

## Private evidence

The private transcript (`radix-transcript.jsonl`) records per model try a
`model_request` (size and SHA-256 of the logical request) and a
`model_exchange` (the message actually sent, connection reuse, incremental or
full, and the received events), `model_retry` rows with failure, kind and
delay, and every tool and nested tool call with its captured and model-visible
output. Usage of an interrupted try is unknown. The transcript stays local on
archive upload.

The preflight probe checks through the same Seatbelt launcher that protected
files and the network are unreachable. The learner's process group and observed
descendants are terminated at the end; a fully detached process chain is not
tracked. After an accepted submission the broker admits no further effects.
