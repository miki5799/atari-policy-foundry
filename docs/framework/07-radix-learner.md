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
`view_image`, and compaction in its current form (see
[Compaction](#compaction)).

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

### OpenAI-compatible HTTPS providers

With `learner.provider` (`base_url` and `env_key`) on
`learner.profile: "codex-0.160-direct"`, the harness calls the provider over HTTPS,
authenticated with the named host environment variable (`Authorization: Bearer $<env_key>`).
No SIWC registration or separate SIWC venv is needed; the transport worker runs in the run's
reserved Python interpreter, the Seatbelt preflight asserts that `<env_key>` is absent from
the capsule environment, and `credential_echo` aborts if the token ever appears in a response
stream. On this route a stream retry also follows a transient HTTP 429, and every stream
retry waits longer than Codex's: at most 7 per request, 1 s doubling to 64 s (about
2 minutes in all), or the server's suggested delay, so a gateway model that answers 503 for
a while does not end the run. Example learner block:

```json
"learner": {"backend": "radix", "model": "<provider-model-id>", "reasoning": "medium",
            "profile": "codex-0.160-direct",
            "provider": {"base_url": "https://<gateway>/v1", "env_key": "PROVIDER_API_KEY"}}
```
 Without `learner.provider`, `codex-0.160` and `codex-0.160-direct` continue
to use the SIWC route unchanged.

The provider is reached through Chat Completions (`model_route: "chat-completions-v1"`,
`POST <base_url>/chat/completions`, streamed, `radix/chat.py`). This is infrastructure, not a
run setting: the model sees the same prompt as through the Responses API, so learners on either
endpoint are compared as one condition. Runs recorded before 3 December have no `api` and keep
the Responses route (`"https-responses-sse-v1"`, `POST <base_url>/responses`) when resumed. Some gateways (for example LiteLLM) wrap Chat
Completions in its Responses endpoint, which sends nothing until an answer is complete and
gives up with HTTP 504 after about 10 minutes; Chat Completions streams reasoning, text and
tool calls token by token.

The history stays in Responses items, and each request is translated as the gateway's
wrapper translates it: the instructions as the system message, each model turn as one
assistant message with its reasoning as `reasoning_content`, each tool output as a `tool`
message, tools with their `strict` flag. On 3 December the prompt tokens of six recorded
study requests (conditions B, D and L1, up to 153,018 tokens) matched those through the
Responses endpoint exactly. The run's session ID is sent as `user`, which keys the gateway's
response cache, so one run's answers never reach another. A Chat Completions request that takes
over 60 s to connect or send, or to bring response headers, or that streams no event for 60 s
is retried; the transcript
keeps each assembled answer, not its chunks. Each HTTPS request's `request_completed`
telemetry event records `first_event_seconds` (from sending to the first streamed event) and
`max_gap_seconds` (the longest pause between events, including the one a stream ended in),
which tell a slow stream from a hung one.

### Claude Messages API

`learner.provider.api: "claude-messages"` (with `base_url:
"https://api.anthropic.com/v1"` and `env_key: "ANTHROPIC_API_KEY"`) selects route
`claude-messages-v1`: `POST <base_url>/messages`, streamed, API version `2026-10-21`
(`radix/claude.py`). The history stays in Responses items; each request is translated
into a Messages request and each streamed answer back into items, and every block
Claude returned (thinking with its signature, text, tool calls) is sent back verbatim.
What the model gets is Claude's own API, not a reproduction of another one:

- Adaptive thinking at the run's effort (`low` to `max`; others are refused), with the
  thinking text omitted, as the OpenAI routes request no summaries. The conversation check
  of preserved thinking is enforced (`prefix_mismatch_behavior: "error"`), so a history the
  harness edited fails instead of losing reasoning silently. `learner.reasoning` is sent
  as Claude's `output_config.effort`, which sets the work of the whole response (text and
  tool calls too), not only the thinking; `thinking` stays `adaptive` at every effort.
- `parallel_tool_calls: false` is sent as `disable_parallel_tool_use`; at most 128,000
  output tokens a response; one automatic cache breakpoint with a one-hour lifetime, since a
  policy test can outlast the five-minute cache.
- Compaction defaults to `server` ([Compaction](#compaction)).
- No server-side model fallbacks: a refusal ends the run (`model_refusal`), since the model
  is a contract field. Anthropic's overload (HTTP 529, or `overloaded_error` within the
  stream) is waited out like a 503, other failures as on the other provider routes.

Messages of one role in a row are merged into one Messages message. See
[seaquest-b-claude.json](../../configs/runs/seaquest-b-claude.json).

## Models

On the SIWC route the Codex profiles run only the models of the pinned Codex 0.160
catalog, `gpt-6.1-sol` and `gpt-5.6-sol`, because their instructions and threshold come
from it; on a provider route another model gets gpt-6.1-sol's.
The study profiles take any `learner.model` the route serves. On the SIWC route,
`gpt-6.1-sol`, `gpt-6.2-sol`, `gpt-5.6-sol`, `gpt-6-luna` and `gpt-6.1-terra`
answered a study-shaped request (xhigh, server compaction) on 27 November.

## Requests

The [Seaquest recipe](../../configs/runs/seaquest-radix.json) names the model
and reasoning effort explicitly. Reserving binds the source package, the Python
3.12 interpreter, Seatbelt, the isolated SIWC runtime and the model
configuration; the reservation holds only a random local registration
identifier.

Each round sends one `response.create` over a WebSocket to
`wss://api.openai.com/v1/responses` (route
`siwc-responses-ws-v3`). The request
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

Failure handling is not a research variable, so it follows Codex 0.160, except
that a provider overload is retried:

| Failure | Handling |
|---|---|
| Disconnect, reset, protocol violation or timeout after dispatch; an HTTPS request not sent, or without response headers, within 600 s (a provider may send them only with the finished response), or no event for 300 s while streaming; retryable `response.failed`/error events (5xx, connection limit, `previous_response_not_found`, rate limits) | Stream retry: at most 5 per request, 0.2 s doubling with jitter, or the server's suggested delay (`learner.provider`: see above) |
| Connection cannot be opened (including a handshake over 15 s) | Connection retry: unlimited, 5 s doubling to 60 s |
| `server_is_overloaded` (Codex stops here) | Stream retry after the server's `retry-after` (at most 900 s), else 60 s doubling |
| Context, quota and plan-usage codes, policy codes, `invalid_prompt`, SIWC account codes, status 400, 401 (after one token renewal) and 429 | The learner stops with that stop reason (outcome `failed`, below) |

Every retry resends the full request on a new connection. The wall-clock
limit is a safety guard, not a research budget, so a retry's wait moves the
run's deadline by the same time, up to two hours a run in total
(`RETRY_EXTENSION_SECONDS`); the learner sees the moved deadline in its status.
A retry that cannot start before the deadline is not attempted; the learner
waits until the deadline and the run ends as a budget stop. Under the Codex profiles, once the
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
| `codex-0.160-direct` | `codex-0.160-direct-v2` | `exec_command`, `write_stdin` and `apply_patch` as direct tools (also supports `learner.provider`) |
| `apf-l0-prior` | `apf-l0-prior-v1` | None: one reply, whose last fenced code block is submitted as `policy.py` (`tools: "none"`, `feedback: "blind"`) |
| `apf-l1-iterative` | `apf-l1-iterative-v1` | None: the host tests each reply's policy and answers with the result (needs fixed `tests.frames`) |
| `apf-a-native` | `apf-a-native-v1` | Seven native policy tools, no shell |
| `apf-b-shell` | `apf-b-shell-v1` | The same seven, plus `exec_command` and `write_stdin` (non-login) |
| `apf-c-native-game` | `apf-c-native-game-v1` | A's seven plus nine native game tools (`tools: "interactive"`) |
| `apf-d-shell-game` | `apf-d-shell-game-v1` | C's tools plus B's shell, with `environment.py` in the capsule |

**Study profiles** (`apf-*`, all also support `learner.provider`) use neutral
instructions and one task specification `M` (`study_prompts.py`) instead of Codex's,
a single-file policy and one test worker. `M` is byte-identical in A to D; L0's
run conditions say there are no tests, L1's state its fixed test length and no
Validation panels. Only the tool appendix differs otherwise.

- **L0** sends one request. A reply without a fenced code block submits nothing
  (`no_evaluable_policy`); there is no retry, repair or selection.
- **L1** saves the last fenced code block of every reply as `policy.py`, tests it
  on all Train starts at the run's test length, and answers with the
  `test_policy` result and the `read_history` rows of the lowest-return episode
  (ties: lowest start ID), from the episode end backwards up to 64 KB
  (`apf_tools.L1_EVIDENCE_BYTES`). Rows other than the last leave out
  `next_observation`, the next row's `observation`, which doubles the rows per
  report (64 KB is about 30k tokens and, with full rows of 1.8–6.4 KB, would hold
  only 10–36 decisions). A reply of `SUBMIT` alone submits `policy.py`.
  Learning ends there, after three consecutive replies with neither
  (`invalid_replies`), or once the remaining frames cannot pay a full test at the
  longest startup (`frame_budget`); both are learner exits. Each report starts
  with the tested source, which compaction could otherwise remove from context.
- **C and D** add the broker's session protocol as native tools: `game_open`,
  `game_reset` (Train starts only), `game_observe`, `game_step` (up to 256
  actions), `game_rollout` (a fresh instance of `policy.py` acting from the
  current state in the isolated policy process), `game_clone`, `game_restore`
  (exact, including the game's RNG), `game_release`, `game_close`. Results give
  the observation, state, rewards and a history handle for `read_history`; every
  frame is charged to the learning budget. D's shell reaches the same sessions
  through `environment.py`; the broker projects every session result to the
  policy observation fields for both.

If learning ends for any reason
without a submission, the last tested policy with at least one
scoring-eligible episode is frozen; `completion.selection_source` distinguishes
this from an explicit submission. Failed tests report the failure category and
builtin exception type. Well-formed calls to unavailable tools return an error.

Both Codex profiles share the pinned catalog's base instructions (checked by SHA-256)
and Codex's opening items: the permissions message (workspace-write, no
approvals, the capsule as writable root), the default collaboration mode,
`<environment_context>` for the capsule, and the Codex backend's task prompt.
Rendered for a Codex reference run's capsule they equal what Codex sent, except
for the shell path.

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

**Unified exec** (`unified_exec.py`, used by both Codex profiles and `apf-b-shell`). Commands run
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
response-size or tool-time limits. Context is
counted in tokens as Codex counts it (last reported `total_tokens` plus tool
output since, bytes / 4); at Codex's threshold, 90 % of the catalog window (244,800
of 272,000 tokens), it is [compacted](#compaction). The study profiles compact every
model at this same 244,800 tokens, independent of the catalog, so context does not
differ between models (newer Codex catalogs give gpt-6.1-sol, gpt-6.2-sol and
gpt-6.1-terra 500,000 tokens). The private transcript, which records
every request in full, is capped at 2 GiB (`transcript_limit`) to protect the host's disk.

`budget.seconds` bounds every run. The SIWC preview does not support
`max_output_tokens`, so provider consumption can exceed what local limits bound.

## Compaction

At the threshold the harness replaces the history and goes on, under every profile.
`learner.compaction` names the method and is part of the contract:

| Method | What replaces the history | Default for |
|---|---|---|
| `server` | Every request carries `context_management: [{type: compaction, compact_threshold}]`; the server compacts within the response that crosses the threshold and emits an opaque `compaction` item ([guide](https://developers.openai.com/api/docs/guides/compaction)). On the Claude route: Claude's threshold compaction, below | the SIWC and Claude routes, and available only there |
| `opencode` | A summary in OpenCode's template, updated at later compactions, with the newest items as text (15,000 tokens, as in OpenCode) in one user message | other `learner.provider` routes |
| `codex-summary` | Codex 0.160's local summary as one user message, without a tail | – |

Every method keeps the opening items (instructions, environment and task). The
default follows the route, not the model name: an OpenAI model behind
`learner.provider` has no server-side compaction. The other two methods can be
selected on every route.

On the Claude route `server` is Claude's [threshold compaction](https://platform.claude.com/docs/en/build-with-claude/compaction-threshold)
(`compact_20260112` at the same threshold, with `pause_after_compaction`): the server
writes the summary with its own prompt and stops. The API drops everything before its
summary block, and the opening items re-sent after it read as a new request (a probe on
1 December restarted the finished task). So the history continues as after an
`opencode` compaction: the opening items, then the summary in OpenCode's checkpoint
message, without a tail; no compaction block is sent back. A summary the server could not
write is followed by an `opencode` compaction, recorded
with `server_summary_missing`. Summary requests on this route keep the run's tools with
`tool_choice: none`, as Claude refuses tool calls in a history without tools and binds
thinking to them.
`server` is therefore a different intervention on the two routes, a readable summary the
server wrote on Claude and an opaque continuation on the SIWC route; analyses name the route
with it.

`server` is the closest the SIWC route allows to Codex, which asks the server with
a `compaction_trigger` item. The route rejects that item
(`subscription_sharing_unsupported_capability`) and `POST /v1/responses/compact`
(401), probed on 20 November. Both items are opaque, so a run that compacted is not
shown to have the same context as a Codex run.

For the other two, the harness asks for the summary in a request without tools. An
unusable reply (empty, or for `opencode` without a heading of the template) is asked
for once more and then ends the run with `compaction_failed`; a failed request ends
it with its own reason. Both count as `failed`. Outputs of `exec` cells started
before a compaction are dropped, as Codex drops outputs without a call.

`opencode` stands in for what Codex's server-side compaction does not show: it
follows OpenCode's implementation where that does not conflict with Codex's
visible behaviour. Codex's server-side compaction retains no tool calls or results
as readable items, whereas `opencode` keeps a recent tail of them; what the opaque
item carries is unknown, so how close the two are is not established. Differences
from OpenCode are Codex's threshold for every method, no background summary, no
resend after an overflow, the task prompt as a message of its own, and a tail also
at a first compaction whose whole history would fit in it.

**Limits.** Under the Codex profiles, a model missing from the pinned catalog uses
gpt-6.1-sol's threshold on a provider route and is refused on the SIWC route; a model
whose window is smaller than 244,800 tokens fails before it compacts. The
methods were live in earlier versions: `server` twice with the threshold lowered to
17,000 tokens, `opencode` in exploratory DeepSeek 4.1 and GLM-5.3 runs at the full
threshold with a shorter tail, `codex-summary` in earlier ones. The summary methods on the SIWC route
and compaction under the study profiles have not run live.

The transcript has one `compaction` record per compaction: method, tokens before
and limit, position, usage, window number, estimated tokens after and the full
replacement history. A summary request is a model request of its own (attempt
`compaction-N.M`); a failure leaves `compaction_failed`. On the SIWC route each
compaction starts a new context window in the request metadata.

## Resuming an interrupted run

`tools/run.py resume DIR` continues a radix run that ended without a
submission (a provider or transport failure, a usage limit, the wall deadline
or a crash) in place, with a fresh wall-clock limit (`learning_seconds`). It
runs from committed local main or `--commit REF`, which may be later than the
reserved source; the recipe, model, prompt and tools must be unchanged. The
capsule, the frame ledger (frames used and Validation panels claimed) and the
public history carry on, so only the remaining frames are spent.

The conversation is rebuilt from the transcript: every recorded response, tool
output and compaction is replayed in order, and each recorded request is
rendered again and must match its recorded digest byte for byte, so the model
continues exactly the conversation it had, in the same session. An unfinished
last step (a failed request, or tool calls that did not all return) is dropped
and its request sent again; frames a tool spent before the interruption stay
charged. Open shell and game sessions, journal state and code-mode cells do not
survive; a code-mode run that received exec notifications cannot be resumed
(they are not in the transcript, so the digest check stops it). Files compressed or
evicted by maintenance are restored first (downloaded from the archive if
needed). The previous end state (`frozen/`, `result.json`, `status.json`,
`learner-status.json`, `failure.json`, `terminal-report.json`) moves to
`private/interruptions/N/`, and `private/resumes.json` records each resume
with the resuming source commit. The evaluation after a resumed run is named
`RUN-rN-eval`.

## Run outcomes

Every learner backend ends a run in one of four classes
(`autonomous.outcome_class`):

| Class | Codex / OpenCode | Radix `learner_stop_reason` |
|---|---|---|
| `submitted` | accepted `finish` | `accepted_submission` |
| `learner_exit` | process exits 0 | `model_stopped` (a response without a tool call), L1's `frame_budget` and `invalid_replies` |
| `budget_stop` | killed at the deadline | `wall_deadline` |
| `failed` | process exits nonzero | every other reason: account, provider and transport failures, invalid responses, the learner's own limits |

Except under the study profiles (above), every run freezes the policy its learner
saved, whatever the class; a `failed`
run's freeze has completion reason `learner_failed` and its result is
`completed_with_limitations`. Each evaluation records the parent's
`learner_outcome`. The default inclusion rule, `assessments.official_score`,
treats evaluations of both `failed` and `budget_stop` parents as diagnostic.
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
