"""Own freshly authored Toy controllers through real policy workers, no game.

Exports an empty actual capsule; no historical controller, model/auth/provider,
private seed/registry reservation, JAX or native game execution is used.
"""
import argparse
import copy
import functools
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'common'),str(BASE/'context_maintenance_checks')]
from recovery_fixture_worker import FakeRuntime,broker_module
from test_integrated_recovery import supervisor_module
import capability_contract as contract
import storage_contract


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def observation(n):
    return {'objects':[{'category':'Synthetic','x':n,'y':0,'width':1,'height':1,'hud':False,'orientation':0,'value':0}], 'episode_step':n}


class ToyRuntime(FakeRuntime):
    def observation(self):return observation(self.index)


CONTROLLER='''class Capability:
    def __init__(self,data):self.data=data
    def reset(self):self.calls=0
    def can_start(self,observation):return observation['episode_step']>=self.data['minimum']
    def finished(self,observation):return observation['episode_step']>=self.data['finish']
    def act(self,observation):
        result=self.data['action']+self.calls
        self.calls+=1
        return result
'''


def entry(version):
    return '''class Policy:
    def __init__(self):self.reset()
    def reset(self):self.skills=own_capabilities()
    def act(self,observation):
        if self.skills.state in ('idle','rejected'):self.skills.activate(VERSION,observation)
        action=self.skills.act(observation)
        return 0 if action is None else action
'''.replace('VERSION',repr(version))


def run(output):
    if subprocess.check_output(['git','-C',str(BASE),'status','--porcelain','--untracked-files=no'],text=True).strip():raise ValueError('Pin source before qualification')
    source=subprocess.check_output(['git','-C',str(BASE),'rev-parse','HEAD'],text=True).strip()
    result={'status':'failed','source_commit':source,'actual_native_game_frames':0,'model_inferences':0,'external_provider_requests':0,
            'auth_inspections':0,'authoritative_reservations':0,'scope':'Empty actual capsule plus own synthetic capability packing/real Seatbelt workers/Toy Broker only; no learner benefit or empirical planning proof'}
    try:
        prepare=load('capability_prepare',BASE/'prepare.py')
        config=prepare.export('seaquest',output/'export','own-capability-local-proof',own_capabilities=True)
        baseline=prepare.export('seaquest',output/'baseline','capability-baseline-proof')
        capsule=Path(config['capsule_dir']);plain=Path(baseline['capsule_dir'])
        expected=set(prepare.PUBLIC_FILES)|{'capabilities.py','capabilities.json'}
        assert {p.name for p in capsule.iterdir()}==expected
        initial=json.loads((capsule/'capabilities.json').read_text())
        assert initial=={'revision':contract.REVISION,'owner_run_id':config['run_id'],'capabilities':[]}
        assert config['storage_contract']==baseline['storage_contract'] and config['scoring_contract']==baseline['scoring_contract']
        for name in ('AGENTS.md','RUN.md','GAME.md','lab.py','environment.py'):
            assert (capsule/name).read_bytes()==(plain/name).read_bytes()
        assert not Path(config['private_dir']).exists() and config['reservation_path'] is None
        exported={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in capsule.iterdir()}
        helper=load('exported_own_capabilities',capsule/'capabilities.py')
        registry=helper.Registry(capsule)
        v1=registry.register('pulse',CONTROLLER,data={'action':3,'minimum':0,'finish':100},max_decisions=2)
        v2=registry.register('later',CONTROLLER,data={'action':6,'minimum':2,'finish':3},max_decisions=4)
        v3=registry.register('pulse',CONTROLLER,data={'action':9,'minimum':0,'finish':100},max_decisions=2)
        assert v1!=v3
        all_records={r['version']:r for r in registry.manifest['capabilities']}
        assert all_records[v1]['source_sha256']==all_records[v3]['source_sha256']
        assert all_records[v1]['data_sha256']!=all_records[v3]['data_sha256']
        before=sorted(p.name for p in capsule.iterdir())
        try:registry.register('nan',CONTROLLER,data={'bad':float('nan')},max_decisions=2)
        except ValueError:pass
        else:raise AssertionError('Nonfinite data accepted')
        assert sorted(p.name for p in capsule.iterdir())==before
        try:registry.pack('x'*200000)
        except ValueError:pass
        else:raise AssertionError('Packed200KB ceiling bypassed')
        packed,metadata=registry.pack(entry(v1),versions=[v1])
        frozen=output/'frozen-policy.py';frozen.write_text(packed)
        freeze=contract.freeze_metadata(packed,config)
        assert freeze['capability_bundle']==metadata
        foreign=copy.deepcopy(config);foreign['run_id']='foreign-own-run'
        try:contract.freeze_metadata(packed,foreign)
        except ValueError:pass
        else:raise AssertionError('Foreign owner accepted')
        try:contract.freeze_metadata(packed+'\n# changed after packaging\n',config)
        except ValueError:pass
        else:raise AssertionError('Noncanonical bundle accepted')
        assert contract.freeze_metadata('class Policy: pass',config)['capability_bundle'] is None
        runtime=supervisor_module()
        changed=copy.deepcopy(config);changed['capability_source_closure']['research/jaxatari/scaffolds/template/capabilities.py']='changed'
        try:runtime.validate_resources(changed)
        except ValueError:pass
        else:raise AssertionError('Public capability source drift accepted')
        assert runtime.validate_resources(config)['capability_contract']==contract.contract()
        # Packing is static: a source that would write or raise is not run here.
        poison=registry.register('poison','raise RuntimeError("must not execute while packing")',data={},max_decisions=1)
        registry.pack('class Policy: pass',versions=[poison])
        policy_module=load('actual_isolated_policy',contract.ROOT/'research/jaxatari/policy_process.py')
        common=Path(subprocess.check_output(['git','-C',str(BASE),'rev-parse','--git-common-dir'],text=True).strip())
        if not common.is_absolute():common=BASE/common
        python=common.resolve().parent/'.local/jaxatari/venv/bin/python'
        worker=lambda src:policy_module.PolicyProcess(src,python=python)
        with worker(packed) as process:
            process.reset();trace=[process.act(observation(n)) for n in range(3)]
            assert trace==[3,4,0]
            process.reset();assert process.act(observation(0))==3
        packed_later,_=registry.pack(entry(v2),versions=[v2])
        with worker(packed_later) as process:
            process.reset();later=[process.act(observation(n)) for n in range(4)]
            assert later==[0,0,6,0]
        # Learner-authored composition example exists only in this diagnostic.
        composed_entry='''class Policy:
    def __init__(self):self.reset()
    def reset(self):self.skills=own_capabilities();self.second=False
    def act(self,observation):
        if self.skills.activation==0:self.skills.activate(FIRST,observation)
        action=self.skills.act(observation)
        if action is None and not self.second:
            self.second=True;self.skills.activate(SECOND,observation);action=self.skills.act(observation)
        return 0 if action is None else action
'''.replace('FIRST',repr(v1)).replace('SECOND',repr(v2))
        composed,_=registry.pack(composed_entry,versions=[v1,v2])
        with worker(composed) as process:
            process.reset();composition=[process.act(observation(n)) for n in range(4)]
            assert composition==[3,4,6,0]
        bad=registry.register('bad_condition',CONTROLLER.replace("return observation['episode_step']>=self.data['minimum']",'return 1'),data={'action':3,'minimum':0,'finish':100},max_decisions=2)
        packed_bad,_=registry.pack(entry(bad),versions=[bad])
        with worker(packed_bad) as process:
            process.reset()
            try:process.act(observation(0))
            except policy_module.PolicyError:pass
            else:raise AssertionError('Non-bool precondition accepted')
        private=output/'private-sentinel.txt';private.write_text('private diagnostic marker')
        malicious=CONTROLLER.replace("result=self.data['action']+self.calls",'result=len(open('+repr(str(private))+').read())')
        denied=registry.register('private_read',malicious,data={'action':3,'minimum':0,'finish':100},max_decisions=2)
        packed_denied,_=registry.pack(entry(denied),versions=[denied])
        with worker(packed_denied) as process:
            process.reset()
            try:process.act(observation(0))
            except policy_module.PolicyError:pass
            else:raise AssertionError('Packed capability escaped policy filesystem boundary')
        # Edit an own registry file after freeze; an existing packed copy is exact.
        version_file=capsule/all_records[v1]['source_file'];version_file.write_text(CONTROLLER+'\n# changed\n')
        try:registry.pack(entry(v1),versions=[v1])
        except ValueError:pass
        else:raise AssertionError('Changed source version silently repacked')
        with worker(frozen.read_text()) as process:
            process.reset();assert [process.act(observation(n)) for n in range(3)]==trace
        # Actual public broker dispatch, ordinary ledger/frame/fold/storage path.
        broker_module_=broker_module();broker_module_.Runtime=ToyRuntime;broker_module_.PolicyProcess=worker
        def evaluated(label,src):
            case=output/label;case.mkdir();(case/'private').mkdir()
            broker=broker_module_.Broker(case/'capsule',case/'private',time.time()+30,12,game='Toy-only',
                development_folds={'exploration':[0],'validation-a':[[1]],'validation-b':[[2]]},
                durable=True,storage_contract=storage_contract.profile(12),runtime_identity={'source':source,'scope':'Toy-only'})
            try:
                def exchange(payload,tag):
                    rid=hashlib.sha256(tag.encode()).hexdigest()[:32]
                    (broker.mailbox/'requests'/(rid+'.json')).write_text(json.dumps(payload))
                    assert broker.poll_once()
                    return json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text())
                response=exchange({'op':'evaluate','source':src,'seeds':[0],'fold':'exploration','max_decisions':3},label)
                assert response['ok'],response
                budget=broker.status();assert budget['charged_native_frames']==budget['completed_native_frames']==12
                assert budget['uncertain_charged_native_frames']==0
                over=exchange({'op':'evaluate','source':src,'seeds':[0],'fold':'exploration','max_decisions':1},label+'-over')
                assert not over['ok'] or over['result']['scoring']['primary_mean'] is None
                assert broker.status()['charged_native_frames']==12
                hidden=exchange({'op':'experiment','method':'restore','checkpoint':'unavailable'},label+'-hidden')
                assert hidden['ok'] is False
                return {'budget':budget,'result':response}
            finally:broker.close()
        packed_budget=evaluated('packed-budget',packed)
        plain_budget=evaluated('plain-budget','class Policy:\n def act(self,observation):return 0\n')
        assert packed_budget['budget']['charged_native_frames']==plain_budget['budget']['charged_native_frames']
        result.update(status='passed',exported_empty_capsule_sha256=exported,initial_registry=initial,
            public_files=sorted(expected),export_contract=prepare.contract_metadata(config),freeze=freeze,
            controller_versions=[v1,v2,v3],stateful_trace=trace,pre_post_trace=later,engineered_composition_trace=composition,
            reset_repeats_first_action=True,invalid_data_rejected_before_registration=True,invalid_condition_rejected=True,
            source_and_freeze_drift_rejected=True,policy_filesystem_denial=True,packing_does_not_execute_controller=True,
            selected_definition_and_packed_size_limits=True,packed_budget=packed_budget,plain_budget=plain_budget,
            policy_worker_identity={name:hashlib.sha256((contract.ROOT/'research/jaxatari'/name).read_bytes()).hexdigest() for name in ('policy_process.py','policy_worker.py')},
            python={'invocation':str(python),'resolved':str(python.resolve()),'sha256':hashlib.sha256(python.resolve().read_bytes()).hexdigest()},
            limits=['Engineered Toy composition, not learner discovery, within-run learned reuse or longer planning benefit',
                    'Activation bounds are local mechanism bounds, not extra frame/time allowances','No change to PolicyProcess/worker/Broker/Folds/Runtime/Scoring/Storage contracts'])
    except BaseException as exc:
        result['error']=type(exc).__name__+': '+str(exc);raise
    finally:(output/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=False)
    result=run(args.output);print(json.dumps({'status':result['status'],'actual_native_game_frames':0,'source':result['source_commit']}))
