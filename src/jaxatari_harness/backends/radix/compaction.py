"""Context compaction of the Codex profiles, after Codex 0.160's automatic compaction.

When the context reaches the threshold (`codex_context.compaction_limit`), Codex replaces its
history with a shorter one and goes on. Which way it does that depends on the model provider, and
so it does here (`implementation`, by route):

- Server side (the Sign in with ChatGPT route, as OpenAI's Responses API documents it): every
  request carries `context_management: [{type: compaction, compact_threshold}]`. When the
  rendered context crosses the threshold, the server compacts in that very response and emits
  an opaque `compaction` item among the output items. Codex 0.160 itself asks for the same
  compaction with a `compaction_trigger` item, which this route rejects (see below); the
  history it keeps afterwards is the same, and is built by `server_replacement`.
- Local (any other route, as Codex does for a provider without remote compaction): the harness
  counts the context itself; at the threshold it asks the model for a summary with Codex's
  prompt in a request without tools, and keeps the reply as a user message
  (`local_replacement`).

Both keep the initial context (permissions, environment) and the real user messages and end with
the compaction item or the summary. Not ported: the token budgets that truncate retained user
messages (64,000 tokens remote, 20,000 local; the only user message of a capsule is its short
task prompt), the trimming of oversized tool outputs before a request (the threshold lies below
the model's window), Codex's hooks and analytics, and the model fallback.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: `core/src/compact_remote_v2.rs`
(`build_v2_compacted_history`), `core/src/compact.rs` (`run_compact_task_inner_impl`,
`build_compacted_history`, `insert_initial_context_before_last_real_user_or_summary`),
`core/src/responses_metadata.rs` (`CompactionTurnMetadata`) and `prompts/templates/compact/`.
"""
from .context import CODEX_ROUTE, ROUTE

SERVER = 'server_side'
LOCAL = 'responses'  # Codex's `CompactionImplementation` name of the local summary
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


def implementation(config):
    """Server-side compaction on the OpenAI route, the local summary on any other."""
    return SERVER if config.model_route in (ROUTE, CODEX_ROUTE) else LOCAL


def context_management(threshold):
    """The request field that makes the server compact once the context crosses `threshold`."""
    return [{'type': 'compaction', 'compact_threshold': threshold}]


def request_metadata():
    """`CompactionTurnMetadata` of the local compaction request between two requests of a turn."""
    return {'trigger': 'auto', 'reason': 'context_limit', 'implementation': LOCAL, 'phase': 'mid_turn',
            'strategy': 'memento'}


def user_message(text):
    return {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': text}]}


def is_summary(item):
    """A summary of an earlier local compaction (Codex's `is_summary_message`), which a new
    compaction summarizes again and does not keep."""
    content = item.get('content')
    return (isinstance(content, list) and bool(content) and isinstance(content[0], dict)
            and str(content[0].get('text', '')).startswith(SUMMARY_PREFIX + '\n'))


def request_items(history):
    """The input of the local compaction request, after the prefix."""
    return [*history, user_message(SUMMARIZATION_PROMPT)]


def summary(response):
    """The text of the last assistant message of a completed local compaction response."""
    output = response.get('output')
    texts = [
        '\n'.join(part['text'] for part in item['content'] if part.get('type') == 'output_text' and part.get('text'))
        for item in output if isinstance(output, list) and isinstance(item, dict)
        and item.get('type') == 'message' and item.get('role') == 'assistant' and isinstance(item.get('content'), list)]
    return texts[-1] if texts else ''


def _users(initial_context, history):
    """The real user messages (Codex's `parse_turn_item` user messages: not the initial
    context, not a summary)."""
    return [item for item in history[len(initial_context):]
            if item.get('type') == 'message' and item.get('role') == 'user' and not is_summary(item)]


def local_replacement(initial_context, history, text):
    """The history after a local compaction: the initial context, the real user messages, then
    the summary."""
    return [*initial_context, *_users(initial_context, history), user_message(f'{SUMMARY_PREFIX}\n{text}')]


def server_replacement(initial_context, history, call_index):
    """The history after a response with `compaction` items: the initial context, the real
    user messages, then everything from the last compaction item on (the documented pruning; the
    item carries what came before). A call of this response's action, whose output is still to
    come, stays even if the compaction item follows it (`call_index`, or None)."""
    last = max(i for i, item in enumerate(history) if item.get('type') == 'compaction')
    cut = last if call_index is None else min(last, call_index)
    return [*initial_context, *_users(initial_context, history[:cut]), *history[cut:]]
