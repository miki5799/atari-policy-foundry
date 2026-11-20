"""Codex 0.160's request metadata for the `codex-0.160` profile, restated from `codex-rs`
(`core/src/responses_metadata.rs`, `client.rs` `build_websocket_headers`, `build_responses_options`).

Codex sends, per Responses request, a `client_metadata` object (installation, session, thread,
window and turn identifiers and a JSON turn-metadata blob) and, on the WebSocket upgrade or the
HTTP request, the same identifiers as headers (`session-id`, `thread-id`, `x-client-request-id`,
`x-codex-window-id`, `x-codex-turn-metadata`, `x-codex-routing-hint`). Values that describe Codex
itself or the user's machine are not reproduced: the client names itself honestly
(`ORIGINATOR`, `USER_AGENT`), and the Git workspace details, the beta-feature list, the tool
inventory and analytics flags of Codex's turn metadata are left out. The thread is the session
(Codex's root thread has the same identifier), and one run is one turn; each compaction starts
a new context window (`advance_window`), numbered from 0 like Codex's `window_number`.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the request metadata and
headers (`core/src/responses_metadata.rs`, `core/src/client.rs`) and the context window
advance (`core/src/state/auto_compact_window.rs`).
"""
import json
import uuid

ORIGINATOR = 'atari_policy_foundry'
USER_AGENT = 'atari-policy-foundry-radix/1'
TURN_STATE = 'x-codex-turn-state'
TURN_STATE_BYTES = 16 * 1024  # a longer server token is ignored


def new_identity(registration, model, effort, started_ms):
    """Per-run values: the installation identifier is a one-way hash of the local registration,
    the turn and context window identifiers are random."""
    return {'installation_id': str(uuid.uuid5(uuid.NAMESPACE_OID, 'foundry-installation:' + registration)),
            'turn_id': str(uuid.uuid4()), 'context_window_id': str(uuid.uuid4()), 'window_number': 0,
            'started_ms': started_ms, 'model': model, 'reasoning_effort': effort}


def window_id(identity, session):
    return f"{session}:{identity['window_number']}"


def advance_window(identity):
    """A compaction starts a new context window (`AutoCompactWindow::advance`): the number
    counts up and the window gets a new identifier."""
    identity['window_number'] += 1
    identity['context_window_id'] = str(uuid.uuid4())


def _blob(identity, session, kind, compaction=None):
    in_turn = kind in ('turn', 'compaction')
    blob = {'installation_id': identity['installation_id'], 'session_id': session, 'thread_id': session,
            'agent_name': '/root'}
    if in_turn:
        blob['turn_id'] = identity['turn_id']
    blob.update(window_id=window_id(identity, session), window_number=identity['window_number'],
                context_window_id=identity['context_window_id'],
                request_kind=kind, sandbox='seatbelt', sandbox_mode='workspace-write',
                auto_review_enabled=False)
    if in_turn:
        blob['turn_started_at_unix_ms'] = identity['started_ms']
    if compaction is not None:
        blob['compaction'] = compaction
    blob.update(model=identity['model'], reasoning_effort=identity['reasoning_effort'])
    return json.dumps(blob, ensure_ascii=True, separators=(',', ':'))


def client_metadata(identity, session, kind, compaction=None):
    """The `client_metadata` of one request of `kind` ('turn', 'prewarm' for the warm-up or
    'compaction' with its `CompactionTurnMetadata`)."""
    result = {'x-codex-installation-id': identity['installation_id'], 'session_id': session,
              'thread_id': session, 'x-codex-window-id': window_id(identity, session)}
    if kind in ('turn', 'compaction'):
        result['turn_id'] = identity['turn_id']
    result['x-codex-turn-metadata'] = _blob(identity, session, kind, compaction)
    return result


def headers(identity, session, kind):
    """The identity and routing headers Codex sends with a request or an upgrade."""
    return {'originator': ORIGINATOR, 'User-Agent': USER_AGENT, 'x-client-request-id': session,
            'session-id': session, 'thread-id': session, 'x-codex-window-id': window_id(identity, session),
            'x-codex-turn-metadata': _blob(identity, session, kind),
            'x-codex-routing-hint': 'model=' + identity['model']}


def turn_state(message):
    """The server's sticky-routing token in one `response.metadata` event message, else None
    (`codex-api` `ResponsesStreamEvent::turn_state`)."""
    if TURN_STATE.encode() not in message.lower():
        return None
    try:
        event = json.loads(message)
    except ValueError:
        return None
    found = event.get('headers') if isinstance(event, dict) and event.get('type') == 'response.metadata' else None
    for name, value in (found.items() if isinstance(found, dict) else ()):
        if name.lower() == TURN_STATE and isinstance(value, str) and 0 < len(value) <= TURN_STATE_BYTES:
            return value
    return None
