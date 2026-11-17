"""Retained local qualification, always on a committed named source revision."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import test_adoption


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source',required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--test',action='append')
    args=parser.parse_args();root=HERE.parents[3]
    head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    if args.source!=head:raise ValueError('Source pin differs from HEAD')
    if subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip():raise ValueError('Qualification requires clean committed source')
    if args.output.exists():raise ValueError('Retain every attempt; output must be absent')
    args.output.mkdir(parents=True)
    source={str(p.relative_to(root)):sha(p.read_bytes()) for p in [test_adoption.BASE/'prepare.py',*[test_adoption.BASE/'common'/name for name in ('telemetry.py','telemetry_contract.py','telemetry_capture.py','transport_observer.py','broker.py','evaluations.py','supervisor.py','learner_context.py','experiments.py')],HERE/'test_adoption.py',HERE/'qualify.py',HERE/'CONTRACT.md']}
    unchanged={}
    for name in ('storage_contract.py','scoring_contract.py','result_contract.py','durable_broker.py'):
        relative='research/jaxatari/scaffolds/common/'+name
        before=subprocess.check_output(['git','-C',str(root),'show','1d7cc0a:'+relative]);after=(root/relative).read_bytes()
        if before!=after:raise ValueError('Unchanged Foundation semantic component drift: '+name)
        unchanged[name]=sha(after)
    relative='research/jaxatari/scaffolds/common/experiments.py'
    before=ast.parse(subprocess.check_output(['git','-C',str(root),'show','1d7cc0a:'+relative]))
    after=ast.parse((root/relative).read_bytes())
    cls=next(n for n in after.body if isinstance(n,ast.ClassDef) and n.name=='Experiments')
    deadline=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_deadline')
    guard=deadline.body.pop(0)
    if not isinstance(guard,ast.If) or 'require_telemetry' not in ast.unparse(guard) or ast.dump(before,include_attributes=False)!=ast.dump(after,include_attributes=False):
        raise ValueError('Experiment semantics changed beyond the selected telemetry stop guard')
    unchanged['experiments.py_scope']='AST identical to Foundation after removal of one opt-in telemetry stop guard'
    names=unittest.defaultTestLoader.getTestCaseNames(test_adoption.AdoptionTests)
    if args.test:
        if not set(args.test).issubset(names):raise ValueError('Unknown targeted test')
        suite=unittest.TestSuite(test_adoption.AdoptionTests(name) for name in args.test)
    else:suite=unittest.defaultTestLoader.loadTestsFromTestCase(test_adoption.AdoptionTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    record={'schema':'a32-foundation-telemetry-qualification-v1','source_commit':head,'source_hashes':source,
        'base_foundation':'1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc','o18_component':'bb9074e7244f0494706529cbd56c95258eba8e1d',
        'unchanged_semantic_source_hashes':unchanged,'status':'passed' if result.wasSuccessful() else 'failed',
        'tests_run':result.testsRun,'selected_tests':args.test or names,'failures':[test.id() for test,_ in result.failures],'errors':[test.id() for test,_ in result.errors],
        'facts':test_adoption.FACTS,'actual_game_frames':0,'real_model_requests':0,'external_provider_requests':0,'auth_imports':0,'actual_reservations':0,
        'scope':'Actual local Python/SQLite/FakeRuntime, bounded native byte subprocesses, disabled exports, synthetic reservation documents and read-only source gates. No production CLI/model/Pi/runtime/game evaluation or resource-capacity promise.',
        'limitations':['Conservative event slots can bind before learning-frame ceiling.','Disk admission is a current-space check, not an exclusive multi-run reservation.','Native byte prefix completeness does not establish complete provider traffic or usage.','Telemetry is not atomic with effects; known budget/folds/history remain authoritative.','No O17 production resume/natural completion or Pi live-v2 integration.']}
    (args.output/'qualification.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':record['status'],'tests':result.testsRun,'actual_game_frames':0,'qualification_sha256':sha((args.output/'qualification.json').read_bytes())}))
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
