import sys, json, hashlib, os, time, subprocess, concurrent.futures, statistics
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
COMMON=ROOT/'.local/jaxatari/sources/f00d4e95869338cc282c772eca804678339b4096/research/jaxatari/scaffolds/common'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name,obj):
 p=BASE/name;t=p.with_suffix('.tmp');t.write_text(json.dumps(obj,indent=2));t.replace(p)
sys.path.insert(0,str(COMMON))
if len(sys.argv)>1:
 import runtime
 original=runtime.make_advance
 def no_sticky(native_step,project,frameskip=4,sticky_probability=.25):
  assert frameskip==4 and sticky_probability==.25
  return original(native_step,project,frameskip=4,sticky_probability=0.0)
 runtime.make_advance=no_sticky
 from broker import final_episode
 final_episode((BASE/'policy.py').read_text(),int(sys.argv[1]),BASE/f'seed-{sys.argv[1]}.json',200000,game='donkeykong')
else:
 from supervisor import runtime_identity
 reservation=json.loads((BASE/'reservation.json').read_text())
 before=runtime_identity();write('runtime-before.json',before)
 old=json.loads((ROOT/'.local/jaxatari/runs/jaxatari-donkeykong-v4-sol-xhigh-20260928-01/private/runtime-before.json').read_text())
 if before!=old:raise RuntimeError('Runtime differs from original frozen run')
 assert sha(BASE/'policy.py')==reservation['policy_sha256']
 write('status.json',{'state':'evaluating','pid':os.getpid(),'completed':0,'started_at':time.time()})
 def episode(seed):
  with (BASE/f'seed-{seed}.log').open('w') as log:
   p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),str(seed)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   try:p.wait(timeout=7200)
   except subprocess.TimeoutExpired:
    import signal
    os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=15)
    write(f'seed-{seed}.json',{'seed':seed,'status':'censored','outcome':'operational_timeout'})
  f=BASE/f'seed-{seed}.json'
  return json.loads(f.read_text()) if f.exists() else {'seed':seed,'status':'failed','exit_code':p.returncode}
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  for f in concurrent.futures.as_completed([pool.submit(episode,s) for s in reservation['evaluation_seeds']]):
   results.append(f.result());write('status.json',{'state':'evaluating','pid':os.getpid(),'completed':len(results),'updated_at':time.time()})
 unchanged=runtime_identity()==before and sha(BASE/'policy.py')==reservation['policy_sha256']
 vals=[r['return'] for r in results if r.get('status')=='completed' and r.get('outcome')=='game_over']
 result={'state':'completed' if len(vals)==20 and unchanged else 'completed_with_limitations','episodes':sorted(results,key=lambda r:r['seed']),'natural_episodes':len(vals),'mean':statistics.mean(vals) if vals else None,'median':statistics.median(vals) if vals else None,'runtime_and_policy_unchanged':unchanged,'sticky_probability':0.0,'finished_at':time.time()}
 write('result.json',result);write('status.json',{k:v for k,v in result.items() if k!='episodes'})
