import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import plistlib
from datetime import datetime, timezone

base = pathlib.Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari')
source = base / 'sources/48319d18f6fc1ce4606ff42fa24572b18174d1a6'
registry_path = base / 'run-registry.json'
lock_path = base / 'run-registry.lock'
run_base = base / 'runs'
source_commit = '48319d18f6fc1ce4606ff42fa24572b18174d1a6'
venv_python = base / 'venv/bin/python'
app_cli = pathlib.Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex')
standalone_cli = pathlib.Path('/Users/mikaelhailu/.local/bin/codex')
specs = [
    ('jaxatari-mspacman-v412-gpt61-sol-xhigh-20260930-02', 'gpt-6.1-sol', 'xhigh', app_cli),
    ('jaxatari-mspacman-v412-gpt61-sol-medium-20260930-02', 'gpt-6.1-sol', 'medium', app_cli),
    ('jaxatari-mspacman-v412-gpt6-luna-max-20260930-02', 'gpt-6-luna', 'max', standalone_cli),
]

assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip() == source_commit
assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
assert all(cli.is_file() and os.access(cli,os.X_OK) for _,_,_,cli in specs)
assert venv_python.is_file()
for name, *_ in specs:
    assert not (run_base / name).exists(), name

spec = importlib.util.spec_from_file_location('v412_prepare', source / 'research/jaxatari/scaffolds/prepare.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with lock_path.open('a+') as lock:
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
    registry = json.loads(registry_path.read_text())
    start = registry['next_seed']
    assert start >= 100000000
    assert all(name not in registry['runs'] for name, *_ in specs)
    previous = set()
    for entry in registry['runs'].values():
        previous.update(entry.get('evaluation_seeds') or [])
    allocation = {}
    for i, (name, model, effort, cli) in enumerate(specs):
        seeds = list(range(start + 20*i, start + 20*(i+1)))
        assert previous.isdisjoint(seeds)
        allocation[name] = seeds
        registry['runs'][name] = dict(
            path=str(run_base / name), game='mspacman', evaluation_seeds=seeds,
            scaffold_version='4.1.2', source_commit=source_commit,
            status='reserved-preparing', model=model, reasoning_effort=effort,
        )
    registry['next_seed'] = start + 60
    temp = registry_path.with_name(registry_path.name + '.matrix-tmp')
    temp.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n')
    os.replace(temp,registry_path)

for name, model, effort, cli in specs:
    root = run_base / name
    config = module.export('mspacman', root, name)
    config.update(
        status='reserved-ready', evaluation_seeds=allocation[name], model=model,
        reasoning_effort=effort, codex_executable=str(cli),
        reservation_path=str(root / 'reservation.json'), source_commit=source_commit,
        run_kind='independent',
        capsule_manifest_sha256=hashlib.sha256((root / 'capsule-manifest.json').read_bytes()).hexdigest(),
    )
    (root / 'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    (root / 'reservation.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    assert (root / 'capsule/MEMORY.md').stat().st_size == 0

with lock_path.open('a+') as lock:
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
    registry = json.loads(registry_path.read_text())
    for name, *_ in specs:
        config = json.loads((run_base / name / 'config.json').read_text())
        assert registry['runs'][name]['evaluation_seeds'] == config['evaluation_seeds']
        registry['runs'][name]['status'] = 'reserved-ready'
        registry['runs'][name]['config_sha256'] = hashlib.sha256((run_base / name / 'config.json').read_bytes()).hexdigest()
    temp = registry_path.with_name(registry_path.name + '.matrix-tmp')
    temp.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n')
    os.replace(temp,registry_path)

main = base / 'worktrees/coordination-main-v42'
dest = main / 'research/jaxatari/runs/gpt6-v412-restart-20260930'
dest.mkdir(parents=True, exist_ok=False)
wrapper = dest / 'run_once.py'
wrapper.write_bytes(pathlib.Path(__file__).with_name('run_once.py').read_bytes())
tokens = main / 'research/jaxatari/runs/gpt6-model-matrix-20260930/token_usage.py'
manifest = dest / 'launches.json'
report = base / 'token-reports/gpt6-v412-restart-20260930.json'
records = []
for name, model, effort, cli in specs:
    root = run_base / name
    config = json.loads((root / 'config.json').read_text())
    label = 'local.jaxatari.' + name
    arguments = [str(venv_python), str(wrapper), '--config', str(root / 'config.json'),
                 '--source', str(source), '--tokens', str(tokens), '--manifest', str(manifest),
                 '--report', str(report)]
    plist = dict(Label=label, ProgramArguments=arguments, RunAtLoad=True, KeepAlive=False,
                 WorkingDirectory=str(source), StandardOutPath=str(root / 'launchd.log'),
                 StandardErrorPath=str(root / 'launchd.log'), AbandonProcessGroup=False,
                 EnvironmentVariables={'PATH': '/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',
                                       'HOME': str(pathlib.Path.home()), 'PYTHONDONTWRITEBYTECODE':'1'})
    plist_path = root / 'launcher.plist'
    plist_path.write_bytes(plistlib.dumps(plist))
    records.append(dict(run_id=name,root=str(root),game='mspacman',model=model,
                        reasoning_effort=effort,scaffold_version='4.1.2',source_commit=source_commit,
                        evaluation_seeds=allocation[name],replaces_run_id=name[:-2]+'01',
                        launcher_label=label,launcher_plist=str(plist_path),
                        wrapper_sha256=hashlib.sha256(wrapper.read_bytes()).hexdigest(),
                        config_sha256=hashlib.sha256((root/'config.json').read_bytes()).hexdigest()))
manifest.write_text(json.dumps(records,indent=2)+'\n')
for record in records:
    subprocess.run(['/bin/launchctl','bootstrap','gui/'+str(os.getuid()), record['launcher_plist']],check=True)
    print(json.dumps(record))
