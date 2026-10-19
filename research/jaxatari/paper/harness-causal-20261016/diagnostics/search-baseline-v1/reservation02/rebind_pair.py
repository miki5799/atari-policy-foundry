"""Exact pre-study storage/root continuation; default read-only, no seed allocation."""
from pathlib import Path
import argparse,copy,fcntl,importlib.util,json,os
H=Path(__file__).resolve().parent;I=H.parent/'proposal02/REBIND_INPUT.json';EXPECTED='6f3e4a9a4d86646801336f98fb628c2ae8a633556ef3c83b0a20cc0d3dce866c';O=H/'effect'
U=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-sbr-reservation-20261017/research/jaxatari/studies/feedback-pilot-v1/allocator.py');sp=importlib.util.spec_from_file_location('retained_reservation_utilities',U);u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u);need,enc,sha=u.require,u.encode,u.sha

def preview():
 reviewed={}
 def read(p,h=None):
  p=Path(p);b=u.safe_read(p);need(h is None or sha(b)==h,'CAS pin differs: '+str(p));reviewed[p]=b;return b
 plan=json.loads(read(I,EXPECTED));source=Path(plan['source_path']);need(u.git(source,'rev-parse','HEAD').decode().strip()==plan['source_commit'] and not u.git(source,'status','--porcelain'),'clean frozen source required')
 for p,h in plan['inputs'].items():read(p,h)
 read(U);read(Path(__file__))
 adjustment=json.loads(read(plan['adjustment_file'],plan['adjustment_sha256']));need(adjustment['original_native_starts']==0 and adjustment['original_consumed_slots']==0 and adjustment['scientific_plan_sha256']==plan['scientific_plan_sha256'],'before-study unchanged science required')
 cut=json.loads(read(adjustment['original_admission_result_file'],adjustment['original_admission_result_sha256']));need(cut['execution']['native_model_starts']==0 and cut['execution']['consumed_candidate_slots']==0 and cut['execution']['native_frames']==0,'prior attempt consumed study resources')
 registry=Path(plan['registry_file']);before=json.loads(read(registry,plan['registry_before_sha256']));need(len(before['runs'])==202 and before['next_seed']==100002016,'Registry count/cursor changed')
 lock=Path(plan['lock_file']);need([lock.stat().st_dev,lock.stat().st_ino]==plan['lock_identity'],'lock changed');need(not any(O.iterdir()),'retained effect/intent; no retry')
 after=copy.deepcopy(before);receipts={};ids=[s['search_id'] for s in plan['searches']];need([s['arm'] for s in plan['searches']]==['R','S'],'fixed R/S order changed')
 allowed={'source_commit','runtime_commit','path','reservation_file','reservation_sha256','operational_storage_adjustment_file','operational_storage_adjustment_sha256'}
 for s,old in zip(plan['searches'],plan['original_starts']):
  key=s['search_id'];need(key==old['search_id'] and s['arm']==old['arm'],'assignment changed');row=before['runs'][key]
  need(row['source_commit']=='5987841aa962add3eb4d9b6241fdb6c7814889e5' and row['path']==old['run_root'] and row['reservation_sha256']==old['reservation_sha256'],'original reserved row changed')
  need(row['panel_starts']==plan['panel_starts'] and row['f_starts']==plan['f_starts'] and row['all_reserved_seeds']==list(range(100002009,100002016)),'seven original starts only')
  if s['arm']=='S':need(not Path(old['run_root']).exists(),'original S already used')
  for p in [s['run_root'],*s['generation_roots']]:need(not Path(p).exists() and not Path(p).is_symlink(),'new target used')
  receipt={'schema_version':1,'status':'reserved','reservation_id':'search-baseline-storage:'+plan['adjustment_sha256']+':'+key,'study_plan_sha256':plan['scientific_plan_sha256'],'search_id':key,'panel_starts':plan['panel_starts'],'f_starts':plan['f_starts']};receipts[key]=receipt
  revised=after['runs'][key];revised.update(source_commit=plan['source_commit'],runtime_commit=plan['source_commit'],path=s['run_root'],reservation_file=str(O/(key+'.reservation.json')),reservation_sha256=sha(enc(receipt)),operational_storage_adjustment_file=plan['adjustment_file'],operational_storage_adjustment_sha256=plan['adjustment_sha256'])
  need(all(row[k]==revised[k] for k in row if k not in allowed),'nonmetadata changed')
 need(all(enc(after['runs'][k])==enc(v) for k,v in before['runs'].items() if k not in ids) and len(after['runs'])==202 and after['next_seed']==100002016,'other rows/count/cursor changed')
 public={'status':'prepared-no-mutation','rebind_input_sha256':EXPECTED,'source_commit':plan['source_commit'],'scientific_plan_sha256':plan['scientific_plan_sha256'],'adjustment_sha256':plan['adjustment_sha256'],'transaction_sha256':sha(reviewed[Path(__file__)]),'registry_before_sha256':sha(reviewed[registry]),'registry_after_sha256':sha(enc(after)),'rows_before_and_after':202,'cursor_before_and_after':100002016,'unchanged_other_rows':200,'new_private_starts':0,'same_reserved_seven_starts':list(range(100002009,100002016)),'searches':{s['search_id']:{**s,'reservation_file':str(O/(s['search_id']+'.reservation.json')),'reservation_sha256':sha(enc(receipts[s['search_id']]))} for s in plan['searches']},'models':0,'frames':0}
 return public,reviewed,plan,after,receipts

def execute(previewsha):
 public,reviewed,plan,after,receipts=preview();need(sha(u.safe_read(H/'PREVIEW.json'))==previewsha and json.loads(u.safe_read(H/'PREVIEW.json'))==public,'readonly preview changed')
 fd=os.open(plan['lock_file'],os.O_RDONLY|os.O_NOFOLLOW);effect='replace_not_attempted'
 try:
  fcntl.flock(fd,fcntl.LOCK_EX);need([os.fstat(fd).st_dev,os.fstat(fd).st_ino]==plan['lock_identity'],'opened lock differs');need(not any(O.iterdir()),'retained effect')
  need(u.git(plan['source_path'],'rev-parse','HEAD').decode().strip()==plan['source_commit'] and not u.git(plan['source_path'],'status','--porcelain'),'source changed under lock')
  for p,b in reviewed.items():need(u.safe_read(p)==b,'CAS changed: '+str(p))
  for s in plan['searches']:
   for p in [s['run_root'],*s['generation_roots']]:need(not Path(p).exists() and not Path(p).is_symlink(),'target appeared')
  u.save_new(O/'INTENT.json',enc({'preview':public,'preview_sha256':previewsha,'user_authorization_file':plan['adjustment_file'],'authorization_sha256':plan['adjustment_sha256'],'no_retry_on_ambiguity':True}));u.sync_dir(O);registry=Path(plan['registry_file']);u.save_new(O/'registry-before.json',reviewed[registry]);effect='unknown_after_replace_attempt'
  u.atomic_registry_replace(registry,registry.with_name('run-registry.search-storage-'+EXPECTED+'.tmp'),public['registry_before_sha256'],enc(after))
  for key,receipt in receipts.items():u.save_new(O/(key+'.reservation.json'),enc(receipt))
  need(u.safe_read(registry)==enc(after),'Registry readback differs')
  for key,receipt in receipts.items():need(u.safe_read(O/(key+'.reservation.json'))==enc(receipt),'receipt readback differs')
  result={**public,'status':'administrative-rebind-complete-reserved-unused'};u.save_new(O/'READBACK.json',enc(result));u.sync_dir(O);return result
 except BaseException as error:error.add_note('effect='+effect+'; no automatic retry');raise
 finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--preview-sha256');a=p.parse_args();print(enc(execute(a.preview_sha256) if a.execute else preview()[0]).decode(),end='')
