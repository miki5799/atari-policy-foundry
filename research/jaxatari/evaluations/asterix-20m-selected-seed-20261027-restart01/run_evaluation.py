from pathlib import Path
import os,sys,json,hashlib,time,datetime,importlib.metadata,subprocess,traceback
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
CONFIG=json.loads((OUT/'config.json').read_text())
import importlib.util
storage_path=Path(CONFIG['storage_runtime'])
assert hashlib.sha256(storage_path.read_bytes()).hexdigest()==CONFIG['storage_runtime_sha256'],'storage runtime changed'
_spec=importlib.util.spec_from_file_location('restart_storage',storage_path)
_storage=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_storage)
atomic_json,require_starts_allowed=_storage.atomic_json,_storage.require_starts_allowed
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(name,data):atomic_json(OUT/name,data)
def identity():
 paths=list(CONFIG['source_hashes'])
 paths.extend(str(p) for p in sorted((ROOT/'.local/jaxatari/upstream/src/jaxatari').rglob('*.py')))
 paths.extend(str(p) for p in sorted((ROOT/'.local/jaxatari/data/sprites/asterix').rglob('*')) if p.is_file())
 return {'files':{p:sha(p) for p in sorted(set(paths))},'packages':dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions())),
         'python':sys.version,'executable':str(Path(sys.executable).resolve()),'executable_sha256':sha(Path(sys.executable).resolve())}
status={'state':'starting','pid':os.getpid(),'started_at':stamp(),'seed':CONFIG['seed'],'max_native_frames':CONFIG['max_native_frames']}
write('status.json',status)
try:
 require_starts_allowed(ROOT)
 assert sha(OUT/'run_evaluation.py')==CONFIG['runner_sha256'],'runner changed'
 for p,h in CONFIG['source_hashes'].items():assert sha(p)==h,'source changed: '+p
 assert sha(OUT/'policy.py')==CONFIG['policy_sha256'],'policy changed'
 before=identity();write('runtime-before.json',before)
 write('consumption.json',dict(status='consumed-before-first-frame',seed=CONFIG['seed'],at=stamp(),scope='User-selected reuse of strongest original final seed; not fresh held-out evidence'))
 sys.path.insert(0,CONFIG['original_common'])
 import broker
 client_spec=importlib.util.spec_from_file_location('policy_process_restart',OUT/'policy_process_restart.py')
 restart_client=importlib.util.module_from_spec(client_spec);client_spec.loader.exec_module(restart_client)
 restart_client.PAUSE_LOG=OUT/'host-pauses.jsonl'
 broker.PolicyProcess=restart_client.PolicyProcess
 original_write=broker.write_json
 prefix_checked=False
 def checkpoint(path,data):
  global prefix_checked
  original_write(path,data)
  if data.get('decisions',0)%10000==0:
   with (OUT/'progress.jsonl').open('a') as f:f.write(json.dumps(dict(at=stamp(),**data))+'\n')
  if not prefix_checked and data.get('native_frames')==800000:
   prefix_checked=True
   same=data.get('return')==CONFIG['original_reference']['return']
   write('reference-checkpoint.json',{'at':stamp(),'matches_original_return':same,'original':CONFIG['original_reference'],'current':dict(data)})
   if not same:raise RuntimeError('Original 800K-frame score did not reproduce; stop rather than continue under unqualified runtime drift')
 original_checkpoint=checkpoint
 def checkpoint_with_later_reference(path,data):
  original_checkpoint(path,data)
  if data.get('native_frames')==3960000:
   same=data.get('return')==22531000.0
   write('prior-attempt-checkpoint.json',{'matches_previous_return':same,'expected_return':22531000.0,'current':dict(data),'at':stamp()})
   if not same:raise RuntimeError('Prior-attempt 3.96M-frame return did not reproduce')
 broker.write_json=checkpoint_with_later_reference
 status.update(state='evaluating',runtime_before_sha256=sha(OUT/'runtime-before.json'));write('status.json',status)
 result=broker.final_episode((OUT/'policy.py').read_text(),CONFIG['seed'],OUT/'episode.json',CONFIG['max_decisions'],game='asterix')
 after=identity();write('runtime-after.json',after)
 unchanged=before==after and sha(OUT/'policy.py')==CONFIG['policy_sha256']
 result.update(runtime_and_policy_unchanged=unchanged,run_id=CONFIG['run_id'],scope=CONFIG['scope'],max_native_frames=CONFIG['max_native_frames'],finished_at=stamp(),reference_checkpoint= json.loads((OUT/'reference-checkpoint.json').read_text()) if (OUT/'reference-checkpoint.json').exists() else None)
 if not unchanged:result.update(status='failed',error='Runtime or frozen policy changed during evaluation')
 write('result.json',result)
 status.update(state=result['status'],finished_at=result['finished_at'],result_path=str(OUT/'result.json'));write('status.json',status)
except BaseException as exc:
 status.update(state='failed',finished_at=stamp(),error=type(exc).__name__+': '+str(exc));write('status.json',status)
 traceback.print_exc();raise
