#!/usr/bin/env python3
"""Finite study queue with exact reserved pins and optional inherited monitoring.

Plans remain run-state inputs; this module creates no reservations or checkouts.
Existing processes are only inspected, never signaled or restarted.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from .installation import resolve_source, framework_environment

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

def write(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)

def read(path):
    if path.exists():return json.loads(path.read_text())
    zipped=Path(str(path)+'.gz')
    return json.loads(gzip.open(zipped,'rt').read()) if zipped.exists() else None

def resources(run,elapsed):
    frozen=read(run/'private/frozen/freeze.json') or {}
    budget=frozen.get('learning_budget',{})
    result=read(run/'private/result.json') or {}
    events=run/'private/learner-events.jsonl'
    usage=[];completed=False;parse_errors=0
    selected=events if events.exists() else Path(str(events)+'.gz')
    if selected.exists():
        opener=gzip.open if selected.suffix=='.gz' else open
        with opener(selected,'rt') as stream:
            for line in stream:
                try:event=json.loads(line)
                except (ValueError,UnicodeError):parse_errors+=1;continue
                if event.get('type')=='turn.completed':
                    completed=True
                    if isinstance(event.get('usage'),dict):usage.append(event['usage'])
    totals={}
    for item in usage:
        for key,value in item.items():
            if type(value) in (int,float):totals[key]=totals.get(key,0)+value
    return {'schema':'experiment-design-resources-v1','recorded_at':now(),
        'wall_seconds_including_prepare_and_final':elapsed,
        'learning_budget':budget,'native_usage_totals':totals,
        'usage_records':len(usage),'usage_parse_errors':parse_errors,
        'native_turn_completed':completed,
        'usage_scope':'Native turn.completed usage; unavailable or incomplete for interrupted/unreported turns. No monetary inference.',
        'final_native_frames':sum(row.get('native_frames',0) for row in result.get('episodes',[]) if type(row.get('native_frames',0)) is int),
        'final_records':len(result.get('episodes',[])),
        'supplemental_development_native_frames':sum(r.get('native_frames',0) for r in result.get('development_seed_diagnostic',{}).get('episodes',[])),
        'outcome_source':'private/result.json; no score-based queue decisions'}


def inherited_running(pid, run):
    """Read process identity; never signal or restart an inherited learner."""
    status=subprocess.run(['ps','-p',str(pid),'-o','stat=,command='],capture_output=True,text=True)
    output=status.stdout.strip()
    if status.returncode or not output or output.split()[0].startswith('Z'):
        return False
    if str(run) not in output:
        raise RuntimeError('Inherited PID identity changed before a terminal receipt')
    return True


def monitor_inherited(plan, state, study):
    pending=[r for r in state['runs'] if r['state']=='running']
    while pending:
        for row in list(pending):
            run=Path(plan['runs'][row['run_id']]['path'])
            if inherited_running(row['pid'],run):
                continue
            # execute_registered publishes this after owned close at the run root.
            report=read(run/'terminal-report.json')
            if report is None:
                raise RuntimeError('Inherited process ended without terminal closure receipt')
            success=(report.get('lifecycle',{}).get('status')=='completed'
                     and report['lifecycle'].get('owned_close_succeeded') is True
                     and report.get('reporting_status')=='completed')
            row.update(state='completed' if success else 'failed',returncode=None,finished_at=now(),
                       completion_evidence='Owned process ended and terminal-report.json inspected; original exit code unavailable')
            elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(row['started_at'])).total_seconds()
            write(study/(row['run_id']+'-resources.json'),resources(run,elapsed))
            pending.remove(row);write(study/'queue-status.json',state)
        if pending:time.sleep(5)
    return all(r['state']=='completed' for r in state['runs'])

def main(argv=None, *, adopt_inherited=False):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adopt-inherited',action='store_true',default=adopt_inherited)
    parser.add_argument('plan',type=Path);args=parser.parse_args(argv)
    plan_path=args.plan.resolve();plan=json.loads(plan_path.read_text())
    root=Path(plan['installation']);study=plan_path.parent
    framework_environment(root, packaged=True)  # Reject conflicting inherited authority before effects.
    lock=study/'queue.lock'
    import fcntl
    with lock.open('a') as owned:
        fcntl.flock(owned,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (study/'queue-status.json').exists():raise RuntimeError('Queue already attempted; no implicit resume/retry')
        route=json.loads((root/'.local/jaxatari/run-storage-routing.json').read_text())
        for entry in plan['runs'].values():
            if route['supported_sources'][entry['family']]['commit'] != entry['source_commit']:
                raise RuntimeError('Study source route changed')
        schema = 'seedbreadth-access-amended-queue-v1' if args.adopt_inherited else 'seedbreadth-access-queue-v1'
        state={'schema':schema,'state':'running','pid':os.getpid(),'started_at':now(),'runs':[]}
        if args.adopt_inherited:
            assert all(e['game'] in ('seaquest','frostbite','mspacman') for e in plan['runs'].values())
            state['runs']=[dict(r, inherited=True) for r in plan['inherited_records']]
        write(study/'queue-status.json',state)
        if args.adopt_inherited:
            try:
                inherited_success = monitor_inherited(plan,state,study)
            except Exception as error:
                state.update(state='stopped_inherited_monitor_error',error=str(error),finished_at=now());write(study/'queue-status.json',state);return
            if not inherited_success:
                state.update(state='stopped_after_inherited_failure',finished_at=now());write(study/'queue-status.json',state);return
        for pair in plan['pairs']:
            if shutil.disk_usage(root).free < 4*1024**3:
                state.update(state='stopped_disk_floor',finished_at=now());write(study/'queue-status.json',state);return
            children=[]
            for run_id in pair:
                entry=plan['runs'][run_id];run=Path(entry['path'])
                reservation=json.loads((run/'reservation.json').read_text())
                if hashlib.sha256((run/'reservation.json').read_bytes()).hexdigest()!=entry['reservation_sha256']:
                    raise RuntimeError('Reservation drift')
                if reservation['source_commit']!=entry['source_commit'] or (run/'private').exists() or (run/'capsule').exists():
                    raise RuntimeError('Run source/ownership already attempted')
                selected = route['supported_sources'][entry['family']]
                try:
                    source, _ = resolve_source(root, selected)
                except (OSError, ValueError, subprocess.CalledProcessError) as error:
                    state.update(state='stopped_preflight_failure',failed_run=run_id,
                        preflight_error=str(error)[-3000:],finished_at=now())
                    write(study/'queue-status.json',state);return
                environment = framework_environment(root, packaged='package_path' in selected)
                check=[plan['python'],'-B','-c',
                    'import sys; sys.path.insert(0,sys.argv[1]); from jaxatari_harness.preparation import load_reserved; load_reserved(sys.argv[2])',
                    str(source/'src'),str(run)]
                checked=subprocess.run(check,cwd=source,capture_output=True,text=True,env=environment)
                if checked.returncode:
                    state.update(state='stopped_preflight_failure',failed_run=run_id,preflight_error=checked.stderr[-3000:],finished_at=now())
                    write(study/'queue-status.json',state);return
                command=[plan['python'],str(root/'tools/run_scaffold.py'),entry['family'],'execute',str(run)]
                log=(study/(run_id+'.log')).open('xb')
                before=time.monotonic()
                try:child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,cwd=root,env=environment,start_new_session=True)
                finally:log.close()
                record={'run_id':run_id,'state':'running','pid':child.pid,'started_at':now(),'command':command}
                state['runs'].append(record);children.append((child,record,run,before))
                write(study/'queue-status.json',state)
            while children:
                for item in list(children):
                    child,record,run,before=item
                    code=child.poll()
                    if code is None:continue
                    record.update(state='completed' if code==0 else 'failed',returncode=code,finished_at=now())
                    write(study/(record['run_id']+'-resources.json'),resources(run,time.monotonic()-before))
                    children.remove(item);write(study/'queue-status.json',state)
                if children:time.sleep(5)
            # A failed attempt is retained. Do not silently dispatch later pairs
            # under an unexamined potentially shared implementation fault.
            if any(row['state']=='failed' for row in state['runs']):
                state.update(state='stopped_after_failure',finished_at=now());write(study/'queue-status.json',state);return
        state.update(state='completed',finished_at=now());write(study/'queue-status.json',state)

if __name__=='__main__':main()
