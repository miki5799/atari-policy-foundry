"""APF-owned native policy tools dispatched through the trusted Broker.

Generic Radix (`backends/radix/`) never imports this module. `RadixBackend` attaches
`APFPolicyToolSurface` for the neutral-instruction study profiles A to D (C and D with the
game tools) and `APFHostSurface` for the tool-free baselines L0 and L1.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from ..environments.actions import ACTION_NAMES
from ..policies.policy_bundle import MAX_SOURCE_BYTES, _read_source as read_policy_source


def _json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _error_reply(message, *, code='tool_error'):
    raw = _json_text({'ok': False, 'error': message}).encode('utf-8')
    return raw.decode('utf-8'), None, raw, {'status': code}


def _ok_reply(payload, *, status='ok'):
    raw = _json_text(payload).encode('utf-8')
    return raw.decode('utf-8'), None, raw, {'status': status}


def _parse_args(arguments, allowed, required=()):
    def reject_constant(value):
        raise ValueError('non-finite JSON constant: ' + value)

    try:
        parsed = json.loads(arguments, parse_constant=reject_constant)
    except (ValueError, TypeError) as error:
        raise ValueError('invalid JSON arguments: ' + str(error)) from None
    if not isinstance(parsed, dict):
        raise ValueError('arguments must be a JSON object')
    unknown = set(parsed) - set(allowed)
    if unknown:
        raise ValueError('unexpected argument(s): ' + ', '.join(sorted(unknown)))
    missing = set(required) - set(parsed)
    if missing:
        raise ValueError('missing required argument(s): ' + ', '.join(sorted(missing)))
    return parsed


def _int_arg(value, name, *, low=None, high=None):
    if type(value) is not int:
        raise ValueError(name + ' must be an integer')
    if low is not None and value < low:
        raise ValueError(f'{name} must be >= {low}')
    if high is not None and value > high:
        raise ValueError(f'{name} must be <= {high}')
    return value


def _syntax_check(source):
    try:
        ast.parse(source)
    except SyntaxError as error:
        return False, f'SyntaxError at line {error.lineno}: {error.msg}'
    except (ValueError, RecursionError, MemoryError) as error:
        return False, f'{type(error).__name__}: {error}'
    return True, None


def native_policy_tool_definitions(contract):
    """Exact shared 7-tool manifest for A and B (and base policy tools for C and D)."""
    fresh = bool(contract['panels'].get('fresh'))
    if fresh:
        test_props = {
            'fold': {'type': 'string', 'enum': ['fresh'], 'description': 'Fresh Train episodes ("fresh").'},
            'episodes': {'type': 'integer', 'description': 'Number of fresh Train episodes to draw (>= 1).'},
        }
    else:
        test_props = {
            'fold': {'type': 'string', 'enum': ['train', 'validation'],
                     'description': 'Starts to evaluate: "train" (Train starts) or "validation" (the next Validation panel).'},
            'seeds': {'anyOf': [{'type': 'string', 'enum': ['all']},
                                {'type': 'array', 'items': {'type': 'integer'}, 'minItems': 1}],
                      'description': 'Required for fold="train", omitted for "validation": "all" or a list of '
                                     f'Train start IDs {list(contract["panels"]["train"])}.'},
        }
    if contract['test_frames'] == 'chosen':
        test_props['decisions'] = {
            'type': 'integer',
            'description': 'Decision horizon per episode, in decisions of 4 native frames. Required.',
        }
    else:
        test_props['decisions'] = {
            'type': 'integer',
            'description': f'Optional decision horizon; must equal the fixed run horizon ({contract["test_frames"] // 4}).',
        }

    return [
        {
            'type': 'function',
            'name': 'read_policy',
            'description': 'Read the current policy.py source (optionally a 1-based inclusive line range).',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {
                    'start_line': {'type': 'integer', 'description': 'Optional 1-based start line.'},
                    'end_line': {'type': 'integer', 'description': 'Optional 1-based inclusive end line.'},
                },
                'required': [],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'write_policy',
            'description': 'Replace policy.py atomically with complete UTF-8 Python source (<= 200,000 bytes).',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {
                    'content': {'type': 'string', 'description': 'Complete Python source for policy.py.'},
                },
                'required': ['content'],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'edit_policy',
            'description': 'Apply one or more exact unique text replacements atomically to policy.py.',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {
                    'edits': {
                        'type': 'array',
                        'description': 'Ordered list of {old_text, new_text} replacements. Fails atomically if any match is missing or ambiguous.',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'old_text': {'type': 'string', 'description': 'Exact unique substring currently in policy.py.'},
                                'new_text': {'type': 'string', 'description': 'Replacement substring.'},
                            },
                            'required': ['old_text', 'new_text'],
                            'additionalProperties': False,
                        },
                    },
                },
                'required': ['edits'],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'test_policy',
            'description': 'Evaluate the current policy.py synchronously on Train starts or a Validation panel and return results, budget status, and history handles.',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': test_props,
                'required': ['fold', 'decisions'] if contract['test_frames'] == 'chosen' else ['fold'],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'read_history',
            'description': ('Retrieve a complete page of public trajectory records for a history handle.'
                            if contract['tools'] != 'interactive' else
                            'Retrieve a complete page of public trajectory records for a history handle '
                            'from test_policy or a game tool.'),
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {
                    'history': {'type': 'string', 'description': 'History handle from test_policy.'
                                if contract['tools'] != 'interactive' else 'History handle from test_policy or a game tool.'},
                    'start': {'type': 'integer', 'description': '0-based starting row index (default 0).'},
                    'count': {'type': 'integer', 'description': 'Rows to return, 1..128 (default 64).'},
                    'fields': {
                        'type': 'array',
                        'items': {'type': 'string'},
                        'description': 'Optional allowlist of row fields to return.',
                    },
                },
                'required': ['history'],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'get_status',
            'description': 'Read `seconds_remaining`, `native_frame_budget` and `charged_native_frames` (remaining frames are the difference), the Train starts and Validation panels (under `development_folds`), and history storage usage.',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {},
                'required': [],
                'additionalProperties': False,
            },
        },
        {
            'type': 'function',
            'name': 'submit_policy',
            'description': 'Submit the current policy.py as the final policy and finish learning.',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {},
                'required': [],
                'additionalProperties': False,
            },
        },
    ]


def _function(name, description, properties, required=()):
    return {'type': 'function', 'name': name, 'description': description, 'strict': False,
            'parameters': {'type': 'object', 'properties': properties, 'required': list(required),
                           'additionalProperties': False}}


_SESSION = {'session': {'type': 'string', 'description': 'Session handle from game_open.'}}
_CHECKPOINT = {'checkpoint': {'type': 'string', 'description': 'Checkpoint handle from game_clone.'}}


def game_tool_definitions(contract):
    """Native interactive-game tools of C and D over the broker's session protocol."""
    starts = list(contract['panels']['train'])
    return [
        _function('game_open', 'Open an interactive game session and return its handle.', {}),
        _function('game_reset', 'Start the session at a Train start and return the first observation.',
                  {**_SESSION, 'start': {'type': 'integer', 'description': f'Train start ID {starts}.'},
                   'max_decisions': {'type': 'integer', 'description': 'Optional decision guard for this episode.'}},
                  ('session', 'start')),
        _function('game_observe', "Return the session's current observation and state.", _SESSION, ('session',)),
        _function('game_step', 'Execute 1..256 actions in order (stopping at the episode end) and return '
                  'their rewards and the resulting observation and state.',
                  {**_SESSION, 'actions': {'type': 'array', 'minItems': 1, 'maxItems': 256,
                                           'items': {'anyOf': [{'type': 'integer'}, {'type': 'string'}]},
                                           'description': 'Action IDs 0..17 or exact uppercase ALE action names.'}},
                  ('session', 'actions')),
        _function('game_rollout', 'Let a fresh, reset instance of the current policy.py act from the current '
                  'state for up to `decisions` decisions or the episode end, and return the rewards and the '
                  'resulting observation and state.',
                  {**_SESSION, 'decisions': {'type': 'integer', 'description': 'Maximum decisions (>= 1).'}},
                  ('session', 'decisions')),
        _function('game_clone', "Save the session's exact state, including the game's random state, as a checkpoint.",
                  {**_SESSION, 'label': {'type': 'string', 'description': 'Optional label (<= 200 characters).'}},
                  ('session',)),
        _function('game_restore', 'Continue the session exactly from a checkpoint.', {**_SESSION, **_CHECKPOINT},
                  ('session', 'checkpoint')),
        _function('game_release', 'Free a checkpoint.', _CHECKPOINT, ('checkpoint',)),
        _function('game_close', 'Close a session.', _SESSION, ('session',)),
    ]


def _public_observation(obs):
    """The policy observation fields only, as `read_history` projects them."""
    return {'episode_step': obs['episode_step'], 'objects': [
        {k: obj[k] for k in ('category', 'x', 'y', 'width', 'height', 'hud', 'orientation', 'value') if k in obj}
        for obj in obs['objects']]}


_STATE_KEYS = ('terminated', 'truncated', 'decisions', 'history', 'start_id', 'startup_native_frames', 'budget', 'checkpoint', 'label',
               'continuation', 'steps', 'rewards', 'reward_total', 'session', 'released', 'closed')


class APFPolicyToolSurface:
    """Native APF policy tools sharing identical behavior across variants A and B."""

    def __init__(self, capsule, broker, contract):
        self.capsule = Path(capsule).resolve(strict=True)
        self.broker = broker
        self.contract = contract
        self.definitions = native_policy_tool_definitions(contract)
        if contract['tools'] == 'interactive':
            self.definitions += game_tool_definitions(contract)
        self.names = frozenset(tool['name'] for tool in self.definitions)

    def _policy_path(self):
        if self.capsule.is_symlink() or self.capsule.resolve() != self.capsule:
            raise ValueError('capsule boundary changed')
        target = self.capsule / 'policy.py'
        if target.is_symlink():
            raise ValueError('policy.py must not be a symlink')
        if target.exists() and target.is_dir():
            raise ValueError('policy.py must be a regular file, not a directory')
        if target.parent.resolve() != self.capsule:
            raise ValueError('policy path escapes capsule')
        return target

    def _read_source(self):
        target = self._policy_path()
        try:
            data = read_policy_source(target)
        except FileNotFoundError:
            return None
        except OSError as error:
            raise ValueError('cannot read policy.py: ' + (error.strerror or str(error))) from None
        try:
            return data.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('policy.py is not valid UTF-8') from None

    def _write_source(self, content):
        if not isinstance(content, str):
            raise ValueError('content must be a string')
        try:
            encoded = content.encode('utf-8')
        except UnicodeEncodeError:
            raise ValueError('policy source must be valid UTF-8') from None
        if not content.strip():
            raise ValueError('policy source must be nonempty')
        if len(encoded) > MAX_SOURCE_BYTES:
            raise ValueError(f'policy source exceeds {MAX_SOURCE_BYTES} byte limit ({len(encoded)} bytes)')
        target = self._policy_path()
        fd, temp_name = tempfile.mkstemp(prefix='.policy-', dir=self.capsule)
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(encoded)
                stream.flush()
            # Re-verify target is not a symlink right before atomic replace.
            if target.is_symlink() or (target.exists() and target.is_dir()):
                raise ValueError('policy.py must be a regular file')
            os.replace(temp_path, target)
        finally:
            temp_path.unlink(missing_ok=True)
        digest = hashlib.sha256(encoded).hexdigest()
        syntax_ok, syntax_error = _syntax_check(content)
        return {
            'ok': True,
            'sha256': digest,
            'bytes': len(encoded),
            'lines': len(content.splitlines()),
            'syntax_ok': syntax_ok,
            'syntax_error': syntax_error,
        }

    def _read_policy(self, arguments):
        args = _parse_args(arguments, ('start_line', 'end_line'))
        start_line = _int_arg(args['start_line'], 'start_line', low=1) if 'start_line' in args else None
        end_line = _int_arg(args['end_line'], 'end_line', low=1) if 'end_line' in args else None
        if start_line is not None and end_line is not None and end_line < start_line:
            raise ValueError('end_line must be >= start_line')
        source = self._read_source()
        if source is None:
            return _ok_reply({'ok': True, 'exists': False, 'message': 'policy.py does not exist yet'})
        lines = source.splitlines(keepends=True)
        total = len(lines)
        start = 1 if start_line is None else min(start_line, total + 1)
        end = total if end_line is None else min(end_line, total)
        sliced = ''.join(lines[start - 1:end]) if start <= end else ''
        return _ok_reply({
            'ok': True,
            'exists': True,
            'sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
            'bytes': len(source.encode('utf-8')),
            'total_lines': total,
            'start_line': start if total else 0,
            'end_line': end if total else 0,
            'content': sliced,
        })

    def _write_policy(self, arguments):
        args = _parse_args(arguments, ('content',), ('content',))
        return _ok_reply(self._write_source(args['content']))

    def _edit_policy(self, arguments):
        args = _parse_args(arguments, ('edits',), ('edits',))
        edits = args['edits']
        if not isinstance(edits, list) or not edits:
            raise ValueError('edits must be a nonempty array of {old_text, new_text} objects')
        source = self._read_source()
        if source is None:
            raise ValueError('policy.py does not exist yet. Use write_policy first')
        updated = source
        for idx, item in enumerate(edits, 1):
            if not isinstance(item, dict) or set(item) != {'old_text', 'new_text'}:
                raise ValueError(f'edit {idx} requires exactly old_text and new_text')
            old_text, new_text = item['old_text'], item['new_text']
            if not isinstance(old_text, str) or not isinstance(new_text, str):
                raise ValueError(f'edit {idx} old_text and new_text must be strings')
            if not old_text:
                raise ValueError(f'edit {idx} old_text must be nonempty')
            matches = updated.count(old_text)
            if matches == 0:
                raise ValueError(f'edit {idx} old_text not found in policy.py')
            if matches > 1:
                raise ValueError(f'edit {idx} old_text matched {matches} times. Provide more surrounding context')
            updated = updated.replace(old_text, new_text, 1)
        result = self._write_source(updated)
        result['edits_applied'] = len(edits)
        return _ok_reply(result)

    def _test_policy_request(self, arguments):
        fresh = bool(self.contract['panels'].get('fresh'))
        allowed = ('fold', 'episodes', 'decisions') if fresh else ('fold', 'seeds', 'decisions')
        args = _parse_args(arguments, allowed, ('fold',))
        fold = args['fold']
        if fresh and fold != 'fresh':
            raise ValueError('fold must be "fresh" in fresh-starts mode')
        if not fresh and fold not in ('train', 'validation'):
            raise ValueError('fold must be "train" or "validation"')
        source = self._read_source()
        if source is None:
            raise ValueError('policy.py does not exist. Write policy.py before testing')
        if not source.strip():
            raise ValueError('policy.py must be nonempty')
        request = {'op': 'evaluate', 'source': source, 'fold': fold}
        if fresh:
            if 'episodes' not in args:
                raise ValueError('episodes is required for fold="fresh"')
            request['episodes'] = _int_arg(args['episodes'], 'episodes', low=1)
        elif fold == 'train':
            if 'seeds' not in args:
                raise ValueError('seeds is required for fold="train" (pass "all" or a list of Train start IDs)')
            seeds = args['seeds']
            if seeds != 'all':
                if not isinstance(seeds, list) or not seeds or any(type(s) is not int for s in seeds):
                    raise ValueError('seeds must be "all" or a nonempty list of integer Train start IDs')
            request['seeds'] = seeds
        elif 'seeds' in args:
            raise ValueError('omit seeds for fold="validation"')
        if 'decisions' in args:
            request['max_decisions'] = _int_arg(args['decisions'], 'decisions', low=1)
        return request, 'policy test failed', 'ok'

    def _read_history_request(self, arguments):
        args = _parse_args(arguments, ('history', 'start', 'count', 'fields'), ('history',))
        history = args['history']
        if not isinstance(history, str) or not history:
            raise ValueError('history must be a nonempty handle string')
        request = {'op': 'experiment', 'method': 'history', 'history': history}
        if 'start' in args:
            request['start'] = _int_arg(args['start'], 'start', low=0)
        request['count'] = _int_arg(args['count'], 'count', low=1, high=128) if 'count' in args else 64
        if 'fields' in args:
            fields = args['fields']
            if not isinstance(fields, list) or any(not isinstance(f, str) for f in fields):
                raise ValueError('fields must be a list of field names')
            request['fields'] = fields
        return request, 'history request failed', 'ok'

    def _get_status_request(self, arguments):
        _parse_args(arguments, ())
        return {'op': 'status'}, 'status request failed', 'ok'

    def _submit_policy_request(self, arguments):
        _parse_args(arguments, ())
        return {'op': 'finish'}, 'submission failed', 'submitted'

    def _game_request(self, name, arguments):
        if self.contract['tools'] != 'interactive':
            raise KeyError(name)
        method = name[len('game_'):]
        fields = {'open': (), 'reset': ('session', 'start', 'max_decisions'), 'observe': ('session',),
                  'step': ('session', 'actions'), 'rollout': ('session', 'decisions'),
                  'clone': ('session', 'label'), 'restore': ('session', 'checkpoint'),
                  'release': ('checkpoint',), 'close': ('session',)}[method]
        required = [f for f in fields if f not in ('max_decisions', 'label')]
        args = _parse_args(arguments, fields, required)
        request = {'op': 'experiment', 'method': {'step': 'steps'}.get(method, method)}
        for key in ('session', 'checkpoint', 'label'):
            if key in args:
                if not isinstance(args[key], str):
                    raise ValueError(key + ' must be a string')
                request[key] = args[key]
        if method == 'reset':
            request['seed'] = _int_arg(args['start'], 'start', low=0)
            if 'max_decisions' in args:
                request['max_decisions'] = _int_arg(args['max_decisions'], 'max_decisions', low=1)
        elif method == 'step':
            actions = args['actions']
            if not isinstance(actions, list) or not 1 <= len(actions) <= 256:
                raise ValueError('actions must be a list of 1..256 actions')
            request['actions'] = [ACTION_NAMES.index(a) if isinstance(a, str) and a in ACTION_NAMES
                                  else _int_arg(a, 'action', low=0, high=17) for a in actions]
        elif method == 'rollout':
            request['decisions'] = _int_arg(args['decisions'], 'decisions', low=1)
            source = self._read_source()
            if source is None or not source.strip():
                raise ValueError('policy.py does not exist. Write policy.py before a rollout')
            request['source'] = source
        return request

    @staticmethod
    def _game_result(result):
        """Observation, state and rewards; per-step rows are read through `read_history`."""
        public = {key: result[key] for key in _STATE_KEYS if key in result}
        if 'observation' in result:
            public['observation'] = _public_observation(result['observation'])
        if 'rows' in result:
            public['steps'] = len(result['rows'])
            public['rewards'] = [row['reward'] for row in result['rows']]
            public['reward_total'] = sum(public['rewards'])
        return public

    def dispatch(self, name, arguments, call_id, caller):
        if name.startswith('game_') and self.contract['tools'] == 'interactive' and name in self.names:
            try:
                request = self._game_request(name, arguments)
            except ValueError as error:
                return _error_reply(str(error), code='invalid_arguments')
            reply = self.broker.dispatch_direct(request)
            if not reply.get('ok'):
                return _error_reply(str(reply.get('error', 'game request failed')), code='broker_rejected')
            return _ok_reply({'ok': True, **self._game_result(reply['result'])})
        local_handlers = {
            'read_policy': self._read_policy,
            'write_policy': self._write_policy,
            'edit_policy': self._edit_policy,
        }
        broker_builders = {
            'test_policy': self._test_policy_request,
            'read_history': self._read_history_request,
            'get_status': self._get_status_request,
            'submit_policy': self._submit_policy_request,
        }
        local = local_handlers.get(name)
        if local is not None:
            try:
                return local(arguments)
            except ValueError as error:
                return _error_reply(str(error), code='invalid_arguments')
        builder = broker_builders.get(name)
        if builder is None:
            return _error_reply('tool unavailable: ' + str(name), code='unavailable_tool')
        try:
            request, default_error, ok_status = builder(arguments)
        except ValueError as error:
            return _error_reply(str(error), code='invalid_arguments')
        # Broker dispatch runs outside local argument validation so fatal post-finish errors propagate like poll_once().
        reply = self.broker.dispatch_direct(request)
        if not reply.get('ok'):
            return _error_reply(str(reply.get('error', default_error)), code='broker_rejected')
        return _ok_reply({'ok': True, **reply['result']}, status=ok_status)


FENCE = re.compile(r'```[^\n`]*\n(.*?)```', re.DOTALL)
L1_EVIDENCE_BYTES = 64 * 1024  # trajectory rows of the worst episode per L1 report
L1_INVALID_REPLIES = 3  # consecutive replies without a policy or SUBMIT that end L1


def policy_from_reply(text):
    """The last fenced code block of a reply, or None. The one extraction rule of L0 and L1."""
    blocks = FENCE.findall(text)
    return blocks[-1] if blocks else None


class APFHostSurface(APFPolicyToolSurface):
    """L0 and L1: no learner tools. The host saves the policy of every reply; L0 submits it
    unchanged, L1 tests it on all Train starts at the run's fixed horizon and reports the test
    result and the tail of the worst episode's trajectory, until SUBMIT or the frame budget ends."""

    def __init__(self, capsule, broker, contract):
        super().__init__(capsule, broker, contract)
        self.definitions, self.names = [], frozenset()
        self.invalid = 0

    def dispatch(self, name, arguments, call_id, caller):
        return _error_reply('tool unavailable: ' + str(name), code='unavailable_tool')

    def _direct(self, request):
        reply = self.broker.dispatch_direct(request)
        if not reply.get('ok'):
            raise RuntimeError(str(reply.get('error')))
        return reply['result']

    def reply(self, text, caller):
        source = policy_from_reply(text)
        if self.contract['learner_profile'] == 'apf-l0-prior':
            try:
                self._write_source(source if source is not None else '')
            except ValueError:
                return 'model_stopped', None  # no admissible policy: no submission, nothing to evaluate
            self.broker.dispatch_direct({'op': 'finish'})
            return 'model_stopped', None  # the harness reports an accepted submission as such
        if source is None:
            lines = [line.strip() for line in text.strip().splitlines()]
            if lines and lines[-1] == 'SUBMIT':
                self.broker.dispatch_direct({'op': 'finish'})
                return 'model_stopped', None
            return self._invalid('Your reply has no fenced code block and does not end with SUBMIT.')
        try:
            self._write_source(source)
        except ValueError as error:
            return self._invalid(str(error) + '.')
        self.invalid = 0
        status = self._direct({'op': 'status'})
        train = list(self.contract['panels']['train'])
        startup = self.contract['startup']
        start_frames = (startup['noop_native_frames'] or [0, 0])[1] + int(bool(startup['activation']))
        if (status['native_frame_budget'] - status['charged_native_frames']
                < len(train) * (self.contract['test_frames'] + start_frames)):
            return 'frame_budget', None
        try:
            result = self._direct({'op': 'evaluate', 'source': source, 'fold': 'train', 'seeds': 'all',
                                   'max_decisions': self.contract['test_frames'] // 4})
            return None, self._report(result)
        except RuntimeError as error:  # as `test_policy` reports a rejected test to A
            return None, 'The test of the policy in your last reply failed: ' + str(error)

    def _invalid(self, problem):
        self.invalid += 1
        if self.invalid >= L1_INVALID_REPLIES:
            return 'invalid_replies', None
        return None, (problem + ' Reply with the complete policy.py in a fenced code block, '
                      'or with SUBMIT alone to submit the current policy.py.')

    def _report(self, result):
        parts = ['Test result of the policy in your last reply (Train starts "all", '
                 f'{self.contract["test_frames"] // 4:,} decisions):', _json_text({'ok': True, **result})]
        episodes = [e for e in result.get('episodes', []) if e.get('history')]
        if not episodes:
            return '\n\n'.join(parts + ['No episode has a trajectory.'])
        worst = min(episodes, key=lambda e: (e['return'] if e.get('return') is not None else float('-inf'),
                                             e.get('seed', 0)))
        first = self._direct({'op': 'experiment', 'method': 'history', 'history': worst['history'], 'count': 1})
        total, rows, size, start = first['total'], [], 0, first['total']
        while start > 0 and size < L1_EVIDENCE_BYTES:
            count = min(128, start)
            page = self._direct({'op': 'experiment', 'method': 'history', 'history': worst['history'],
                                 'start': start - count, 'count': count})['rows']
            for row in reversed(page):
                encoded = len(_json_text(row).encode('utf-8')) + 1
                if size + encoded > L1_EVIDENCE_BYTES:
                    break
                rows.append(row)
                size += encoded
                start -= 1
            else:
                continue
            break
        rows.reverse()
        scope = ('all rows' if start == 0 else
                 f'rows {start} to {total - 1}, the end of the episode; rows 0 to {start - 1} are omitted '
                 f'to keep the report under {L1_EVIDENCE_BYTES // 1024} KB')
        parts += [f'Trajectory of the lowest-return episode (Train start {worst.get("seed")}, '
                  f'{total} rows): {scope}.', _json_text({'rows': rows, 'total': total})]
        return '\n\n'.join(parts)
