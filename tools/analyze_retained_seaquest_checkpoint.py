#!/usr/bin/env python3
"""Recompute retained finite Seaquest checkpoint records; no runtime imports."""
import argparse
import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess

DIAGNOSTIC = 'harness-seaquest-checkpoint-20261016'
PRODUCER = '7252985f8f1aefed375e8a0d30fd37a66ad246f0'
PUBLIC_KEYS = ('initial','prefix','suffix','observation','history','done')
COUNTERS = ('charged_native_frames','execution_observed_native_frames','completed_native_frames',
            'public_history_native_frames')
UNCERTAIN = ('uncertain_reserved_native_frames','uncertain_settled_native_frames',
             'uncheckpointed_settled_native_frames','uncertain_charged_native_frames')
PREFIX = [1,3,3,0,4,4,0,1]
SUFFIX = [2,0,5,0,3,4,0,0]


def sha(raw): return hashlib.sha256(raw).hexdigest()
def encoded(value): return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def require(value,message):
    if not value: raise ValueError(message)


def fingerprint(state):
    require(set(state) == {'tree_structure','leaves','sha256'}, 'Fingerprint schema')
    require(len(state['leaves']) == 33, 'Expected retained Seaquest PyTree leaf count')
    paths=[]
    for leaf in state['leaves']:
        require(set(leaf) == {'path','dtype','shape','weak_type','sha256'}, 'Value-free leaf fields')
        require(re.fullmatch('[0-9a-f]{64}',leaf['sha256']) is not None, 'Leaf digest')
        paths.append(leaf['path'])
    require(len(set(paths)) == len(paths), 'Distinct private leaf paths')
    require(sha(encoded({key:state[key] for key in ('tree_structure','leaves')})) == state['sha256'],
            'Recomputed PyTree record digest')
    return state['sha256']


def accounting(stage,frames,decisions):
    require(all(stage['budget'][key] == frames for key in COUNTERS), 'Stage cost counters')
    require(all(stage['budget'][key] == 0 for key in UNCERTAIN), 'Stage uncertain cost')
    require((stage['runtime_frames'],stage['runtime_decisions'],stage['history_rows']) ==
            (frames,decisions,decisions+1), 'Stage runtime/history counts')
    require(all(stage['budget']['development_folds'][name]['folds_consumed'] == 0
                for name in ('validation-a','validation-b')), 'Protected consumption')
    require(len(stage['sessions']) == 1, 'Exactly one live session')
    session=next(iter(stage['sessions'].values()))
    require(session['depth'] == decisions and not session['terminated'] and not session['truncated'],
            'Live finite session depth/end flags')
    fingerprint(session['state'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    require(not args.output.exists(),'Fresh retained-analysis directory')
    root=Path(__file__).resolve().parents[1]
    source=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    require(not subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip(),
            'Committed clean analysis source')
    require(Path(__file__).read_bytes() == subprocess.check_output(['git','-C',str(root),'show',
            source+':tools/analyze_retained_seaquest_checkpoint.py']), 'Tracked analyzer source')
    inventory={}; buffers={}
    def read(path):
        path=Path(path); raw=path.read_bytes(); key=str(path.resolve())
        if key in buffers: require(buffers[key] == raw,'Input changed during analysis: '+key)
        else: buffers[key]=raw
        inventory[key]={'bytes':len(raw),'sha256':sha(raw)}
        return json.loads(raw)
    def retained(relative): return read(args.raw/relative)
    claim=retained('frozen-inputs01/ROOT_CLAIM.json')
    require(claim['diagnostic_id'] == DIAGNOSTIC and claim['source_commit'] == PRODUCER,'Selected diagnostic/source')
    seals={}
    for key in ('binding','reservation','root_intent','runtime_freeze','main_ledger',
                'probe','wrapper','loading_helper'):
        item=claim[key]; path=Path(item['path']); raw=path.read_bytes()
        require(sha(raw) == item['sha256'],'Current final seal: '+key)
        buffers[str(path.resolve())]=raw
        inventory[str(path.resolve())]={'bytes':len(raw),'sha256':sha(raw)}
        seals[key]={'sha256':sha(raw),'bytes':len(raw),'unchanged':True}
    binding=read(claim['binding']['path']); reservation=read(claim['reservation']['path'])
    registry=read(claim['shared_registry']['path']); ledger=read(claim['main_ledger']['path'])
    claimed=retained('frozen-inputs01/CLAIMED_REGISTRY.json')
    claimed_path=str((args.raw/'frozen-inputs01/CLAIMED_REGISTRY.json').resolve())
    require(sha(buffers[claimed_path]) == claim['shared_registry']['sha256'],'Exact claimed registry snapshot')
    terminal=retained('frozen-inputs01/REGISTRY_TERMINAL_SYNC.json')
    registry_sha=inventory[str(Path(claim['shared_registry']['path']).resolve())]['sha256']
    require(terminal['registry_before_sha256'] == claim['shared_registry']['sha256'] and
            terminal['registry_after_sha256'] == registry_sha and terminal['status'] == 'consumed-terminal' and
            terminal['actual_native_frames'] == 128 and terminal['uncertain_native_frames'] == 0 and
            terminal['protected_reserved_unused_seeds'] == [100001804,100001805], 'Declared Root terminal registry transition')
    require(len(registry['runs']) == len(claimed['runs']) == terminal['run_count'] == 147 and
            registry['next_seed'] == claimed['next_seed'] == terminal['next_seed'] == 100001806,
            'No new allocation in terminal transition')
    require({k:v for k,v in registry['runs'].items() if k!=DIAGNOSTIC} ==
            {k:v for k,v in claimed['runs'].items() if k!=DIAGNOSTIC}, 'Unrelated registry runs unchanged')
    seals['shared_registry']={'claimed_sha256':claim['shared_registry']['sha256'],
        'terminal_sha256':registry_sha,'intentional_root_terminal_transition':True}
    selected=claimed['runs'][DIAGNOSTIC]
    require(selected['state'] == 'consumed-before-attempt' and
            selected['protected_reserved_unused_seeds'] == [100001804,100001805], 'Registry preterminal claim/protection')
    ledger_entry=ledger['harness_seaquest_checkpoint_20261016']
    require(ledger_entry['status'] == 'reserved-unused' and
            ledger_entry['protected_seeds_reserved_unused'] == [100001804,100001805], 'Main preterminal reservation/protection')
    require(binding['prefix'] == reservation['prefix'] == PREFIX and binding['suffix'] == reservation['suffix'] == SUFFIX,
            'Predeclared fixed actions')
    require(binding['maximum_actual_native_frames'] == reservation['max_native_frames'] == 128 and
            binding['frames_per_arm'] == 64 and binding['seed'] == 100001803 and
            binding['intentional_exploration_seed_reuse'] is True,'Frozen native pair budget/reuse')
    wrapper=retained('execution01.wrapper-report.json'); attempt=retained('execution01.attempt.json')
    probe=retained('execution01/probe-result.json')
    require(wrapper['status'] == wrapper['probe_status'] == probe['status'] == 'completed','Completed outer/probe')
    require(wrapper['identity'] == attempt['identity'] and wrapper['claim'] == attempt['claim'],'Wrapper invocation identity')
    require(wrapper['claim']['sha256'] == inventory[str((args.raw/'frozen-inputs01/ROOT_CLAIM.json').resolve())]['sha256'],
            'Wrapper exact Root claim')
    require([(g.get('arm'),g['phase']) for g in wrapper['gates']] ==
            [('reference','before-arm'),('crash-resume','before-arm'),(None,'after-run')], 'Both arm gates and post gate')
    require(all(g['receipt']['status'] == 'passed' and g['receipt']['gameframes'] == 0 and
                g['receipt']['runtime_imports'] == 0 for g in wrapper['gates']), 'Byte-only wrapper gate receipts')
    source_root=Path(reservation['source_root'])
    require(binding['source_files'] == probe['source_files'],'Bound producer source list')
    for relative,expected in binding['source_files'].items():
        actual=(source_root/relative).read_bytes()
        require(sha(actual) == expected and actual == subprocess.check_output(
            ['git','-C',str(source_root),'show',PRODUCER+':'+relative]), 'Actual/pinned producer bytes: '+relative)
    arms={}; cleanup=[]; cost_total=0
    for arm in ('reference','crash-resume'):
        result=retained('execution01/'+arm+'/result.json'); arms[arm]=result
        require(result['status'] == 'completed' and result['actual_game_frames'] == 64 and
                result['toy_only'] is False and result['synthetic_units'] == 0,'Actual native arm completion')
        config=retained('execution01/'+arm+'/config.json')
        require(config['deadline'] == result['deadline'] and config['seed'] == 100001803 and
                config['prefix'] == PREFIX and config['suffix'] == SUFFIX,'Unchanged arm invocation/deadline')
        for stage,filename,frames,decisions in (('prefix','prefix-committed.json',32,8),
                ('suffix','suffix-committed.json',64,16)):
            snapshot=retained('execution01/'+arm+'/private/'+filename)
            require(result[stage] == snapshot,'Embedded/standalone committed snapshot: '+stage)
            accounting(snapshot,frames,decisions)
            require(snapshot['deadline'] == result['deadline'],'Stage deadline remains original')
        prefix=result['prefix']; replay=result['replay']; suffix=result['suffix']
        accounting(replay,32,8)
        for key in ('sessions','reservation_rows','runtime_frames','runtime_decisions','history_rows','deadline'):
            require(replay[key] == prefix[key],'Reply replay had an effect: '+key)
        rid=prefix['request_id']; original=next(x for x in prefix['receipts'] if x['id'] == rid)
        require(original['state'] == 'completed' and original['response']['ok'] is True and
                next(x for x in replay['receipts'] if x['id'] == rid) == original,'Exact same RID receipt replay')
        if arm == 'crash-resume':
            restored=retained('execution01/'+arm+'/private/resumed.json')
            require(result['restored'] == restored,'Standalone restored snapshot')
            accounting(restored,32,8)
            for key in ('sessions','reservation_rows','runtime_frames','runtime_decisions','history_rows','deadline','receipts'):
                require(restored[key] == prefix[key],'Restored committed prefix differs: '+key)
            require(result['hardkill']['signal'] == 'SIGKILL' and result['hardkill']['returncode'] == -9,
                    'Actual hardkill record')
        sid=next(iter(prefix['sessions'])); ps=prefix['sessions'][sid]; ss=suffix['sessions'][sid]
        require(ps['branch'] == ss['branch'] and set(suffix['sessions']) == {sid},'Original session/branch continued')
        public=result['public']; recorded_public=retained('execution01/'+arm+'/capsule/client-result.json')
        require(public == recorded_public and public['session'] == sid and public['done'] is False,'Entire recorded public result')
        prefix_public=retained('execution01/'+arm+'/capsule/client-prefix.json')
        require(prefix_public['session'] == sid and prefix_public['history'] == ps['branch']+':8' and
                prefix_public['rows'] == public['prefix'] and prefix_public['initial'] == public['initial'] and
                prefix_public['observation'] == public['prefix'][-1]['next_observation'] and
                prefix_public['done'] is False,'Exact public prefix/session/branch')
        rows=public['prefix']+public['suffix']
        require(len(rows) == 16 and [r['action'] for r in rows] == PREFIX+SUFFIX,'All sixteen executed actions')
        require(public['history'][0] == {'index':0,'initial_observation':public['initial']} and
                len(public['history']) == 17,'Initial public history record')
        observation=public['initial']
        for index,row in enumerate(rows,1):
            require(row['observation'] == observation and row['next_observation']['episode_step'] == index and
                    row['native_frames'] == 4 and row['episode_native_frames'] == index*4 and
                    row['terminated'] is False and row['truncated'] is False and row['termination_reason'] is None,
                    'Public transition/accounting chain')
            require(public['history'][index] == {'index':index,**row},'Whole public history transition')
            observation=row['next_observation']
        require(public['observation'] == observation,'Final public successor')
        require(sum(r['native_frames'] for r in rows) == 64,'Independent public frame sum')
        for key in COUNTERS: require(public['status'][key] == 64,'Final public cost: '+key)
        for key in UNCERTAIN: require(public['status'][key] == 0,'Final public uncertainty')
        final=retained('execution01/'+arm+'/private/final.json'); accounting(final,64,16)
        require(final['sessions'] == suffix['sessions'] and final['reservation_rows'] == suffix['reservation_rows'] and
                final['deadline'] == result['deadline'],'Final committed session/cost/deadline')
        dbpath=args.raw/'execution01'/arm/'private/budget-ledger.sqlite'
        dbraw=dbpath.read_bytes(); inventory[str(dbpath.resolve())]={'bytes':len(dbraw),'sha256':sha(dbraw)}
        db=sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
        try: ledger_rows=[list(row) for row in db.execute(
            'SELECT id,request,frames,charged,used,state,settle_sequence,checkpointed FROM reservations ORDER BY id')]
        finally: db.close()
        require(ledger_rows == suffix['reservation_rows'] and len(ledger_rows) == 2,'Read-only budget DB reservations')
        require(all(row[2:6] == [32,32,32,'settled'] and row[7] == 1 for row in ledger_rows) and
                sorted(row[6] for row in ledger_rows) == [1,2], 'Exactly two settled/checkpointed effects, no replay cost')
        require(dbpath.read_bytes() == dbraw,'Read-only SQLite left bytes unchanged')
        require(sum(row[3] for row in ledger_rows) == sum(row[4] for row in ledger_rows) == 64,'Independent SQLite costs')
        require(result['known_root_closure_verified'] is True and len(result['cleanup']) == (2 if arm=='reference' else 3),
                'Known-root terminal evidence')
        require(all(set(row) == {'pid','returncode'} and row['returncode'] in (0,-9) for row in result['cleanup']),
                'All known own roots waited/reaped')
        cleanup+=result['cleanup']; cost_total+=64
    a,b=(arms[key] for key in ('reference','crash-resume'))
    require(all(a['public'][key] == b['public'][key] for key in PUBLIC_KEYS),'All public game fields cross-arm')
    require(all(next(iter(a[stage]['sessions'].values()))['state'] == next(iter(b[stage]['sessions'].values()))['state']
                for stage in ('prefix','suffix')), 'Entire private prefix/suffix fingerprints cross-arm')
    require(len({x['pid'] for x in cleanup}) == 5 and sum(x['returncode']==-9 for x in cleanup)==1,'Five distinct reaped known roots')
    require(cost_total == probe['actual_game_frames'] == 128 and probe['synthetic_units'] == 0 and probe['toy_only'] is False,
            'Exact independent total native cost')
    # Byte stability check after reading. Root may settle these global files only
    # after this finite snapshot; this analyzer never writes their state.
    for path,raw in buffers.items(): require(Path(path).read_bytes() == raw,'Post-analysis retained/live drift: '+path)
    report={'status':'verified-scoped','diagnostic_id':DIAGNOSTIC,'analysis_source_commit':source,
        'analyzed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'producer_source_commit':PRODUCER,'wrapper_source_commit':claim['wrapper']['source_commit'],
        'actual_native_frames':128,'new_native_frames_from_analysis':0,'runtime_imports':0,'registry_writes':0,
        'per_arm':{name:{'frames':64,'decisions':16,'history_rows':17,'prefix_frames':32,'prefix_decisions':8,
            'prefix_history_rows':9,'public_return':sum(row['reward'] for row in value['public']['prefix']+value['public']['suffix']),
            'public_game_sha256':sha(encoded({key:value['public'][key] for key in PUBLIC_KEYS})),
            'prefix_state_sha256':next(iter(value['prefix']['sessions'].values()))['state']['sha256'],
            'suffix_state_sha256':next(iter(value['suffix']['sessions'].values()))['state']['sha256'],
            'protected_calls':0,'cleanup':value['cleanup']} for name,value in arms.items()},
        'checks':{'same_rid_receipt_replay':True,'restored_session_branch_reservations_deadline_pytree':True,
            'replay_cost_or_state_effect':False,'all_public_game_fields_equal':True,'private_prefix_suffix_equal':True,
            'read_only_budget_sqlite_recomputed':True,'protected_consumption':0,'known_roots_reaped':5,
            'two_before_arm_and_one_post_byte_gates':True,'final_live_seals_unchanged':seals},
        'raw_inventory':inventory,
        'limitations':['One fixed scripted prefix/checkpoint/suffix on one intentionally shared development seed.',
            'Private comparison uses recorded structure/dtype/shape/leaf-byte fingerprints, not imported/restored pickle state.',
            'Finite committed-prefix checkpoint only; no native-CLI+game, arbitrary interruption, full O17 or unknown-lineage closure proof.',
        'Frozen claim and unchanged Main/reservation are distinguished from the explicit Root-only terminal registry transition.']}
    args.output.mkdir(parents=True,exist_ok=False)
    evidence=args.output/'evidence'; evidence.mkdir()
    selected=['execution01.wrapper-report.json','execution01.attempt.json','execution01/probe-result.json',
              'execution01/reference/result.json','execution01/crash-resume/result.json',
              'frozen-inputs01/ROOT_CLAIM.json','frozen-inputs01/binding.json','frozen-inputs01/reservation.json']
    for relative in selected:
        path=(args.raw/relative).resolve(); raw=buffers[str(path)]
        (evidence/(relative.replace('/','--')+'.gz')).write_bytes(gzip.compress(raw,mtime=0))
    (args.output/'analysis.json').write_text(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'status':report['status'],'actual_native_frames':128,'new_native_frames':0,
                      'analysis_source_commit':source,'output':str(args.output/'analysis.json')}))


if __name__ == '__main__': main()
