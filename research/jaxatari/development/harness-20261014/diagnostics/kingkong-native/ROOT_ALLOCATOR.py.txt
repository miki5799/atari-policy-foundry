"""One exact, reviewed local diagnostic allocation; no runtime import/execution."""
import datetime,fcntl,hashlib,json,os,pathlib,re,stat,subprocess
R=pathlib.Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
M=R/'.local/jaxatari/worktrees/coordination-main-v42'
F=R/'.local/jaxatari/diagnostics/harness-kingkong-public-variation-20261015/frozen-inputs-01'
P=R/'.local/jaxatari/run-registry.json';L=P.with_name('run-registry.lock')
EXPECTED='3cfccc22897b3c48771213e7a15d71d9c2316f823d7d2e4ddefa0c4d5db5d094'
MAIN='7446cfd3da6becec30be6728ae3109cf67288468'
SEEDS=list(range(100001798,100001803)); ID='harness-kingkong-public-variation-20261015'
H=lambda x:hashlib.sha256(x).hexdigest()
G=lambda p,*a:subprocess.check_output(['git','-C',str(p),*a],text=True).strip()
def save_new(p,data):
 with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
def encoded(d):return (json.dumps(d,indent=2,ensure_ascii=False)+'\n').encode()
pre=json.loads((F/'PREPARATION.json').read_bytes())
assert pre['status']=='prepared-awaiting-peer-and-canonical-reservation'
assert not pathlib.Path(pre['output_must_remain_absent']).exists()
for n,k in [('binding.json','binding_sha256'),('config.json','config_sha256'),('reservation.json','reservation_sha256'),('capsule-manifest.json','manifest_sha256'),('RUNTIME_QUALIFICATION.json','runtime_receipt_sha256')]:assert H((F/n).read_bytes())==pre[k],n
assert not (F/'REGISTRY_RESERVATION.json').exists()
res=json.loads((F/'reservation.json').read_bytes());binding=json.loads((F/'binding.json').read_bytes());config=json.loads((F/'config.json').read_bytes())
assert list(binding['seeds'][k] for k in ('R','A','B'))==SEEDS[:3]
assert res['protected_reserved_unused_seeds']==SEEDS[3:]
assert config['native_frame_budget']==binding['max_native_frames']==24576
for n,h in json.loads((F/'capsule-manifest.json').read_bytes()).items():assert H((F/'capsule'/n).read_bytes())==h
for p,pin in [(R/'.local/kingkong-root-driver-20261015','87585956a85fe5298f0a2e0dcf86259b05bda6a0'),(R/'.local/jaxatari/sources/5eef3127f96284290db908b9bace1c65a1573987',binding['source_commit'])]:assert G(p,'rev-parse','HEAD')==pin and not G(p,'status','--porcelain')
for p in (P,L):assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink()
with L.open('rb') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 before=P.read_bytes();assert H(before)==EXPECTED
 d=json.loads(before);assert d['next_seed']==SEEDS[0] and len(d['runs'])==145 and ID not in d['runs']
 pattern=re.compile(r'(?<!\d)(?:'+'|'.join(map(str,SEEDS))+r')(?!\d)')
 assert not pattern.search(json.dumps(d['runs']))
 ledger=M/'consolidation/CONSUMED_PANELS.json';raw=ledger.read_bytes()
 assert G(M,'rev-parse','HEAD')==MAIN
 assert subprocess.check_output(['git','-C',str(M),'show','HEAD:consolidation/CONSUMED_PANELS.json'])==raw
 assert H(raw)==res['ledger_before_sha256'] and not pattern.search(raw.decode())
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 record={**res,'status':'reserved-unused','registry_reserved_at':now,'prepared_reservation_at':res['reserved_at'],
 'all_reserved_seeds':SEEDS,'evaluation_seeds':[],'development_folds':config['development_folds'],
 'binding_sha256':pre['binding_sha256'],'reservation_path':str(F/'reservation.json'),
 'config_sha256':pre['config_sha256'],'runtime_receipt_sha256':pre['runtime_receipt_sha256'],
 'path':str(F.parent),'registry_before_sha256':EXPECTED,
 'scope':'Exactly one six-phase local native public-API diagnostic, <=24576 frames; no models/auth/learner/finals/retry/replacement/extension. Guards reserved-unused.'}
 d['runs'][ID]=record;d['next_seed']=SEEDS[-1]+1
 after=encoded(d);temp=P.with_name('run-registry.kingkong-20261016.tmp')
 save_new(temp,after);assert H(P.read_bytes())==EXPECTED;os.replace(temp,P)
 fd=os.open(P.parent,os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
 assert P.read_bytes()==after
 receipt={'status':'registry-reserved-unused','allocated_at':now,'registry_before_sha256':EXPECTED,'registry_after_sha256':H(after),
 'run_count_before':145,'run_count_after':146,'next_seed_before':SEEDS[0],'next_seed_after':SEEDS[-1]+1,
 'existing_lock_exclusive':True,'registry_created':False,'all_reserved_seeds':SEEDS,'record':record,
 'canonical_ledger_at_allocation':MAIN,'canonical_ledger_sha256':H(raw),'canonical_commit_pending':True,
 'runtime_imports':0,'gameframes':0,'model_requests':0,'auth_imports':0}
 save_new(F/'REGISTRY_RESERVATION.json',encoded(receipt))
 print(json.dumps({k:receipt[k] for k in ['status','allocated_at','registry_after_sha256','next_seed_after','gameframes']}))
