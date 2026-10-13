"""Coordinator-only: reserve two fresh A3 capsules and prepare one-shot launchd jobs."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
COMMON=Path(subprocess.check_output(['git','-C',str(HERE),'rev-parse','--git-common-dir'],text=True).strip()).resolve()
REPO=COMMON.parent
SOURCE=REPO/'.local/jaxatari/worktrees/jaxatari-baseline-A3'
CLI=Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex')
assert CLI.is_file()
spec=importlib.util.spec_from_file_location('a3_prepare',SOURCE/'research/jaxatari/scaffolds/prepare.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
records=[]
for game in ['kangaroo','donkeykong']:
    rid=f'jaxatari-{game}-a3-sol61-xhigh-20261001-01'
    root=REPO/'.local/jaxatari/runs'/rid
    prepared=module.start(game,root,rid,launch=False)
    config=json.loads((root/'config.json').read_text())
    assert config['model']=='gpt-6.1-sol' and config['reasoning_effort']=='xhigh'
    assert Path(config['codex_executable'])==CLI
    assert config['learning_seconds']==7200 and config['native_frame_budget']==1000000
    assert sorted(p.name for p in (root/'capsule').iterdir())==['AGENTS.md','GAME.md','RUN.md','TOOLS.md','environment.py','lab.py']
    # Snapshot coordinator lifecycle scripts as well as the source checkout.
    for name in ['run_once.py','token_usage.py']:shutil.copyfile(HERE/name,root/name)
    manifest=root/'launch-manifest.json'
    record=prepared|{'root':str(root),'learning_seconds':7200,'native_frame_budget':1000000,
        'codex_executable':str(CLI),'scaffold_version':config['scaffold_version'],
        'config_sha256':hashlib.sha256((root/'config.json').read_bytes()).hexdigest(),
        'launchd_label':'local.jaxatari.'+rid,'state_at_record':'reserved-not-launched'}
    manifest.write_text(json.dumps([record],indent=2)+'\n')
    plist={'Label':record['launchd_label'],'ProgramArguments':[config['learner_python'],str(root/'run_once.py'),
        '--config',str(root/'config.json'),'--source',prepared['source'],
        '--tokens',str(root/'token_usage.py'),'--manifest',str(manifest),'--report',str(root/'token-usage.json')],
        'WorkingDirectory':prepared['source'],'EnvironmentVariables':{'PATH':'/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'},
        'RunAtLoad':True,'KeepAlive':False,'AbandonProcessGroup':False,
        'StandardOutPath':str(root/'launchd.log'),'StandardErrorPath':str(root/'launchd.log')}
    path=root/'launcher.plist';path.write_bytes(plistlib.dumps(plist))
    record.update(launcher_plist=str(path),launcher_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    records.append(record)
    (HERE/'launches.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2))
