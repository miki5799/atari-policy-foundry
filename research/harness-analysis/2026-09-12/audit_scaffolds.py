"""Read-only source and historical event audit. No games, model calls or auth reads."""
from pathlib import Path
import collections
import gzip
import hashlib
import json
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
manifest=[]
for label,ref in [('v2','jaxatari-scaffold-v2'),('v4','mspacman-v4-replicate-20260911'),
                  ('v42','jaxatari-scaffold-v4.2'),('v52','jaxatari-scaffold-v5.2')]:
    commit=subprocess.check_output(['git','rev-parse',ref],cwd=ROOT,text=True).strip()
    for file in ['common/supervisor.py','common/learner_runtime.py','common/broker.py',
                 'template/lab.py','template/environment.py','template/RUN.md','template/TOOLS.md']:
        source='research/jaxatari/scaffolds/'+file
        proc=subprocess.run(['git','show',f'{commit}:{source}'],cwd=ROOT,capture_output=True)
        if proc.returncode:
            manifest.append(dict(ref=ref,commit=commit,path=source,absent=True)); continue
        dest=HERE/'sources/scaffolds'/label/file
        dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(proc.stdout)
        manifest.append(dict(ref=ref,commit=commit,path=source,copy=str(dest.relative_to(HERE)),
                             sha256=hashlib.sha256(proc.stdout).hexdigest()))

runs=[('mspacman-v4-replicate-20260911','jaxatari-mspacman-v4-sol-xhigh-20260911-02'),
      ('frostbite-v4.2','jaxatari-frostbite-v42-sol-xhigh-20260911-01'),
      ('mspacman-v5.2','jaxatari-mspacman-v52-sol-high-20260908-01')]
audits=[]
for branch,run in runs:
    private=ROOT/'.local/jaxatari/worktrees'/branch/'.local/jaxatari/runs'/run/'private'
    launch=json.loads((private/'learner-launch.json').read_text())
    counts=collections.Counter(); completed=collections.Counter(); output_chars=[]; usage=[]
    tool_errors=0; shell_exit_codes=collections.Counter(); event_keys=set(); examples={}; missing_commands=[]; errors=[]
    archive=private/'learner-events.jsonl.gz'
    with gzip.open(archive,'rt') as stream:
        for line in stream:
            event=json.loads(line); et=event.get('type','<missing>'); counts[et]+=1
            event_keys.update(event)
            if et=='error': errors.append(event)
            if et=='turn.completed': usage.append(event.get('usage'))
            item=event.get('item') or {}
            if et=='item.completed':
                kind=item.get('type','<missing>'); completed[kind]+=1
                examples.setdefault(kind,sorted(item.keys()))
                if kind=='command_execution':
                    shell_exit_codes[str(item.get('exit_code'))]+=1
                    output_chars.append(len(item.get('aggregated_output','')))
                    if item.get('exit_code')==127:
                        missing_commands.append({'command':item.get('command'), 'output':item.get('aggregated_output')})
                if item.get('status')=='failed':tool_errors+=1
    training_counts=collections.Counter(); failures=[]
    for line in (private/'training-events.jsonl').open():
        event=json.loads(line); training_counts[event.get('type','<missing>')]+=1
        if event.get('type')=='request_failed': failures.append(event.get('error'))
    audit=dict(run_id=run,branch=branch,launch_command=launch['command'],
       launch_prompt=launch['prompt'],cli_sha256=launch.get('cli_sha256'),
       model=launch.get('model'),reasoning_effort=launch.get('reasoning_effort'),
       archive_path=str(archive),archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
       events=dict(counts),completed_item_types=dict(completed),item_schema_keys=examples,
       failed_completed_items=tool_errors,shell_exit_codes=dict(shell_exit_codes),
       missing_command_errors=missing_commands,
       cli_error_events=errors,
       shell_output_chars=dict(total=sum(output_chars),maximum=max(output_chars,default=0),count=len(output_chars)),
       terminal_usage=usage,training_events=dict(training_counts),training_request_failures=failures,
       limits='Retained exec JSON is a projection, not full request/prompt/context trace. No causal attribution from counts.')
    audits.append(audit)
(HERE/'scaffold-sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
(HERE/'historical-event-audit.json').write_text(json.dumps(audits,indent=2)+'\n')
print(json.dumps([{k:v for k,v in a.items() if k in ['run_id','cli_sha256','events','completed_item_types','shell_exit_codes','shell_output_chars','terminal_usage','training_request_failures']} for a in audits],indent=2))
