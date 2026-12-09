"""Runs inside a Colab kernel (sent by `remote.ColabEvaluator`, never imported locally).

`start()` unpacks the uploaded source archive, syncs `uv.lock`, installs the sprite assets
and starts `jaxatari_harness.remote` in the background; `status()`
prints one `APF-STATUS {...}` line.
"""
import glob
import json
import os
import subprocess
import sys

ROOT, OUT, LOG, EXIT = '/content/apf', '/content/out', '/content/apf.log', '/content/apf.exit'


def _run(*command, **kwargs):
    print('$', ' '.join(command), flush=True)
    done = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, **kwargs)
    print(done.stdout[-3000:], done.stderr[-3000:], flush=True)
    done.check_returncode()


def start():
    if os.path.exists(LOG):
        raise SystemExit('a job was already started on this session')
    os.makedirs(ROOT)
    subprocess.run(['tar', 'xzf', '/content/apf.tar.gz', '-C', ROOT], check=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'uv'], check=True)
    uv = subprocess.run([sys.executable, '-c', 'import uv; print(uv.find_uv_bin())'],
                        check=True, text=True, capture_output=True).stdout.strip()
    _run(uv, 'sync', '--locked')
    python = ROOT + '/.venv/bin/python'
    owned = dict(os.environ, JAXATARI_CONFIRM_OWNERSHIP='1', JAXTARI_CONFIRM_OWNERSHIP='1')
    for simulator in ('jaxtari', 'jaxatari'):
        _run(python, '-m', simulator + '.install_sprites', env=owned)
    # The archive has no .git, so the install root is given. Colab's kernel has no Landlock:
    # policies play unconfined here (recorded in result['host']).
    play = (f'PYTHONPATH=src JAXATARI_INSTALL_ROOT={ROOT}/.local/jaxatari APF_REMOTE_PROVIDER=colab APF_UNSANDBOXED_POLICY=1 {python} -m jaxatari_harness.remote '
            f'/content/job.b64 {OUT}; code=$?; tar czf /content/out.tar.gz -C /content out; '
            f'echo $code > {EXIT}')
    with open(LOG, 'w') as log:
        subprocess.Popen(['bash', '-c', play], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                         start_new_session=True)
    print('started', flush=True)


def status():
    finished = os.path.exists(EXIT)
    alive = subprocess.run(['pgrep', '-f', 'jaxatari_harness.remote'], capture_output=True).returncode == 0
    tail = open(LOG).read()[-3000:] if os.path.exists(LOG) else ''
    print('APF-STATUS ' + json.dumps({
        'finished': finished or (os.path.exists(LOG) and not alive),
        'alive': alive, 'result': os.path.exists(OUT + '/result.json') and os.path.exists('/content/out.tar.gz'),
        'exit': open(EXIT).read().strip() if finished else None,
        'episodes': len(glob.glob(OUT + '/episodes/seed-*.json')),
        'log_tail': tail if finished else tail[-500:]}), flush=True)


def abort_and_pack():
    """Stop a timed-out remote evaluation and pack any available episode checkpoints."""
    import time
    for sig, wait in (('-TERM', 15), ('-KILL', 1)):
        for pat in ('jaxatari_harness.evaluation', 'jaxatari_harness.remote', 'policy_worker.py'):
            subprocess.run(['pkill', sig, '-f', pat], capture_output=True)
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            if subprocess.run(['pgrep', '-f', 'jaxatari_harness.remote'], capture_output=True).returncode != 0:
                break
            time.sleep(1)
    packed = False
    if os.path.isdir(OUT):
        packed = subprocess.run(['tar', 'czf', '/content/out.tar.gz', '-C', '/content', 'out'],
                                capture_output=True).returncode == 0
    print('APF-ABORTED ' + json.dumps({
        'packed': packed and os.path.exists('/content/out.tar.gz'),
        'result': os.path.exists(OUT + '/result.json'),
        'episodes': len(glob.glob(OUT + '/episodes/seed-*.json')),
    }), flush=True)
