"""Reserved short CPU throughput/parity check. No learner or held-out panel."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from broker import Broker
from supervisor import runtime_identity, compress_artifact

SOURCE = 'class Policy:\n def __init__(self): self.n = 0\n def act(self, obs):\n  self.n += 1\n  return 3 if (self.n // 40) % 2 else 4\n'


def run(broker, mode, seeds, limit):
    request=dict(source=SOURCE,seeds=seeds,max_decisions=limit)
    started=time.monotonic()
    before=broker.completed_frames
    if mode=='legacy':
        result=broker.evaluate(request,'benchmark')
    else:
        submitted=broker.evaluations.submit(dict(request,workers=int(mode)),'benchmark')
        token=submitted['job']
        while True:
            broker.poll_once()
            result=broker.evaluations.result(token)
            if result['status'] in ('completed','failed','cancelled'):break
            time.sleep(.001)
        assert result['status']=='completed',result
        broker.evaluations.dispatch(dict(method='release',job=token),'benchmark')
    seconds=time.monotonic()-started
    signatures=[]
    for episode in result['episodes']:
        records=[];start=0
        while True:
            page=broker.experiments.history(episode['history'],start,128)
            records.extend(page['rows'])
            if page['next_start'] is None:break
            start=page['next_start']
        signatures.append(hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest())
    frames=broker.completed_frames-before
    return dict(mode=mode,seconds=seconds,native_frames=frames,fps=frames/seconds,
                traces=signatures,episodes=[{k:e[k] for k in ('seed','return','decisions','outcome')} for e in result['episodes']])


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    identity=runtime_identity();record=dict(status='running',games={},native_frames=0)
    (a.output/'identity.json').write_text(json.dumps(identity));compress_artifact(a.output/'identity.json')
    b=None
    try:
        for game in ('pong','frostbite'):
            b=Broker(a.output/game/'capsule',a.output/game/'private',time.time()+240,60000,game=game)
            warm=run(b,'1',[0],16)
            trials=[run(b,mode,[0,1,2,3],512) for mode in ('legacy','1','2','2','1','legacy')]
            assert all(t['traces']==trials[0]['traces'] for t in trials),'serial/parallel public trajectory mismatch'
            assert b.completed_frames==b.charged_frames
            means={mode:sum(t['seconds'] for t in trials if t['mode']==mode)/2 for mode in ('legacy','1','2')}
            record['games'][game]=dict(warmup=warm,trials=trials,mean_seconds=means,
                speedup_over_legacy=means['legacy']/means['2'],speedup_over_async_serial=means['1']/means['2'],
                trajectory_parity=True,native_frames=b.completed_frames)
            record['native_frames']+=b.completed_frames
            b.close();compress_artifact(b.private/'public-history.sqlite');b=None
            print(json.dumps({game:record['games'][game]['mean_seconds']}),flush=True)
        assert runtime_identity()==identity,'runtime identity changed'
        record.update(status='passed',pinned_files_unchanged=len(identity['files']))
    except BaseException as exc:
        record.update(status='failed',error=type(exc).__name__+': '+str(exc))
        if b is not None:record['native_frames']+=b.completed_frames
        raise
    finally:
        if b is not None:b.close()
        (a.output/'result.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps(record),flush=True)


if __name__=='__main__':main()
