"""Exactly two approved diagnostic calls to existing Broker.evaluate/history."""
import datetime,gzip,hashlib,json,os,subprocess,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent
C=json.loads((D/'CONTRACT.json').read_text())
S=Path(C['source_dir'])
sys.path.insert(0,str(S/'research/jaxatari/scaffolds/common'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,x):
    p=Path(p)
    with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def verify():
    assert sha(D/'CONTRACT.json')=='20cba1ef5034c40ec63024e988498940f780ddb61b6d28369d6535fa3281824e'
    assert sha(C['registry_file'])==C['registry_before_sha256']
    assert sha(C['runtime_identity_file'])==C['runtime_identity_sha256']
    for p,h in C['selected_startup_file_pins'].items():assert sha(p)==h,p
    for p in C['order']:assert sha(p['policy_file'])==p['policy_sha256']
if len(sys.argv)>1:
    label=sys.argv[1];p=next(p for p in C['order'] if p['label']==label);out=D/label
    verify()
    from broker import Broker
    start_wall=time.time();start_mono=time.monotonic();b=None;error=None;result=None
    try:
        b=Broker(out/'capsule',out/'private',deadline=time.time()+600,frame_budget=200000,game='kingkong',development_folds=C['fold_config'])
        result=b.evaluate(dict(source=Path(p['policy_file']).read_bytes().decode('utf-8'),fold='exploration',seeds=[100001875],max_decisions=50000),label+'-reused-diagnostic')
        save(out/'PANEL.json',result)
        handle=result['episodes'][0].get('history')
        if handle is None:raise RuntimeError('No public history handle; retained raw database instead')
        cursor=0;rows=0;frames=0;reward=0.0
        with gzip.open(out/'history.jsonl.gz','wt',encoding='utf-8') as f:
            while cursor is not None:
                page=b.experiments.history(handle,start=cursor,count=128,fields=None)
                for row in page['rows']:
                    f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n');rows+=1
                    frames+=row.get('native_frames',0);reward+=row.get('reward',0.0)
                cursor=page['next_start']
        save(out/'HISTORY_EXPORT.json',dict(handle=handle,rows=rows,total=page['total'],native_frames=frames,reward_sum=reward,sha256=sha(out/'history.jsonl.gz'),budget=b.status(),export='Existing Experiments.history API, all fields'))
    except BaseException as e:
        error=type(e).__name__+': '+str(e)
        raise
    finally:
        close_error=None
        if b is not None:
            try:b.close()
            except BaseException as e:close_error=type(e).__name__+': '+str(e)
        save(out/'CHILD_END.json',dict(ended_at_utc=now(),pid=os.getpid(),monotonic_seconds=time.monotonic()-start_mono,wall_seconds=time.time()-start_wall,error=error,close_error=close_error,broker_closed=None if b is None else b._closed,broker_close_errors=None if b is None else b._close_errors))
else:
    from process_tree import darwin_identity,stop,require_verified
    save(D/'CONTROLLER_START.json',dict(pid=os.getpid(),started_at_utc=now(),contract_sha256=sha(D/'CONTRACT.json'),caffeinate='-i utility-bound to this controller',registry_before_sha256=sha(C['registry_file'])))
    print(json.dumps(dict(controller_pid=os.getpid(),started_at_utc=now())),flush=True)
    for p in C['order']:
        verify();out=D/p['label'];out.mkdir(mode=0o700)
        save(out/'CONSUMED_CALL.json',dict(policy=p,seed=100001875,scope='reused diagnostic',started_call_opportunity=True,recorded_at_utc=now(),max_native_frames=200000,max_decisions=50000,no_retry=True))
        start_wall=time.time();start_mono=time.monotonic()
        with (out/'stdout.log').open('xb') as stdout,(out/'stderr.log').open('xb') as stderr:
            proc=subprocess.Popen([C['python'],str(Path(__file__).resolve()),p['label']],cwd=S,stdout=stdout,stderr=stderr,start_new_session=True)
            identity=darwin_identity(proc.pid)
            save(out/'START.json',dict(child_pid=proc.pid,identity=identity,controller_pid=os.getpid(),started_at_utc=now(),policy_sha256=p['policy_sha256'],contract_sha256=sha(D/'CONTRACT.json')))
            print(json.dumps(dict(event='episode_started',label=p['label'],child_pid=proc.pid)),flush=True)
            stop_receipt=None
            try:rc=proc.wait(timeout=600)
            except subprocess.TimeoutExpired:
                stop_receipt=stop(proc);save(out/'STOP.json',stop_receipt);require_verified(stop_receipt);rc=proc.returncode
            end_identity=darwin_identity(proc.pid)
            save(out/'EXIT.json',dict(exit_code=rc,ended_at_utc=now(),monotonic_seconds=time.monotonic()-start_mono,wall_seconds=time.time()-start_wall,kernel_identity_after_wait=end_identity,stop_receipt=stop_receipt))
        print(json.dumps(dict(event='episode_terminal',label=p['label'],exit_code=rc)),flush=True)
        if rc!=0 or end_identity is not None:raise RuntimeError('Replay failure; second call suspended, no retry')
        end=json.loads((out/'CHILD_END.json').read_text())
        if end['error'] or end['close_error'] or not end['broker_closed']:raise RuntimeError('Broker closure unqualified; no further call')
    assert sha(C['registry_file'])==C['registry_before_sha256']
    save(D/'CONTROLLER_END.json',dict(status='two_terminal_calls',ended_at_utc=now(),registry_after_sha256=sha(C['registry_file'])))
