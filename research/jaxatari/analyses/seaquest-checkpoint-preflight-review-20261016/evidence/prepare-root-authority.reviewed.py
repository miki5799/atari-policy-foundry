"""Seal one already-reserved local diagnosis; no runtime import or gameplay."""
import datetime, fcntl, hashlib, json, os, pathlib, stat, subprocess, sys

R = pathlib.Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
M = R/'.local/jaxatari/worktrees/coordination-main-v42'
F = R/'.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/frozen-inputs01'
P = R/'.local/jaxatari/run-registry.json'; L = P.with_name('run-registry.lock')
ID = 'harness-seaquest-checkpoint-20261016'
EXPECTED = '0080cdaf6dbb0bb7d62980f99ffd3487ece5bc375f91406a80e5cd3ca1d31c55'
MAIN = '24c6bf8b44c3ab4ede8a6bc005560eb80524a91b'
LEDGER = '0aa12c79ad33138ce7bab3986c320ec87ba104b5a358361c5b91dc150bede45a'
SOURCE = '7252985f8f1aefed375e8a0d30fd37a66ad246f0'
FREEZE = R/'.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/freeze01/runtime-freeze.json'
FREEZE_SHA = 'b8771eb4f9f572a4184c56a3f971e57990647783137b8ac883f3469312d976e0'
RESERVATION_SHA = '663d7b688ece20c53832e9c34102ff46c27c253094a74e9b6e4ac46b10e6d3e0'

def sha(b): return hashlib.sha256(b).hexdigest()
def encoded(v): return (json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
def git(p,*args): return subprocess.check_output(['git','-C',str(p),*args]).decode().strip()
def save_new(p,b):
    with p.open('xb') as f: f.write(b); f.flush(); os.fsync(f.fileno())
def sync_dir(p):
    fd=os.open(p,os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)
def pin(p): return {'path':str(p),'sha256':sha(reviewed[p])}

# Exact Root-reviewed immutable wrapper revision is supplied explicitly.
wrapper = pathlib.Path(sys.argv[1]); wrapper_commit = sys.argv[2]
assert wrapper.is_absolute() and len(wrapper_commit)==40
wrapper_root = pathlib.Path(git(wrapper.parent,'rev-parse','--show-toplevel'))
wrapper_relative = str(wrapper.relative_to(wrapper_root))
wrapper_raw = wrapper.read_bytes()
assert wrapper_raw == subprocess.check_output(['git','-C',str(wrapper_root),'show',wrapper_commit+':'+wrapper_relative])
assert not git(wrapper_root,'status','--porcelain','--untracked-files=no')
freeze_raw=FREEZE.read_bytes(); assert sha(freeze_raw)==FREEZE_SHA; freeze=json.loads(freeze_raw)
assert freeze['source_commit']==SOURCE and freeze['execution_scope']=='scripted-seaquest-committed-checkpoint-v1'
source=pathlib.Path(freeze['source_root']); probe=source/'research/jaxatari/scaffolds/game_checkpoint_checks/probe.py'
assert git(source,'rev-parse','HEAD')==SOURCE and not git(source,'status','--porcelain')
probe_raw=probe.read_bytes()
assert probe_raw==subprocess.check_output(['git','-C',str(source),'show',SOURCE+':'+str(probe.relative_to(source))])
assert sha(probe_raw)==freeze['source_files'][str(probe.relative_to(source))]
reservation_raw=(F/'reservation.json').read_bytes(); assert sha(reservation_raw)==RESERVATION_SHA
reservation=json.loads(reservation_raw); assert reservation['max_native_frames']==128
assert reservation['all_reserved_seeds']==[100001803,100001804,100001805]
output=pathlib.Path(reservation['output_root']); assert not output.exists()
for name in ['ROOT_INTENT.json','ROOT_CLAIM.json','binding.json','CLAIMED_REGISTRY.json']:
    assert not (F/name).exists(), 'A prior intent is retained; no automatic retry'
assert not output.with_name(output.name+'.attempt.json').exists()
for p in (P,L): assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink()
ledger=M/'consolidation/CONSUMED_PANELS.json'
ledger_raw=ledger.read_bytes(); assert sha(ledger_raw)==LEDGER
helper=pathlib.Path(freeze['loading_closure']['helper']['path']); helper_raw=helper.read_bytes()
assert sha(helper_raw)==freeze['loading_closure']['helper']['sha256']
reviewed={FREEZE:freeze_raw,F/'reservation.json':reservation_raw,wrapper:wrapper_raw,
          probe:probe_raw,ledger:ledger_raw,helper:helper_raw}
preparer_raw=pathlib.Path(__file__).read_bytes()
def check_reviewed():
    for path, raw in reviewed.items(): assert path.read_bytes()==raw, 'Reviewed input changed: '+str(path)
    assert git(source,'rev-parse','HEAD')==SOURCE and not git(source,'status','--porcelain')
    assert git(M,'rev-parse','HEAD')==MAIN
    assert not git(wrapper_root,'status','--porcelain','--untracked-files=no')
with L.open('rb') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    before=P.read_bytes(); assert sha(before)==EXPECTED; registry=json.loads(before)
    assert len(registry['runs'])==147 and registry['next_seed']==100001806
    record=registry['runs'][ID]
    assert record['status']=='reserved-unused' and record['reservation_sha256']==RESERVATION_SHA
    assert git(M,'rev-parse','HEAD')==MAIN
    assert ledger_raw==subprocess.check_output(['git','-C',str(M),'show','HEAD:consolidation/CONSUMED_PANELS.json'])
    entry=json.loads(ledger_raw)['harness_seaquest_checkpoint_20261016']
    assert entry['status']=='reserved-unused' and entry['reservation_sha256']==RESERVATION_SHA
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    common={'diagnostic_id':ID,'execution_authorized':True,'no_retry':True,
        'source_commit':SOURCE,'output_root':str(output),'maximum_actual_native_frames':128,
        'runtime_freeze':pin(FREEZE),'reservation':pin(F/'reservation.json'),
        'wrapper':{**pin(wrapper),'source_commit':wrapper_commit},
        'probe':{**pin(probe),'source_commit':SOURCE},
        'loading_helper':freeze['loading_closure']['helper'],'main_commit':MAIN,'main_ledger':pin(ledger)}
    intent={'schema':'scripted-seaquest-root-intent-v1',**common,'intent_at':now,
        'registry_before_sha256':EXPECTED,'final_binding_path':str(F/'binding.json'),
        'final_claim_path':str(F/'ROOT_CLAIM.json'),'root_preparer_sha256':sha(preparer_raw)}
    check_reviewed()
    intent_raw=encoded(intent); save_new(F/'ROOT_INTENT.json',intent_raw); sync_dir(F)
    record.update(status='consumed-before-attempt',state='consumed-before-attempt',root_intent_sha256=sha(intent_raw),
        root_intent_path=str(F/'ROOT_INTENT.json'),root_claim_path=str(F/'ROOT_CLAIM.json'),
        wrapper_sha256=sha(wrapper_raw),wrapper_source_commit=wrapper_commit,claimed_at=now,
        accounting={'actual_native_frames':None,'maximum_native_frames':128,'status':'claimed-awaiting-one-attempt'})
    after=encoded(registry);temp=P.with_name('run-registry.seaquest-claim-20261016.tmp')
    save_new(temp,after);assert sha(P.read_bytes())==EXPECTED;os.replace(temp,P);sync_dir(P.parent)
    assert P.read_bytes()==after
    save_new(F/'CLAIMED_REGISTRY.json',after)
    binding={'schema':'scripted-seaquest-committed-checkpoint-v1','diagnostic_id':ID,'execution_authorized':True,
        'game':'seaquest','arms':2,'frames_per_arm':64,'maximum_actual_native_frames':128,
        'wall_safety_seconds_per_arm':180,'intentional_exploration_seed_reuse':True,
        'prefix':reservation['prefix'],'suffix':reservation['suffix'],'seed':100001803,
        'development_folds':reservation['development_folds'],'output_root':str(output),
        'source_commit':SOURCE,'source_files':freeze['source_files'],
        'python_invocation':freeze['python_invocation'],'python_binary_sha256':freeze['python_binary_sha256'],
        'installation_root':freeze['installation_root'],
        'runtime_identity':{'harness':'A3.2','mode':'scripted-committed-prefix-native-checkpoint-v1',
            'source_commit':SOURCE,'runtime_base':reservation['runtime_base'],'runtime_freeze_sha256':FREEZE_SHA,
            'game':'seaquest','action_repeat':4,'sticky_probability':0.0,'noop_max':0,
            'storage_contract':'foundry-bounded-storage-v1:profile(64)','absolute_arm_deadline_seconds':180},
        'runtime_freeze':pin(FREEZE),'reservation':pin(F/'reservation.json'),'main_ledger':pin(ledger),
        'shared_registry':{'path':str(P),'sha256':sha(after)}}
    binding_raw=encoded(binding);save_new(F/'binding.json',binding_raw)
    claim={'schema':'scripted-seaquest-root-claim-v1',**common,'claimed_at':now,
        'binding':{'path':str(F/'binding.json'),'sha256':sha(binding_raw)},
        'root_intent':{'path':str(F/'ROOT_INTENT.json'),'sha256':sha(intent_raw)},
        'shared_registry':{'path':str(P),'sha256':sha(after)},
        'claim_order':'durable-intent → existing-lock-registry-consumed → final-binding → final-claim; registry binds intent, never final-claim/binding SHA'}
    check_reviewed(); assert P.read_bytes()==after
    save_new(F/'ROOT_CLAIM.json',encoded(claim));sync_dir(F)
    print(json.dumps({'status':'claimed-not-executed','intent_sha256':sha(intent_raw),
        'registry_claimed_sha256':sha(after),'binding_sha256':sha(binding_raw),
        'claim_sha256':sha((F/'ROOT_CLAIM.json').read_bytes()),'native_frames':0}))
