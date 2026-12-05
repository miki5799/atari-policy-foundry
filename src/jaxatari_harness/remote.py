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


def build_batch_bundle(entries):
    """One job input for several evaluations: `entries` are (name, recipe, frozen, seeds);
    the runner plays each into `out/<name>/`."""
    return _encode({'batch': [{'name': name, 'job': _job(recipe, frozen, seeds)}
                              for name, recipe, frozen, seeds in entries]})


def import_remote_bundle(downloaded_dir, output, **host_fields):
    """Import `episodes/` and `result.json` produced by `python -m jaxatari_harness.remote`."""
    downloaded_dir = Path(downloaded_dir)
    shutil.move(downloaded_dir / 'episodes', Path(output))
    remote = json.loads((downloaded_dir / 'result.json').read_text())
    result = remote['result']
    result['host'] = {**remote['host'], **host_fields}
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


def run_batch(entries, runner, title, downloaded, ref='main'):
    """Play several reserved evaluations in one GitHub job and download its artifact to
    `downloaded/` (one subdirectory per entry name). Returns the job's id and URL."""
    from .preparation import qualified_source
    payload = build_batch_bundle(entries)
    existing = {r['databaseId'] for r in remote_runs(50)}
    _gh('workflow', 'run', WORKFLOW, '--ref', ref, '-f', 'evaluation=' + title,
        '-f', 'commit=' + qualified_source()[1], '-f', 'runner=' + runner, '-f', 'job=' + payload)
    run = None
    while run is None:
        time.sleep(5)
        run = next((r for r in remote_runs(50) if r['displayTitle'] == title
                    and r['databaseId'] not in existing), None)
    print(f"batch job {run['url']}", file=sys.stderr, flush=True)
    from . import storage
    while run.get('status') != 'completed':
        subprocess.run(['gh', 'run', 'watch', str(run['databaseId']), '--interval', '30'],
                       cwd=storage.install_root(), stdout=subprocess.DEVNULL, check=False)
        try:
            run = json.loads(_gh('run', 'view', str(run['databaseId']), '--json',
                                 'databaseId,status,conclusion,url', capture_output=True))
        except subprocess.CalledProcessError:
            pass
        if run.get('status') != 'completed':
            time.sleep(30)  # a watch that fails at once must not turn this into a busy loop
    if run.get('conclusion') != 'success':
        raise RuntimeError(f"remote batch {run['url']} ended {run.get('status')}/{run.get('conclusion')}")
    download(run['databaseId'], downloaded)
    return {'database_id': run['databaseId'], 'run_url': run['url']}


class PrefetchedEvaluator:
    """Imports one entry of a finished batch job as the result of an evaluation."""

    def __init__(self, directory, **host_fields):
        self.directory, self.host_fields = Path(directory), host_fields

    def evaluate(self, recipe, frozen, seeds, output):
        played = json.loads((self.directory / 'job.json').read_text())
        if played != {'policy_sha256': frozen.sha256, 'seeds': list(seeds)}:
            raise ValueError('batch entry played another policy or other seeds')
        return import_remote_bundle(self.directory, output, **self.host_fields)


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
            raise RuntimeError(f"remote evaluation {run['url']} ended {run.get('status')}/{run.get('conclusion')}")
        with tempfile.TemporaryDirectory() as downloaded:
            download(run['databaseId'], downloaded)
            return import_remote_bundle(downloaded, output, database_id=run['databaseId'], run_url=run['url'])


class ColabEvaluator:
    """Adapter for Google Colab CLI (`colab`) using the same `jaxatari_harness.remote` bundle."""

    def __init__(self, runtime='default', *, detach=False):
        self.runtime, self.detach = runtime, detach

    def evaluate(self, recipe, frozen, seeds, output):
        from . import storage
        if not shutil.which('colab'):
            raise RuntimeError('Google Colab CLI (`colab`) is not installed or on PATH')
        output = Path(output)
        directory = output.parent if (output.parent / 'reservation.json').is_file() else output.parent.parent
        record = json.loads((directory / 'reservation.json').read_text())
        from .preparation import qualified_source
        payload = build_job_bundle(recipe, frozen, seeds)
        remote_info = {'provider': 'colab', 'runtime': self.runtime, 'job_id': record['run_id']}
        storage.atomic_json(directory / 'private/remote.json', remote_info)
        with tempfile.TemporaryDirectory() as scratch:
            script = Path(scratch) / 'run_colab_eval.sh'
            script.write_text(
                f"#!/usr/bin/env bash\nset -euo pipefail\n"
                f"git clone https://github.com/miki5799/atari-policy-foundry.git /tmp/apf && cd /tmp/apf\n"
                f"git checkout {qualified_source()[1]}\n"
                f"uv sync --locked\n"
                f"JAXATARI_CONFIRM_OWNERSHIP=1 .venv/bin/python -m jaxatari.install_sprites\n"
                f"JAXTARI_CONFIRM_OWNERSHIP=1 .venv/bin/python -m jaxtari.install_sprites\n"
                f".venv/bin/python scripts/check_isolation.py\n"
                f"printf '%s' '{payload}' > job.b64\n"
                f"PYTHONPATH=src .venv/bin/python -m jaxatari_harness.remote job.b64 /tmp/apf-out\n"
            )
            subprocess.run(['colab', 'exec', '-f', str(script)], check=True)
            subprocess.run(['colab', 'download', '/tmp/apf-out', str(scratch)], check=True)
            out_dir = Path(scratch) / 'apf-out' if (Path(scratch) / 'apf-out').is_dir() else Path(scratch)
            return import_remote_bundle(out_dir, output, provider='colab', runtime=self.runtime)


def main(job_file, out):
    """Runner side: play the episodes of one job into `out/`, or of a batch into `out/<name>/`."""
    from .installation import require_locked_environment
    job = json.loads(gzip.decompress(base64.b64decode(Path(job_file).read_text())))
    require_locked_environment()
    if 'batch' not in job:
        return _play(job, Path(out))
    Path(out).mkdir()
    for entry in job['batch']:
        _play(entry['job'], Path(out) / entry['name'])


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
    result = SubprocessFinalEvaluator().evaluate(
        ResolvedRecipe(canonical(job['recipe'])),
        FrozenPolicy(str(policy), job['policy_sha256'], job['policy_format']),
        job['seeds'], out / 'episodes')
    host = {'provider': 'github-actions', 'image': os.environ.get('ImageOS', '') + ' ' + os.environ.get('ImageVersion', ''),
            'platform': platform.platform(), 'machine': platform.machine(), 'cpus': os.cpu_count(),
            'python': sys.version, 'lock_sha256': hashlib.sha256(LOCK.read_bytes()).hexdigest(),
            'sprites_sha256': sprites, 'peak_episode_rss_mib': round(
                resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / (1024 if sys.platform == 'linux' else 1024**2))}
    (out / 'result.json').write_text(json.dumps({'result': result, 'host': host}, indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:])
