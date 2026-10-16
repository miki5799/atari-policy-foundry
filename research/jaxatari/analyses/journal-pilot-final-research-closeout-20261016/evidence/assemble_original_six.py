from pathlib import Path
import json, hashlib, datetime, os
BASE=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local')
DOC=BASE/'harness-open-points-audit-20261014'
DIAG=DOC/'research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3'
STUDY=BASE/'jaxatari/studies/kingkong-journal-pilot-v3-20261016'
OUT=STUDY/'analysis-final01'
EXPECTED=[('B1.journal_instruction','kingkong-journal-v3-b1-journal-20261016-01',99169,77843),('B1.control','kingkong-journal-v3-b1-control-20261016-01',98144,53628),('B2.control','kingkong-journal-v3-b2-control-20261016-01',99756,44991),('B2.journal_instruction','kingkong-journal-v3-b2-journal-20261016-01',49222,0),('B3.journal_instruction','kingkong-journal-v3-b3-journal-20261016-01',98900,59604),('B3.control','kingkong-journal-v3-b3-control-20261016-01',99243,75539)]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def ref(p, raw=None):
    raw=p.read_bytes() if raw is None else raw
    return {'path':str(p),'sha256':sha(raw),'bytes':len(raw)}
def save(p,raw):
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def encode(value):return (json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode()
assert not OUT.exists(), 'One retained assembly only; do not overwrite/retry'
alloc=STUDY/'analysis-inputs01/ALLOCATION.json';assert sha(alloc.read_bytes())=='60ea5f4fd29ce867aa9b43fff79d500938acd7c76e95b7349ea302484cd25445'
records=[];acceptances=[]
for index,(slot,run,learning,final_frames) in enumerate(EXPECTED,1):
    p=DIAG/f'SLOT{index:02d}_ROOT_TERMINAL_ACCEPTANCE.json';raw=p.read_bytes();a=json.loads(raw)
    if index==6:assert sha(raw)=='ffe0733a2a6ddeb4dbe17a26f4211c66ee05091dee2832060dccf9b6e42952c3'
    assert a['run_id']==run and a['learner_slot']==slot
    for phase,frames in [('learning',learning),('final',final_frames)]:
        costs=a['terminal']['accounting'][phase]
        assert set(costs)=={'charged_native_frames','observed_native_frames','completed_native_frames','uncertain_native_frames_upper_bound'}
        assert all(type(costs[k]) is int and costs[k]==frames for k in ['charged_native_frames','observed_native_frames','completed_native_frames'])
        assert costs['uncertain_native_frames_upper_bound']==0
    private=STUDY/'preparation01/runs'/run/'private';sp=private/'status.json';sb=sp.read_bytes();status=json.loads(sb)
    assert status['run_id']==run and status['state']==a['registry_status']
    errors=[]
    if index==4:
        assert a['registry_status']=='failed' and not (private/'result.json').exists()
        for field,dimension in [('error','supervisor'),('telemetry_reporting_error','telemetry-reporting')]:
            if field in status:errors.append({'dimension':dimension,'original_field':field,'value':status[field]})
        final=None;result_ref=None
    else:
        assert a['registry_status']=='completed'
        rp=private/'result.json';rb=rp.read_bytes();result_ref=ref(rp,rb)
        assert any(x['path']==str(rp) and x['sha256']==sha(rb) for x in a['terminal']['artifacts'])
        final=json.loads(rb);assert final['scoring']['primary_mean']==a['complete_panel_primary_mean']
        assert len(final['episodes'])==4 and sum(x['native_frames'] for x in final['episodes'])==final_frames
        assert final['runtime_and_policy_unchanged'] and final['reporting_errors']==[]
    records.append({'learner_slot':slot,'actual_run_id':run,'lifecycle_status':a['registry_status'],'costs':a['terminal']['accounting'],'errors':errors,'final':final,'root_terminal_acceptance':ref(p,raw),'original_result':result_ref,'original_status':ref(sp,sb),'provider_requests':None,'provider_token_usage':None})
    acceptances.append(ref(p,raw))
assert len(records)==6 and len({r['learner_slot'] for r in records})==6
sums={phase:sum(r['costs'][phase]['charged_native_frames'] for r in records) for phase in ['learning','final']}
assert sums=={'learning':544434,'final':311605}
OUT.mkdir(exist_ok=False)
source=Path(__file__);save(OUT/'assemble_original_six.py',source.read_bytes())
raw=encode(records);save(OUT/'RECORDS.json',raw)
assembly={'schema':'root-original-six-records-assembly-v1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'records':ref(OUT/'RECORDS.json',raw),'assembler':ref(OUT/'assemble_original_six.py'),'allocations':ref(alloc),'root_acceptances':acceptances,'recorded_original_slots':6,'completed':5,'failed':1,'not_executed':0,'learning_frames':sums['learning'],'final_frames':sums['final'],'total_native_frames':sum(sums.values()),'nested_final_episodes':20,'provider_requests':None,'provider_token_usage':None,'full_original_assignment_retained':True,'failure_scope':'Original B2 journal fails with its original errors/costs and final:null; no fabricated result/score, imputation, deletion or replacement.','source_scope':'Whole unchanged original result JSON objects embedded. Raw source byte hashes retained; reducer separately re-scores existing typed episode fields. No native/model/game execution.'}
save(OUT/'ASSEMBLY.json',encode(assembly));print(json.dumps({'records_sha256':sha(raw),'assembly_sha256':sha((OUT/'ASSEMBLY.json').read_bytes()),'costs':sums,'total':sum(sums.values()),'original_slots':len(records)}))
