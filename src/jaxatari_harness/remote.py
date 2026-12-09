"""Play a reserved evaluation's episodes on a GitHub-hosted runner.

Only the episodes move. The local installation keeps the reservation, seed
consumption, status and run record (`assessments.execute`). The runner checks
out the executing package's source commit, syncs the same `uv.lock`, refuses to start
unless its sprite assets equal the local ones, and plays the reserved seeds with
the unchanged `SubprocessFinalEvaluator` and Seatbelt policy worker. The
interpreter build and the host differ and are recorded in `result['host']`.
"""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import tempfile
import time

WORKFLOW = 'evaluate.yml'


def sprites_sha256(contract):
    """One digest over the installed sprite and state files of the contract's simulator."""
    from .installation import SIMULATORS, simulator, sprite_directory
    root = sprite_directory(SIMULATORS[simulator(contract)]).parent
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_file() and not path.name.startswith('.'):
            digest.update(str(path.relative_to(root)).encode() + b'\0' + path.read_bytes())
    return digest.hexdigest()


class DispatchedRemote(RuntimeError):
    def __init__(self, remote_info):
        super().__init__('remote evaluation dispatched: ' + str(remote_info.get('run_url') or remote_info.get('job_id')))
        self.remote_info = remote_info


def _job(recipe, frozen, seeds):
    return {'recipe': recipe.as_dict(), 'policy': Path(frozen.path).read_text(),
            'policy_sha256': frozen.sha256, 'policy_format': frozen.format,
            'seeds': list(seeds), 'sprites_sha256': sprites_sha256(recipe.contract)}


def _encode(job):
    return base64.b64encode(gzip.compress(json.dumps(job).encode())).decode()


def build_job_bundle(recipe, frozen, seeds):
    """Provider-neutral gzip+base64 job input for `python -m jaxatari_harness.remote`."""
    return _encode(_job(recipe, frozen, seeds))


def import_remote_bundle(downloaded_dir, output, **host_fields):
    """Import `episodes/` and `result.json` produced by `python -m jaxatari_harness.remote`."""
    downloaded_dir = Path(downloaded_dir)
    shutil.move(downloaded_dir / 'episodes', Path(output))
    remote = json.loads((downloaded_dir / 'result.json').read_text())
    result = remote['result']
    result['host'] = {**remote['host'], **host_fields}
    return result


def import_partial_timeout_bundle(downloaded_dir, output, recipe, seeds, *, elapsed_seconds, **host_fields):
    """Import whatever `episodes/` checkpoints exist after a remote outer timeout and write a timeout note."""
    from .evaluation import finalize_episodes
    downloaded_dir = Path(downloaded_dir)
    output = Path(output)
    episodes_src = downloaded_dir / 'episodes'
    if episodes_src.is_dir():
        shutil.move(episodes_src, output)
    else:
        output.mkdir(parents=True, exist_ok=True)
    timed_out = []
    for seed in seeds:
        target = output / f'seed-{seed}.json'
        try:
            st = json.loads(target.read_text()).get('status')
        except (FileNotFoundError, ValueError):
            st = None
        if st not in ('completed', 'failed'):
            timed_out.append(seed)
    contract = recipe.contract
    result = finalize_episodes(
        seeds, output, config=contract['evaluation_contract'],
        timeout_seconds=contract.get('final_timeout_seconds', 7200),
        elapsed_seconds=elapsed_seconds, timed_out=timed_out,
    )
    result['host'] = {'timed_out_remotely': True, **host_fields}
    return result


def parse_remote_spec(spec):
    if ':' in spec:
        provider, target = spec.split(':', 1)
        if provider in ('github', 'github-actions'):
            return 'github-actions', target
        if provider == 'colab':
            return 'colab', target or 'default'
        raise ValueError('unsupported remote provider: ' + provider)
    if spec == 'colab':
        return 'colab', 'default'
    return 'github-actions', spec


def remote_evaluator(spec, *, detach=False):
    provider, target = parse_remote_spec(spec)
    if provider == 'github-actions':
        return GitHubEvaluator(target, detach=detach)
    if provider == 'colab':
        return ColabEvaluator(target, detach=detach)
    raise ValueError('unsupported remote provider: ' + provider)


def remote_runs(limit=50):
    """Query recent evaluate workflow runs from GitHub Actions."""
    from . import storage
    out = subprocess.run(
        ['gh', 'run', 'list', '--workflow', WORKFLOW, '--limit', str(limit),
         '--json', 'databaseId,displayTitle,url,status,conclusion'],
        cwd=storage.install_root(), check=True, text=True, capture_output=True).stdout
    return json.loads(out)


def _gh(*args, **kwargs):
    from . import storage
    return subprocess.run(['gh', *args], cwd=storage.install_root(), check=True, text=True, **kwargs).stdout


def download(database_id, directory, tries=5):
    """Download a finished job's `evaluation` artifact; a dropped connection (a laptop waking
    up, a VPN reconnecting) is retried after a pause."""
    for attempt in range(tries):
        try:
            return _gh('run', 'download', str(database_id), '--name', 'evaluation', '--dir', str(directory))
        except subprocess.CalledProcessError:
            if attempt == tries - 1:
                raise
            for partial in Path(directory).glob('*'):  # gh refuses to overwrite a partial download
                shutil.rmtree(partial) if partial.is_dir() else partial.unlink()
            time.sleep(60)


class GitHubEvaluator:
    """Dispatch the episodes to `.github/workflows/evaluate.yml` and wait for them."""

    def __init__(self, runner, ref='main', *, detach=False):
        self.runner, self.ref, self.detach = runner, ref, detach

    def evaluate(self, recipe, frozen, seeds, output):
        from . import storage
        output = Path(output)
        directory = output.parent
        if not (directory / 'reservation.json').is_file():
            directory = directory.parent.parent
        record = json.loads((directory / 'reservation.json').read_text())
        from .preparation import qualified_source
        commit = qualified_source()[1]  # the executing package's source plays the episodes
        root = storage.install_root()

        def gh(*args, **kwargs):
            return subprocess.run(['gh', *args], cwd=root, check=True, text=True, **kwargs).stdout

        remote_path = directory / 'private/remote.json'
        run = None
        if remote_path.is_file():
            saved = json.loads(remote_path.read_text())
            run_id = saved.get('database_id')
            if run_id and saved.get('provider') == 'github-actions':
                try:
                    info = json.loads(gh('run', 'view', str(run_id), '--json',
                                         'databaseId,status,conclusion,url', capture_output=True))
                    if info.get('status') != 'completed' or info.get('conclusion') == 'success':
                        run = info
                except subprocess.CalledProcessError:
                    pass
        if run is None:
            payload = build_job_bundle(recipe, frozen, seeds)
            existing = {r['databaseId'] for r in remote_runs(50)}
            gh('workflow', 'run', WORKFLOW, '--ref', self.ref, '-f', 'evaluation=' + record['run_id'],
               '-f', 'commit=' + commit, '-f', 'runner=' + self.runner, '-f', 'job=' + payload)
            while run is None:
                time.sleep(5)
                runs = remote_runs(50)
                run = next((r for r in runs if r['displayTitle'] == record['run_id']
                            and r['databaseId'] not in existing), None)
            # Written before waiting: an interrupted local process leaves the remote job findable.
            storage.atomic_json(remote_path, {'provider': 'github-actions',
                'runner': self.runner, 'ref': self.ref,
                'database_id': run['databaseId'], 'run_url': run['url']})
        if self.detach and run.get('status') != 'completed':
            raise DispatchedRemote({'provider': 'github-actions', 'runner': self.runner,
                                    'ref': self.ref, 'database_id': run['databaseId'], 'run_url': run['url']})
        while run.get('status') != 'completed':
            # `gh run watch` can exit nonzero on a dropped connection while the job goes on, so
            # its exit says nothing; the job's own status and conclusion decide.
            subprocess.run(['gh', 'run', 'watch', str(run['databaseId']), '--interval', '30'],
                           cwd=root, stdout=sys.stderr, check=False)
            try:
                run = json.loads(gh('run', 'view', str(run['databaseId']), '--json',
                                    'databaseId,status,conclusion,url', capture_output=True))
            except subprocess.CalledProcessError:
                time.sleep(30)
        if run.get('conclusion') != 'success':
            if run.get('conclusion') in ('cancelled', 'timed_out'):
                with tempfile.TemporaryDirectory() as downloaded:
                    try:
                        download(run['databaseId'], downloaded, tries=2)
                    except subprocess.CalledProcessError:
                        pass
                    else:
                        if (Path(downloaded) / 'result.json').is_file():
                            return import_remote_bundle(downloaded, output, database_id=run['databaseId'], run_url=run['url'])
                        return import_partial_timeout_bundle(
                            downloaded, output, recipe, seeds,
                            elapsed_seconds=recipe.contract.get('final_timeout_seconds', 7200),
                            provider='github-actions', runner=self.runner,
                            database_id=run['databaseId'], run_url=run['url'],
                        )
            raise RuntimeError(f"remote evaluation {run['url']} ended {run.get('status')}/{run.get('conclusion')}")
        with tempfile.TemporaryDirectory() as downloaded:
            download(run['databaseId'], downloaded)
            return import_remote_bundle(downloaded, output, database_id=run['databaseId'], run_url=run['url'])


class ColabEvaluator:
    """Play the episodes on a Google Colab runtime through the `colab` CLI (OAuth2).

    The executing package's source commit is uploaded as a `git archive`, synced with the same
    `uv.lock` and sprite assets, and plays the job in the background; the local process polls it,
    downloads `out/` and stops the session. `runtime` is `default` (CPU) or a Colab GPU name."""

    STATE = Path.home() / '.local/state/colab-cli/apf.sessions.json'
    BOOTSTRAP = Path(__file__).with_name('colab_bootstrap.py')
    # uv installs the CLI to ~/.local/bin, which a launchd or caffeinate PATH (the study queue's) lacks.
    CLI = shutil.which('colab') or str(Path.home() / '.local/bin/colab')

    def __init__(self, runtime='default', *, detach=False):
        self.runtime, self.detach = runtime, detach

    def _colab(self, *args, **kwargs):
        self.STATE.parent.mkdir(parents=True, exist_ok=True)
        return subprocess.run([self.CLI, '--auth=oauth2', '--config', str(self.STATE), *args],
                              check=True, text=True, stdin=subprocess.DEVNULL, **kwargs)

    def _exec(self, session, code, timeout):
        with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False) as f:
            f.write(code)
        try:
            # The CLI's own timeout does not cover a connection lost while the Mac slept: such a call hung for 10 h.
            return self._colab('exec', '-s', session, '--timeout', str(timeout), '-f', f.name,
                               capture_output=True, timeout=timeout + 300).stdout
        finally:
            os.unlink(f.name)

    def _probe(self, session):
        """The remote job's state as the bootstrap's `status` reports it, or None if unreachable."""
        try:
            out = self._exec(session, self.BOOTSTRAP.read_text() + '\nstatus()\n', 120)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None
        line = next((l for l in reversed(out.splitlines()) if l.startswith('APF-STATUS ')), None)
        return json.loads(line[len('APF-STATUS '):]) if line else None

    def _abort_and_pack(self, session):
        """Stop a remote Colab job that outlived the outer timeout and pack any checkpoints."""
        try:
            out = self._exec(session, self.BOOTSTRAP.read_text() + '\nabort_and_pack()\n', 180)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None
        line = next((l for l in reversed(out.splitlines()) if l.startswith('APF-ABORTED ')), None)
        return json.loads(line[len('APF-ABORTED '):]) if line else None

    def evaluate(self, recipe, frozen, seeds, output):
        from . import storage
        from .preparation import qualified_source
        if not Path(self.CLI).is_file():
            raise RuntimeError('Google Colab CLI (`colab`) is not installed or on PATH')
        output = Path(output)
        directory = output.parent if (output.parent / 'reservation.json').is_file() else output.parent.parent
        record = json.loads((directory / 'reservation.json').read_text())
        remote_path = directory / 'private/remote.json'
        saved = json.loads(remote_path.read_text()) if remote_path.is_file() else {}
        session = saved.get('session') if saved.get('provider') == 'colab' else None
        started_at = saved.get('started_at') if session else None
        state = self._probe(session) if session else None
        if state is None:
            session = 'apf-' + hashlib.sha256(record['run_id'].encode()).hexdigest()[:10] + '-' + str(int(time.time()))
            root, commit = qualified_source()
            new = ['new', '-s', session]
            if self.runtime not in ('default', 'cpu'):
                new += ['--gpu', self.runtime]
            # The account runs few sessions at once (3 on 7 December 2026); a refused one waits for a slot.
            for wait in [120] * 90 + [None]:
                try:
                    self._colab(*new)
                    break
                except subprocess.CalledProcessError:
                    if wait is None:
                        raise
                    print(f'Colab refused session {session}; retrying in {wait} s', file=sys.stderr, flush=True)
                    time.sleep(wait)
            # Written before bootstrapping: an interrupted local process leaves the session findable.
            started_at = time.time()
            info = {'provider': 'colab', 'runtime': self.runtime, 'session': session,
                    'commit': commit, 'started_at': started_at}
            storage.atomic_json(remote_path, info)
            try:
                with tempfile.TemporaryDirectory() as scratch:
                    archive, job = Path(scratch) / 'apf.tar.gz', Path(scratch) / 'job.b64'
                    # Without the records (docs, research, results, tests): 0.5 MB instead of 6 MB. Uploads
                    # to the runtime ran at ~65 kB/s on 9 December 2026 and the CLI aborts a write after ~30 s.
                    subprocess.run(['git', 'archive', '--format=tar.gz', '-o', str(archive), commit, '--', '.',
                                    *(f':(exclude){d}' for d in ('docs', 'research', 'results', 'tests'))],
                                   cwd=root, check=True)
                    job.write_text(build_job_bundle(recipe, frozen, seeds))
                    self._colab('upload', '-s', session, str(archive), '/content/apf.tar.gz')
                    self._colab('upload', '-s', session, str(job), '/content/job.b64')
                out = self._exec(session, self.BOOTSTRAP.read_text() + '\nstart()\n', 1800)
                print(out[-2000:], file=sys.stderr)
            except BaseException:
                self._stop(session)
                raise
            state = self._probe(session)
        elif started_at is None:
            started_at = remote_path.stat().st_mtime if remote_path.is_file() else time.time()
        if self.detach and not (state or {}).get('finished'):
            raise DispatchedRemote({'provider': 'colab', 'runtime': self.runtime, 'session': session})
        timeout = recipe.contract.get('final_timeout_seconds', 7200)
        # SubprocessFinalEvaluator enforces `timeout` on the VM; this outer guard caps setup + packaging too.
        outer_limit = timeout + 900
        misses = 0
        aborted = None
        while not (state or {}).get('finished'):
            if time.time() - started_at >= outer_limit:
                print(f'colab {session}: exceeded outer timeout ({outer_limit}s); stopping and downloading checkpoints',
                      file=sys.stderr, flush=True)
                aborted = self._abort_and_pack(session) or {'packed': False, 'result': False}
                break
            time.sleep(120)
            state = self._probe(session)
            misses = misses + 1 if state is None else 0
            if misses >= 5:
                raise RuntimeError(f'Colab session {session} unreachable; it may have been reclaimed')
            if state:
                print(f"colab {session}: {state.get('episodes')} episode rows, alive={state.get('alive')}",
                      file=sys.stderr, flush=True)
        try:
            if aborted is not None:
                with tempfile.TemporaryDirectory() as downloaded:
                    if aborted.get('packed'):
                        self._colab('download', '-s', session, '/content/out.tar.gz', downloaded + '/out.tar.gz')
                        subprocess.run(['tar', 'xzf', 'out.tar.gz'], cwd=downloaded, check=True)
                        out_dir = Path(downloaded) / 'out'
                        if aborted.get('result') and (out_dir / 'result.json').is_file():
                            return import_remote_bundle(out_dir, output, provider='colab',
                                                        runtime=self.runtime, session=session)
                    else:
                        out_dir = Path(downloaded) / 'out'
                        out_dir.mkdir(parents=True, exist_ok=True)
                    return import_partial_timeout_bundle(
                        out_dir, output, recipe, seeds,
                        elapsed_seconds=time.time() - started_at,
                        provider='colab', runtime=self.runtime, session=session,
                    )
            if not state.get('result'):
                raise RuntimeError(f'Colab evaluation ended without a result:\n{state.get("log_tail")}')
            with tempfile.TemporaryDirectory() as downloaded:
                self._colab('download', '-s', session, '/content/out.tar.gz', downloaded + '/out.tar.gz')
                subprocess.run(['tar', 'xzf', 'out.tar.gz'], cwd=downloaded, check=True)
                return import_remote_bundle(Path(downloaded) / 'out', output, provider='colab',
                                            runtime=self.runtime, session=session)
        finally:
            self._stop(session)

    def _stop(self, session):
        try:
            self._colab('stop', '-s', session, capture_output=True)
        except subprocess.CalledProcessError as exc:
            print(f'could not stop Colab session {session}: {exc.stderr}', file=sys.stderr)


def main(job_file, out):
    """Runner side: play the episodes of one job into `out/`."""
    from .installation import require_locked_environment
    job = json.loads(gzip.decompress(base64.b64decode(Path(job_file).read_text())))
    require_locked_environment()
    return _play(job, Path(out))


def _play(job, out):
    from .evaluation import SubprocessFinalEvaluator
    from .execution import FrozenPolicy
    from .installation import LOCK
    from .recipes import ResolvedRecipe, canonical
    sprites = sprites_sha256(job['recipe']['contract'])
    if sprites != job['sprites_sha256']:
        raise SystemExit('runner sprite assets differ from the reserving installation')
    out.mkdir()
    (out / 'job.json').write_text(json.dumps({'policy_sha256': job['policy_sha256'], 'seeds': job['seeds']}))
    policy = Path(tempfile.mkdtemp()) / 'policy.py'
    policy.write_text(job['policy'])
    result = SubprocessFinalEvaluator(policy_workers=os.cpu_count() or 1).evaluate(
        ResolvedRecipe(canonical(job['recipe'])),
        FrozenPolicy(str(policy), job['policy_sha256'], job['policy_format']),
        job['seeds'], out / 'episodes')
    host = {'provider': os.environ.get('APF_REMOTE_PROVIDER', 'github-actions'), 'image': os.environ.get('ImageOS', '') + ' ' + os.environ.get('ImageVersion', ''),
            'platform': platform.platform(), 'machine': platform.machine(), 'cpus': os.cpu_count(),
            'python': sys.version, 'lock_sha256': hashlib.sha256(LOCK.read_bytes()).hexdigest(),
            'sprites_sha256': sprites,
            'policy_sandbox': 'none' if os.environ.get('APF_UNSANDBOXED_POLICY') == '1' else 'enforced', 'peak_episode_rss_mib': round(
                resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / (1024 if sys.platform == 'linux' else 1024**2))}
    (out / 'result.json').write_text(json.dumps({'result': result, 'host': host}, indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:])
