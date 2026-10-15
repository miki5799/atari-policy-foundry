"""Read-only independent Git/byte audit and portable metadata curation; no SDK import."""
import ast
import hashlib
import json
from pathlib import Path
from pathlib import PurePosixPath
import re
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
REPO = Path(subprocess.check_output(['git','-C',str(HERE),'rev-parse','--show-toplevel'],text=True).strip())
RAW = Path(sys.argv[1]).resolve()
BASE = '7b4f7a75c9e62e84a32317db5c286508e3c8247f'
SDK = '57331b12c51744c7a7184b547e79fb4f20106857'
META = ('cb0371c6f5a8c7ac34e5589a7fdcef93da5ef18b','e9ab284b5a91736ad9779a97decc3d80fe13726b','c322de3ad93deba4f0dcd2da8e0fe08e562e8c0a')
CURRENT = META[-1]
SHARED = subprocess.check_output(['git','-C',str(REPO),'rev-parse','bb9074e'],text=True).strip()
PREFIX = 'research/jaxatari/'
FILES = ('pi-adapter/adapter.mjs','pi-adapter/runner.mjs','pi-adapter/runtime-pin.json','pi-adapter/os-qualification.json','pi-adapter/source_closure.py','pi-adapter/inspect_model.mjs','scaffolds/prepare.py','scaffolds/common/supervisor.py','scaffolds/common/learner_runtime.py','scaffolds/common/process_tree.py','pi-adapter/events-v2.mjs','pi-adapter/event-bridge.mjs','pi-adapter/event_contract.py')
EVIDENCE = HERE/'evidence'
EVIDENCE.mkdir(exist_ok=True)
(EVIDENCE/'events').mkdir(exist_ok=True)

def sha(data): return hashlib.sha256(data).hexdigest()
def git(ref,name): return subprocess.check_output(['git','-C',str(REPO),'show',ref+':'+name])
def load(path): return json.loads(path.read_bytes())
def write(path,value): path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
def retain(name,path):
    data=path.read_bytes();(EVIDENCE/name).write_bytes(data)
    return {'source_sha256':sha(data),'bytes':len(data),'portable_file':name}

sdkroot=RAW/'pi-event-v2-sdk-20261015-01'
exportroot=RAW/'pi-event-v2-export-20261015-01'
sdk=load(sdkroot/'RESULT.json');export=load(exportroot/'RESULT.json')
assert sdk['status']==export['status']=='passed' and sdk['source_commit']==export['source_commit']==SDK
sources={ref:{name:sha(git(ref,PREFIX+name)) for name in FILES} for ref in (SDK,*META)}
assert export['source_closure']==sources[SDK]
assert all((REPO/PREFIX/name).read_bytes()==git(CURRENT,PREFIX+name) for name in FILES)
for ref in (SDK,CURRENT):
    adapter=git(ref,PREFIX+'pi-adapter/adapter.mjs').decode()
    selected=ast.literal_eval(re.search(r'const sourceFiles=(\[[\s\S]+?\]);',adapter)[1])
    assert set(selected)==set(FILES) and len(selected)==len(FILES)
    closure=git(ref,PREFIX+'pi-adapter/source_closure.py').decode()
    expression=next(node.value for node in ast.parse(closure).body if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='FILES' for target in node.targets))
    def static_path(node):
        if isinstance(node,ast.Name) and node.id in ('BASE','SCAFFOLDS'):return PurePosixPath({'BASE':'pi-adapter','SCAFFOLDS':'scaffolds'}[node.id])
        if isinstance(node,ast.Constant) and isinstance(node.value,str):return node.value
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Div):return static_path(node.left)/static_path(node.right)
        raise AssertionError('Nonliteral source closure expression')
    python_files=[str(static_path(item)) for item in expression.elts]
    assert set(python_files)==set(FILES) and len(python_files)==len(FILES)
changed=[name for name in FILES if sources[SDK][name]!=sources[CURRENT][name]]
assert changed==['pi-adapter/adapter.mjs','pi-adapter/events-v2.mjs']
all_scaffolds=subprocess.check_output(['git','-C',str(REPO),'ls-tree','-r','--name-only',BASE,PREFIX+'scaffolds'],text=True).splitlines()
unchanged={name:{'sha256':sha(git(BASE,name)),'unchanged':git(BASE,name)==git(CURRENT,name)} for name in all_scaffolds if name not in (PREFIX+'scaffolds/prepare.py',PREFIX+'scaffolds/common/supervisor.py')}
assert len(unchanged)==127 and all(item['unchanged'] for item in unchanged.values())
public={p.name:sha(p.read_bytes()) for p in (exportroot/'selected/capsule').iterdir()}
assert len(public)==15 and all((exportroot/'baseline/capsule'/name).read_bytes()==(exportroot/'selected/capsule'/name).read_bytes() for name in public)

# Read the *pinned primary reconstructor*, rather than importing the testdriver
# or a subsequently edited checkout copy. This executes trusted repository code,
# never an SDK, runtime, model, session, provider or learner-owned controller.
reconstructor=git(SHARED,PREFIX+'scaffolds/common/telemetry.py')
module=types.ModuleType('pinned_pi_event_reconstruction');sys.modules[module.__name__]=module
exec(compile(reconstructor,'git:'+SHARED+':telemetry.py','exec'),module.__dict__)
reconstructed={};raw_origins={}
for row in sdk['records']:
    original=Path(row['log']);assert original.is_relative_to(sdkroot)
    data=original.read_bytes();events=[json.loads(line) for line in data.splitlines()]
    assert all(event['schema']=='foundry-event-v2' and event['source_ref'] is None for event in events)
    assert all(event['runtime']['source_commit']==SDK for event in events)
    assert all(event['usage']['metrics']['input_tokens'] is None for event in events)
    assert all(event['usage']['origin'] in ('unobserved','sdk_synthetic') for event in events)
    assert not re.search(rb'PRIVATE_SENTINEL|KNOWN_EFFECT_RESULT|PRIMARY_ORIGINAL_ERROR|/Users/|Bearer |Authorization',data)
    assert all(len(line)+1<=16384 for line in data.splitlines())
    result=module.reconstruct(events)
    assert result['observed_http_attempts']==0 and result['provider_requests_total'] is None and result['complete_provider_usage'] is None
    portable='events/'+row['case']+'.jsonl';(EVIDENCE/portable).write_bytes(data)
    reconstructed[row['case']]={'log_sha256':sha(data),'bytes':len(data),'portable_file':portable,'reconstruction':result}
assert reconstructed['main']['reconstruction']['observed_sdk_calls']==4
assert reconstructed['main']['reconstruction']['starts_without_paired_end']==0
assert reconstructed['main']['reconstruction']['counts']['sdk_call:request_end_unattributed']==3
assert sum(item['reconstruction']['observed_sdk_calls'] for item in reconstructed.values())==sdk['observed_actual_sdk_calls']==9
native_files={}
for case in reconstructed:
    home=sdkroot/case/'private/pi-home/sessions'
    native_files[case]=[{ 'relative_private_file':str(p.relative_to(sdkroot/case)), 'bytes':p.stat().st_size, 'sha256':sha(p.read_bytes()) } for p in sorted(home.rglob('*.jsonl'))]
    assert len(native_files[case])==1
write(HERE/'NATIVE_STATE_HASHES.json',{'scope':'Hashes/sizes of fixture-owned private native SDK JSONL only. Contents remain private outside the metadata quota, never copied into this evidence. No unknown session/parentlineage closure implied.','cases':native_files})
for index,ref in enumerate(META,1):
    path=RAW/f'pi-event-v2-metadata-20261015-0{index}'/'RESULT.json'
    metadata=load(path);assert metadata['source_commit']==ref and metadata['status']=='passed' and metadata['sdk_calls']==0
    raw_origins['metadata_'+str(index)]=retain('METADATA_0'+str(index)+'.json',path)
raw_origins['shared_reconstruction']=retain('ORIGINAL_RECONSTRUCTION.json',sdkroot/'RECONSTRUCTION.json')
raw_origins['export_result']=retain('EXPORT_RESULT.json',exportroot/'RESULT.json')
raw_origins['sdk_result']={'source_sha256':sha((sdkroot/'RESULT.json').read_bytes()),'projection':'Only log paths and Node executable path removed; synthetic identity and outcomes retained.'}
for row in sdk['records']:row['log']='events/'+row['case']+'.jsonl'
sdk['sdk_identity']['node'].pop('executable',None)
write(EVIDENCE/'SDK_RESULT.json',sdk)
write(HERE/'RECONSTRUCTION.json',{'status':'passed','qualification_source_commit':SDK,'reconstructor_source':SHARED,'reconstructor_sha256':sha(reconstructor),'actual_sdk_calls':9,'cases':reconstructed,'limits':'Unknown callbackfixture usage remains raw and is excluded from paired totals; HTTP/provider totals and inclusive input remain unknown.'})
write(HERE/'SOURCE_COMPARISON.json',{'status':'passed','base':BASE,'sdk_export_source':SDK,'final_runtime_source':CURRENT,'metadata_sources':list(META),'source_closures':sources,'runtime_files_changed_after_sdk':changed,'unchanged_base_scaffold_files':unchanged,'actual_public_capsule_hashes':public,'source_lists_match':True,'no_foundation_or_O17_port':True,'limits':'Only prepare/supervisor compose event fields; 127 other selected v4.1.2 scaffold bytes unchanged. Actual SDK run uses explicit Faux injection; production source gates are separate disabled-export/static cases.'})
files={str(p.relative_to(HERE)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size} for p in sorted(HERE.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
write(HERE/'MANIFEST.json',{'status':'passed','audit_source_sha256':sha(Path(__file__).read_bytes()),'raw_origins':raw_origins,'files':files,'raw_root':str(RAW),'scope':'Portable whitelisted event metadata and results only; no private SDK session contents, prompts or tooloutputs copied. Process/SDK/frame activity during audit:0.'})
print(json.dumps({'status':'passed','source_files':len(FILES),'unchanged_scaffold_files':len(unchanged),'public_files':len(public),'sdk_calls':9,'reconstructed_logs':len(reconstructed),'runtime_after_sdk_changed':changed}))
