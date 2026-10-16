#!/usr/bin/env python3
"""Verify portable retained records; no runtime or pickle imports."""
import gzip
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_bytes())
for name,expected in manifest['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == expected,name
analysis=json.loads((root/'analysis.json').read_bytes())
assert analysis['status'] == 'verified-scoped' and analysis['actual_native_frames'] == 128
assert analysis['new_native_frames_from_analysis'] == analysis['runtime_imports'] == analysis['registry_writes'] == 0
raw=analysis['raw_inventory']
for name,original in manifest['compressed_originals'].items():
    data=gzip.decompress((root/name).read_bytes())
    assert len(data) == raw[original]['bytes']
    assert hashlib.sha256(data).hexdigest() == raw[original]['sha256']
    json.loads(data)
assert analysis['checks']['known_roots_reaped'] == 5
assert analysis['checks']['protected_consumption'] == 0
assert analysis['checks']['replay_cost_or_state_effect'] is False
a,b=(analysis['per_arm'][name] for name in ('reference','crash-resume'))
assert a['public_game_sha256'] == b['public_game_sha256']
assert a['prefix_state_sha256'] == b['prefix_state_sha256']
assert a['suffix_state_sha256'] == b['suffix_state_sha256']
assert a['prefix_state_sha256'] != a['suffix_state_sha256']
print(json.dumps({'status':'passed','files':len(manifest['files']),
    'compressed_originals':len(manifest['compressed_originals']),'actual_native_frames':128,'new_frames':0}))
