"""Independent metadata/Git/public-byte readback; no policy/runtime/worker imports."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE='40786dfbf43ae2ceb391d3915a3658a60e769469'
SOURCE='5dd6fa81727b027755ea84e9f5db4d912e6165a5'
ATTEMPT='a6d3e916d020f7416dcb68ed9452262d7f847b42'
STOP='50cba2a1a74011e29aa1d582820aa36584367d13'
REL=str(HERE.relative_to(ROOT))
RAW=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/diagnostics')

def sha(data):return hashlib.sha256(data).hexdigest()
def git(ref,name):return subprocess.check_output(['git','-C',str(ROOT),'show',ref+':'+name])
def load(path):return json.loads(path.read_bytes())
def write(path,value):path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')

first=load(HERE/'evidence/ATTEMPT_01.json');main=load(HERE/'evidence/ATTEMPT_02.json');stop=load(HERE/'evidence/STOP_SUFFIX_01.json')
assert first['source_commit']==SOURCE and first['status']=='failed' and first['workers_created']==0
assert main['source_commit']==ATTEMPT and main['status']=='passed' and main['workers_created']==3
assert stop['source_commit']==STOP and stop['status']=='passed' and stop['workers_created']==2
assert not first['worker_cleanup_errors'] and not main['worker_cleanup_errors'] and not stop['worker_cleanup_errors']
for name,raw in [('ATTEMPT_01.json','seaquest-quantized-motion-20261015-01'),('ATTEMPT_02.json','seaquest-quantized-motion-20261015-02'),('STOP_SUFFIX_01.json','seaquest-quantized-stop-suffix-20261015-01')]:
    assert (HERE/'evidence'/name).read_bytes()==(RAW/raw/'RESULT.json').read_bytes()
policy_hash=sha((HERE/'policy.py').read_bytes())
assert all(sha(git(ref,REL+'/policy.py'))==policy_hash for ref in (SOURCE,ATTEMPT,STOP))
assert policy_hash==main['identities']['new']==stop['identities']['new']
assert sha(git(ATTEMPT,REL+'/CONTRACT.md'))==main['identities']['contract']
assert sha(git(ATTEMPT,REL+'/qualify_mechanics.py'))==main['identities']['driver']
assert sha(git(STOP,REL+'/STOP_SUPPLEMENT.md'))==stop['identities']['contract']
assert sha(git(STOP,REL+'/qualify_stop_suffix.py'))==stop['identities']['driver']
old='research/jaxatari/analyses/seaquest-vertical-shark-repair-20261014/'
unchanged={}
for name,key in [(old+'original_policy.py','original'),(old+'policy.py','current'),('research/jaxatari/policy_process.py','process'),('research/jaxatari/policy_worker.py','worker')]:
    data=(ROOT/name).read_bytes();assert data==git(BASE,name) and sha(data)==main['identities'][key]
    unchanged[name]=sha(data)
changed=subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only',BASE],text=True).splitlines()
assert all(name=='PROJECT_STATE.md' or name.startswith(REL+'/') for name in changed)
provenance=load(HERE/'inputs/PROVENANCE.json');inputs={}
raw_public=ROOT.parent/'harness-open-points-audit-20261014/research/jaxatari/development/harness-20261014/diagnostics/seaquest-repair/cases'
for label,meta in provenance.items():
    file=HERE/'inputs'/meta['prefix_file'];data=gzip.decompress(file.read_bytes());rows=[json.loads(line) for line in data.splitlines()]
    assert sha(file.read_bytes())==meta['prefix_sha256'] and sha(data)==meta['uncompressed_sha256']
    assert len(rows)==88 and [row['observation_before']['episode_step'] for row in rows]==list(range(88))
    full=raw_public/meta['source_case']/'public_trace.jsonl.gz';assert sha(full.read_bytes())==meta['source_full_trace_sha256']
    with gzip.open(full,'rt') as stream:
        expected=[]
        for line in stream:
            row=json.loads(line)
            if 'observation_before' in row and row['observation_before']['episode_step']<=87:expected.append({key:row[key] for key in ('observation_before','action','observation_after')})
    assert rows==expected
    record=main['teacher_forcing'][label]
    assert record['actions'][label]==[row['action'] for row in rows]
    diffs=[i for i,(a,b) in enumerate(zip(record['actions']['new'],record['actions']['current'])) if a!=b]
    assert diffs==record['new_current_different_inputs']==[86]
    inputs[label]=rows
row=inputs['current'][86];player=next(o for o in row['observation_before']['objects'] if o['category']=='Player');shark=next(o for o in row['observation_before']['objects'] if o['category']=='Shark' and o['x']==46 and o['y']==96)
assert player['y']==71
# Independent authored geometric recomputation from retained public boxes/action
# semantics; no controller method is executed by this audit.
dy={1:0,10:-4,11:0,12:0,13:4,14:-4,15:-4,16:4,17:4};geometry={}
for mode in ('original','current','new'):
    action=main['teacher_forcing']['current']['actions'][mode][86];ny=player['y']+dy[action]
    gap=max(0,shark['y']-1-(ny+player['height']),ny-(shark['y']+shark['height']))
    assert main['primary_geometry']['outcomes'][mode]['declared_uncertainty_vertical_gap']==gap
    geometry[mode]={'action':action,'modeled_y':ny,'gap':gap}
assert geometry['new']['gap']==13 and geometry['current']['gap']==9
assert stop['new']['suffix_actions']==[1,13,13] and stop['current']['suffix_actions']==[13,13,13]
assert all(value['objects']==stop['synthetic_suffix_inputs'][0]['objects'] for value in stop['synthetic_suffix_inputs'])
for file in (HERE/'evidence').iterdir():assert not file.is_symlink()
write(HERE/'AUDIT.json',{'status':'passed','method':'Read-only Git/byte/public-data/geometry audit, no policy/SDK/worker/runtime execution','base':BASE,'policy_source':SOURCE,'main_worker_source':ATTEMPT,'activated_expiry_source':STOP,'new_policy_sha256':policy_hash,'unchanged_selected_sources':unchanged,'all_other_tracked_base_paths_unchanged':True,'input_prefixes_exact_chronological_subsets':True,'original_current_each_reproduced_own_recorded_actions':88,'new_current_difference_inputs_each_path':[86],'independent_primary_geometry':geometry,'activated_stop_actions':{'current':stop['current']['suffix_actions'],'new':stop['new']['suffix_actions']},'successful_workers':5,'retained_preconstructor_failure_attempts':1,'native_gameframes_added':0,'limits':'Action/geometry observations in fixed public teacher forcing. No new native collision, fire-hit, life, score or trajectory outcome.'})
files={str(file.relative_to(HERE)):{'sha256':sha(file.read_bytes()),'bytes':file.stat().st_size} for file in sorted(HERE.rglob('*')) if file.is_file() and file.name!='MANIFEST.json'}
write(HERE/'MANIFEST.json',{'status':'passed','source_lineage':[SOURCE,ATTEMPT,STOP],'audit_script_sha256':sha(Path(__file__).read_bytes()),'files':files,'raw_diagnostics_root':str(RAW),'private_contents_exported':False,'scope':'Own new source, authored contract/synthetic input and retained public-prefix/result evidence; no native simulator state or private learner/auth data.'})
assert all(sha((HERE/name).read_bytes())==record['sha256'] for name,record in files.items())
print(json.dumps({'status':'passed','files':len(files),'unchanged_selected_source_files':len(unchanged),'successful_workers':5,'retained_failure':1,'native_gameframes':0}))
