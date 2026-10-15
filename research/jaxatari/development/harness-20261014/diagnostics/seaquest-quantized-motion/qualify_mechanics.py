"""Pinned zero-gameframe geometry and actual Seatbelt teacher-forcing checks."""
import argparse
import ast
import hashlib
import importlib.util
import gzip
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OLD=HERE.parent/'seaquest-vertical-shark-repair-20261014'
BASE='40786dfbf43ae2ceb391d3915a3658a60e769469'
EXPECTED={'original':'e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3','current':'4ae376c95e6131e2b7c93ca1d9bb17fdabcfb9dd7ae1dee8e83ef241aaf0f153','process':'8d0151172287bb15bce5a1480ec42ccb6b7b151704a424551f1470dd04d5f03f','worker':'a596cd03d94ad3926d2cf3861a928d05cb8ef884326b19b53e342c20a62bd7c8','python':'30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e'}
DY={1:0,10:-4,11:0,12:0,13:4,14:-4,15:-4,16:4,17:4}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def helpers(path,names):
    policy=next(node for node in ast.parse(path.read_text()).body if isinstance(node,ast.ClassDef) and node.name=='Policy')
    methods=[node for node in policy.body if isinstance(node,ast.FunctionDef) and node.name in names]
    assert {node.name for node in methods}==set(names)
    tree=ast.Module(body=[ast.ClassDef(name='AuthoredPureHelpers',bases=[],keywords=[],body=methods,decorator_list=[])],type_ignores=[])
    namespace={};exec(compile(ast.fix_missing_locations(tree),'<authored-pure-mechanics>','exec'),namespace)
    return namespace['AuthoredPureHelpers']()

def obj(category,x=0,y=0,width=0,height=0,value=None):
    return dict(category=category,x=x,y=y,width=width,height=height,hud=value is not None,orientation=None,value=value)

def obs(step,y,*,lives=3,sharks=None):
    return {'episode_step':step,'objects':[obj('Player',80,80,16,11),*(sharks if sharks is not None else [obj('Shark',104+2*step,y,8,7)]),obj('OxygenBar',value=63),obj('CollectedDivers',value=0),obj('Lives',value=lives),obj('PlayerScore',value=0)]}

def motion_sequence(helper,ys):
    helper.previous_bodies=[];records=[]
    for step,y in enumerate(ys):
        enemy=obj('Shark',104+2*step,y,8,7)
        motion=helper.shark_vertical_motion(enemy,step>0,[enemy])
        helper.previous_bodies=[dict(enemy,vy=motion[0],vy_low=motion[1],vy_high=motion[2],quantized_hold=motion[3])]
        records.append(motion)
    return records

def run(output,python):
    output.mkdir(parents=True,exist_ok=False)
    source=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    result={'revision':'seaquest-quantized-motion-mechanics.1','status':'failed','source_commit':source,'base_commit':BASE,'native_gameframes':0,'models':0,'provider_requests':0,'auth_inspections_or_imports':0,'reservations':0,'final_evaluations':0,'workers_created':0,'checks':{},'teacher_forcing':{},'controller_regressions':{}}
    workers={};primary=None
    try:
        if subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain','--untracked-files=no'],text=True).strip():raise ValueError('Commit clean source before workers')
        paths={'original':OLD/'original_policy.py','current':OLD/'policy.py','new':HERE/'policy.py','process':ROOT/'research/jaxatari/policy_process.py','worker':ROOT/'research/jaxatari/policy_worker.py','python':python.resolve(strict=True),'contract':HERE/'CONTRACT.md','driver':Path(__file__)}
        result['identities']={name:sha(path) for name,path in paths.items()}
        assert all(result['identities'][key]==value for key,value in EXPECTED.items())
        for name in ('original','current','process','worker'):
            file=str(paths[name].relative_to(ROOT));assert paths[name].read_bytes()==subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+file])
        provenance=json.loads((HERE/'inputs/PROVENANCE.json').read_bytes());public={}
        for name,record in provenance.items():
            path=HERE/'inputs'/record['prefix_file'];assert not path.is_symlink() and sha(path)==record['prefix_sha256']
            with gzip.open(path,'rb') as stream:data=stream.read(1024**2+1)
            assert len(data)<=1024**2 and hashlib.sha256(data).hexdigest()==record['uncompressed_sha256']
            public[name]=[json.loads(line) for line in data.splitlines()]
            assert len(public[name])==88 and [row['observation_before']['episode_step'] for row in public[name]]==list(range(88))
        assert all(public['original'][i]['observation_before']==public['current'][i]['observation_before'] for i in range(86))
        result['input_provenance']=provenance;result['checks']['unchanged_original_worker_and_public_prefix_identity']=True
        new=helpers(paths['new'],{'shark_vertical_motion','vertical_bounds','firing_factor'});current=helpers(paths['current'],{'firing_factor'});new.body_speed=current.body_speed=1.33
        sequences={label:motion_sequence(new,ys) for label,ys in {'up_quantized':[97,96,96,95],'down_quantized':[95,96,96,97],'stationary':[96,96,96,96],'reversal':[97,96,96,97],'hold_expires':[97,96,96,96]}.items()}
        assert sequences['up_quantized'][2]==(0,-1,0,True) and sequences['up_quantized'][3]==(-1,-1,-1,False)
        assert sequences['down_quantized'][2]==(0,0,1,True) and sequences['down_quantized'][3]==(1,1,1,False)
        assert all(row==(0,0,0,False) for row in sequences['stationary'])
        assert sequences['reversal'][3]==(1,1,1,False) and sequences['hold_expires'][3]==(0,0,0,False)
        result['motion_sequences']=sequences;result['checks']['one_zero_uncertainty_stationary_sign_and_expiry']=True
        previous=dict(obj('Shark',104,97,8,7),vy=-1,vy_low=-1,vy_high=-1,quantized_hold=False);enemy=obj('Shark',106,97,8,7)
        new.previous_bodies=[previous];assert new.shark_vertical_motion(enemy,False,[enemy])==(0,0,0,False)
        new.previous_bodies=[];assert new.shark_vertical_motion(enemy,True,[enemy])==(0,0,0,False)
        new.previous_bodies=[previous,dict(previous,x=105)];assert new.shark_vertical_motion(enemy,True,[enemy])==(0,0,0,False)
        new.previous_bodies=[previous];assert new.shark_vertical_motion(enemy,True,[enemy,dict(enemy,x=107)])==(0,0,0,False)
        assert new.shark_vertical_motion(dict(enemy,y=102),True,[dict(enemy,y=102)])==(0,0,0,False)
        result['checks']['gap_reset_ambiguity_and_large_jump_clear_extension']=True
        held=dict(obj('Shark',110,80,8,7),speed=1.33,vy=0,vy_low=-1,vy_high=0)
        stationary=dict(held,vy_low=0,vy_high=0)
        args=lambda e:(e,80,80,80,80,0,1,None,[e])
        firing={'held':{'current':current.firing_factor(*args(held)),'new':new.firing_factor(*args(held))},'stationary':{'current':current.firing_factor(*args(stationary)),'new':new.firing_factor(*args(stationary))}}
        assert firing['held']=={'current':.45,'new':1} and firing['stationary']=={'current':.45,'new':.45}
        result['firing_geometry']=firing;result['checks']['fireline_uncertainty_never_promises_shot_discount']=True
        spec=importlib.util.spec_from_file_location('o14_actual_seatbelt_process',paths['process']);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for name in ('original','current','new'):
            workers[name]=module.PolicyProcess(paths[name].read_text(),python=python);result['workers_created']+=1
        for label,rows in public.items():
            actions={}
            for name,worker in workers.items():
                worker.reset();actions[name]=[worker.act(row['observation_before']) for row in rows]
            assert actions[label]==[row['action'] for row in rows],label+' does not reproduce its own retained88 actions'
            result['teacher_forcing'][label]={'actions':actions,'own_recorded_actions_reproduced':88,'new_current_different_inputs':[i for i,(a,b) in enumerate(zip(actions['new'],actions['current'])) if a!=b],'new_original_different_inputs':[i for i,(a,b) in enumerate(zip(actions['new'],actions['original'])) if a!=b],'scope':'Chronological retained public inputs, including own recorded player successors after a counterfactual action; not new trajectories.'}
        row=public['current'][86];player=next(o for o in row['observation_before']['objects'] if o['category']=='Player');shark=next(o for o in row['observation_before']['objects'] if o['category']=='Shark' and (o['x'],o['y'])==(46,96))
        low,high=new.vertical_bounds(dict(shark,vy=0,vy_low=-1,vy_high=0));target={}
        for name in workers:
            action=result['teacher_forcing']['current']['actions'][name][86];dy=DY[action];ny=min(141,max(46,player['y']+dy));gap=max(0,low-(ny+11),ny-high)
            target[name]={'action':action,'modeled_dy':dy,'modeled_next_player_y':ny,'declared_uncertainty_vertical_gap':gap}
        assert target['new']['modeled_dy']<=0 and target['new']['declared_uncertainty_vertical_gap']>=10
        assert target['current']['modeled_dy']==4 and target['current']['declared_uncertainty_vertical_gap']==9
        result['primary_geometry']={'input_step':86,'public_player_y':player['y'],'public_shark_y':shark['y'],'swept_y_interval':[low,high],'outcomes':target,'scope':'Predeclared authored one-step geometry, not a new native state/collision/missile outcome.'};result['checks']['actual_new_controller_avoids_declared_immediate_risk_band_return']=True
        cases={**{'stationary_'+str(y):[obs(i,y) for i in range(4)] for y in (70,82,95)},'reversal':[obs(i,y) for i,y in enumerate((97,96,96,97))],'motion_then_stop':[obs(i,y) for i,y in enumerate((97,96,96,96,96))],'gap':[obs(0,97),obs(1,96),obs(10,96)],'ambiguity':[obs(0,97,sharks=[obj('Shark',104,97,8,7),obj('Shark',106,97,8,7)]),obs(1,96),obs(2,96,sharks=[obj('Shark',108,96,8,7),obj('Shark',110,96,8,7)])],'life_change':[obs(0,97),obs(1,96),obs(2,96,lives=2),obs(3,95,lives=2)]}
        for label,inputs in cases.items():
            actions={}
            for name,worker in workers.items():worker.reset();actions[name]=[worker.act(value) for value in inputs]
            result['controller_regressions'][label]={'public_inputs':inputs,'actions':actions}
            if label.startswith('stationary'):assert actions['original']==actions['current']==actions['new']
            else:assert actions['new'][-1]==actions['current'][-1],label+' does not clear/replace uncertainty on its final input'
            if label=='motion_then_stop':assert actions['new'][3:]==actions['current'][3:],'A real stop must expire after one zero, not cause continuing flight'
        worker=workers['new'];worker.reset();baseline=[worker.act(v) for v in cases['stationary_82']];worker.reset()
        for v in cases['reversal'][:3]:worker.act(v)
        worker.reset();after=[worker.act(v) for v in cases['stationary_82']]
        assert baseline==after;result['reset_regression']={'fresh':baseline,'after_motion_and_reset':after}
        result['checks']['actual_stationary_reversal_gap_ambiguity_life_and_reset_regressions']=True
        result['status']='passed'
        result['limits']=['Finite authored geometry and actual policy-worker interface only; no native collision, survival, fire hit, full trajectory or score advantage.','Both retained paths are teacher forcing after any changed action; earlier new-policy action changes are retained, not hidden.','One conservative zero interval can overreact to a real stop; repeated-zero expiry bounds this side effect, not a proof of native motion.','No automatic model/game/native follow-up, independent discovery or final evaluation.']
    except BaseException as error:
        primary=error;result['error']={'type':type(error).__name__,'message':str(error)}
    finally:
        errors=[]
        for worker in workers.values():
            try:worker.close()
            except BaseException as error:errors.append(type(error).__name__)
        result['worker_cleanup_errors']=errors
        if errors:result['status']='failed'
        try:(output/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
        except BaseException as error:
            if primary is not None:primary.add_note('Result reporting failed: '+type(error).__name__)
            else:raise
        if primary is not None:raise primary
        if errors:raise RuntimeError('Worker cleanup failed: '+','.join(errors))
    print(json.dumps({'status':result['status'],'source_commit':source,'workers':result['workers_created'],'checks':result['checks'],'primary_geometry':result['primary_geometry'],'native_gameframes':0}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--python',type=Path,required=True);args=parser.parse_args();run(args.output.resolve(),args.python)
