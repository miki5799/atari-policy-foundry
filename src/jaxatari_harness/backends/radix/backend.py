"""A serial model/action loop, run by a host.

The harness knows nothing about the experiment it serves. It takes a `context.Config` and a caller
that supplies the wall deadline, a way to let the caller's own work proceed while the harness
waits, the hooks of an accepted submission, and telemetry admission and events (`Caller` below).

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the retry loop and its
HTTPS fallback (`core/src/responses_retry.rs`, `core/src/client.rs`) and the code-mode call
handling (`core/src/tools/code_mode/execute_handler.rs`, `wait_handler.rs`,
`core/src/tools/handlers/sleep.rs`) and the compaction between requests
(`core/src/session/turn.rs`; the methods are in `compaction.py`).
"""
from pathlib import Path
import base64
import hashlib
import json
import itertools
import shlex
import sys
import time
import uuid

from ..learner_runtime import python_identity, sha
from ..sandbox_tools import CapsuleCommand, sandbox_profile
from . import apply_patch, claude, code_mode, code_mode_host, code_mode_tools, compaction, context, metadata, patch_tool
from .unified_exec import Collect, ToolError, UnifiedExec, exec_command_tool, write_stdin_tool
from .evidence import Transcript, TranscriptLimit, encoded_payload, payload_room, write_json
from .events import (CONNECTION, PROVIDER_STREAM_RETRIES, STREAM, STREAM_MAX_RETRIES, completed_response, connection_delay,
                     response_usage, retry_delay, retry_kind)
from .transport import Exchange, HTTPSResponsesAPI, ResponsesAPI, WIRE_SLACK


# How far retry waits may move a run's wall deadline in total (`Agent._model`).
RETRY_EXTENSION_SECONDS = 7200.0

TOOL_PROBE = '''import errno,os,socket,statistics,sys
assert sys.version_info[:2] == (3, 12) and statistics.mean([2, 4]) == 3
sep = sys.argv.index('--')
for key in sys.argv[1:sep]:
    assert key not in os.environ
for name in sys.argv[sep + 1:]:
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
    def __init__(self, python, forbidden_paths, *, registration=None, provider=None, transport=None):
        self.python = Path(python).absolute()
        self.server_compaction = False
        self.resume = False  # set by the experiment side to continue an interrupted run (`_replay`)
        self.forbidden_paths = tuple(Path(path).resolve(strict=True) for path in forbidden_paths)
        if not self.forbidden_paths:
            raise ValueError('explicit protected source paths required for sandbox proof')
        self.synthetic = transport is not None
        self.registration = registration or 'synthetic'
        self.provider = provider
        self.meta = None
        if self.synthetic:
            self.transport = transport
        elif provider is not None:
            self.transport = HTTPSResponsesAPI(base_url=provider['base_url'], env_key=provider['env_key'],
                                               interpreter=self.python, api=provider.get('api'),
                                               service_tier=provider.get('service_tier', 'standard'))
        else:
            self.transport = ResponsesAPI(registration)
        self.prepared = None
        self.unified = None

    def prepare(self, config, capsule, private):
        self.prepared = None
        self.transport.prepare()
        capsule, private = capsule.resolve(), private.resolve()
        identity = python_identity(self.python)
        if not config.allow_shell:
            # No-shell profile (e.g. Variant A): no learner shell, no capsule python wrapper,
            # no Seatbelt shell profile, and no learner-controlled subprocesses.
            write_json(private / 'learner-python-preflight.json', {
                'shell_enabled': False, 'identity': identity, 'profile_sha256': None,
                'apply_patch_executable': None, 'code_mode_host': None,
                'source_paths_denied': 0, 'network_denied': True, 'native_frames': 0,
            })
            self.prepared = (config, capsule, private, None, None, identity)
            self.patcher_identity = None
            self.host_identity = None
            self.host_profile = None
            return
        if sys.platform != 'darwin':
            raise ValueError('Radix harness shell execution requires macOS Seatbelt')
        targets = self.forbidden_paths
        if not self.synthetic and getattr(self.transport, 'protected_path', None) is not None:
            targets += (self.transport.protected_path,)
        targets += (private / 'sandbox-private-probe',)
        if any(p.is_relative_to(identity['base_prefix']) or p.is_relative_to(capsule) for p in targets):
            raise ValueError('public interpreter or capsule overlaps protected source')
        (capsule / '.tmp').mkdir(exist_ok=self.resume)
        bindir = capsule / '.python-bin'
        bindir.mkdir(exist_ok=self.resume)
        launcher = '#!/bin/sh\nexec ' + shlex.quote(identity['executable']) + ' -S -B "$@"\n'
        for name in ('python', 'python3'):
            path = bindir / name
            path.write_text(launcher)
            path.chmod(0o755)
        patcher = apply_patch.executable_identity() if config.uses_codex_context else None
        host = code_mode_host.host_identity() if config.code_mode else None
        executables = ()
        if patcher is not None:
            entry = apply_patch.install_entry_point(private, patcher['path'])
            executables = (patcher['path'], str(entry))
        profile = private / 'radix-learner.sb'
        profile.write_text(sandbox_profile(capsule, identity, pty=True, executables=executables))
        self.host_profile = None
        if host is not None:
            self.host_profile = private / 'code-mode-host.sb'
            self.host_profile.write_text(code_mode_host.host_profile(host['path']))
        targets[-1].write_text('private sandbox probe')
        probe = None
        env_keys = ['OPENAI_API_KEY']
        if config.provider is not None and config.provider['env_key'] not in env_keys:
            env_keys.append(config.provider['env_key'])
        try:
            command = shlex.join(['python3', '-c', TOOL_PROBE, *env_keys, '--', *map(str, targets)])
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
            'shell_enabled': True, 'identity': identity, 'profile_sha256': sha(profile),
            'apply_patch_executable': patcher,
            'code_mode_host': host and {**host, 'profile_sha256': sha(self.host_profile)},
            'source_paths_denied': len(targets), 'network_denied': True, 'native_frames': 0,
        })
        self.prepared = (config, capsule, private, profile, sha(profile), identity)
        self.patcher_identity = patcher
        self.host_identity = host

    def run(self, config, capsule, private, caller, *, tool_surface=None, prompt_bundle=None):
        capsule, private = capsule.resolve(), private.resolve()
        prepared, self.prepared = self.prepared, None
        if prepared is None or prepared[:3] != (config, capsule, private):
            raise RuntimeError('matching Agent.prepare is required before learning')
        _, _, _, profile, profile_hash, identity = prepared
        if profile is not None and sha(profile) != profile_hash:
            raise ValueError('radix harness sandbox profile changed')
        # All attempts share one ordered logical history. Only observed output
        # and the exact tool result enter subsequent requests.
        self.standard = config.https_route
        self.retry_429 = config.model_retries == context.HTTPS_RETRIES
        self.extended = 0.0
        self.stream_retries = PROVIDER_STREAM_RETRIES if self.retry_429 else STREAM_MAX_RETRIES
        self.host = None
        self.patcher = None
        self.tool_surface = tool_surface
        from .codex_context import compaction_limit, context_tokens, opening
        effective_instructions = None
        effective_tools = None
        allowed_tools = None
        if config.uses_codex_context:
            self.mode = 'code' if config.code_mode else 'direct'
            today = None
            if self.resume:
                first_launch = json.loads((private / 'learner-launch.json').read_text())
                started_ms = (first_launch.get('request_identity') or {}).get('started_ms')
                if started_ms is not None:
                    today = time.strftime('%Y-%m-%d', time.localtime(started_ms / 1000))
            history = opening(config.model, capsule, identity, allow_fallback=self.standard, today=today)
            # Our Codex runs set `allow_login_shell=false`; the direct profile keeps its login shell.
            self.unified = UnifiedExec(capsule, profile, allow_login_shell=config.allow_login_shell)
            self.patcher = apply_patch.ApplyPatch(capsule, profile, private, identity,
                                                  self.patcher_identity['path'], deadline=lambda: caller.deadline)
            if self.mode == 'code':
                if sha(self.host_identity['path']) != self.host_identity['sha256']:
                    raise ValueError('codex-code-mode-host changed')
        else:
            if tool_surface is None or prompt_bundle is None:
                raise ValueError('neutral study profiles require an explicit tool_surface and prompt_bundle')
            self.mode = 'surface'
            history = list(prompt_bundle['opening_items'])
            effective_instructions = prompt_bundle['system_instructions']
            self.unified = (UnifiedExec(capsule, profile, allow_login_shell=config.allow_login_shell, study=True)
                            if config.allow_shell else None)
            shell_tools = ([exec_command_tool(config.allow_login_shell, include_approvals=False, study=True),
                            write_stdin_tool(study=True)]
                           if config.allow_shell else [])
            effective_tools = [*tool_surface.definitions, *shell_tools]
            allowed_tools = frozenset(tool['name'] for tool in effective_tools)
        opening_items = len(history)  # kept by every compaction
        # One fresh random session per run: provider cache affinity key, never account-derived.
        session = str(uuid.uuid4())
        # SIWC routes send request metadata, warm the connection up and may fall back to HTTPS.
        self.meta = None
        if not self.standard:
            warmup_req = context.request(config, [], session,
                                         instructions=effective_instructions, tools=effective_tools)
            self.meta = {'identity': metadata.new_identity(self.registration, config.model,
                                                           config.reasoning_effort, int(time.time() * 1000)),
                         'warmup_items': len(warmup_req['input']),
                         'transport': 'websocket'}
        used_calls = set()
        attempt = 0
        terminal = caller.admit(1)
        context_limit = compaction_limit(config.model, allow_fallback=self.standard,
                                         study=not config.uses_codex_context)
        launch = {'model': config.model, 'route': config.model_route,
            'model_retries': config.model_retries, 'learner_profile': config.profile,
            'learner_tools': config.tools,
            'reasoning_effort': config.reasoning_effort,
            'session_id': session, 'sandbox_profile_sha256': profile_hash, 'synthetic_transport': self.synthetic,
            'request_identity': self.meta and self.meta['identity'],
            'compaction': config.compaction, 'compaction_token_limit': context_limit}
        if not config.uses_codex_context:
            launch.update(
                shell_enabled=config.allow_shell,
                allow_login_shell=config.allow_login_shell,
                system_instructions_sha256=prompt_bundle['system_instructions_sha256'],
                task_spec_sha256=prompt_bundle['task_spec_sha256'],
                tool_appendix_sha256=prompt_bundle['tool_appendix_sha256'],
                tool_names=[tool['name'] for tool in effective_tools],
                tool_definitions_sha256=hashlib.sha256(context.wire(effective_tools)).hexdigest(),
            )
        if config.provider is not None:
            launch.update(endpoint=context.endpoint_url(config.provider['base_url'], config.provider.get('api')),
                          env_key=config.provider['env_key'])
            if 'service_tier' in config.provider:
                launch['service_tier'] = config.provider['service_tier']
        if self.resume:
            # The interrupted run's session, request identity and learner surface carry on.
            first = json.loads((private / 'learner-launch.json').read_text())
            fixed = ('session_id', 'request_identity', 'synthetic_transport', 'sandbox_profile_sha256')
            if {k: v for k, v in launch.items() if k not in fixed} != {k: v for k, v in first.items() if k not in fixed}:
                raise ValueError('resume would change the learner launch (model, tools or prompt)')
            session = first['session_id']
            if self.meta is not None:
                self.meta['identity'] = first['request_identity']
        else:
            write_json(private / 'learner-launch.json', launch)
        try:
            with Transcript(private, context.CODEX_TRANSCRIPT_BYTES, resume=self.resume) as transcript:
                self.nested_context = (transcript, 0, None)
                if self.mode == 'code':
                    # One host and session per run, as Codex keeps one code-mode session per thread.
                    nested = code_mode_tools.NestedTools(capsule, self.unified, self.patcher, self._record_nested)
                    self.host = code_mode_host.HostSession(self.host_identity['path'], self.host_profile,
                                                           nested.dispatch)
                reason = 'request_limit'
                # The server compacts by itself when every request asks for it; else the harness does.
                server = config.compaction == compaction.SERVER
                managed = compaction.context_management(context_limit) if server else None
                self.server_compaction = server
                self.compactions = 0
                self.last_total_tokens = 0
                first_index = 1
                if self.resume:
                    def render(items):
                        return context.wire(context.request(
                            config, items, session, self.meta and self.meta['identity'],
                            instructions=effective_instructions, tools=effective_tools, context_management=managed))
                    first_index = self._replay(transcript.path, history, used_calls, render, allowed_tools)
                since = len(history)
                for index in itertools.count(first_index):
                    if time.time() >= caller.deadline:
                        reason = 'wall_deadline'
                        break
                    self._notifications(history)
                    before = context_tokens(self.last_total_tokens, history[since:])
                    if not server and index > 1 and before >= context_limit:
                        # Codex 0.160 compacts here, before its next request.
                        reason = self._compact(config, config.compaction, history, opening_items, session, index,
                                               before, context_limit, transcript, caller, used_calls,
                                               effective_instructions, effective_tools)
                        if reason is not None:
                            break
                        since = len(history)
                    body = context.wire(context.request(
                        config, history, session, self.meta and self.meta['identity'],
                        instructions=effective_instructions, tools=effective_tools, context_management=managed))
                    reason, items, actions = self._model(
                        body, session, index, transcript, caller, used_calls, allowed_tools=allowed_tools)
                    attempt = index
                    if items is not None:
                        history.extend(items)
                        if server and any(item.get('type') == 'compaction' for item in items):
                            # Also recorded when the same response ends the run.
                            reason = self._server_compacted(
                                config, history, items, opening_items, actions, index, context_limit, transcript,
                                caller, used_calls, session, effective_instructions, effective_tools) or reason
                    if reason == 'model_stopped' and self.mode == 'surface' and hasattr(tool_surface, 'reply'):
                        # A tool-free surface (L0, L1) answers a final reply as the next user turn.
                        since = len(history)
                        reason, text = self._reply(tool_surface, items, attempt, transcript, caller)
                        reason = reason or (None if text else 'model_stopped')
                        if reason is None:
                            history.append({'type': 'message', 'role': 'user',
                                            'content': [{'type': 'input_text', 'text': text}]})
                            self._notifications(history)
                            reason = 'request_limit'
                            continue
                    if reason is not None:
                        break
                    since = len(history)
                    for call_id, name, payload in actions:
                        used_calls.add(call_id)
                        if ((profile is not None and sha(profile) != profile_hash)
                                or sha(identity['executable']) != identity['executable_sha256']):
                            raise ValueError('radix harness tool runtime changed')
                        if self.mode == 'code':
                            reason, delivered = self._code(name, payload, call_id, attempt, transcript, caller)
                        elif self.mode == 'surface' and (name in tool_surface.names or name not in allowed_tools):
                            # The surface answers unavailable tools with an error and runs nothing.
                            reason, delivered = self._surface(tool_surface, name, payload, call_id, attempt, transcript, caller)
                        else:
                            reason, delivered = self._unified(name, payload, call_id, attempt, transcript, caller)
                        if reason is not None:
                            break
                        history.append(self._output(name, call_id, delivered))
                    if reason is not None:
                        break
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
            'cleanup_scope': 'owned-process-group-and-observed-descendants' if config.allow_shell else 'no-learner-subprocesses'})
        return reason

    def _output(self, name, call_id, delivered):
        """The history item that returns one tool call's output to the model."""
        custom = (name.startswith(context.CUSTOM_CALL) if self.mode == 'surface' else
                  name == code_mode.PUBLIC_TOOL_NAME or (name == 'apply_patch' and not self.standard))
        return {'type': 'custom_tool_call_output' if custom else 'function_call_output',
                'call_id': call_id, 'output': delivered}

    def _replay(self, path, history, used_calls, render, allowed_tools):
        """Rebuild an interrupted run's conversation from its transcript, which records every
        response, tool output and compaction, and return the attempt to continue with. Each
        recorded request is rendered again from the rebuilt history and must match its recorded
        digest byte for byte, so the resumed learner continues exactly the conversation it had.
        An unfinished last step (a failed request, or tools that did not all return) is dropped and
        its request sent again; an effect of a tool that ran but did not return stays charged."""
        def state():
            identity = self.meta and dict(self.meta['identity'])
            return (list(history), set(used_calls), self.compactions, self.last_total_tokens, identity)

        def restore(saved):
            history[:], used, self.compactions, self.last_total_tokens, identity = saved
            used_calls.clear()
            used_calls.update(used)
            if identity is not None:
                self.meta['identity'] = identity

        saved, attempt, complete, pending, paused = state(), 1, False, {}, False
        with open(path, 'rb') as records:
            for line in records:
                record = json.loads(line)
                kind, number = record['kind'], record.get('attempt')
                if kind == 'model_request' and type(number) is int and record['try_number'] == 1:
                    if number == attempt and not complete:
                        restore(saved)  # an earlier resume sent this unfinished step's request again
                    elif number != attempt + 1 and number != 1 or number == attempt + 1 and not complete:
                        raise ValueError(f'transcript has request {number} after an unfinished step')
                    if hashlib.sha256(render(history)).hexdigest() != record['request_sha256']:
                        raise ValueError(f'transcript replay diverged at request {number}')
                    saved, attempt, complete, pending, paused = state(), number, False, {}, False
                elif kind == 'model_exchange' and type(number) is int and record['outcome'] in (
                        'tool_requested', 'model_stopped', 'compacted'):
                    payload = base64.b64decode(record['response_b64'])
                    response, _ = completed_response(Exchange('terminal_response', payload=payload), None)
                    items, actions = context.next_actions(
                        response, used_calls, codex='code' if self.mode == 'code' else self.unified is not None,
                        standard=self.standard, allowed_tools=allowed_tools)
                    history.extend(items)
                    total = (response.get('usage') or {}).get('total_tokens')
                    self.last_total_tokens = total if type(total) is int and total >= 0 else self.last_total_tokens
                    pending = {call_id: name for call_id, name, _ in actions}
                    used_calls.update(pending)
                    paused = record['outcome'] == 'compacted'
                elif kind == 'compaction':
                    history[:] = record['replacement']
                    # A paused compaction's step ends with its replacement (also an `opencode` one
                    # after a missing summary); without the record its request is sent again.
                    complete = complete or paused
                    self.compactions += 1
                    self.last_total_tokens = 0
                    if self.meta is not None:
                        identity = self.meta['identity']
                        identity['window_number'] += 1
                        identity['context_window_id'] = record['context_window_id']
                elif kind == 'tool_result' and record['call_id'] in pending:
                    if record.get('model_history_output') is None:
                        continue  # stopped inside this tool: the step stays unfinished
                    history.append(self._output(pending.pop(record['call_id']), record['call_id'],
                                                record['model_history_output']))
                    complete = not pending
                elif kind == 'host_reply':
                    if record.get('model_history_output') is None:
                        continue
                    history.append({'type': 'message', 'role': 'user',
                                    'content': [{'type': 'input_text', 'text': record['model_history_output']}]})
                    complete = True
        if complete:
            return attempt + 1  # the last step finished; its next request was never sent
        restore(saved)
        return attempt

    def _compact(self, config, method, history, opening_items, session, index, before, limit, transcript, caller,
                 used_calls, instructions, tools, **extra):
        """A summary compaction between two requests: one model request without tools through the
        same path as any other, then `history` is replaced in place. A failed request ends the run
        with its own reason, an unusable summary (after one repeat) with `compaction_failed`."""
        fields = {'method': method, 'after_request': index - 1, 'tokens_before': before,
                  'token_limit': limit, 'history_items_before': len(history), **extra}
        for number in range(1, compaction.SUMMARY_TRIES + 1):
            label = f'compaction-{self.compactions + 1}.{number}'
            body = context.wire(context.request(
                config, compaction.request_items(method, history, update=self.compactions > 0,
                                                 repeat=number > 1), session, self.meta and self.meta['identity'],
                instructions=instructions, tools=tools, summarize=compaction.request_metadata()))
            reason, text, _ = self._model(body, session, label, transcript, caller, used_calls, summarize=True)
            if reason is not None or compaction.usable(method, text):
                break
        else:
            reason = 'compaction_failed'
        fields.update(attempt=label, compaction_usage=self.last_usage)
        if reason is not None:
            transcript.append('compaction_failed', failure=reason, **fields)
            return reason
        self._replace(history, compaction.summary_replacement(
            method, history[:opening_items], history[opening_items:], text), fields, transcript)
        return None

    def _server_compacted(self, config, history, items, opening_items, actions, index, limit, transcript, caller,
                          used_calls, session, instructions, tools):
        """The server compacted within the response `items`, which end `history`. The usage of that
        response counted the context before the compaction. A Claude compaction without a summary
        leaves the history as it was and is followed by an `opencode` compaction."""
        if any(claude.summary_missing(item) for item in items):
            del history[-len(items):]
            return self._compact(config, compaction.OPENCODE, history, opening_items, session, index + 1,
                                 self.last_total_tokens, limit, transcript, caller, used_calls, instructions, tools,
                                 server_summary_missing=index)
        fields = {'method': compaction.SERVER, 'attempt': index, 'after_request': index,
                  'tokens_before': self.last_total_tokens, 'token_limit': limit,
                  'compaction_items_in_output': [i for i, item in enumerate(items) if item.get('type') == 'compaction'],
                  'history_items_before': len(history), 'compaction_usage': self.last_usage}
        call_id = actions[0][0] if actions else None
        self._replace(history, compaction.server_replacement(history[:opening_items], history, call_id), fields,
                      transcript)
        return None

    def _replace(self, history, new, fields, transcript):
        from .codex_context import context_tokens
        self.compactions += 1
        identity = self.meta and self.meta['identity']  # the HTTPS route sends no request identity
        if identity is not None:
            metadata.advance_window(identity)
        transcript.append('compaction', **fields, window_number=self.compactions,
                          context_window_id=identity and identity['context_window_id'],
                          estimated_tokens_after=context_tokens(0, new), replacement=new)
        history[:] = new
        self.last_total_tokens = 0  # until the next response reports the compacted context

    def _model(self, body, session, attempt, transcript, caller, used_calls, *, allowed_tools=None, summarize=False):
        """One model request with Codex 0.160's retry policy. A retryable failure sends the
        same full request again after Codex's backoff, on a new connection because a failed
        one is never continued. Tools run only after a completed response, so a retry never
        repeats a game effect; each try is its own transcript and telemetry attempt. A summary
        request (`summarize`) returns its text in place of the response items and has no action."""
        stream_retries = connection_retries = try_number = 0
        overflow_retried = False
        while True:
            try_number += 1
            stop, reason, items, action, exchange = self._model_try(
                body, session, attempt, try_number, transcript, caller, used_calls, allowed_tools=allowed_tools,
                summarize=summarize)
            if stop is not None or reason in (None, 'model_stopped', 'invalid_response'):
                return stop or reason, items, action
            kind = retry_kind(exchange, retry_429=self.retry_429)
            if self.meta is not None and self.meta['transport'] == 'websocket' and exchange.http_status == 426:
                # Codex: an upgrade-required answer moves the session to HTTPS at once.
                kind = 'fallback'
                delay = 0
            elif kind == STREAM and stream_retries >= self.stream_retries and self.meta is not None \
                    and self.meta['transport'] == 'websocket':
                # Codex: exhausted stream retries switch the rest of the session to HTTPS, with a
                # fresh retry budget and no wait.
                kind = 'fallback'
                delay = 0
                stream_retries = 0
            elif kind == CONNECTION:
                connection_retries += 1
                delay = connection_delay(connection_retries)
            elif kind == STREAM and stream_retries < self.stream_retries:
                stream_retries += 1
                delay = retry_delay(exchange, stream_retries, provider=self.retry_429)
            elif kind is None and reason == 'context_limit' and self.server_compaction and not overflow_retried:
                # Not Codex: with server compaction an overflow means the server did not compact in
                # time, which may not recur. One repeat of the same request, then the run ends.
                overflow_retried = True
                kind = 'context_limit_retry'
                delay = retry_delay(exchange, 1, provider=self.retry_429)
            else:
                return reason, None, None
            # Not Codex: the wait for a retry does not count against the learning time. The wall
            # deadline is a safety guard, so it moves by the wait, up to RETRY_EXTENSION_SECONDS a run.
            extension = min(delay, max(0.0, RETRY_EXTENSION_SECONDS - self.extended))
            if extension > 0 and hasattr(caller, 'extend'):
                caller.extend(extension)
                self.extended += extension
            else:
                extension = 0
            if time.time() + delay >= caller.deadline:
                # Codex would still be waiting to retry when the learning time ends: the run ends at
                # the deadline, with the caller and background tools still serving until then.
                stop, _ = _wait(_Delay(max(0, caller.deadline - time.time())), self._stop_tools, caller, self._pump)
                return stop or 'wall_deadline', None, None
            if kind == 'fallback':
                self.meta['transport'] = 'https'
            transcript.append('model_retry', attempt=attempt, after_try=try_number, failure=reason,
                              retry_kind=kind, stream_retries=stream_retries,
                              connection_retries=connection_retries, delay_seconds=round(delay, 3),
                              deadline_extension_seconds=round(extension, 3))
            stop, _ = _wait(_Delay(delay), self._stop_tools, caller)
            if stop is not None:
                return stop, None, None

    def _model_try(self, body, session, attempt, try_number, transcript, caller, used_calls, *, allowed_tools=None,
                   summarize=False):
        response_bytes = None  # Codex 0.160 has no limit on a received response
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
        items = actions = None
        if stop is None and reason is None:
            try:
                if summarize:
                    items = compaction.summary(response)
                else:
                    items, actions = context.next_actions(response, used_calls,
                                                          codex='code' if self.mode == 'code' else self.unified is not None,
                                                          standard=self.standard,
                                                          allowed_tools=allowed_tools)
                    # A response of compaction items only is a step: Claude's pause after its summary
                    # (`stop_reason: compaction`) holds the block alone when no server tools are
                    # declared (captured in the probe of 1 December).
                    if not actions and not all(item.get('type') == 'compaction' for item in items):
                        reason = 'model_stopped'
            except context.InvalidResponse:
                reason = 'invalid_response'
        payload = exchange.payload if response_bytes is None or len(exchange.payload) <= response_bytes else b''
        observed_usage = response_usage(response, self.synthetic)
        self.last_usage = observed_usage
        if items is not None and not summarize:
            total = ((response or {}).get('usage') or {}).get('total_tokens')
            self.last_total_tokens = total if type(total) is int and total >= 0 else self.last_total_tokens
        completed = 'summarized' if summarize else 'tool_requested' if actions else 'compacted'
        transcript.append('model_exchange', attempt=attempt, try_number=try_number,
            transport_outcome=exchange.outcome, error_code=exchange.error_code,
            http_status=exchange.http_status, connection=exchange.connection, incremental=exchange.incremental,
            transport=exchange.transport, warmup=exchange.warmup, rejected_attempts=list(exchange.rejected_attempts),
            warmup_sent_b64=encoded_payload(exchange.warmup_sent) if exchange.warmup_sent else None,
            sent_b64=encoded_payload(exchange.sent) if exchange.sent else None,
            response_b64=encoded_payload(payload) if payload else None,
            outcome=stop or reason or completed, usage=observed_usage,
            call_id=actions[0][0] if actions else None)
        caller.event('request_completed', admission=lease, boundary='http_attempt',
            correlation=correlation, http_status=exchange.http_status, outcome=stop or reason or completed,
            reported_usage=observed_usage, succeeded=stop is None and reason in (None, 'model_stopped'),
            first_event_seconds=exchange.first_event_seconds, max_gap_seconds=exchange.max_gap_seconds)
        return stop, reason, items, actions, exchange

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
            # Codex drops an output whose call is gone from the history (`normalize.rs`
            # `remove_orphan_outputs`), as that of a cell started before a compaction.
            calls = {item.get('call_id') for item in history if item.get('type') == 'custom_tool_call'}
            history.extend(code_mode_tools.notification_item(call_id, text)
                           for call_id, text in self.host.take_notifications() if call_id in calls)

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

    def _surface(self, tool_surface, name, arguments, call_id, attempt, transcript, caller):
        """Dispatch one caller-supplied native function tool (APF tool surface)."""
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
        caller.tool_call = call_id
        caller.hooks(lambda: self._stop_tools('accepted_submission'), self._pump)
        try:
            delivered, stop, raw, record = tool_surface.dispatch(name, arguments, call_id, caller)
        finally:
            caller.hooks(None, None)
            caller.tool_call = None
        if stop is None and caller.submission is not None:
            stop = 'accepted_submission'
            delivered = None
        elif stop is None and time.time() >= caller.deadline:
            stop = 'wall_deadline'
            delivered = None
        transcript.append('tool_result', attempt=attempt, call_id=call_id, tool=name, **record,
                          captured_b64=encoded_payload(raw[:4 * 1024**2]), model_history_output=delivered)
        caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=None, stop_reason=stop or record.get('status'))
        return stop, delivered

    def _reply(self, tool_surface, items, attempt, transcript, caller):
        """Hand a reply without tool calls to the surface: (stop reason, next user message)."""
        text = '\n'.join(part.get('text', '') for item in items
                         if item.get('type') == 'message' and item.get('role') == 'assistant'
                         for part in item['content'] if part.get('type') == 'output_text')
        transcript.require(payload_room(4 * 1024**2) + 12 * 64 * 1024 + 2048)
        lease = caller.admit(2)
        correlation = {'request_id': f'radix-model-{attempt}'}
        caller.event('radix_tool_started', admission=lease, boundary='coordinator_run', correlation=correlation)
        stop = None
        if time.time() >= caller.deadline:
            stop, message = 'wall_deadline', None
        else:
            caller.hooks(lambda: self._stop_tools('accepted_submission'), self._pump)
            try:
                stop, message = tool_surface.reply(text, caller)
            finally:
                caller.hooks(None, None)
            if caller.submission is not None:
                stop, message = 'accepted_submission', None
            elif stop is None and time.time() >= caller.deadline:
                stop, message = 'wall_deadline', None
        transcript.append('host_reply', attempt=attempt, stop_reason=stop, model_history_output=message)
        caller.event('radix_tool_closed', admission=lease, boundary='coordinator_run',
            correlation=correlation, exit_code=None, stop_reason=stop or 'ok')
        return stop, message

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
                patch_text = patch_tool.parse_function_arguments(arguments) if self.standard else arguments
                delivered, raw, record = self.patcher.apply(patch_text)
            except ValueError as error:
                delivered, raw, record = str(error), b'', {'status': 'invalid_arguments'}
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
