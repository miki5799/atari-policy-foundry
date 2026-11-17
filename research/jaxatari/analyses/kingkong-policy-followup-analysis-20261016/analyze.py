#!/usr/bin/env python3
"""One terminal read-only Stdlib analysis; never imports project/runtime code."""
import argparse
from collections import Counter
import hashlib
import fcntl
import json
import math
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import tempfile
import zlib

SOURCE='e0301d1328f5f87ec9ee33b39a8a82fe53483d61'
FOLLOWUP='276f06f2912f2b75162b366d07a514ad3391222d'
COLLECTOR='5eef3127f96284290db908b9bace1c65a1573987'
POLICY='cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be'
PRIOR='1ca93c340ad3e9dba7f44bcd31a7fc2be477ed15a241c7ca77e4c6d98d3f08d4'
PHASES=('original-policy-A','original-policy-B')
SEEDS=(100001799,100001800)
MAX_INPUT=128*1024**2
MAX_TOTAL=512*1024**2
FIELDS={'category','x','y','width','height','hud','orientation','value'}


def need(v,message):
    if not v:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def read(path):
    p=Path(path);need(p.is_absolute() and p.resolve(strict=True)==p and not p.is_symlink(),'Canonical regular input required')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_size<=MAX_INPUT,'Input ceiling/type')
        parts=[];left=before.st_size
        while left:
            b=os.read(fd,min(65536,left));need(b,'Input shrank');parts.append(b);left-=len(b)
        need(not os.read(fd,1) and identity(before)==identity(os.fstat(fd))==identity(p.lstat()),'Input changed')
        return b''.join(parts)
    finally:os.close(fd)


class Inputs:
    def __init__(self,spec):self.spec=spec;self.raw={};self.values={};self.total=0
    def bytes(self,key):
        if key not in self.raw:
            ref=self.spec['files'][key];b=read(ref['path']);need(sha(b)==ref['sha256'],'Pinned input mismatch: '+key)
            self.total+=len(b);need(self.total<=MAX_TOTAL,'Total analysis input ceiling')
            self.raw[key]=b
        return self.raw[key]
    def json(self,key):
        if key not in self.values:self.values[key]=json.loads(self.bytes(key))
        return self.values[key]
    def final_check(self):
        return all(read(self.spec['files'][k]['path'])==b for k,b in self.raw.items())


def observation(v,step):
    need(type(v) is dict and set(v)=={'objects','episode_step'} and type(v['episode_step']) is int and v['episode_step']==step,'Public observation/step')
    need(type(v['objects']) is list,'Public objects')
    for o in v['objects']:
        need(type(o) is dict and set(o)==FIELDS and type(o['category']) is str and type(o['hud']) is bool,'Public object allowlist')
        need(all(type(o[k]) is int for k in ('x','y','width','height')) and o['width']>=0 and o['height']>=0,'Public geometry')
        need(all(o[k] is None or type(o[k]) is int for k in ('value','orientation')),'Public scalar')
    return v

def canonical(v):
    q=dict(v);q['objects']=sorted(v['objects'],key=enc);return q

def trace(case):
    return sha(enc({'initial':canonical(case['initial']),'rows':[{**{k:r[k] for k in ('action','reward','terminated','truncated','termination_reason','native_frames')},'observation_after':canonical(r['observation_after'])} for r in case['rows']]}))

def case_check(case):
    rows=case['rows'];before=observation(case['initial'],0);frames=0;rewards=[]
    need(len(rows)<=1024,'Bounded case rows')
    for i,r in enumerate(rows):
        need(r['decision']==i and type(r['action']) is int and 0<=r['action']<18,'Action/decision')
        need(r['observation_before']==before,'Public trajectory continuity')
        after=observation(r['observation_after'],i+1)
        need(type(r['native_frames']) is int and 1<=r['native_frames']<=4,'Native step counter')
        need(finite(r['reward']) and type(r['terminated']) is bool and type(r['truncated']) is bool and not(r['terminated'] and r['truncated']),'Reward/end class')
        reason='game_over' if r['terminated'] else 'decision_guard' if r['truncated'] else None
        need(r['termination_reason']==reason,'End reason')
        need(r['terminated'] or r['native_frames']==4,'Nonterminal repeat4')
        need(not(r['terminated'] or r['truncated']) or i==len(rows)-1,'No rows after end')
        frames+=r['native_frames'];need(r['case_native_frames']==frames,'Case frame prefix');rewards.append(r['reward']);before=after
    need(case['actions']==[r['action'] for r in rows] and case['native_frames']==frames and case['decisions']==len(rows),'Case counters/actions')
    need(case['observed_prefix_return']==sum(rewards),'Observed prefix return')
    complete=case['status']=='completed'
    if complete:
        need(rows and rows[-1]['terminated']!=rows[-1]['truncated'],'Completed terminal evidence')
        end='natural' if rows[-1]['terminated'] else 'horizon'
        need(case['episode_end']==end and (end=='natural' or frames==4096 and len(rows)==1024),'Natural or full horizon')
        need(case['bounded_return']==sum(rewards) and case['public_trace_sha256']==trace(case),'Return/trace digest')
        need(not case.get('error') and not case.get('cleanup_errors') and not case.get('journal_error'),'Completed case errors')
    return {'case_id':case['case_id'],'seed':case['seed'],'status':case['status'],'decisions':len(rows),'native_frames':frames,
        'return_recomputed':sum(rewards),'episode_end':case.get('episode_end'),'trace_sha256_recomputed':trace(case),
        'actions_histogram':dict(sorted(Counter(case['actions']).items())),'errors':{k:case[k] for k in ('error','cleanup_errors','journal_error') if case.get(k)}}


def pairing(policy,replay):
    a,b=policy['actions'],replay['actions'];common=min(len(a),len(b))
    first=next((i for i in range(common) if a[i]!=b[i]),None)
    x=[policy['initial']]+[r['observation_after'] for r in policy['rows']]
    y=[replay['initial']]+[r['observation_after'] for r in replay['rows']]
    first_obs=next((i for i in range(min(len(x),len(y))) if canonical(x[i])!=canonical(y[i])),None)
    prefix=common if first is None else first
    return {'seed':policy['seed'],'policy_case_id':policy['case_id'],'replay_case_id':replay['case_id'],
        'chronological_prior_index':3 if policy['seed']==SEEDS[0] else 5,'common_decisions':common,'first_action_difference':first,
        'first_public_observation_difference':first_obs,'same_public_prefix_through_first_different_action_input':all(canonical(x[i])==canonical(y[i]) for i in range(min(prefix+1,len(x),len(y)))),
        'policy_return':sum(r['reward'] for r in policy['rows']),'replay_return':sum(r['reward'] for r in replay['rows']),
        'paired_bounded_return_difference':sum(r['reward'] for r in policy['rows'])-sum(r['reward'] for r in replay['rows']),
        'policy_end':policy.get('episode_end'),'replay_end':replay.get('episode_end')}


def journal_check(raw,cases):
    lines=raw.splitlines();need(raw.endswith(b'\n'),'Journal incomplete last row')
    active=None;index=0;positions=Counter();starts={};durations={};pending=None;known=0
    for sequence,line in enumerate(lines):
        row=json.loads(line);need(row['sequence']==sequence and finite(row['recorded_monotonic']),'Journal sequence/clock')
        event=row['event']
        if event=='case_started':
            need(active is None and row['case']['case_id']==PHASES[index],'Fixed journal case order');active=cases[index];starts[active['case_id']]=row['recorded_monotonic']
        elif event=='after_reset':need(row['case_id']==active['case_id'] and row['observation']==active['initial'],'Journal reset')
        elif event=='before_step':
            i=positions[active['case_id']];r=active['rows'][i] if i<len(active['rows']) else None
            need(pending is None and row['case_id']==active['case_id'] and row['decision']==i and row['known_native_frames']==known and row['possible_next_native_frames']==4,'Before-effect journal')
            if r is not None:need(row['action']==r['action'] and row['observation_before']==r['observation_before'],'Journal input action/obs')
            pending=row
        elif event=='after_step':
            i=positions[active['case_id']];r=active['rows'][i]
            need(pending is not None and row['case_id']==active['case_id'] and row['row']==r,'After-effect journal')
            known+=r['native_frames'];need(row['known_native_frames']==known,'Journal cumulative charge observation');positions[active['case_id']]+=1;pending=None
        elif event=='case_finished':
            need(row['case']['case_id']==active['case_id'] and positions[active['case_id']]==len(active['rows']),'Journal case finish')
            durations[active['case_id']]=row['recorded_monotonic']-starts[active['case_id']]
            need(0<=durations[active['case_id']]<120,'Original case wall boundary');active=None;index+=1
        elif event!='before_reset':raise ValueError('Unexpected journal event')
    return {'rows':len(lines),'finished_cases':index,'known_native_frames_recomputed':known,'pending_effect_ceiling':4 if pending else 0,'case_wall_seconds':durations}


def ledger_check(connection):
    rows=connection.execute('SELECT request,frames,charged,used,state,settle_sequence,checkpointed FROM reservations ORDER BY settle_sequence').fetchall()
    need(len(rows)<=2048 and all(type(f) is int and type(ch) is int and type(u) is int and 0<=u<=ch<=f and state in ('reserved','settled','uncertain') and cp in (0,1) for _,f,ch,u,state,_,cp in rows),'Ledger rows')
    charged=sum(r[2] for r in rows);observed=sum(r[3] for r in rows);completed=sum(r[3] for r in rows if r[4]=='settled' and r[6]==1)
    uncertain=sum(r[2] for r in rows if r[4]!='settled' or r[6]!=1)
    need(charged<=8192,'Original budget ceiling')
    claims=connection.execute('SELECT kind,position,seeds,request FROM fold_claims').fetchall();need(claims==[],'Protected folds remain unused')
    config=json.loads(connection.execute('SELECT config FROM fold_contract WHERE id=1').fetchone()[0])
    need(config=={'exploration':[100001798,100001799,100001800],'protected':{'validation-a':[[100001801]],'validation-b':[[100001802]]}},'Unchanged original DevelopmentFolds')
    return {'rows':len(rows),'charged_native_frames':charged,'execution_observed_native_frames':observed,'completed_native_frames':completed,
        'uncertain_charged_native_frames':uncertain,'pending_reservation_rows':sum(r[4]!='settled' for r in rows),'uncheckpointed_reservation_rows':sum(r[6]!=1 for r in rows),'protected_fold_claims':0,
        'settlement_sequence_is_complete': [r[5] for r in rows]==list(range(1,len(rows)+1))},rows


def receipt_json(value):
    if type(value) is str:return json.loads(value)
    prefix=b'foundry-zlib-json-v1\0'
    need(type(value) is bytes and value.startswith(prefix),'Exact5eef receipt encoding required')
    decoder=zlib.decompressobj();raw=decoder.decompress(value[len(prefix):],1024*1024+1)
    need(len(raw)<=1024*1024 and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'Bounded receipt JSON required')
    return json.loads(raw)


def history_check(connection,cases,ledger_rows):
    receipts=connection.execute('SELECT id,request,response,state FROM broker_receipts').fetchall();need(len(receipts)<10000,'Receipt ceiling')
    resets={};steps={};operations=Counter();step_ids=[]
    for rid,rq,rs,state in receipts:
        request=receipt_json(rq);response=receipt_json(rs) if rs is not None else None
        need(request.get('op')=='experiment' and type(request.get('method')) is str,'Selected public experiment receipt')
        method=request['method'];operations[method]+=1
        need(state=='completed' and response and response.get('ok') is True,'Completed successful receipt')
        result=response['result']
        if method=='reset':
            seed=request['seed'];need(seed in SEEDS and seed not in resets,'Exactly one reset per selected diagnosed start');resets[seed]=result['history'].split(':')[0]
        if method=='steps':
            need(len(request['actions'])==len(result['rows'])==1,'Single public action receipt')
            branch=result['history'].split(':')[0];step=result['rows'][0];steps[(branch,step['next_observation']['episode_step'])]=step;step_ids.append(rid)
    need(set(resets)==set(SEEDS),'Both selected public resets')
    need(set(step_ids)=={r[0] for r in ledger_rows},'Ledger request/step-receipt identity')
    reports=[];public_frames=0;public_rows=0
    for case in cases:
        branch=resets[case['seed']];rows=connection.execute('SELECT depth,body FROM history WHERE branch=? ORDER BY depth',(branch,)).fetchall()
        need(len(rows)==len(case['rows'])+1,'Public history prefix length');public_rows+=len(rows)
        for depth,body in rows:
            decoder=zlib.decompressobj();raw=decoder.decompress(body,1024*1024+1);need(len(raw)<=1024*1024 and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'Bounded compressed public row')
            row=json.loads(raw)
            if depth==0:need(row=={'initial_observation':case['initial']},'History reset public observation');continue
            c=case['rows'][depth-1];expected={**{k:c[k] for k in ('action','reward','terminated','truncated','termination_reason','native_frames')},'observation':c['observation_before'],'next_observation':c['observation_after'],'episode_native_frames':c['case_native_frames']}
            need(row==expected and steps[(branch,depth)]==row,'Client/history/receipt public trajectory');public_frames+=row['native_frames']
        reports.append({'case_id':case['case_id'],'history_rows':len(rows),'matching_client_rows':len(rows)-1})
    need(connection.execute('SELECT COUNT(*) FROM history').fetchone()[0]==public_rows,'No extra public history')
    return {'receipt_operations':dict(operations),'receipts':len(receipts),'history_rows':public_rows,'public_history_native_frames':public_frames,'cases':reports,'pickle_or_checkpoint_state_read':False}


def registry_hash(i):
    # Root explicitly requests byte-only before/after terminal-registry checks.
    path=Path(i.json('authority')['registry_path']);lock=path.with_name('run-registry.lock')
    need(lock.is_file() and not lock.is_symlink(),'Existing shared lock required')
    with lock.open('rb') as stream:
        fcntl.flock(stream,fcntl.LOCK_SH);raw=read(path)
    need(sha(raw)==i.spec['terminal_registry_sha256'],'Terminal registry changed')
    return {'path':str(path),'sha256':sha(raw),'bytes':len(raw),'lock':'existing LOCK_SH','content_parsed':False}


def identity_check(i):
    a=i.json('authority');b=i.json('binding');r=i.json('reservation');bridge=i.json('source_bridge');e=i.json('execution_receipt');intent=i.json('root_intent');terminal=i.json('terminal')
    need(a['driver_source_commit']==SOURCE and b['followup_source_commit']==FOLLOWUP and b['source_commit']==COLLECTOR and b['policy_sha256']==POLICY,'Selected exact source/policy pins')
    need(a['binding_sha256']==sha(i.bytes('binding')) and a['reservation_sha256']==sha(i.bytes('reservation')) and a['source_bridge_sha256']==sha(i.bytes('source_bridge')),'Authority parsed-byte pins')
    need(a['diagnostic_id']==b['diagnostic_id']==r['diagnostic_id']==e['diagnostic_id']==intent['diagnostic_id'],'Run identity chain')
    need(e['authority_sha256']==sha(i.bytes('authority'))==intent['authority_sha256'] and e['binding_sha256']==sha(i.bytes('binding'))==intent['binding_sha256'] and e['reservation_sha256']==sha(i.bytes('reservation')),'Intent/execution identity')
    need(e['claim_state']=='consumed-before-attempt' and e['root_intent_sha256']==sha(i.bytes('root_intent'))==terminal['root_intent_sha256'],'Before-effect claim')
    need(terminal['root_result_sha256']==sha(i.bytes('root')) and terminal['claimed_registry_sha256']==e['claimed_registry_sha256'] and terminal['terminal_registry_sha256']==i.spec['terminal_registry_sha256'],'Terminal receipt identity')
    need(terminal['terminal_complete'] is True and terminal['reservation_consumed'] is True and terminal['automatic_retry'] is False,'Terminal completeness/no retry')
    need(r['new_seeds']==[] and r['new_guard_reservations']==0 and r['intentional_start_reuse'] is True and b['seeds']=={'A':SEEDS[0],'B':SEEDS[1]},'No new seeds/guards, selected reuse')
    need(r['protected_calls_allowed'] is False and r['final_calls_allowed'] is False,'No protected/final calls')
    need(bridge['root_adapter_source_commit']==SOURCE and bridge['client_source_commit']==COLLECTOR and bridge['followup_source_commit']==FOLLOWUP,'Separate source bridge')
    for rel,digest in bridge['root_adapter_files'].items():need(sha(subprocess.check_output(['git','show',SOURCE+':'+rel]))==digest,'Root source Git hash')
    for name,digest in bridge['followup_files'].items():need(sha(subprocess.check_output(['git','show',FOLLOWUP+':research/jaxatari/diagnostics/kingkong_followup/'+name]))==digest,'Client source Git hash')
    need(sha(read(a['policy']))==POLICY,'Original policy bytes unchanged')
    ledger=subprocess.check_output(['git','show',a['canonical_ledger_commit']+':consolidation/CONSUMED_PANELS.json'])
    need(sha(ledger)==a['canonical_ledger_sha256'],'Committed preexecution canonical ledger hash')
    entry=json.loads(ledger)[a['canonical_entry_key']];need(entry['binding_sha256']==sha(i.bytes('binding')) and entry['intentional_start_reuse'] is True,'Canonical reservation entry')
    return {'source_commit':SOURCE,'followup_commit':FOLLOWUP,'collector_commit':COLLECTOR,'policy_sha256':POLICY,'canonical_preexecution_commit':a['canonical_ledger_commit'],'terminal_registry_sha256':terminal['terminal_registry_sha256'],'shared_registry_reread':False,'new_seeds':[],'new_guards':0,'protected_execution':False,'final_execution':False}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--inputs',type=Path,required=True);parser.add_argument('--inputs-sha256',required=True);parser.add_argument('--source-commit',required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--sql-only-prior',type=Path);parser.add_argument('--prior-sha256');args=parser.parse_args()
    here=Path(__file__).resolve();need(subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==args.source_commit,'Pinned analyzer checkout')
    relative=str(here.relative_to(Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip())))
    need(read(here)==subprocess.check_output(['git','show',args.source_commit+':'+relative]),'Exact analyzer Git bytes')
    raw=read(args.inputs.resolve());need(sha(raw)==args.inputs_sha256,'Analysis input manifest hash');spec=json.loads(raw)
    need(spec['terminal_confirmed_by_root'] is True and len(spec['files'])<=32,'Root terminal bounded handoff required')
    args.output.mkdir(parents=True,exist_ok=False);i=Inputs(spec);record={'schema':'o08-independent-readonly-terminal-analysis-v1','analyzer_commit':args.source_commit,'analyzer_sha256':sha(read(here)),'input_manifest_sha256':sha(raw),'stages':{},'errors':[],'actual':{'frames':0,'runtime_calls':0,'models':0,'auth':0,'registry_writes':0,'registry_hash_reads':2,'registry_json_parses':0,'tests':0},'limitations':['Two deliberately reused diagnosed development starts; no fresh, independent or final superiority claim.','Original policy versus fixed reference-R actions is the selected intervention. No best-of phase selection.','Runs occurred at different times; worker scheduling, wall-time and implementation scope bound causal interpretation.','No native/controller execution, retry, additional reservation or pickle/checkpoint deserialization.']}
    targeted=args.sql_only_prior is not None
    need(targeted==(args.prior_sha256 is not None),'Both prior ref arguments required')
    if targeted:
        prior_raw=read(args.sql_only_prior.resolve());need(sha(prior_raw)==args.prior_sha256,'Retained prior record hash')
        prior=json.loads(prior_raw)
        need(prior['analyzer_commit']=='713483cd9d3e1d17db2c0c76bb76ddc757514fe0' and prior['input_manifest_sha256']==sha(raw) and prior['status']=='analysis-failed-retained','Exact original failed SQL attempt')
        need([v['stage'] for v in prior['errors']]==['sql','reconciliation'],'No rerun of any other failed stage')
        need(prior['stages']['inputs_stable_at_end'] is True,'Original raw bytes stable')
        old_source=subprocess.check_output(['git','show',prior['analyzer_commit']+':'+relative]);need(sha(old_source)==prior['analyzer_sha256'],'Original analyzer byte identity')
        record['stages']={k:v for k,v in prior['stages'].items() if k not in ('sql','reconciliation','inputs_stable_at_end')}
        record['carried_stage_names']=list(record['stages'])
        record['prior_analysis']={'path':str(args.sql_only_prior.resolve()),'sha256':sha(prior_raw),'source_commit':prior['analyzer_commit'],'retained_errors':prior['errors']}
        record['execution_scope']='Only corrected SQL decoding/reconciliation plus raw-byte stability; other stages inherited by exact prior hash, not reexecuted together'
        record['actual']['registry_hash_reads']=0;record['referenced_prior_registry_hash_reads']=2
        for item in prior['inputs']:
            need(spec['files'][item['role']]['sha256']==item['sha256'],'Same prior raw input hash');i.bytes(item['role'])
    def stage(name,fn):
        try:record['stages'][name]=fn()
        except BaseException as error:record['errors'].append({'stage':name,'type':type(error).__name__,'message':str(error)})
    if not targeted:
        stage('registry_before',lambda:registry_hash(i))
        stage('identities',lambda:identity_check(i))
        for n in range(2):stage('case_'+str(n),lambda n=n:case_check(i.json('client')['cases'][n]))
    def compare():
        prior=i.json('reference_result');need(sha(i.bytes('reference_result'))==PRIOR and prior['status']=='completed' and len(prior['cases'])==6,'Pinned original chronological six phases')
        policy=i.json('client')['cases'];need([x['case_id'] for x in policy]==list(PHASES),'Exactly two fixed policy cases')
        replay=i.json('reference_replay');need(replay['source_policy_sha256']==POLICY and replay['actions']==prior['cases'][0]['actions'],'Original frozen R-action source')
        result=[]
        for n,index in enumerate((3,5)):
            r=prior['cases'][index];need(r['case_id']==('replay-A' if n==0 else 'replay-B') and r['seed']==SEEDS[n] and r['actions']==replay['actions'][:len(r['actions'])],'Fixed prior chronological pairing')
            case_check(r);result.append(pairing(policy[n],r))
        producer=i.json('client')['comparisons'];need(len(producer)==2,'Two producer comparisons')
        for calculated,reported in zip(result,producer):
            need(reported['first_action_difference']==calculated['first_action_difference'] and reported['paired_return_difference']==calculated['paired_bounded_return_difference'] and reported['policy_bounded_return']==calculated['policy_return'] and reported['replay_bounded_return']==calculated['replay_return'],'Recomputed/producer comparison disagreement')
        return result
    if not targeted:
        stage('comparisons',compare)
        stage('journal',lambda:journal_check(i.bytes('journal'),i.json('client')['cases']))
    def sql():
        with tempfile.TemporaryDirectory(prefix='o08-readonly-') as directory:
            paths={}
            for key in ('budget_sqlite','history_sqlite'):
                path=Path(directory)/(key+'.sqlite');path.write_bytes(i.bytes(key));paths[key]=path
                original=Path(i.spec['files'][key]['path']);need(not original.with_name(original.name+'-wal').exists() and not original.with_name(original.name+'-shm').exists(),'Closed SQLite files without sidecars required')
            budget=sqlite3.connect(paths['budget_sqlite'].as_uri()+'?mode=ro&immutable=1',uri=True);history=sqlite3.connect(paths['history_sqlite'].as_uri()+'?mode=ro&immutable=1',uri=True)
            try:
                totals,rows=ledger_check(budget);h=history_check(history,i.json('client')['cases'],rows)
                return {'ledger':totals,'history':h}
            finally:budget.close();history.close()
    stage('sql',sql)
    def reconcile():
        root=i.json('root');host=i.json('host');client=i.json('client');terminal=i.json('terminal');outer=root['outer'];after=i.json('after_identity')
        need(record['stages']['registry_before']['sha256']==i.spec['terminal_registry_sha256'],'Registry before identity')
        need(root['status']==terminal['status']==client['status']=='completed' and root['closure_verified'] is True and root['post_identity_verified'] is True and client['missing_cases']==[] and after['status']=='passed','All completion/identity states')
        need(host['client_exit_code']==outer['exit_code']==0 and host['status']=='client-returned' and outer['known_process_group_empty'] is True and outer['finished_cases']==2 and not outer.get('timeout'),'Host/outer lifecycle')
        need(all(not v.get(k) for v in (root,host,client,outer) for k in ('error','cleanup_error','secondary_errors','journal_close_error')),'No hidden failure record')
        sql=record['stages']['sql'];totals=sql['ledger'];expected=sum(x['native_frames'] for x in client['cases'])
        for key in ('charged_native_frames','execution_observed_native_frames','completed_native_frames'):
            need(totals[key]==root['accounting'][key]==host['budget'][key]==expected,'SQL/Root/host/client counters:'+key)
        need(expected==client['budget']['known_native_frames']==sql['history']['public_history_native_frames']==host['budget']['public_history_native_frames'],'Public/client/host history frames')
        need(totals['uncertain_charged_native_frames']==0 and totals['pending_reservation_rows']==0 and totals['uncheckpointed_reservation_rows']==0 and totals['settlement_sequence_is_complete'] and client['budget']['inflight_native_upper']==0,'No unresolved effect')
        need(all(host['budget'][k]==0 for k in ('uncertain_charged_native_frames','uncertain_reserved_native_frames','uncertain_settled_native_frames','uncheckpointed_settled_native_frames')),'No hidden host uncertainty')
        need(not host['budget'].get('durable_checkpoint_failed') and host['budget'].get('broker_close_errors')==[],'Host clean checkpoint/close')
        need(root['accounting']['uncertainty_retained'] is False and root['accounting']['uncertain_charged_native_frames']==0,'Root uncertainty')
        need(root['completion_accounting_validation']['actual_native_frames']==expected and root['accounting']['reservation_rows']==totals['rows'],'Root completion reconstruction')
        need(record['stages']['journal']['finished_cases']==2 and record['stages']['journal']['pending_effect_ceiling']==0 and record['stages']['journal']['known_native_frames_recomputed']==expected,'Journal/counters')
        return {'charged_native_frames':expected,'execution_observed_native_frames':expected,'completed_native_frames':expected,'uncertain_native_frames':0,'reservation_rows':totals['rows'],'known_process_group_empty':True,'outer_observed_lifetimes':len(outer['observed_lifetimes']),'terminal_complete':terminal['terminal_complete'],'protected_guards_unused':[100001801,100001802]}
    stage('reconciliation',reconcile)
    if not targeted:stage('registry_after',lambda:registry_hash(i))
    stage('inputs_stable_at_end',lambda:need(i.final_check() and read(args.inputs.resolve())==raw,'Input bytes changed during analysis') or True)
    record['inputs']=[{'role':k,**spec['files'][k],'bytes':len(b)} for k,b in i.raw.items()]
    record['status']='validated-finite-development-comparison' if not record['errors'] else 'analysis-failed-retained'
    with (args.output/'analysis.json').open('xb') as stream:stream.write(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False).encode()+b'\n')
    print(json.dumps({'status':record['status'],'errors':record['errors'],'comparisons':record['stages'].get('comparisons'),'reconciliation':record['stages'].get('reconciliation')}))
    if record['errors']:raise SystemExit(1)
if __name__=='__main__':main()
