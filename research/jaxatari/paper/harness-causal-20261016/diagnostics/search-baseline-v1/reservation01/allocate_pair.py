"""One fixed seven-start/two-search reservation; default readonly, no execution route."""
import argparse,copy,fcntl,importlib.util,json,os,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
INPUT=HERE.parent/'proposal01/ALLOCATION_INPUT.json'
INPUT_SHA='115a326402e41d4ee92ff62f6f5f76f0a2ff532c86339138aa8e62c0125aa7e1'
UTIL=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-sbr-reservation-20261017/research/jaxatari/studies/feedback-pilot-v1/allocator.py')
spec=importlib.util.spec_from_file_location('existing_sbr_allocator_utilities',UTIL);u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
require,sha,encode=u.require,u.sha,u.encode
OUTPUT=HERE/'effect'

def preview():
 reviewed={}
 def read(path,expected=None):
  path=Path(path);raw=u.safe_read(path);require(expected is None or sha(raw)==expected,'Reviewed SHA differs: '+str(path));reviewed[path]=raw;return raw
 plan=json.loads(read(INPUT,INPUT_SHA));source=Path(plan['source_path'])
 require(u.git(source,'rev-parse','HEAD').decode().strip()==plan['source_commit'] and not u.git(source,'status','--porcelain'),'clean frozen source required')
 require(u.git(plan['main_path'],'rev-parse','HEAD').decode().strip()==plan['main_commit'],'canonical Main advanced')
 for p,h in {**plan['inputs'],**plan['freshness_files']}.items():read(p,h)
 read(UTIL);read(Path(__file__))
 registry_path=Path(plan['registry_file']);require(registry_path==source.parents[1]/'.local/jaxatari/run-registry.json','canonical shared Registry required')
 before=json.loads(read(registry_path,plan['registry_before_sha256']))
 require(len(before['runs'])==200 and before['next_seed']==100002009,'exact Registry before-state changed')
 starts=plan['panel_starts']['A']+plan['panel_starts']['V']+plan['f_starts'];seeds=[s['seed'] for s in starts]
 require(seeds==plan['private_starts']==list(range(100002009,100002016)) and len({s['episode_id'] for s in starts})==7,'exact A2/V3/F2 roster required')
 require(len(plan['panel_starts']['A'])==2 and len(plan['panel_starts']['V'])==3 and len(plan['f_starts'])==2,'role counts changed')
 require(not set(seeds).intersection(u.typed_used_seeds(before['runs'])),'Registry collision')
 for p in plan['freshness_files']:require(not set(seeds).intersection(u.typed_used_seeds(json.loads(reviewed[Path(p)]))),'freshness evidence collision')
 searches=plan['searches'];require([s['arm'] for s in searches]==['R','S'] and len({s['search_id'] for s in searches})==2,'original R then S only')
 lock=Path(plan['lock_file']);require(stat.S_ISREG(lock.lstat().st_mode) and [lock.stat().st_dev,lock.stat().st_ino]==plan['lock_identity'],'existing lock identity changed')
 require(OUTPUT.resolve()==OUTPUT and OUTPUT.stat().st_mode&0o777==0o700 and not any(OUTPUT.iterdir()),'empty exclusive output required; never repeat intent')
 after=copy.deepcopy(before);receipts={};ids=[s['search_id'] for s in searches]
 for search in searches:
  key=search['search_id'];require(key not in before['runs'],'search ID already reserved')
  for p in [search['run_root'],*search['generation_roots']]:require(not Path(p).exists() and not Path(p).is_symlink(),'target already used')
  receipt={'schema_version':1,'status':'reserved','reservation_id':'search-baseline:'+INPUT_SHA+':'+key,'study_plan_sha256':plan['study_plan_sha256'],'search_id':key,'panel_starts':copy.deepcopy(plan['panel_starts']),'f_starts':copy.deepcopy(plan['f_starts'])}
  receipts[key]=receipt
  after['runs'][key]={'path':search['run_root'],'game':'kingkong','status':'reserved','arm':search['arm'],'source_commit':plan['source_commit'],'runtime_commit':'898ed7484edd9293fc19c03b80a0ea1d693e78fb','model':plan['model'],'reasoning_effort':plan['reasoning_effort'],'study_plan_sha256':plan['study_plan_sha256'],'allocation_plan_sha256':INPUT_SHA,'shared_panel_group':'search-baseline-v1-pair01','shared_run_ids':ids,'panel_starts':copy.deepcopy(plan['panel_starts']),'f_starts':copy.deepcopy(plan['f_starts']),'evaluation_seeds':seeds[5:],'all_reserved_seeds':seeds,'development_folds':{'exploration':seeds[:5],'validation-a':[[seeds[5]]],'validation-b':[[seeds[6]]]},'reservation_file':str(OUTPUT/(key+'.reservation.json')),'reservation_sha256':sha(encode(receipt))}
 after['next_seed']=100002016
 require(len(after['runs'])==202 and all(encode(after['runs'][k])==encode(v) for k,v in before['runs'].items()),'old200 rows changed')
 public={'schema_version':1,'status':'prepared-not-reserved','allocation_plan_sha256':INPUT_SHA,'scientific_plan_sha256':plan['study_plan_sha256'],'source_commit':plan['source_commit'],'transaction_source_sha256':sha(reviewed[Path(__file__)]),'registry_before_sha256':sha(reviewed[registry_path]),'registry_after_sha256':sha(encode(after)),'registry_rows_before':200,'registry_rows_after':202,'cursor_before':100002009,'cursor_after':100002016,'distinct_private_starts':7,'all_new_private_starts':seeds,'old200_rows_preserved':True,'serial_search_order':ids,'searches':{s['search_id']:{**s,'reservation_file':str(OUTPUT/(s['search_id']+'.reservation.json')),'reservation_sha256':sha(encode(receipts[s['search_id']]))} for s in searches},'scope':'reservation only; zero learner/game starts'}
 return public,reviewed,after,receipts,plan

def execute(preview_sha,approval_file):
 public,reviewed,after,receipts,plan=preview();approval_raw=u.safe_read(approval_file);approval=json.loads(approval_raw)
 require(approval['authorizes']=='exact seven-start two-search reservation only' and approval['allocation_plan_sha256']==INPUT_SHA and approval['source_commit']==plan['source_commit'] and approval['scientific_plan_sha256']==plan['study_plan_sha256'],'external Root approval differs')
 raw=u.safe_read(HERE/'PREVIEW.json');require(sha(raw)==preview_sha and json.loads(raw)==public,'preview changed')
 lock=Path(plan['lock_file']);fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW);effect='replace_not_attempted';registry=Path(plan['registry_file'])
 try:
  fcntl.flock(fd,fcntl.LOCK_EX);require([os.fstat(fd).st_dev,os.fstat(fd).st_ino]==plan['lock_identity'],'opened lock differs')
  require(not any(OUTPUT.iterdir()),'retained intent; never retry')
  require(u.git(plan['source_path'],'rev-parse','HEAD').decode().strip()==plan['source_commit'] and not u.git(plan['source_path'],'status','--porcelain'),'source changed under lock')
  require(u.git(plan['main_path'],'rev-parse','HEAD').decode().strip()==plan['main_commit'],'Main changed under lock')
  for p,b in reviewed.items():require(u.safe_read(p)==b,'CAS input changed: '+str(p))
  require(u.safe_read(approval_file)==approval_raw,'approval changed')
  for s in plan['searches']:
   for p in [s['run_root'],*s['generation_roots']]:require(not Path(p).exists() and not Path(p).is_symlink(),'target appeared under lock')
  u.save_new(OUTPUT/'INTENT.json',encode({'preview':public,'preview_sha256':preview_sha,'approval_file':str(approval_file),'approval_sha256':sha(approval_raw),'no_retry_on_ambiguity':True}));u.sync_dir(OUTPUT)
  u.save_new(OUTPUT/'registry-before.json',reviewed[registry]);effect='unknown_after_replace_attempt'
  u.atomic_registry_replace(registry,registry.with_name('run-registry.search-baseline-'+INPUT_SHA+'.tmp'),public['registry_before_sha256'],encode(after))
  for key,receipt in receipts.items():u.save_new(OUTPUT/(key+'.reservation.json'),encode(receipt))
  require(u.safe_read(registry)==encode(after),'Registry readback mismatch')
  for key,receipt in receipts.items():require(u.safe_read(OUTPUT/(key+'.reservation.json'))==encode(receipt),'receipt mismatch')
  readback={**public,'status':'reserved-unused','effect':'verified_registry_and_two_receipts','approval_file':str(approval_file),'approval_sha256':sha(approval_raw),'registry_before_file':str(OUTPUT/'registry-before.json'),'learner_starts':0,'game_frames':0}
  u.save_new(OUTPUT/'READBACK.json',encode(readback));u.sync_dir(OUTPUT);return readback
 except BaseException as error:
  error.add_note('Allocation effect: '+effect+'; no retry or reassignment');raise
 finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--preview-sha256');p.add_argument('--approval-file',type=Path);a=p.parse_args();result=execute(a.preview_sha256,a.approval_file) if a.execute else preview()[0];print(encode(result).decode(),end='')
