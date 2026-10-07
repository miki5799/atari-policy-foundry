"""Prepare fresh user-authorised v4.1.2-20M capsules, panels and one-shot launchers."""
import datetime as dt
import fcntl
import hashlib
import importlib.util
import importlib.metadata
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
MAIN=HERE.parents[3]
REPO=Path(subprocess.check_output(['git','-C',str(MAIN),'rev-parse','--git-common-dir'],text=True).strip()).resolve().parent
SHARED=REPO/'.local/jaxatari'
SOURCE=SHARED/'worktrees/v412-20m-three-bindings-20261007'
OLD=HERE.parent/'v412-gpt61-four-games-20261001'
KEY='v412_20m_three_additions_20261007'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
def git(*args):return subprocess.check_output(['git','-C',str(SOURCE),*args],text=True).strip()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
assert not (HERE/'launches.json').exists(),'Preparation already recorded; no retry'
assert not git('status','--porcelain'),'Source must be committed'
source_commit=git('rev-parse','HEAD')
def seed_values(value, inherited=False):
 if isinstance(value,dict):
  out=set()
  for k,v in value.items():
   if k!='next_seed':out |= seed_values(v,inherited or 'seed' in k.lower())
  return out
 if isinstance(value,list):
  out=set()
  for v in value:out |= seed_values(v,inherited)
  return out
 return {value} if inherited and type(value) is int and 0<=value<=2**32-1 else set()
seen=set();checked=[]
paths={MAIN/'consolidation/CONSUMED_PANELS.json',SHARED/'run-registry.json'}
for p in json.loads((HERE.parent/'v412-20m-three-games-20261005/freshness.json').read_text())['checked_paths']:
 if p.startswith('/'):paths.add(Path(p))
names={'config.json','reservation.json','run-config.json','result.json','panels.json','held_out_panel.json','search_panel.json'}
for directory,folders,files in os.walk(SHARED):
 folders[:]=[f for f in folders if f not in {'.git','venv','upstream','sources','data','capsule','.python-bin','frozen'}]
 paths.update(Path(directory)/f for f in files if f in names)
for p in sorted(paths):
 assert p.is_file(),f'Retained metadata absent: {p}'
 seen|=seed_values(json.loads(p.read_text()));checked.append(str(p))
for branch in ['main','jaxatari-scaffold-v4.1.2-20M','jaxatari-scaffold-v4.1.2','donkeykong-v412-20260928','kingkong-v4.1.2-20261002','seaquest-v4.1.2','frostbite-v4.1.2','jaxatari-kangaroo']:
 label=branch+':consolidation/CONSUMED_PANELS.json'
 seen|=seed_values(json.loads(subprocess.check_output(['git','-C',str(REPO),'show',label],text=True)));checked.append(label)
prep=module('v412_20m_prepare',SOURCE/'research/jaxatari/scaffolds/prepare.py')
frozen=SHARED/'sources'/source_commit
if not frozen.exists():subprocess.run(['git','-C',str(SOURCE),'worktree','add','--detach',str(frozen),source_commit],check=True)
assert subprocess.check_output(['git','-C',str(frozen),'rev-parse','HEAD'],text=True).strip()==source_commit
assert not subprocess.check_output(['git','-C',str(frozen),'status','--porcelain'],text=True).strip()
sys.path.insert(0,str(frozen/'research/jaxatari/scaffolds/common'))
import supervisor
for name in ['run_once.py','token_usage.py']:
 shutil.copyfile(OLD/name,HERE/name)
(HERE/'dispatch.py').write_text((OLD/'dispatch.py').read_text().replace('v412_gpt61_four_games_20261001',KEY).replace('four fresh','three fresh').replace('v4.1.2 learners','v4.1.2-20M learners'))
oldrun=json.loads((OLD/'launches.json').read_text())[0]
oldidentity=json.loads((Path(oldrun['root'])/'planned-runtime.json').read_text())
files=set()
for p in oldidentity['files']:
 path=Path(p)
 try:path=frozen/path.relative_to(Path(oldrun['source']))
 except ValueError:pass
 if path.is_file():files.add(path)
files.update(p for p in (frozen/'research/jaxatari/scaffolds/common').glob('*.py'))
files.update(p for p in (frozen/'research/jaxatari/scaffolds/template').iterdir() if p.is_file())
files.update(p for p in (frozen/'research/jaxatari/scaffolds/games').glob('*/*') if p.is_file())
files.update([frozen/'research/jaxatari/scaffolds/MANUAL_PROVENANCE.json',frozen/'research/jaxatari/scaffolds/EXPERIMENT.json',frozen/'research/jaxatari/scaffolds/prepare.py'])
cli='/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'
identity={'packages':dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions())),'python':sys.version,'python_sha256':sha(Path(sys.executable).resolve()),'upstream_commit':git('-C',str(SHARED/'upstream'),'rev-parse','HEAD'),'cli_sha256':sha(cli),'files':{str(p):sha(p) for p in sorted(files)},'limitation':'Selected source and existing package/asset closure; not a complete OS proof.'}
records=[]
for game in ['mspacman','donkeykong','kingkong']:
 rid=f'jaxatari-{game}-v412-20m-gpt61-sol-xhigh-20261007-01';root=SHARED/'runs'/rid
 assert not root.exists()
 with (SHARED/'run-registry.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);reg=json.loads((SHARED/'run-registry.json').read_text())
  assert rid not in reg['runs'];seed=reg['next_seed'];seeds=list(range(seed,seed+20))
  assert seed>=100000000 and seed+20<=2**32 and not set(seeds)&seen
  reg['next_seed']+=20;reg['runs'][rid]={'path':str(root),'game':game,'evaluation_seeds':seeds,'scaffold_version':'4.1.2-20M','source_commit':source_commit,'status':'reserved'};write(SHARED/'run-registry.json',reg)
 config=prep.export(game,root,rid)
 config.update(status='reserved-ready',model='gpt-6.1-sol',reasoning_effort='xhigh',source_commit=source_commit,run_kind='independent',reservation_path=str(root/'reservation.json'),shared_registry_path=str(SHARED/'run-registry.json'),evaluation_seeds=seeds,capsule_manifest_sha256=sha(root/'capsule-manifest.json'))
 supervisor.validate_control_contract(config)
 supervisor.validate_final_seeds(config,config['development_seeds'])
 assert config['native_frame_budget']==20000000 and config['evaluation_max_decisions']*config['action_repeat']==20000000
 assert config['learning_seconds']==7200 and config['evaluation_episode_timeout_seconds']==7200
 assert (root/'capsule/MEMORY.md').read_text()==''
 for name in ['config.json','reservation.json']:write(root/name,config)
 with (SHARED/'run-registry.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);reg=json.loads((SHARED/'run-registry.json').read_text());reg['runs'][rid].update(config_sha256=sha(root/'config.json'),status='prepared');write(SHARED/'run-registry.json',reg)
 for name in ['run_once.py','token_usage.py']:shutil.copyfile(HERE/name,root/name)
 write(root/'planned-runtime.json',identity)
 record={'run_id':rid,'root':str(root),'game':game,'source_commit':source_commit,'source':str(frozen),'model':config['model'],'reasoning_effort':config['reasoning_effort'],'scaffold_version':config['scaffold_version'],'evaluation_seeds':seeds,'learning_seconds':7200,'native_frame_budget':20000000,'evaluation_max_decisions':5000000,'config_sha256':sha(root/'config.json'),'capsule_files':sorted(prep.PUBLIC_FILES),'state_at_record':'reserved-not-launched','launchd_label':'local.jaxatari.'+rid,'planned_runtime_sha256':sha(root/'planned-runtime.json'),'planned_runtime_files':len(identity['files'])}
 write(root/'launch-manifest.json',[record])
 plist={'Label':record['launchd_label'],'ProgramArguments':[sys.executable,str(root/'run_once.py'),'--config',str(root/'config.json'),'--source',str(frozen),'--tokens',str(root/'token_usage.py'),'--manifest',str(root/'launch-manifest.json'),'--report',str(root/'token-usage.json')],'WorkingDirectory':str(frozen),'EnvironmentVariables':{'PATH':'/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'},'RunAtLoad':True,'KeepAlive':False,'AbandonProcessGroup':False,'StandardOutPath':str(root/'launchd.log'),'StandardErrorPath':str(root/'launchd.log')}
 launcher=root/'launcher.plist';launcher.write_bytes(plistlib.dumps(plist));record.update(launcher_plist=str(launcher),launcher_sha256=sha(launcher))
 records.append(record);write(HERE/'launches.json',records)
write(HERE/'freshness.json',{'checked_paths':checked,'metadata_files_checked':len(checked),'evaluation_seeds':[r['evaluation_seeds'] for r in records],'matching_seed_fields':[],'limitation':'No recorded overlap in canonical main, branch and retained source metadata; unrecorded external use cannot be excluded.'})
write(HERE/'verification.json',{'syntax_checked':True,'exported_games':[r['game'] for r in records],'capsule_files':list(prep.PUBLIC_FILES),'controls_and_budgets_checked':True,'native_game_frames':0,'additional_test_suite':False,'planned_runtime_files':len(identity['files'])})
ledgerp=MAIN/'consolidation/CONSUMED_PANELS.json';ledger=json.loads(ledgerp.read_text());assert KEY not in ledger
ledger[KEY]={'status':'reserved-unused-not-launched','evidence':str(HERE.relative_to(MAIN))+'/','scaffold':'4.1.2-20M','source_commit':source_commit,'model':'gpt-6.1-sol','reasoning_effort':'xhigh','learning_seconds':7200,'native_frame_budget':20000000,'evaluation_max_decisions':5000000,'evaluation_episode_timeout_seconds':7200,'diagnostic_native_frames':0,'runs':{r['run_id']:{key:r[key] for key in ['game','root','evaluation_seeds','config_sha256','source_commit']}|{'panel_status':'reserved-unused'} for r in records}}
write(ledgerp,ledger)
print(json.dumps({'prepared':[r['run_id'] for r in records],'panels':[r['evaluation_seeds'] for r in records],'freshness_records':len(checked),'runtime_files':len(identity['files'])}))
