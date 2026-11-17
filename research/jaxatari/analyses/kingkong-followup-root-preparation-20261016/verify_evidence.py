#!/usr/bin/env python3
"""Read-only hash and metadata verification; never imports Root/runtime code."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent
m=json.loads((root/'manifest.json').read_bytes())
for name,expected in m['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name
q=json.loads((root/'evidence/QUALIFICATION.json').read_bytes())
assert q['status']=='passed' and q['source_commit']==m['source_commit']
for key in ('actual_native_frames','actual_native_resets','actual_toy_frames','workers','model_requests',
            'registry_writes','reservations_created','authority_files_created'):
    assert q[key]==0,key
assert q['authentication_imported'] is False
assert q['source_bridge_metadata']['foundation_files']==138
assert q['source_bridge_metadata']['phases']==['original-policy-A','original-policy-B']
assert q['source_bridge_metadata']['maximum_native_frames']==8192
assert len(q['checks']['old_outer_os_function_asts_identical'])==5
assert all(value is True for key,value in q['checks'].items() if key!='old_outer_os_function_asts_identical')
print(json.dumps({'status':'passed','source_commit':q['source_commit'],'files':len(m['files']),
                  'actual_native_frames':0,'authority_files_created':0}))
