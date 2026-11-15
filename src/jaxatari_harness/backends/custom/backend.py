"""A serial model/action loop on the existing autonomous broker lifecycle."""
from io import BytesIO
from pathlib import Path
import shlex
import sys
import time

from ...autonomous import LearnerOutcome
from ...broker import write_json
from ...foundation_telemetry.telemetry import usage
from ..learner_runtime import python_identity, sha
from ..sandbox_tools import CapsuleCommand, sandbox_profile
from . import context
from .evidence import Transcript, TranscriptLimit, encoded_payload, payload_room
from .sse import provider_error, read_stream
from .transport import Exchange, ResponsesAPI


TOOL_PROBE = '''import errno,os,socket,statistics,sys
assert sys.version_info[:2] == (3, 12) and statistics.mean([2, 4]) == 3
assert 'OPENAI_API_KEY' not in os.environ
for name in sys.argv[1:]:
    for mode in ('rb', 'r+b'):
        try:
            with open(name, mode): pass
        except PermissionError:
            pass
        else:
            raise RuntimeError('protected file opened')
try:
    with socket.socket() as sock:
        code = sock.connect_ex(('127.0.0.1', 9))
except PermissionError as exc:
    code = exc.errno
assert code in (errno.EPERM, errno.EACCES)
print('sandbox probe ok')
'''


def _wait(pending, stop, broker):
    """Pump the broker on its owning thread while another process is pending."""
    closed = False
    stop_reason = None
    result = None

    def close(reason):
        nonlocal result, closed, stop_reason
        closed = True
        stop_reason = reason
        result = stop(reason)

    def checkpoint():
        nonlocal closed, result
        if closed:
            return
        if time.time() >= broker.deadline:
            close('wall_deadline')
        else:
            result = pending.poll()
            closed = result is not None

    broker.before_submission = lambda: close('accepted_submission')
    broker.learner_checkpoint = checkpoint
    try:
        while not closed:
            checkpoint()
            if not closed and not broker.poll_once():
                time.sleep(.005)
        return stop_reason, result
    finally:
        broker.before_submission = None
        broker.learner_checkpoint = None
        if not closed:
            close('coordinator_error')


def _response(exchange, limit):
    if len(exchange.payload) > limit:
        return None, 'response_limit'
    if exchange.outcome != 'terminal_response':
        return None, exchange.outcome
    stream = read_stream(BytesIO(exchange.payload), limit)
    if stream.outcome != 'terminal_response':
        return None, stream.outcome
    response = stream.response
    status = response.get('status')
    if status == 'completed':
        return response, None
    if status == 'incomplete':
        return response, 'incomplete_response'
    return response, provider_error(response, 'provider_failed')


def _usage(response, synthetic):
    reported = (response or {}).get('usage')
    if not isinstance(reported, dict):
        return usage()
    values = {key: reported.get(key) for key in ('input_tokens', 'output_tokens', 'total_tokens')}
    for field, key, target in (('input_tokens_details', 'cached_tokens', 'cached_input_tokens'),
                               ('output_tokens_details', 'reasoning_tokens', 'reasoning_output_tokens')):
        sub = reported.get(field)
        if isinstance(sub, dict):
            values[target] = sub.get(key)
    values = {k: v for k, v in values.items() if type(v) is int and 0 <= v < 2**63}
    origin = 'transport_synthetic' if synthetic else 'transport_reported'
    return usage(values, origin=origin)


class CustomBackend:
    def __init__(self, python, forbidden_paths, *, registration=None, transport=None):
        self.python = Path(python).absolute()
        self.forbidden_paths = tuple(Path(path).resolve(strict=True) for path in forbidden_paths)
        if not self.forbidden_paths:
            raise ValueError('explicit protected source paths required for sandbox proof')
        self.synthetic = transport is not None
        self.transport = transport if self.synthetic else ResponsesAPI(registration)
        self.prepared = None

    def prepare(self, recipe, capsule, private):
        self.prepared = None
        self.transport.prepare()
        capsule, private = capsule.resolve(), private.resolve()
        if sys.platform != 'darwin':
            raise ValueError('Custom learner requires macOS Seatbelt')
        identity = python_identity(self.python)
        targets = self.forbidden_paths
        if not self.synthetic:
            targets += (self.transport.protected_path,)
        targets += (private / 'sandbox-private-probe',)
        if any(p.is_relative_to(identity['base_prefix']) or p.is_relative_to(capsule) for p in targets):
            raise ValueError('public interpreter or capsule overlaps protected source')
        (capsule / '.tmp').mkdir()
        bindir = capsule / '.python-bin'
        bindir.mkdir()
        launcher = '#!/bin/sh\nexec ' + shlex.quote(identity['executable']) + ' -S -B "$@"\n'
        for name in ('python', 'python3'):
            path = bindir / name
            path.write_text(launcher)
            path.chmod(0o755)
        profile = private / 'custom-learner.sb'
        profile.write_text(sandbox_profile(capsule, identity))
        targets[-1].write_text('private sandbox probe')
        probe = None
        try:
            command = shlex.join(['python3', '-c', TOOL_PROBE, *map(str, targets)])
            probe = CapsuleCommand(capsule, profile, command, seconds=10, output_bytes=4096)
            while (result := probe.poll()) is None:
                time.sleep(.005)
            if result['exit_code'] != 0 or result['captured'] != b'sandbox probe ok\n':
                raise RuntimeError('custom public Python, protected-path or network preflight failed')
        finally:
            if probe is not None:
                probe.close('probe_cleanup')
            targets[-1].unlink()
        write_json(private / 'learner-python-preflight.json', {
            'identity': identity, 'profile_sha256': sha(profile),
            'source_paths_denied': len(targets), 'network_denied': True, 'native_frames': 0,
        })
        self.prepared = (recipe.sha256, capsule, private, profile, sha(profile), identity)

    def run(self, recipe, capsule, private, broker):
        capsule, private = capsule.resolve(), private.resolve()
        prepared, self.prepared = self.prepared, None
        if prepared is None or prepared[:3] != (recipe.sha256, capsule, private):
            raise RuntimeError('matching CustomBackend.prepare is required before learning')
        _, _, _, profile, profile_hash, identity = prepared
        contract, limits = recipe.contract, recipe.contract['learner_limits']
        if sha(profile) != profile_hash:
            raise ValueError('custom learner sandbox profile changed')
        # All attempts share one ordered logical history. Only observed output
        # and the exact tool result enter subsequent requests.
        history = context.initial_history()
        used_calls = set()
        attempt = 0
        terminal = broker._admit_telemetry(1)
        write_json(private / 'learner-launch.json', {'model': contract['model'], 'route': contract['model_route'],
            'reasoning_effort': contract['reasoning_effort'], 'limits': limits,
            'sandbox_profile_sha256': profile_hash, 'synthetic_transport': self.synthetic})
        try:
            with Transcript(private, limits['transcript_bytes']) as transcript:
                reason = 'request_limit'
                for index in range(1, limits['requests'] + 1):
                    if time.time() >= broker.deadline:
                        reason = 'wall_deadline'
                        break
                    body = context.wire(context.request(contract, history))
                    if len(body) > limits['request_bytes']:
                        reason = 'request_bytes_limit'
                        break
                    reason, items, action = self._model(body, index, transcript, limits, broker, used_calls)
                    attempt = index
                    if reason is not None:
                        break
                    call_id, command = action
                    used_calls.add(call_id)
                    history.extend(items)
                    if sha(profile) != profile_hash or sha(identity['executable']) != identity['executable_sha256']:
                        raise ValueError('custom learner tool runtime changed')
                    reason, delivered = self._tool(capsule, profile, command, call_id, attempt,
                                                   transcript, limits, broker)
                    if reason is not None:
                        break
                    history.append({'type': 'function_call_output', 'call_id': call_id, 'output': delivered})
                    reason = 'request_limit'
        except TranscriptLimit:
            reason = 'transcript_limit'
        except OSError as error:
            broker.poison_telemetry(error)
            raise
        submission = broker.finish_request
        broker._telemetry_event('custom_learner_stopped', admission=terminal, boundary='coordinator_run',
            stop_reason=reason, correlation={'attempt': attempt})
        write_json(private / 'learner-status.json', {'state': 'finished', 'stop_reason': reason,
            'attempts': attempt, 'deadline_reached': reason == 'wall_deadline',
            'submission_request_id': submission['request_id'] if submission is not None else None,
            'cleanup_scope': 'owned-process-group-and-observed-descendants'})
        return LearnerOutcome(0 if reason == 'accepted_submission' else 1,
                              reason == 'wall_deadline', stop_reason=reason)

    def _model(self, body, attempt, transcript, limits, broker, used_calls):
        transcript.require(payload_room(len(body)) + payload_room(limits['response_bytes']) + 2048)
        lease = broker._admit_telemetry(2)
        correlation = {'request_id': f'custom-model-{attempt}', 'attempt': 1}
        transcript.append('model_request', attempt=attempt, correlation=correlation, body_b64=encoded_payload(body))
        broker._telemetry_event('request_started', admission=lease, boundary='http_attempt',
            correlation=correlation, input_utf8_bytes=len(body), observation='transport_dispatch_requested')
        time_left = broker.deadline - time.time()
        if time_left <= 0:
            stop, exchange = 'wall_deadline', Exchange('not_dispatched')
        else:
            try:
                pending = self.transport.start(body, response_bytes=limits['response_bytes'], timeout=time_left)
            except OSError:
                stop, exchange = None, Exchange('transport_launch_error')
            else:
                def cancel(reason):
                    pending.close()
                    return Exchange('transport_interrupted')

                stop, exchange = _wait(pending, cancel, broker)
        response, reason = _response(exchange, limits['response_bytes'])
        items = action = None
        if stop is None and reason is None:
            try:
                items, action = context.next_action(response, used_calls)
                if action is None:
                    reason = 'model_stopped'
            except context.InvalidResponse:
                reason = 'invalid_response'
        payload = exchange.payload if len(exchange.payload) <= limits['response_bytes'] else b''
        observed_usage = _usage(response, self.synthetic)
        transcript.append('model_exchange', attempt=attempt, transport_outcome=exchange.outcome,
            http_status=exchange.http_status, response_b64=encoded_payload(payload) if payload else None,
            outcome=stop or reason or 'tool_requested', usage=observed_usage,
            call_id=action[0] if action is not None else None)
        broker._telemetry_event('request_completed', admission=lease, boundary='http_attempt',
            correlation=correlation, http_status=exchange.http_status, outcome=stop or reason or 'tool_requested',
            reported_usage=observed_usage, succeeded=stop is None and reason in (None, 'model_stopped'))
        return stop or reason, items, action

    def _tool(self, capsule, profile, command, call_id, attempt, transcript, limits, broker):
        # A byte of captured stdout can expand to six escaped characters,
        # twice over when the delivered JSON string is recorded in JSONL.
        transcript.require(payload_room(limits['tool_output_bytes']) + 12 * limits['tool_output_bytes'] + 2048)
        lease = broker._admit_telemetry(2)
        correlation = {'request_id': f'custom-model-{attempt}', 'tool_call_id': call_id}
        transcript.append('tool_started', attempt=attempt, call_id=call_id)
        broker._telemetry_event('custom_tool_started', admission=lease, boundary='coordinator_run', correlation=correlation)
        if time.time() >= broker.deadline:
            transcript.append('tool_skipped', attempt=attempt, call_id=call_id, reason='wall_deadline')
            broker._telemetry_event('custom_tool_closed', admission=lease, boundary='coordinator_run',
                correlation=correlation, stop_reason='wall_deadline')
            return 'wall_deadline', None
        pending = CapsuleCommand(capsule, profile, command, seconds=limits['tool_seconds'],
                                 output_bytes=limits['tool_output_bytes'])
        broker.mailbox_tool_call = call_id
        try:
            stop, result = _wait(pending, pending.close, broker)
        finally:
            broker.mailbox_tool_call = None
        captured = result.pop('captured')
        shown = {'output': captured.decode('utf-8', 'replace'), 'exit_code': result['exit_code'],
                 'reason': result['reason'], 'truncated': result['reason'] == 'tool_output_limit'}
        delivered = context.wire(shown).decode() if stop is None else None
        transcript.append('tool_result', attempt=attempt, call_id=call_id, **result,
                          captured_b64=encoded_payload(captured), model_history_output=delivered)
        broker._telemetry_event('custom_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=result['exit_code'], stop_reason=result['reason'])
        return stop, delivered
