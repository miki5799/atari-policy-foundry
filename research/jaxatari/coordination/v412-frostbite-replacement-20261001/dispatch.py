"""Check reserved inputs and bootstrap a fresh replacement one-shot v4.1.2 learners."""
import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

RECORD = Path(__file__).resolve().parent

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(source, *args): return subprocess.check_output(['git','-C',source,*args],text=True).strip()

def verify(runs):
    ledger=json.loads((RECORD.parents[3]/'consolidation/CONSUMED_PANELS.json').read_text())['v412_frostbite_replacement_20261001']['runs']
    packages=dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions()))
    for run in runs:
        root=Path(run['root'])
        if (root/'dispatch.claim').exists(): continue
        assert not (root/'private').exists() and not (root/'one-shot.claim').exists()
        assert git(run['source'],'rev-parse','HEAD')==run['source_commit']
        assert not git(run['source'],'status','--porcelain')
        assert sha(root/'config.json')==run['config_sha256']
        config=json.loads((root/'config.json').read_text())
        assert json.loads((root/'reservation.json').read_text())==config
        entry=json.loads(Path(config['shared_registry_path']).read_text())['runs'][run['run_id']]
        assert entry['config_sha256']==run['config_sha256']
        assert entry['evaluation_seeds']==ledger[run['run_id']]['evaluation_seeds']==run['evaluation_seeds']
        assert config['model']=='gpt-6.1-sol' and config['reasoning_effort']=='xhigh'
        assert sha(root/'capsule-manifest.json')==config['capsule_manifest_sha256']
        capsule=root/'capsule';manifest=json.loads((root/'capsule-manifest.json').read_text())
        assert sorted(p.name for p in capsule.iterdir())==run['capsule_files']
        assert {p.name:sha(p) for p in capsule.iterdir()}==manifest
        assert not (capsule/'MEMORY.md').read_text()
        assert sha(run['launcher_plist'])==run['launcher_sha256']
        p=root/'planned-runtime.json';assert sha(p)==run['planned_runtime_sha256'];identity=json.loads(p.read_text())
        assert packages==identity['packages'] and sys.version==identity['python']
        assert sha(Path(sys.executable).resolve())==identity['python_sha256']
        assert sha(config['codex_executable'])==identity['cli_sha256']
        assert all(sha(p)==expected for p,expected in identity['files'].items()), 'runtime changed'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    runs=json.loads((RECORD/'launches.json').read_text());verify(runs)
    if args.check:
        print(json.dumps({'state':'verified-not-launched','runs':[r['run_id'] for r in runs]}));return 0
    outcomes=[]
    for run in runs:
        root=Path(run['root'])
        try:
            with (root/'dispatch.claim').open('x') as f:f.write(dt.datetime.now(dt.timezone.utc).isoformat())
        except FileExistsError:
            outcomes.append({'run_id':run['run_id'],'state':'already-claimed-no-retry'});continue
        result=subprocess.run(['/bin/launchctl','bootstrap',f'gui/{os.getuid()}',run['launcher_plist']],capture_output=True,text=True)
        outcome={'run_id':run['run_id'],'state':'dispatched' if result.returncode==0 else 'dispatch-failed-no-retry','at':dt.datetime.now(dt.timezone.utc).isoformat(),'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
        (root/'dispatch-result.json').write_text(json.dumps(outcome,indent=2)+'\n');outcomes.append(outcome)
    report={'outcomes':outcomes};(RECORD/'dispatch-result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));return int(any(o.get('returncode',0) for o in outcomes))

if __name__=='__main__':sys.exit(main())
