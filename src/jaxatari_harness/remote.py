"""Play a reserved evaluation's episodes on a GitHub-hosted runner.

Only the episodes move. The local installation keeps the reservation, seed
consumption, status and run record (`assessments.execute`). The runner checks
out the reserved source commit, syncs the same `uv.lock`, refuses to start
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


def sprites_sha256():
    """One digest over JAXAtari's installed sprite and state files."""
    import platformdirs
    root = Path(platformdirs.user_data_dir('jaxatari'))
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_file() and not path.name.startswith('.'):
            digest.update(str(path.relative_to(root)).encode() + b'\0' + path.read_bytes())
    return digest.hexdigest()


class GitHubEvaluator:
    """Dispatch the episodes to `.github/workflows/evaluate.yml` and wait for them."""

    def __init__(self, runner, ref='main'):
        self.runner, self.ref = runner, ref

    def evaluate(self, recipe, frozen, seeds, output):
        from . import storage
        output = Path(output)
        directory = output.parent
        record = json.loads((directory / 'reservation.json').read_text())
        job = {'recipe': recipe.as_dict(), 'policy': Path(frozen.path).read_text(),
               'policy_sha256': frozen.sha256, 'policy_format': frozen.format,
               'seeds': list(seeds), 'sprites_sha256': sprites_sha256()}
        payload = base64.b64encode(gzip.compress(json.dumps(job).encode())).decode()
        root = storage.install_root()

        def gh(*args, **kwargs):
            return subprocess.run(['gh', *args], cwd=root, check=True, text=True, **kwargs).stdout

        gh('workflow', 'run', WORKFLOW, '--ref', self.ref, '-f', 'evaluation=' + record['run_id'],
           '-f', 'commit=' + record['source_commit'], '-f', 'runner=' + self.runner, '-f', 'job=' + payload)
        run = None
        while run is None:
            time.sleep(5)
            runs = json.loads(gh('run', 'list', '--workflow', WORKFLOW, '--limit', '20',
                                 '--json', 'databaseId,displayTitle,url', capture_output=True))
            run = next((r for r in runs if r['displayTitle'] == record['run_id']), None)
        # Written before waiting: an interrupted local process leaves the remote job findable.
        storage.atomic_json(directory / 'private/remote.json', {'provider': 'github-actions',
                            'runner': self.runner, 'ref': self.ref, 'run_url': run['url']})
        gh('run', 'watch', str(run['databaseId']), '--exit-status', '--interval', '30', stdout=sys.stderr)
        with tempfile.TemporaryDirectory() as downloaded:
            gh('run', 'download', str(run['databaseId']), '--name', 'evaluation', '--dir', downloaded)
            shutil.move(Path(downloaded) / 'episodes', output)
            remote = json.loads((Path(downloaded) / 'result.json').read_text())
        result = remote['result']
        result['host'] = {**remote['host'], 'run_url': run['url']}
        return result


def main(job_file, out):
    """Runner side: play the episodes of one job into `out/`."""
    from .evaluation import SubprocessFinalEvaluator
    from .execution import FrozenPolicy
    from .installation import LOCK, require_locked_environment
    from .recipes import ResolvedRecipe, canonical
    job = json.loads(gzip.decompress(base64.b64decode(Path(job_file).read_text())))
    require_locked_environment()
    sprites = sprites_sha256()
    if sprites != job['sprites_sha256']:
        raise SystemExit('runner sprite assets differ from the reserving installation')
    out = Path(out)
    out.mkdir()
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
