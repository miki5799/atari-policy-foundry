#!/usr/bin/env python3
"""Read only retained metadata; never imports the client or a runtime."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_bytes())
for name,expected in manifest['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == expected,name
qualification=json.loads((root/'evidence/qualification.json').read_bytes())
assert qualification['status'] == 'passed'
assert qualification['source_commit'] == manifest['source_commit']
assert qualification['old_case_collector_called'] is False
for key in ('actual_native_frames','actual_toy_frames','actual_native_resets','policy_workers','model_requests','reservations_created'):
    assert qualification[key] == 0,key
assert qualification['authentication_imported'] is False and qualification['authority_created'] is False
assert qualification['source_comparison']['foundation_git_blob_records_identical'] == 138
complete=json.loads((root/'evidence/metadata-complete-result.json').read_bytes())
failed=json.loads((root/'evidence/metadata-failed-result.json').read_bytes())
assert complete['status'] == 'completed' and complete['missing_cases'] == []
assert [case['seed'] for case in complete['cases']] == [100001799,100001800]
assert [pair['paired_return_difference'] for pair in complete['comparisons']] == [0,0]
assert failed['status'] == 'failed' and failed['missing_cases'] == ['original-policy-B']
assert len(failed['cases']) == 1
for name,expected_count in (('metadata-complete-journal.jsonl',2),('metadata-failed-journal.jsonl',0)):
    rows=[json.loads(line) for line in (root/'evidence'/name).read_bytes().splitlines()]
    assert len(rows) == expected_count
    assert [row['sequence'] for row in rows] == list(range(expected_count))
print(json.dumps({'status':'passed','hashed_files':len(manifest['files']),
    'source_commit':manifest['source_commit'],'actual_native_frames':0,'policy_workers':0}))
