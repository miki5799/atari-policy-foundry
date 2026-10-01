import concurrent.futures,datetime,hashlib,importlib.metadata,json,os,signal,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'reservation.json').read_text())
def write(name,data):
 p=ROOT/name;t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(data,indent=2)+'\n');t.replace(p)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
 m=json.loads((ROOT/'runtime-before.json').read_text())
 changed=[p for p,h in m['files'].items() if not Path(p).is_file() or sha(p)!=h]
 assert not changed, 'Runtime files changed: '+str(changed[:5])
 assert sha(ROOT/'policy.py')==C['policy_sha256']
 assert sha(Path(sys.executable).resolve())==m['python_sha256']
 packages=dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions()))
 assert packages==m['packages'],'Package versions changed'
with (ROOT/'evaluation.claim').open('x') as f:f.write(str(os.getpid()))
S={'state':'preflight','pid':os.getpid(),'started_at':now(),'completed':0};write('status.json',S)
try:
 verify()
 awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
 S.update(state='evaluating',panel_status='consumed-before-first-episode');write('status.json',S)
 def episode(seed):
  out=ROOT/f'seed-{seed}.json'
  command=[sys.executable,C['supervisor'],'--episode',str(ROOT/'policy.py'),str(seed),str(out),'45000','kangaroo']
  with (ROOT/f'seed-{seed}.log').open('w') as log:
   p=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   try:p.wait(timeout=7200)
   except subprocess.TimeoutExpired:
    os.killpg(p.pid,signal.SIGKILL);p.wait();return {'seed':seed,'status':'censored','outcome':'operational_timeout'}
  r=json.loads(out.read_text()) if out.exists() else {'seed':seed,'status':'failed','error':'No episode output'}
  assert r.get('native_frames',0)<=180000
  return r
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  futures=[pool.submit(episode,s) for s in C['seeds']]
  for future in concurrent.futures.as_completed(futures):
   results.append(future.result());S.update(completed=len(results),updated_at=now());write('status.json',S)
 verify();results.sort(key=lambda x:x['seed']);valid=[r['return'] for r in results if r.get('status')=='completed']
 result={'status':'completed' if len(valid)==20 else 'completed_with_failures','metric':'raw return until natural game-over or 180000 native frames','native_frame_limit':180000,'decision_limit':45000,'episodes':results,'horizon_return_mean':sum(valid)/len(valid) if valid else None,'natural_endings':sum(r.get('outcome')=='game_over' for r in results),'horizon_endings':sum(r.get('outcome')=='decision_guard' for r in results),'runtime_and_policy_unchanged':True,'finished_at':now()};write('result.json',result);S.update(state=result['status'],finished_at=now());write('status.json',S)
except BaseException as e:
 S.update(state='failed',error=str(e),finished_at=now());write('status.json',S);raise
