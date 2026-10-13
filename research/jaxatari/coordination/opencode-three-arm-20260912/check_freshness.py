"""Read-only pre-reservation audit; no environment or model execution."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
OUT = Path(__file__).parent
PATTERN = r'(?<![0-9])(?:15[012]00(?:0[0-9]|1[0-9])|153000[012])(?![0-9])'
rx = re.compile(PATTERN)
roots = [ROOT, Path('/Users/mikaelhailu/dev/_atari_foundry_worktrees'),
         Path('/Users/mikaelhailu/dev/seaquest_counterexample_distillation'),
         Path('/Users/mikaelhailu/dev/asterix_discovery')]
records, matches = [], []
names = {'config.json', 'run-config.json', 'reservation.json', 'panels.json',
         'CONSUMED_PANELS.json', 'result.json', 'final-panel-consumption.json'}
skip = {'.git', 'node_modules', 'venv', '.venv', '__pycache__', 'harness-analysis',
        'upstream', 'site-packages', 'sources', 'opencode-three-arm-20260912'}
for root in roots:
    if not root.exists():
        continue
    for directory, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith('mspacman-opencode-')]
        for name in files:
            if name not in names:
                continue
            p = Path(directory)/name
            data = p.read_bytes()
            records.append({'path':str(p), 'sha256':hashlib.sha256(data).hexdigest()})
            found = rx.findall(data.decode(errors='replace'))
            if found:
                matches.append({'path':str(p), 'matches':sorted(set(found))})
histories = []
for root in [ROOT, roots[2], roots[3]]:
    if not (root/'.git').exists():
        continue
    # Extended regex for Git's history search, independent of Python lookarounds.
    pattern = '15[012]00(0[0-9]|1[0-9])|153000[012]'
    cmd = ['git','log','--all','--format=%H','-G',pattern,'--',
           'consolidation','research','envs','*.md','*.json']
    proc = subprocess.run(cmd,cwd=root,capture_output=True,text=True,check=True)
    histories.append({'root':str(root),'matching_commits':proc.stdout.splitlines()})
report = {'pattern':PATTERN,'metadata_records':records,'matches':matches,
          'reachable_histories':histories,
          'limitation':'No matching retained record does not prove absence of unrecorded external use. Run before adding current reservations.'}
(OUT/'freshness.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'records':len(records),'matches':matches,'histories':histories},indent=2))
if matches or any(h['matching_commits'] for h in histories):
    raise SystemExit('Review matches before reservation')
