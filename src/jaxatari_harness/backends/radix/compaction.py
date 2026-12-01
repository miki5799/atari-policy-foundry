"""Context compaction: what replaces the history once the context reaches the threshold
(`codex_context.compaction_limit`), so a run goes on instead of ending there.

`learner.compaction` names the method; the default depends on the route (`default_method`):

- `server` (the Sign in with ChatGPT and Claude routes only, and their default): every request
  carries `context_management: [{type: compaction, compact_threshold}]` as OpenAI's Responses API
  documents it. The server compacts within the response that crosses the threshold and emits an
  opaque `compaction` item. Codex 0.160 asks for this with a `compaction_trigger` item, which
  the route rejects. A request that still overflows the context window (`context_limit`) is
  sent once more, since the server may compact on the repeat. Codex never repeats it. On the
  Claude route this is Claude's threshold compaction (`claude.py`), which pauses after writing
  its summary with its own prompt; the history continues from the opening items and that summary
  in OpenCode's checkpoint message, and a response without a summary (documented when tools are
  present) is followed by an `opencode` compaction.
- `opencode` (the default of any other route): the model fills in a summary template, kept with
  the newest items as text (`compaction_opencode.py`).
- `codex-summary`: Codex 0.160's local summary, kept as a user message without any tail. No
  route's default; selectable for comparison.

For the two summary methods the harness counts the context and asks the model for the summary in
a request without tools.

Every method keeps the run's opening items, which hold all instructions and user messages of a
run. An unusable summary fails the run instead of silently dropping what the learner knew
(Codex keeps a placeholder). Not ported from Codex: the token budgets of retained user messages,
the trimming of oversized outputs and the retry with a shorter history when the summary request
itself overflows, hooks, analytics and the model fallback.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: `core/src/compact_remote_v2.rs`
(`build_v2_compacted_history`), `core/src/compact.rs` (`run_compact_task_inner_impl`,
`build_compacted_history`), `core/src/responses_metadata.rs` (`CompactionTurnMetadata`) and
`prompts/templates/compact/`.
"""
from . import compaction_opencode as opencode
from .context import CLAUDE_ROUTE, CODEX_ROUTE

SERVER, OPENCODE, CODEX_SUMMARY = METHODS = ('server', 'opencode', 'codex-summary')
# Summary requests of one compaction: the first, and one more after an unusable reply.
SUMMARY_TRIES = 2
SUMMARIZATION_PROMPT = '''You are performing a CONTEXT CHECKPOINT COMPACTION. Create a handoff summary for another LLM that will resume the task.

Include:
- Current progress and key decisions made
- Important context, constraints, or user preferences
- What remains to be done (clear next steps)
- Any critical data, examples, or references needed to continue

Be concise, structured, and focused on helping the next LLM seamlessly continue the work.
'''
SUMMARY_PREFIX = ('Another language model started to solve this problem and produced a summary of its thinking '
                  'process. You also have access to the state of the tools that were used by that language model. '
                  'Use this to build on the work that has already been done and avoid duplicating work. Here is the '
                  'summary produced by the other language model, use the information in this summary to assist with '
                  'your own analysis:')


SERVER_ROUTES = (CODEX_ROUTE, CLAUDE_ROUTE)


def default_method(route):
    """Compaction is a property of the endpoint: the OpenAI (SIWC) and Claude routes compact server-side."""
    return SERVER if route in SERVER_ROUTES else OPENCODE


def parse_method(value, route):
    if value not in METHODS:
        raise ValueError('learner.compaction must be one of ' + ', '.join(METHODS))
    if value == SERVER and route not in SERVER_ROUTES:
        raise ValueError('learner.compaction "server" requires the OpenAI (SIWC) or Claude route')
    return value


def context_management(threshold):
    """The request field that makes the server compact once the context crosses `threshold`."""
    return [{'type': 'compaction', 'compact_threshold': threshold}]


def request_metadata():
    """`CompactionTurnMetadata` of a summary request between two requests of a turn."""
    return {'trigger': 'auto', 'reason': 'context_limit', 'implementation': 'responses', 'phase': 'mid_turn',
            'strategy': 'memento'}


def user_message(text):
    return {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': text}]}


def request_items(method, history, *, update, repeat):
    """The input of a summary request. `update`: the history holds an earlier summary; `repeat`:
    the previous reply to this request was unusable."""
    if method == CODEX_SUMMARY:
        return [*history, user_message(SUMMARIZATION_PROMPT)]
    return [*history, user_message(opencode.prompt(update)), *([user_message(opencode.NUDGE)] if repeat else [])]


def summary(response):
    """The text of the last assistant message of a completed summary response, else ''."""
    output = response.get('output')
    texts = ['\n'.join(part['text'] for part in item['content']
                       if isinstance(part, dict) and part.get('type') == 'output_text'
                       and isinstance(part.get('text'), str))
             for item in (output if isinstance(output, list) else ())
             if isinstance(item, dict) and item.get('type') == 'message' and item.get('role') == 'assistant'
             and isinstance(item.get('content'), list)]
    return texts[-1] if texts else ''


def usable(method, text):
    return opencode.filled(text) if method == OPENCODE else bool(text.strip())


def summary_replacement(method, opening, since, text):
    """The history after a summary of the opening items and the items `since`, which include any
    earlier summary."""
    if method == OPENCODE:
        return [*opening, user_message(opencode.checkpoint(text, opencode.recent(since)))]
    return [*opening, user_message(f'{SUMMARY_PREFIX}\n{text}')]


def server_replacement(opening, history, call_id):
    """The history after a response with `compaction` items: the opening items, then everything
    from the last compaction item on (the documented pruning). The call of this response, whose
    output is still to come, stays even if the compaction item follows it."""
    cut = max(i for i, item in enumerate(history) if item.get('type') == 'compaction')
    block = history[cut].get('claude')
    if block is not None:
        # Claude pauses after its summary (`claude.py`). Its API would drop the opening items
        # before the block, and sent after it they read as a new request, so the summary follows
        # them as a checkpoint, the same shape as after an `opencode` compaction.
        return [*opening, user_message(opencode.checkpoint(block['content'], ''))]
    kept = [item for item in history[:cut] if call_id is not None and item.get('call_id') == call_id]
    return [*opening, *kept, *history[cut:]]
