"""Read-only startup audit; no gameplay, learner guidance or process changes."""
import datetime as dt
import hashlib,json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
MAIN=HERE.parents[3]
runs=json.loads((HERE/'launches.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
owned=[];rows=[]
for run in runs:
 root=Path(run['root']);s=json.loads((root/'private/status.json').read_text());life=json.loads((root/'lifecycle.json').read_text());pre=json.loads((root/'private/learner-python-preflight.json').read_text());launch=json.loads((root/'private/learner-launch.json').read_text())
 assert s['state']=='learning',s
 pids=[life['wrapper_pid'],life['supervisor_pid'],life['caffeinate_pid'],s['learner_pid']]
 for pid in pids:os.kill(pid,0)
 job=subprocess.check_output(['/bin/launchctl','print',f"gui/{os.getuid()}/{run['launchd_label']}"],text=True)
 assert 'state = running' in job
 assert len(pre['proof']['results'])==2 and all(x['denied_source_reads']==4 for x in pre['proof']['results'])
 assert launch['model']=='gpt-6.1-sol' and launch['reasoning_effort']=='xhigh'
 identity=json.loads((root/'planned-runtime.json').read_text());mismatches=[p for p,h in identity['files'].items() if sha(p)!=h];assert not mismatches
 events=root/'private/learner-events.jsonl';types={};commands=0;errors=[]
 if events.exists():
  for line in events.read_text().splitlines():
   try:e=json.loads(line)
   except ValueError:continue
   t=e.get('type');types[t]=types.get(t,0)+1
   item=e.get('item',{})
   if item.get('type')=='command_execution' and item.get('status')=='completed':commands+=1
   if t in ('error','turn.failed'):errors.append(e)
 assert not errors,errors
 row=dict(run_id=run['run_id'],game=run['game'],status=s,lifecycle=life,pids=pids,python_source_isolation=pre['proof']['results'],model=launch['model'],reasoning_effort=launch['reasoning_effort'],runtime_files_checked=len(identity['files']),runtime_mismatches=mismatches,event_types=types,completed_native_cli_commands=commands,errors=errors,launchd_running=True)
 rows.append(row);owned+=pids
ps=subprocess.check_output(['/bin/ps','-axo','pid,ppid,pri,nice,time,etime,state,comm'],text=True)
process_rows=[line for line in ps.splitlines()[1:] if int(line.split()[0]) in owned]
assert len(process_rows)==len(owned)
report=dict(at=dt.datetime.now(dt.timezone.utc).isoformat(),runs=rows,owned_processes=process_rows,priority_scope='Single startup PRI/nice/CPU snapshot; no continuous QoS or historical scheduling proof.',global_process_count=len(ps.splitlines())-1,new_diagnostic_frames=0)
(HERE/'startup-audit.json').write_text(json.dumps(report,indent=2)+'\n')
ledgerp=MAIN/'consolidation/CONSUMED_PANELS.json';ledger=json.loads(ledgerp.read_text());entry=ledger['v412_20m_three_additions_20261007'];entry.update(status='learning-final-panels-reserved',startup_audit_at=report['at'],startup_evidence=str(HERE.relative_to(MAIN))+'/startup-audit.json')
for row in rows:
 entry['runs'][row['run_id']].update(learning_started_at=row['status']['started_at'],learning_deadline=row['status']['learning_deadline'],learner_pid=row['status']['learner_pid'],panel_status='reserved-unused')
ledgerp.write_text(json.dumps(ledger,indent=2)+'\n')
print(json.dumps({'at':report['at'],'runs':[{'game':r['game'],'state':r['status']['state'],'start':r['status']['started_at'],'deadline':r['status']['learning_deadline'],'frames':r['status'].get('budget',{}).get('charged_native_frames'),'commands':r['completed_native_cli_commands']} for r in rows],'verified_owned_processes':len(process_rows)}))
