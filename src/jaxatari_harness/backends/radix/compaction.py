"""Context compaction of the Codex profiles, after Codex 0.160's automatic compaction.

When the context reaches the threshold (`codex_context.compaction_limit`), Codex replaces its
history with a shorter one and goes on. It has two implementations, chosen by the model provider:
remote compaction v2 for OpenAI providers, which the Sign in with ChatGPT route is, and a local
summary for any other provider. Both are ported here; `implementation` chooses by route, and
radix has no other route yet, so the local one is not exercised live.

- Remote v2: the request is the normal request with a `compaction_trigger` item appended; the
  server answers with exactly one opaque `compaction` item. The history becomes the initial
  context, the real user messages and that item.
- Local: the request is the history plus a user message with the summarization prompt, sent
  without tools; the model's reply is the summary. The history becomes the initial context, the
  real user messages and the summary as a user message.

Both put the initial context (permissions, environment) before the last real user message, as
Codex's `insert_initial_context_before_last_real_user_or_summary` does. Not ported: the token
budgets that truncate retained user messages (64,000 tokens remote, 20,000 local; the only user
message of a capsule is its short task prompt), the trimming of oversized tool outputs before a
remote request (the threshold lies below the model's window), Codex's hooks and analytics, and the
model fallback.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: `core/src/compact_remote_v2.rs`
(`build_v2_compacted_history`, `collect_compaction_output`), `core/src/compact.rs`
(`run_compact_task_inner_impl`, `build_compacted_history`,
`insert_initial_context_before_last_real_user_or_summary`),
`core/src/responses_metadata.rs` (`CompactionTurnMetadata`) and `prompts/templates/compact/`.
"""
from .context import CODEX_ROUTE, ROUTE, InvalidResponse

REMOTE = 'responses_compaction_v2'  # Codex's `CompactionImplementation` names
LOCAL = 'responses'
# Codex caps the stream retries of a remote compaction below its general budget.
REMOTE_STREAM_RETRIES = 2
TRIGGER = {'type': 'compaction_trigger'}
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
    """Codex's `RemoteCompactionSupport`: v2 for the OpenAI route, local for any other."""
    return REMOTE if config.model_route in (ROUTE, CODEX_ROUTE) else LOCAL


def request_metadata(kind):
    """`CompactionTurnMetadata` of an automatic compaction between two requests of a turn."""
    return {'trigger': 'auto', 'reason': 'context_limit', 'implementation': kind, 'phase': 'mid_turn',
            'strategy': 'memento'}


def user_message(text):
    return {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': text}]}


def is_summary(item):
    """A summary of an earlier local compaction (Codex's `is_summary_message`), which a new
    compaction summarizes again and does not keep."""
    content = item.get('content')
    return (isinstance(content, list) and bool(content) and isinstance(content[0], dict)
            and str(content[0].get('text', '')).startswith(SUMMARY_PREFIX + '\n'))


def request_items(kind, history):
    """The input of the compaction request, after the prefix."""
    return [*history, TRIGGER if kind == REMOTE else user_message(SUMMARIZATION_PROMPT)]


def result(kind, response):
    """What a completed compaction response yields: the `compaction` item (remote; exactly one
    is expected, as in `collect_compaction_output`) or the text of the last assistant message
    (local)."""
    output = response.get('output')
    if not isinstance(output, list):
        raise InvalidResponse('Completed response requires output items')
    if kind == REMOTE:
        found = [item for item in output
                 if isinstance(item, dict) and item.get('type') in ('compaction', 'compaction_summary')]
        if (len(found) != 1 or not isinstance(found[0].get('encrypted_content'), str)
                or not found[0]['encrypted_content']):
            raise InvalidResponse('Expected exactly one compaction output item')
        return {**found[0], 'type': 'compaction'}
    texts = [
        '\n'.join(part['text'] for part in item['content'] if part.get('type') == 'output_text' and part.get('text'))
        for item in output
        if isinstance(item, dict) and item.get('type') == 'message' and item.get('role') == 'assistant'
        and isinstance(item.get('content'), list)]
    return texts[-1] if texts else ''


def replacement(kind, initial_context, history, outcome):
    """The history after compaction: the initial context, the real user messages (Codex's
    `parse_turn_item` user messages; the initial context is not one), then the compaction item
    or the summary."""
    users = [item for item in history[len(initial_context):]
             if item.get('type') == 'message' and item.get('role') == 'user' and not is_summary(item)]
    tail = outcome if kind == REMOTE else user_message(f'{SUMMARY_PREFIX}\n{outcome}')
    return [*initial_context, *users, tail]
