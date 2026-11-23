"""APF-owned native policy tools dispatched through the trusted Broker.

Generic Radix (`backends/radix/`) never imports this module. `RadixBackend` attaches
`APFPolicyToolSurface` for the neutral-instruction study profiles (A/B, and later C/D).
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

from ..policies.policy_bundle import MAX_SOURCE_BYTES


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
            'fold': {'type': 'string', 'enum': ['fresh'], 'description': 'Development fold ("fresh").'},
            'episodes': {'type': 'integer', 'description': 'Number of fresh Train episodes to draw (>= 1).'},
        }
    else:
        test_props = {
            'fold': {'type': 'string', 'enum': ['train', 'validation'],
                     'description': 'Development fold to evaluate: "train" or "validation".'},
            'seeds': {'description': 'For fold="train": "all" or a list of declared Train start IDs.'},
        }
    if contract['test_frames'] == 'chosen':
        test_props['decisions'] = {
            'type': 'integer',
            'description': 'Decision horizon per episode (4 native frames per decision; required).',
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
                        'description': 'Ordered list of {old_text, new_text} replacements; fails atomically if any match is missing or ambiguous.',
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
            'description': 'Evaluate the current policy.py synchronously on permitted development starts and return results, budget status, and history handles.',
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
            'description': 'Retrieve a complete page of public trajectory records for an authorized history handle.',
            'strict': False,
            'parameters': {
                'type': 'object',
                'properties': {
                    'history': {'type': 'string', 'description': 'Authorized history handle from test_policy.'},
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
            'description': 'Read remaining native learning frames, wall time, development folds, and history storage usage.',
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


class APFPolicyToolSurface:
    """Native APF policy tools sharing identical behavior across variants A and B."""

    def __init__(self, capsule, broker, contract):
        self.capsule = Path(capsule).resolve(strict=True)
        self.broker = broker
        self.contract = contract
        self.definitions = native_policy_tool_definitions(contract)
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
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        except OSError as error:
            raise ValueError('cannot read policy.py: ' + error.strerror) from None
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError('policy.py must be a regular file')
            if before.st_size > MAX_SOURCE_BYTES:
                raise ValueError(f'policy.py exceeds {MAX_SOURCE_BYTES} byte limit')
            data = stream.read(MAX_SOURCE_BYTES + 1)
            after = os.fstat(stream.fileno())
        if (before.st_size != len(data) or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns):
            raise ValueError('policy.py changed while being read')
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
            raise ValueError('policy.py does not exist yet; use write_policy first')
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
                raise ValueError(f'edit {idx} old_text matched {matches} times; provide more surrounding context')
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
            raise ValueError('policy.py does not exist; write policy.py before testing')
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

    def dispatch(self, name, arguments, call_id, caller):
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
            return _error_reply('unknown tool: ' + str(name), code='unknown_tool')
        try:
            request, default_error, ok_status = builder(arguments)
        except ValueError as error:
            return _error_reply(str(error), code='invalid_arguments')
        # Broker dispatch runs outside local argument validation so fatal post-finish errors propagate like poll_once().
        reply = self.broker.dispatch_direct(request)
        if not reply.get('ok'):
            return _error_reply(str(reply.get('error', default_error)), code='broker_rejected')
        return _ok_reply({'ok': True, **reply['result']}, status=ok_status)
