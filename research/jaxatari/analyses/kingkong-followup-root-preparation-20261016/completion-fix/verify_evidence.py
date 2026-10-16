#!/usr/bin/env python3
"""Verify retained metadata bytes only; never rerun the qualification."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
manifest=json.loads((here/'manifest.json').read_bytes())
for name,expected in manifest['files'].items():
    raw=(here/name).read_bytes()
    assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],name
q=json.loads((here/'QUALIFICATION.json').read_bytes())
assert q['status']=='passed' and q['source_commit']==manifest['source_commit']
assert len(q['accepted'])==2 and len(q['rejected'])==7
assert all(q[key]==0 for key in ('actual_native_frames','actual_toy_frames','actual_native_resets',
    'workers','model_requests','registry_writes','reservations_created','authority_files_created'))
assert q['authentication_imported'] is False
print(json.dumps({'status':'passed','source_commit':manifest['source_commit'],'files':len(manifest['files']),
    'accepted_metadata_cases':2,'rejected_metadata_cases':7,'actual_native_frames':0}))
