"""Small reserved CPU substrate check; no learner or held-out evaluation.

Uses already-public development seed 0 for four games. Reserve 1024 native
frames before invoking; preserve every output attempt, including failures.
"""
import argparse
import hashlib
import gzip
import json
from pathlib import Path
import subprocess
import time

from broker import Broker, final_episode
from runtime import LOCAL, ROOT
from supervisor import runtime_identity


def hashes():
    files = runtime_identity()["files"]
    files[str(Path(__file__).resolve())] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return files


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    before=hashes()
    with gzip.open(args.output/"identity-before.json.gz", "wt") as output:
        json.dump(before, output, separators=(",", ":"))
    result={'scope':'fixed-action v3 CPU substrate; public development seed 0; no learner/held-out result',
            'status':'running','native_frames':0,'games':{},'native_frame_limit':1024}
    broker=None; accounted=0
    try:
        for game in ('pong','frostbite','kangaroo','montezumarevenge'):
            out=args.output/game;out.mkdir()
            private=out/'private';private.mkdir()
            broker=Broker(out/'capsule',private,time.time()+120,frame_budget=256,game=game)
            api=broker.experiments
            sid=api.open()['session'];api.reset(sid,0)
            api.steps(sid,[0]*4,None,'prefix')
            cp=api.clone(sid,'checkpoint')
            actions=[0,1,2,3,4,5,6,7]
            a=api.steps(sid,actions,None,'branch-a')['rows']
            api.restore(sid,cp['checkpoint'])
            b=api.steps(sid,actions,None,'branch-b')['rows']
            assert a==b,'exact replay mismatch'
            # A second session and a reset do not invalidate saved continuations.
            second=api.open()['session'];api.reset(second,0,max_decisions=2)
            guarded=api.steps(second,[0]*5,None,'guard')
            assert len(guarded['rows'])==2 and guarded['truncated']
            api.restore(second,cp['checkpoint'],sticky_seed=73)
            v1=api.steps(second,[3,4],None,'variant-1')['rows']
            api.restore(second,cp['checkpoint'],sticky_seed=73)
            v2=api.steps(second,[3,4],None,'variant-2')['rows']
            assert v1==v2,'sticky continuation replay mismatch'
            assert api.history(cp['history'])['total']==5
            assert api.describe(sid)['decisions']==12
            # The isolated CLI and fixed-action CLI share this exact engine.
            candidate='class Policy:\n def act(self, observation): return 0\n'
            checked=broker.evaluate(dict(source=candidate,seeds=[0,1],max_decisions=4),'isolated')
            assert len(checked['episodes'])==2
            assert api.history(checked['episodes'][0]['history'])['total']==5
            probed=broker.probe(dict(checkpoint=cp['checkpoint'],actions=[[3,4],[3,4]]),'probe')
            assert probed['branches'][0]==probed['branches'][1]
            assert api.describe(sid)['decisions']==12
            assert cp['checkpoint'] in api.checkpoints
            assert broker.completed_frames==broker.charged_frames==broker.runtime.total_native_frames
            learned=broker.runtime.total_native_frames
            assert learned<=256
            accounted+=learned;result['native_frames']=accounted
            api.close();broker=None
            # Existing final isolated path still receives no clone access.
            final=final_episode('class Policy:\n def act(self, observation): return 0\n',0,out/'final.json',max_decisions=4,game=game)
            accounted+=final.get('native_frames',0);result['native_frames']=accounted
            assert final['status']=='completed' and final['outcome']=='decision_guard', final
            result['games'][game]={'native_frames':learned+final['native_frames'],
                                  'exact_replay':True,'session_isolation':True,'sticky_replay':True,
                                  'history_checkpoint_stable':True,'accounting':True,'final_isolated_guard':True,
                                  'cli_shared_engine':True,'public_checkpoint_survives_cli':True}
            assert accounted<=1024
        after=hashes();result['identity_unchanged']=before==after
        assert before==after,'pinned dependencies changed'
        result['pinned_files']=len(before);result['status']='passed'
    except BaseException as exc:
        if broker is not None:
            result['native_frames']=accounted+broker.runtime.total_native_frames
        result.update(status='failed',error=type(exc).__name__+': '+str(exc))
        raise
    finally:
        if broker is not None:broker.experiments.close()
        (args.output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))


if __name__=='__main__':main()
