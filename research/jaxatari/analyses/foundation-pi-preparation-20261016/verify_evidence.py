#!/usr/bin/env python3
"""Hash/read retained metadata only; no SDK, Broker or test invocation."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
manifest=json.loads((here/'MANIFEST.json').read_bytes())
for name,expected in manifest['files'].items():
    raw=(here/name).read_bytes()
    assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],name
q=json.loads((here/'QUALIFICATION.json').read_bytes())
assert q['status']=='passed' and q['source_commit']==manifest['source_commit']
assert all(q[key]==0 for key in ('actual_native_frames','actual_toy_units','actual_sdk_calls',
    'cli_or_worker_launches','model_or_provider_requests','auth_inspections_or_imports','registry_writes','reservations'))
e=json.loads((here/'PUBLIC_EXPORT_HASHES.json').read_bytes())['exports']
assert e['pi-empty']==e['codex-empty'] and len(e['pi-empty'])==6
assert q['source_comparison']['unchanged_base_files']==136
print(json.dumps({'status':'passed','source_commit':q['source_commit'],'files':len(manifest['files']),
    'public_files_per_export':6,'actual_sdk_calls':0,'actual_native_frames':0}))
