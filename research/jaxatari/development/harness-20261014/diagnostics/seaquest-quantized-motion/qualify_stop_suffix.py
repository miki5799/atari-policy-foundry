"""One activated, then expired, actual-controller uncertainty case; zero gameframes."""
import argparse
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

from qualify_mechanics import HERE,ROOT,OLD,BASE,EXPECTED,DY,sha


def run(output,python):
    output.mkdir(parents=True,exist_ok=False)
    source=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    result={'status':'failed','source_commit':source,'policy_source':'5dd6fa81727b027755ea84e9f5db4d912e6165a5','prior_complete_checks_source':'a6d3e916d020f7416dcb68ed9452262d7f847b42','native_gameframes':0,'models':0,'provider_requests':0,'auth_inspections_or_imports':0,'reservations':0,'workers_created':0,'supplement':'STOP_SUPPLEMENT.md'}
    workers={};primary=None
    try:
        if subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain','--untracked-files=no'],text=True).strip():raise ValueError('Pin clean source before worker')
        paths={'current':OLD/'policy.py','new':HERE/'policy.py','process':ROOT/'research/jaxatari/policy_process.py','worker':ROOT/'research/jaxatari/policy_worker.py','python':python.resolve(strict=True),'contract':HERE/'STOP_SUPPLEMENT.md','driver':Path(__file__),'reused_utilities':HERE/'qualify_mechanics.py'}
        result['identities']={key:sha(value) for key,value in paths.items()}
        assert all(result['identities'][key]==EXPECTED[key] for key in ('current','process','worker','python'))
        assert result['identities']['new']=='6317c8bfa03640ab9b625dd91ab9cc77e8654ea8f2667438c00e5f2129fddbd3'
        for name in ('current','process','worker'):
            assert paths[name].read_bytes()==subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+str(paths[name].relative_to(ROOT))])
        provenance=json.loads((HERE/'inputs/PROVENANCE.json').read_bytes())['current'];file=HERE/'inputs'/provenance['prefix_file'];assert sha(file)==provenance['prefix_sha256']
        with gzip.open(file,'rb') as stream:data=stream.read(1024**2+1)
        assert len(data)<=1024**2 and hashlib.sha256(data).hexdigest()==provenance['uncompressed_sha256']
        rows=[json.loads(line) for line in data.splitlines()];inputs=[row['observation_before'] for row in rows[:86]]
        suffix=[]
        for step in (86,87,88):
            value=copy.deepcopy(rows[86]['observation_before']);value['episode_step']=step;suffix.append(value)
        result['synthetic_suffix_inputs']=suffix;result['retained_input_count']=len(inputs);result['suffix_is_teacher_forcing_not_native_successor']=True
        spec=importlib.util.spec_from_file_location('o14_stop_seatbelt_process',paths['process']);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for name in ('current','new'):
            worker=module.PolicyProcess(paths[name].read_text(),python=python);workers[name]=worker;result['workers_created']+=1
            worker.reset();prefix_actions=[worker.act(value) for value in inputs];suffix_actions=[worker.act(value) for value in suffix]
            result[name]={'prefix_actions':prefix_actions,'suffix_actions':suffix_actions}
            if name=='current':assert prefix_actions==[row['action'] for row in rows[:86]]
        geometry=[]
        for index,step in enumerate((86,87,88)):
            one={'input_step':step,'interval':[-1,0] if index==0 else [0,0]}
            for name in ('current','new'):
                action=result[name]['suffix_actions'][index];ny=71+DY[action];lo=95 if index==0 else 96
                one[name]={'action':action,'modeled_y':ny,'gap':max(0,lo-(ny+11),ny-103)}
            geometry.append(one)
        result['geometry']=geometry
        assert geometry[0]['new']['modeled_y']<=71 and geometry[0]['new']['gap']>=10
        assert geometry[0]['current']['modeled_y']==75 and geometry[0]['current']['gap']==9
        assert result['new']['suffix_actions'][0]!=result['current']['suffix_actions'][0]
        assert result['new']['suffix_actions'][1:]==result['current']['suffix_actions'][1:]
        assert all(record['new']['modeled_y']==75 for record in geometry[1:])
        result['status']='passed';result['conclusion']='Actual full-controller extension activates at first zero and expires by second zero on this declared stationary suffix; no continuing extra evasion on this finite case.'
        result['limits']=['Synthetic suffix with fixed public player/objects; not native successors or dynamic rollout.','A true stop receives one conservative reaction before expiry by design; no hidden velocity or performance claim.']
    except BaseException as error:primary=error;result['error']={'type':type(error).__name__,'message':str(error)}
    finally:
        errors=[]
        for worker in workers.values():
            try:worker.close()
            except BaseException as error:errors.append(type(error).__name__)
        result['worker_cleanup_errors']=errors
        if errors:result['status']='failed'
        try:(output/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
        except BaseException as error:
            if primary is None:raise
            primary.add_note('Supplement reporting failed: '+type(error).__name__)
        if primary is not None:raise primary
        if errors:raise RuntimeError('Worker cleanup failed')
    print(json.dumps({'status':result['status'],'source_commit':source,'workers':result['workers_created'],'geometry':result['geometry'],'native_gameframes':0}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--python',type=Path,required=True);args=parser.parse_args();run(args.output.resolve(),args.python)
