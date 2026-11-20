"""A serial model/action loop, run by a host.

The harness knows nothing about the experiment it serves. It takes a `context.Config` and a caller
that supplies the wall deadline, a way to let the caller's own work proceed while the harness
waits, the hooks of an accepted submission, and telemetry admission and events (`Caller` below).

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the retry loop and its
HTTPS fallback (`core/src/responses_retry.rs`, `core/src/client.rs`) and the code-mode call
handling (`core/src/tools/code_mode/execute_handler.rs`, `wait_handler.rs`,
`core/src/tools/handlers/sleep.rs`) and the compaction between requests
(`core/src/session/turn.rs`; the procedure is in `compaction.py`).
"""
from pathlib import Path
import hashlib
import itertools
import shlex
import sys
import time
import uuid

from ..learner_runtime import python_identity, sha
from ..sandbox_tools import CapsuleCommand, sandbox_profile
from . import apply_patch, code_mode, code_mode_host, code_mode_tools, compaction, context, metadata
from .unified_exec import Collect, ToolError, UnifiedExec
from .evidence import Transcript, TranscriptLimit, encoded_payload, payload_room, write_json
from .events import (CONNECTION, STREAM, STREAM_MAX_RETRIES, completed_response, connection_delay,
                     response_usage, retry_delay, retry_kind)
from .transport import Exchange, ResponsesAPI, WIRE_SLACK


INITIAL_CONTEXT = 2  # the permissions and environment items that open a Codex profile's history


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


class Caller:
    """What the harness needs from whoever runs it; duck-typed.

    - `deadline`: wall-clock time (`time.time()`) at which the run must end.
    - `poll()`: let the caller's own work proceed on this thread; true if it did any.
    - `hooks(before_submission, checkpoint)`: install (or, with None, remove) the callbacks the
      caller invokes when a submission is about to be accepted and at its own checkpoints.
    - `tool_call`: the id of the tool call being served, or None.
    - `submission`: the accepted submission (a dict with `request_id`) or None.
    - `admit(n)`: reserve n telemetry events and return the lease; `event(name, **fields)`
      records one; `poison(error)` marks telemetry unusable after a storage failure.
    """


def _wait(pending, stop, caller, tick=None):
    """Pump the caller on its owning thread while another process is pending. `tick` keeps
    background unified exec sessions drained meanwhile."""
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
        if time.time() >= caller.deadline:
            close('wall_deadline')
        else:
            result = pending.poll()
            closed = result is not None

    caller.hooks(lambda: close('accepted_submission'), checkpoint)
    try:
        while not closed:
            checkpoint()
            if tick is not None and not closed:
                tick()
            if not closed and not caller.poll():
                time.sleep(.005)
        return stop_reason, result
    finally:
        caller.hooks(None, None)
        if not closed:
            close('coordinator_error')


class _Delay:
    """A retry backoff that keeps pumping the caller like any other pending exchange."""

    def __init__(self, seconds):
        self.end = time.monotonic() + seconds

    def poll(self):
        return True if time.monotonic() >= self.end else None


class Agent:
    def __init__(self, python, forbidden_paths, *, registration=None, transport=None):
        self.python = Path(python).absolute()
        self.forbidden_paths = tuple(Path(path).resolve(strict=True) for path in forbidden_paths)
        if not self.forbidden_paths:
            raise ValueError('explicit protected source paths required for sandbox proof')
        self.synthetic = transport is not None
        self.registration = registration or 'synthetic'
        self.meta = None
        self.transport = transport if self.synthetic else ResponsesAPI(registration)
        self.prepared = None
        self.unified = None

    def prepare(self, config, capsule, private):
        self.prepared = None
        self.transport.prepare()
        capsule, private = capsule.resolve(), private.resolve()
        if sys.platform != 'darwin':
            raise ValueError('Radix harness requires macOS Seatbelt')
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
        codex = config.codex
        # Codex's apply_patch runs as the pinned Codex 0.160 executable (`apply_patch.py`); code
        # mode runs scripts in the pinned `codex-code-mode-host` (`code_mode_host.py`).
        patcher = apply_patch.executable_identity() if codex else None
        host = code_mode_host.host_identity() if config.code_mode else None
        entry = apply_patch.install_entry_point(private, patcher['path']) if codex else None
        profile = private / 'radix-learner.sb'
        profile.write_text(sandbox_profile(capsule, identity, pty=codex,
                                           executables=(patcher['path'], str(entry)) if patcher else ()))
        self.host_profile = None
        if host is not None:
            self.host_profile = private / 'code-mode-host.sb'
            self.host_profile.write_text(code_mode_host.host_profile(host['path']))
        targets[-1].write_text('private sandbox probe')
        probe = None
        try:
            command = shlex.join(['python3', '-c', TOOL_PROBE, *map(str, targets)])
            probe = CapsuleCommand(capsule, profile, command, seconds=10, output_bytes=4096)
            while (result := probe.poll()) is None:
                time.sleep(.005)
            if result['exit_code'] != 0 or result['captured'] != b'sandbox probe ok\n':
                raise RuntimeError('radix public Python, protected-path or network preflight failed')
        finally:
            if probe is not None:
                probe.close('probe_cleanup')
            targets[-1].unlink()
        write_json(private / 'learner-python-preflight.json', {
            'identity': identity, 'profile_sha256': sha(profile), 'apply_patch_executable': patcher,
            'code_mode_host': host and {**host, 'profile_sha256': sha(self.host_profile)},
            'source_paths_denied': len(targets), 'network_denied': True, 'native_frames': 0,
        })
        self.prepared = (config, capsule, private, profile, sha(profile), identity)
        self.patcher_identity = patcher
        self.host_identity = host

    def run(self, config, capsule, private, caller):
        capsule, private = capsule.resolve(), private.resolve()
        prepared, self.prepared = self.prepared, None
        if prepared is None or prepared[:3] != (config, capsule, private):
            raise RuntimeError('matching Agent.prepare is required before learning')
        _, _, _, profile, profile_hash, identity = prepared
        limits = config.limits
        if sha(profile) != profile_hash:
            raise ValueError('radix harness sandbox profile changed')
        # All attempts share one ordered logical history. Only observed output
        # and the exact tool result enter subsequent requests.
        codex = config.codex
        self.mode = 'code' if config.code_mode else 'direct' if codex else None
        self.host = None
        if codex:
            from .codex_context import opening
            history = opening(config.model, capsule, identity)
            # Our Codex runs set `allow_login_shell=false`; the direct profile keeps its login shell.
            self.unified = UnifiedExec(capsule, profile, allow_login_shell=self.mode == 'direct')
            self.patcher = apply_patch.ApplyPatch(capsule, profile, private, identity,
                                                  self.patcher_identity['path'], deadline=caller.deadline)
        else:
            history = context.initial_history()
        if self.mode == 'code':
            if sha(self.host_identity['path']) != self.host_identity['sha256']:
                raise ValueError('codex-code-mode-host changed')
        # One fresh random session per run: provider cache affinity key, never account-derived.
        session = str(uuid.uuid4())
        # The `codex-0.160` profile sends Codex's request metadata, warms the connection up and may
        # fall back to HTTPS; `meta` reaches the worker with every request (`metadata.py`).
        self.meta = None
        if codex:
            self.meta = {'identity': metadata.new_identity(self.registration, config.model,
                                                           config.reasoning_effort, int(time.time() * 1000)),
                         'warmup_items': len(context.request(config, [], session)['input']),
                         'transport': 'websocket'}
        used_calls = set()
        attempt = 0
        terminal = caller.admit(1)
        write_json(private / 'learner-launch.json', {'model': config.model, 'route': config.model_route,
            'model_retries': config.model_retries, 'learner_profile': config.profile,
            'learner_tools': config.tools,
            'reasoning_effort': config.reasoning_effort, 'limits': limits,
            'session_id': session, 'sandbox_profile_sha256': profile_hash, 'synthetic_transport': self.synthetic,
            'request_identity': self.meta and self.meta['identity']})
        try:
            with Transcript(private, config.limit('transcript_bytes')) as transcript:
                self.nested_context = (transcript, 0, None)
                if self.mode == 'code':
                    # One host and session per run, as Codex keeps one code-mode session per thread.
                    nested = code_mode_tools.NestedTools(capsule, self.unified, self.patcher, self._record_nested)
                    self.host = code_mode_host.HostSession(self.host_identity['path'], self.host_profile,
                                                           nested.dispatch)
                reason = 'request_limit'
                # `codex-0.160` contracts have no request count or size limit (context.NOT_IN_CODEX).
                indexes = range(1, limits['requests'] + 1) if 'requests' in limits else itertools.count(1)
                server = managed = None
                if codex:
                    from .codex_context import compaction_limit, context_tokens
                    context_limit = compaction_limit(config.model)
                    # Server-side compaction is asked for in every request; any other route compacts here.
                    server = compaction.implementation(config) == compaction.SERVER
                    managed = compaction.context_management(context_limit) if server else None
                self.last_total_tokens = 0
                self.compactions = 0
                since = len(history)
                for index in indexes:
                    if time.time() >= caller.deadline:
                        reason = 'wall_deadline'
                        break
                    self._notifications(history)
                    before = context_tokens(self.last_total_tokens, history[since:]) if codex else 0
                    if codex and not server and index > 1 and before >= context_limit:
                        # Codex 0.160 compacts here and always sends its next request.
                        reason = self._compact(config, history, history[:INITIAL_CONTEXT], index, before,
                                               context_limit, session, transcript, limits, caller, used_calls)
                        if reason is not None:
                            break
                        self.last_total_tokens = 0
                        since = len(history)
                    body = context.wire(context.request(config, history, session, self.meta and self.meta['identity'],
                                                        context_management=managed))
                    if 'request_bytes' in limits and len(body) > limits['request_bytes']:
                        reason = 'request_bytes_limit'
                        break
                    reason, items, action = self._model(body, session, index, transcript, limits, caller, used_calls)
                    attempt = index
                    if reason is not None:
                        break
                    call_id, name, payload = action
                    used_calls.add(call_id)
                    history.extend(items)
                    if server and any(item.get('type') == 'compaction' for item in items):
                        self._server_compacted(history, items, call_id, index, context_limit, transcript)
                    since = len(history)
                    if sha(profile) != profile_hash or sha(identity['executable']) != identity['executable_sha256']:
                        raise ValueError('radix harness tool runtime changed')
                    if self.mode == 'code':
                        reason, delivered = self._code(name, payload, call_id, attempt, transcript, caller)
                    elif codex:
                        reason, delivered = self._unified(name, payload, call_id, attempt, transcript, caller)
                    else:
                        reason, delivered = self._tool(capsule, profile, payload, call_id, attempt,
                                                       transcript, limits, caller)
                    if reason is not None:
                        break
                    custom = name in ('apply_patch', code_mode.PUBLIC_TOOL_NAME) and codex
                    kind = 'custom_tool_call_output' if custom else 'function_call_output'
                    history.append({'type': kind, 'call_id': call_id, 'output': delivered})
                    self._notifications(history)
                    reason = 'request_limit'
        except TranscriptLimit:
            reason = 'transcript_limit'
        except OSError as error:
            caller.poison(error)
            raise
        finally:
            self._close_sessions()
            self.transport.close()
        submission = caller.submission
        caller.event('radix_stopped', admission=terminal, boundary='coordinator_run',
            stop_reason=reason, correlation={'attempt': attempt})
        write_json(private / 'learner-status.json', {'state': 'finished', 'stop_reason': reason,
            'attempts': attempt, 'deadline_reached': reason == 'wall_deadline',
            'submission_request_id': submission['request_id'] if submission is not None else None,
            'cleanup_scope': 'owned-process-group-and-observed-descendants'})
        return reason

    def _compact(self, config, history, initial_context, index, before, limit, session, transcript, limits,
                 caller, used_calls):
        """The local compaction of Codex 0.160 between two requests (`compaction.py`): one model
        request through the same path as any other, then `history` is replaced in place. The
        transcript records the compaction with the replacement and its position; a failure
        ends the run, as it ends Codex's turn."""
        from .codex_context import context_tokens
        self.compactions += 1
        sent, tries = list(history), 0
        while True:
            tries += 1
            label = f'compaction-{self.compactions}.{tries}'  # each request is its own attempt
            body = context.wire(context.request(
                config, compaction.request_items(sent), session, self.meta['identity'],
                compaction=compaction.request_metadata(), tools=[]))
            reason, text, _ = self._model(body, session, label, transcript, limits, caller, used_calls, True)
            if reason == 'context_limit' and len(sent) > 1:
                sent = sent[1:]  # Codex: a summary that overflows drops the oldest item and retries
                continue
            break
        fields = {'attempt': label, 'implementation': compaction.LOCAL, 'after_request': index - 1,
                  'before_request': index, 'tokens_before': before, 'token_limit': limit,
                  'history_items_before': len(history),
                  'history_sha256': hashlib.sha256(context.wire(history)).hexdigest(),
                  'compaction_usage': self.last_usage}
        if reason is not None:
            transcript.append('compaction_failed', failure=reason, **fields)
            return reason
        new = compaction.local_replacement(initial_context, history, text)
        self._replace(history, new, fields, transcript)
        return None

    def _server_compacted(self, history, items, call_id, index, limit, transcript):
        """A response with `compaction` items: the server compacted in it (`compaction.py`).
        `history`, which now ends with the response's items, is replaced in place; the
        transcript records where the compaction items lay in the output and the usage of the
        response, which counted the context before the compaction."""
        base = len(history) - len(items)
        call = next((base + i for i, item in enumerate(items) if item.get('call_id') == call_id), None)
        self.compactions += 1
        fields = {'attempt': index, 'implementation': compaction.SERVER, 'after_request': index,
                  'before_request': index + 1, 'tokens_before': self.last_total_tokens, 'token_limit': limit,
                  'compaction_items_in_output': [i for i, item in enumerate(items) if item.get('type') == 'compaction'],
                  'history_items_before': len(history),
                  'history_sha256': hashlib.sha256(context.wire(history)).hexdigest(),
                  'compaction_usage': self.last_usage}
        self._replace(history, compaction.server_replacement(history[:INITIAL_CONTEXT], history, call), fields,
                      transcript)

    def _replace(self, history, new, fields, transcript):
        from .codex_context import context_tokens
        metadata.advance_window(self.meta['identity'])
        transcript.append('compaction', **fields, window_number=self.meta['identity']['window_number'],
                          context_window_id=self.meta['identity']['context_window_id'],
                          history_items_after=len(new), estimated_tokens_after=context_tokens(0, new),
                          replacement=new)
        history[:] = new
        self.last_total_tokens = 0  # the next response reports the context counted after the compaction

    def _model(self, body, session, attempt, transcript, limits, caller, used_calls, compact=None):
        """One model request with Codex 0.160's retry policy. A retryable failure sends the
        same full request again after Codex's backoff, on a new connection because a failed
        one is never continued. Tools run only after a completed response, so a retry never
        repeats a game effect; each try is its own transcript and telemetry attempt. A local
        compaction request (`compact`) returns its summary in place of the response items and
        has no action."""
        stream_retries = connection_retries = try_number = 0
        max_stream = STREAM_MAX_RETRIES
        while True:
            try_number += 1
            stop, reason, items, action, exchange = self._model_try(
                body, session, attempt, try_number, transcript, limits, caller, used_calls, compact)
            if stop is not None or reason in (None, 'model_stopped', 'invalid_response'):
                return stop or reason, items, action
            kind = retry_kind(exchange)
            if self.meta is not None and self.meta['transport'] == 'websocket' and exchange.http_status == 426:
                # Codex: an upgrade-required answer moves the session to HTTPS at once.
                kind = 'fallback'
                delay = 0
            elif kind == STREAM and stream_retries >= max_stream and self.meta is not None \
                    and self.meta['transport'] == 'websocket':
                # Codex: exhausted stream retries switch the rest of the session to HTTPS, with a
                # fresh retry budget and no wait.
                kind = 'fallback'
                delay = 0
                stream_retries = 0
            elif kind == CONNECTION:
                connection_retries += 1
                delay = connection_delay(connection_retries)
            elif kind == STREAM and stream_retries < max_stream:
                stream_retries += 1
                delay = retry_delay(exchange, stream_retries)
            else:
                return reason, None, None
            if time.time() + delay >= caller.deadline:
                # Codex would still be waiting to retry when the learning time ends: the run ends at
                # the deadline, with the caller and background tools still serving until then.
                stop, _ = _wait(_Delay(max(0, caller.deadline - time.time())), self._stop_tools, caller, self._pump)
                return stop or 'wall_deadline', None, None
            if kind == 'fallback':
                self.meta['transport'] = 'https'
            transcript.append('model_retry', attempt=attempt, after_try=try_number, failure=reason,
                              retry_kind=kind, stream_retries=stream_retries,
                              connection_retries=connection_retries, delay_seconds=round(delay, 3))
            stop, _ = _wait(_Delay(delay), self._stop_tools, caller)
            if stop is not None:
                return stop, None, None

    def _model_try(self, body, session, attempt, try_number, transcript, limits, caller, used_calls, compact=None):
        response_bytes = limits.get('response_bytes')  # None: the profile has no response limit
        transcript.require(payload_room(len(body) + WIRE_SLACK) + payload_room(response_bytes or 0) + 2048)
        lease = caller.admit(2)
        correlation = {'request_id': f'radix-model-{attempt}', 'attempt': try_number}
        # The transcript holds the message actually sent, once per exchange. The
        # request record fixes the logical full request by size and digest.
        transcript.append('model_request', attempt=attempt, try_number=try_number, correlation=correlation,
                          request_bytes=len(body), request_sha256=hashlib.sha256(body).hexdigest())
        caller.event('request_started', admission=lease, boundary='http_attempt',
            correlation=correlation, input_utf8_bytes=len(body), observation='transport_dispatch_requested')
        time_left = caller.deadline - time.time()
        if time_left <= 0:
            stop, exchange = 'wall_deadline', Exchange('not_dispatched')
        else:
            try:
                pending = self.transport.start(body, response_bytes=response_bytes, timeout=time_left,
                                              session=session, meta=self.meta)
            except OSError:
                stop, exchange = None, Exchange('transport_launch_error')
            else:
                def cancel(reason):
                    pending.close()
                    self._close_sessions()  # background unified exec work ends with the learner's turn
                    return Exchange('transport_interrupted', sent=getattr(pending, 'sent', b''))

                stop, exchange = _wait(pending, cancel, caller, self._pump)
        response, reason = completed_response(exchange, response_bytes)
        items = action = None
        if stop is None and reason is None:
            try:
                if compact is not None:
                    items = compaction.summary(response)
                else:
                    items, action = context.next_action(response, used_calls,
                                                        codex='code' if self.mode == 'code' else self.unified is not None)
                    if action is None:
                        reason = 'model_stopped'
            except context.InvalidResponse:
                reason = 'invalid_response'
        payload = exchange.payload if response_bytes is None or len(exchange.payload) <= response_bytes else b''
        observed_usage = response_usage(response, self.synthetic)
        self.last_usage = observed_usage
        if items is not None and compact is None:
            total = ((response or {}).get('usage') or {}).get('total_tokens')
            self.last_total_tokens = total if type(total) is int and total >= 0 else self.last_total_tokens
        transcript.append('model_exchange', attempt=attempt, try_number=try_number,
            transport_outcome=exchange.outcome, error_code=exchange.error_code,
            http_status=exchange.http_status, connection=exchange.connection, incremental=exchange.incremental,
            transport=exchange.transport, warmup=exchange.warmup, rejected_attempts=list(exchange.rejected_attempts),
            warmup_sent_b64=encoded_payload(exchange.warmup_sent) if exchange.warmup_sent else None,
            sent_b64=encoded_payload(exchange.sent) if exchange.sent else None,
            response_b64=encoded_payload(payload) if payload else None,
            outcome=stop or reason or ('compacted' if compact else 'tool_requested'), usage=observed_usage,
            call_id=action[0] if action is not None else None)
        caller.event('request_completed', admission=lease, boundary='http_attempt',
            correlation=correlation, http_status=exchange.http_status,
            outcome=stop or reason or ('compacted' if compact else 'tool_requested'),
            reported_usage=observed_usage, succeeded=stop is None and reason in (None, 'model_stopped'))
        return stop, reason, items, action, exchange

    def _pump(self):
        if self.unified is not None:
            self.unified.pump()
        if self.host is not None:
            self.host.pump()  # nested calls of yielded cells also run while the model thinks

    def _stop_tools(self, reason):
        """Stop callback of a wait that the run ends (accepted submission, deadline): capsule
        processes and cells stop before the caller stages the submitted policy."""
        self._close_sessions()
        return reason

    def _close_sessions(self):
        if self.host is not None:
            self.host.close()  # running cells end with the learner's turn, like Codex's interrupt
            self.host = None
        if self.unified is not None:
            self.unified.close()

    def _notifications(self, history):
        """Exec notifications enter the history as Codex injects them: after the step's outputs."""
        if self.host is not None:
            notices = self.host.take_notifications()
            # Codex drops an output whose call is gone from the history (`normalize.rs`
            # `remove_orphan_outputs`), as that of a cell started before a compaction.
            calls = {item.get('call_id') for item in history if item.get('type') in ('function_call', 'custom_tool_call')}
            history.extend(code_mode_tools.notification_item(call_id, text) for call_id, text in notices
                           if call_id in calls)

    def _record_nested(self, invocation, raw, record, seconds):
        transcript, attempt, call_id = self.nested_context
        transcript.require(payload_room(4 * 1024**2) + 2048)
        transcript.append('nested_tool_result', attempt=attempt, call_id=call_id, cell_id=invocation['cell_id'],
                          runtime_tool_call_id=invocation['runtime_tool_call_id'], tool=invocation['tool_name'],
                          input=invocation.get('input'), seconds=round(seconds, 6), **record,
                          captured_b64=encoded_payload(raw[:4 * 1024**2]))

    def _code(self, name, payload, call_id, attempt, transcript, caller):
        """One call of the `codex-0.160` profile: `exec`, `wait`, `clock.sleep` or
        `request_user_input_async` (`code_mode_tools.py`)."""
        transcript.require(payload_room(4 * 1024**2) + 12 * 64 * 1024 + 2048)
        lease = caller.admit(2)
        correlation = {'request_id': f'radix-model-{attempt}', 'tool_call_id': call_id}
        transcript.append('tool_started', attempt=attempt, call_id=call_id, tool=name, arguments=payload)
        caller.event('radix_tool_started', admission=lease, boundary='coordinator_run', correlation=correlation)
        if time.time() >= caller.deadline:
            transcript.append('tool_skipped', attempt=attempt, call_id=call_id, reason='wall_deadline')
            caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
                correlation=correlation, stop_reason='wall_deadline')
            return 'wall_deadline', None
        self.nested_context = (transcript, attempt, call_id)
        stop, record = None, {}
        try:
            if name == code_mode.PUBLIC_TOOL_NAME:
                delivered, stop, record = self._cell(payload, call_id, caller)
            elif name == code_mode.WAIT_TOOL_NAME:
                delivered, stop, record = self._cell_wait(payload, call_id, caller)
            elif name == 'sleep':
                delivered, stop = self._sleep(payload, caller)
            else:
                delivered = code_mode_tools.request_user_input(payload)
        except ToolError as error:
            delivered = str(error)
        transcript.append('tool_result', attempt=attempt, call_id=call_id, tool=name, **record,
                          model_history_output=delivered)
        caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=None, stop_reason=stop or record.get('status'))
        return stop, delivered

    def _host_result(self, pending, call_id, caller, max_tokens):
        """Await one host operation while the caller, unified exec and nested calls keep running;
        (model output, stop reason, record)."""
        caller.tool_call = call_id
        try:
            stop, result = _wait(pending, self._stop_tools, caller, self._pump)
        finally:
            caller.tool_call = None
        if stop is not None:
            return None, stop, {'stop': stop}
        status, value = result
        if status != 'ok':
            return value, None, {'status': 'host_error'}  # Codex: `RespondToModel(error)`
        (kind, body), = value.items()
        seconds = body['code_mode_host_duration_ns'] / 1e9
        return (code_mode.runtime_output(value, max_tokens, seconds), None,
                {'status': kind, 'cell_id': body['cell_id'], 'host_seconds': seconds})

    def _cell(self, source, call_id, caller):
        try:
            code, yield_ms, max_tokens = code_mode.parse_exec_source(source)
        except ValueError as error:
            return str(error), None, {'status': 'rejected'}
        try:
            pending = self.host.execute(call_id, code_mode.host_tool_definitions(), code,
                                        code_mode.DEFAULT_EXEC_YIELD_TIME_MS if yield_ms is None else yield_ms,
                                        max_tokens)
        except code_mode_host.HostError as error:
            return str(error), None, {'status': 'host_error'}
        return self._host_result(pending, call_id, caller, max_tokens)

    def _cell_wait(self, arguments, call_id, caller):
        cell_id, yield_ms, max_tokens, terminate = code_mode_tools.wait_arguments(arguments)
        try:
            pending = self.host.terminate(cell_id) if terminate else self.host.wait(cell_id, yield_ms)
        except code_mode_host.HostError as error:
            return str(error), None, {'status': 'host_error'}
        return self._host_result(pending, call_id, caller, max_tokens)

    def _sleep(self, arguments, caller):
        """`clock.sleep`: ends early when an exec notification arrives, Codex's new turn input."""
        duration = code_mode_tools.sleep_arguments(arguments)
        started = time.monotonic()
        host = self.host

        class Sleep(_Delay):
            def poll(self):
                if host is not None and host.notifications:
                    return 'interrupted'
                return 'completed' if time.monotonic() >= self.end else None

        stop, outcome = _wait(Sleep(duration / 1000), self._stop_tools, caller, self._pump)
        if stop is not None:
            return None, stop
        return code_mode_tools.sleep_output(time.monotonic() - started, outcome == 'interrupted'), None

    def _unified(self, name, arguments, call_id, attempt, transcript, caller):
        """One Codex unified exec call. A running command keeps its session between calls;
        every session ends at an accepted submission, the wall deadline or the end of the run."""
        transcript.require(payload_room(4 * 1024**2) + 12 * 64 * 1024 + 2048)
        lease = caller.admit(2)
        correlation = {'request_id': f'radix-model-{attempt}', 'tool_call_id': call_id}
        transcript.append('tool_started', attempt=attempt, call_id=call_id, tool=name, arguments=arguments)
        caller.event('radix_tool_started', admission=lease, boundary='coordinator_run', correlation=correlation)
        if time.time() >= caller.deadline:
            transcript.append('tool_skipped', attempt=attempt, call_id=call_id, reason='wall_deadline')
            caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
                correlation=correlation, stop_reason='wall_deadline')
            return 'wall_deadline', None
        stop, raw, record = None, b'', {}
        if name == 'apply_patch':
            # Applied synchronously by the pinned Codex executable (`apply_patch.py`), at the latest
            # until the learning deadline.
            try:
                delivered, raw, record = self.patcher.apply(arguments)
            except apply_patch.Deadline:
                delivered, stop, record = None, 'wall_deadline', {'stop': 'wall_deadline'}
        else:
            delivered, stop, raw, record = self._exec_call(name, arguments, call_id, caller)
        transcript.append('tool_result', attempt=attempt, call_id=call_id, tool=name, **record,
                          captured_b64=encoded_payload(raw[:4 * 1024**2]), model_history_output=delivered)
        caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=record.get('exit_code'), stop_reason=stop or record.get('stop'))
        return stop, delivered

    def _exec_call(self, name, arguments, call_id, caller):
        """One `exec_command` or `write_stdin` call: (model text, stop, captured bytes, record)."""
        try:
            pending, finish = self.unified.begin(name, self.unified.parse(name, arguments))
        except ToolError as error:
            return str(error), None, b'', {}

        def close(reason):
            self._close_sessions()
            return reason

        caller.tool_call = call_id
        try:
            stop, reason = _wait(pending, close, caller, self._pump)
        finally:
            caller.tool_call = None
        if stop is not None:
            return None, stop, b'', {'stop': stop}
        delivered, raw, record = finish(reason)
        return delivered, None, raw, record

    def _tool(self, capsule, profile, command, call_id, attempt, transcript, limits, caller):
        # A byte of captured stdout can expand to six escaped characters,
        # twice over when the delivered JSON string is recorded in JSONL.
        transcript.require(payload_room(limits['tool_output_bytes']) + 12 * limits['tool_output_bytes'] + 2048)
        lease = caller.admit(2)
        correlation = {'request_id': f'radix-model-{attempt}', 'tool_call_id': call_id}
        transcript.append('tool_started', attempt=attempt, call_id=call_id)
        caller.event('radix_tool_started', admission=lease, boundary='coordinator_run', correlation=correlation)
        if time.time() >= caller.deadline:
            transcript.append('tool_skipped', attempt=attempt, call_id=call_id, reason='wall_deadline')
            caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
                correlation=correlation, stop_reason='wall_deadline')
            return 'wall_deadline', None
        pending = CapsuleCommand(capsule, profile, command, seconds=limits['tool_seconds'],
                                 output_bytes=limits['tool_output_bytes'])
        caller.tool_call = call_id
        try:
            stop, result = _wait(pending, pending.close, caller)
        finally:
            caller.tool_call = None
        captured = result.pop('captured')
        shown = {'output': captured.decode('utf-8', 'replace'), 'exit_code': result['exit_code'],
                 'reason': result['reason'], 'truncated': result['reason'] == 'tool_output_limit'}
        delivered = context.wire(shown).decode() if stop is None else None
        transcript.append('tool_result', attempt=attempt, call_id=call_id, **result,
                          captured_b64=encoded_payload(captured), model_history_output=delivered)
        caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=result['exit_code'], stop_reason=result['reason'])
        return stop, delivered
