"""Public game metadata supplement, not model/session event logs or execution."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOTS=[Path('/Users/mikaelhailu/dev/seaquest_counterexample_distillation/envs'),
       Path('/Users/mikaelhailu/dev/asterix_discovery/artifacts')]
PATTERN=re.compile(rb'(?<![0-9])100001(?:798|799|800|801|802)(?![0-9])')


def integers(value):
    if type(value) is int:return [value]
    if isinstance(value,list):return [n for row in value for n in integers(row)]
    if isinstance(value,dict):return [n for row in value.values() for n in integers(row)]
    return []


def seed_values(value):
    found=[]
    if isinstance(value,dict):
        for key,row in value.items():
            if 'seed' in key.lower() or key in ('probe','search','held_out'):found.extend(integers(row))
            else:found.extend(seed_values(row))
    elif isinstance(value,list):
        for row in value:found.extend(seed_values(row))
    return found


def main():
    result={'scope':'Only public game configuration, frozen panels and JSON game artifacts; no NPZ/image loading or raw learner/auth/session data.',
            'records':[],'effects':{'new_reservations':0,'native_frames':0,'runtime_imports':0}}
    for root in ROOTS:
        rows=[]
        for path in sorted(root.rglob('*.json')):
            if path.is_symlink():raise ValueError('Unexpected original game metadata symlink')
            raw=path.read_bytes();value=json.loads(raw)
            rows.append({'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
                         'explicit_seed_numbers':sorted(set(seed_values(value))),
                         'candidate_occurrences':[int(m.group()) for m in PATTERN.finditer(raw)]})
        result['records'].append({'root':str(root),'json_files':len(rows),'files':rows,
                                  'observed_explicit_seed_numbers':sorted({n for r in rows for n in r['explicit_seed_numbers']})})
    result['original_repository_status_after']={str(root.parent):subprocess.check_output(['git','-C',str(root.parent),'status','--porcelain'],text=True) for root in ROOTS}
    (HERE/'ORIGINAL_RECORDS.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'files':[r['json_files'] for r in result['records']],
                      'seed_sets':[r['observed_explicit_seed_numbers'] for r in result['records']],
                      'candidate_matches':sum(len(r['candidate_occurrences']) for group in result['records'] for r in group['files'])}))


if __name__=='__main__':main()
