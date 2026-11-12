"""OpenCode learner adapter for the shared autonomous lifecycle.

No model call on import or prepare. Explicit credentials, when supplied, enter
only the private host runtime. Scientific completion remains broker-owned.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import shlex
import subprocess
import time

from ...autonomous import LearnerOutcome
from ...broker import write_json
from ...installation import local_root
from ..codex import PROMPT, stop_group, utc
from . import runtime
from ...tool_offers import operations


class OpenCodeBackend:
    def __init__(self, executable, python, forbidden_paths, *, auth_file=None):
        self.executable = Path(executable).absolute()
        self.executable_target = self.executable.resolve(strict=True)
        self.executable_sha256 = runtime.sha(self.executable_target)
        self.python = Path(python).absolute()
        self.forbidden_paths = tuple(Path(path).resolve(strict=True) for path in forbidden_paths)
        if not self.forbidden_paths:
            raise ValueError('explicit protected source paths required for sandbox proof')
        self.auth_file = None if auth_file is None else Path(auth_file).resolve(strict=True)
        self._prepared = None

    def _check_executable(self):
        if (self.executable.resolve(strict=True) != self.executable_target
                or runtime.sha(self.executable) != self.executable_sha256):
            raise RuntimeError('selected OpenCode executable changed before learner launch')

    def _prove_sandbox(self, manifest):
        descriptor = json.loads(Path(manifest['descriptor']).read_text())
        # Direct adapter execution, no provider call. Use the identical sandbox
        # and Python launcher used by the learner's shell/native tools.
        probe = '''import json,math,pathlib,statistics,sys
assert sys.version_info[:2] == (3,12)
assert math.sqrt(9) == statistics.mean([3,3]) == 3
for path in sys.argv[1:]:
    try:
        with open(path, 'rb') as stream: stream.read(1)
    except PermissionError: pass
    else: raise AssertionError('protected source readable')
print(json.dumps({'denied_source_reads':len(sys.argv)-1,'stdlib_imports':True}))
'''
        proofs = []
        for name in ('python', 'python3'):
            command = shlex.join([name, '-c', probe, *map(str, self.forbidden_paths)])
            result = runtime.execute_tool(descriptor, {'command': command, 'timeout_ms': 30000})
            if result['exitCode'] != 0 or result['timedOut'] or result['truncated']:
                raise RuntimeError('OpenCode public Python/source-denial preflight failed')
            proofs.append({'command_name': name, **json.loads(result['output'])})
        return {'type': 'direct-seatbelt-tool-no-model', 'results': proofs, 'native_frames': 0}

    def prepare(self, recipe, capsule, private):
        self._prepared = None
        contract = recipe.contract
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        rpc = operations(contract) if contract['transport'] == 'native' else None
        try:
            self._check_executable()
            model = contract['model']
            if '/' not in model:
                model = 'openai/' + model
            manifest = runtime.prepare(capsule, self.python, self.executable, private/'opencode-host',
                model=model, effort=contract['reasoning_effort'],
                native_operations=rpc, context_view=contract['context_view'])
            # Record shared runtime routing privately; never serialize it into
            # public native bridge args or context snapshots.
            write_json(private/'opencode-installation.json', {'local_root': str(local_root())})
            proof = self._prove_sandbox(manifest)
            catalog = runtime.assert_catalog(manifest)
            runtime.verify_manifest(manifest)
            self._check_executable()
            write_json(private/'learner-python-preflight.json', proof)
            write_json(private/'opencode-catalog-preflight.json', catalog)
            self._prepared = (recipe.sha256, capsule, private, manifest)
        except BaseException as exc:
            write_json(private/'learner-status.json', {'state': 'preflight_failed',
                'error_type': type(exc).__name__, 'error': str(exc), 'learner_started': False})
            raise

    def run(self, recipe, capsule, private, broker):
        capsule, private = Path(capsule).resolve(), Path(private).resolve()
        prepared, self._prepared = self._prepared, None
        if prepared is None or prepared[:3] != (recipe.sha256, capsule, private):
            raise RuntimeError('matching OpenCodeBackend.prepare is required before learning')
        _, _, _, manifest = prepared
        contract = recipe.contract
        child = None
        status_path = private/'learner-status.json'
        try:
            deadline = broker.deadline
            start = deadline - contract['learning_seconds']
            if time.time() >= deadline:
                raise TimeoutError('learning deadline reached before learner launch')
            self._check_executable()
            runtime.verify_manifest(manifest)
            if self.auth_file is not None:
                # Explicit caller selection only. The clean tool environment
                # never receives this path or credential-bearing bytes.
                data = self.auth_file.read_bytes()
                if not isinstance(json.loads(data), dict):
                    raise ValueError('OpenCode auth must be a JSON object')
                auth = Path(manifest['host'])/'data/opencode/auth.json'
                auth.parent.mkdir(parents=True, exist_ok=True)
                auth.touch(mode=0o600, exist_ok=False)
                auth.write_bytes(data)
            write_json(private/'capsule-inputs.json', {str(path.relative_to(capsule)): runtime.sha(path)
                for path in capsule.rglob('*') if path.is_file() and '.git' not in path.parts})
            command = runtime.command(manifest, PROMPT, contract['id'])
            write_json(private/'learner-launch.json', {'command': command, 'transport': contract['transport'],
                'started_at': utc(start), 'model': manifest['model'], 'reasoning_effort': manifest['reasoning_effort'],
                'cli_sha256': manifest['opencode_sha256'], 'context_view': contract['context_view']})
            with ExitStack() as streams:
                log = streams.enter_context((private/'learner-events.jsonl').open('w'))
                stderr = streams.enter_context((private/'learner-stderr.log').open('w'))
                try:
                    child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=stderr,
                        cwd=capsule, env=manifest['environment'], start_new_session=True, text=True)
                    write_json(status_path, {'state':'learning','learner_pid':child.pid,
                        'started_at':utc(start),'learning_deadline':utc(deadline)})
                    while child.poll() is None and time.time() < deadline:
                        worked = broker.poll_once()
                        if broker.finish_request is not None:
                            time.sleep(.5)  # source grace for delivery of the acceptance response
                            break
                        if not worked:
                            time.sleep(.005)
                    deadline_reached = child.poll() is None and time.time() >= deadline
                finally:
                    try:
                        if child is not None:
                            stop_group(child)
                    finally:
                        runtime.cleanup_tools(manifest)
            runtime.verify_manifest(manifest)
            write_json(status_path, {'state':'finished','learner_exit_code':child.returncode,
                'deadline_reached':deadline_reached,'finished_at':utc(time.time()), 'budget':broker.status(),
                'cleanup_scope':'owned-process-group-and-observed-registered-tools'})
            return LearnerOutcome(child.returncode, deadline_reached)
        except BaseException as exc:
            write_json(status_path, {'state':'failed','error_type':type(exc).__name__, 'error':str(exc),
                'learner_started':child is not None,'learner_exit_code':None if child is None else child.returncode,
                'finished_at':utc(time.time())})
            raise
