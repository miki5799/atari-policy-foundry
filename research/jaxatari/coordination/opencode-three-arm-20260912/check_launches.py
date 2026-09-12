"""Read-only launch evidence, with no request bodies or credentials in output."""
import hashlib
import json
from pathlib import Path
from status import snapshot


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit():
    state = snapshot()
    result = []
    for arm in state['arms']:
        item = {'arm': arm['arm'], 'run_id': arm['run_id'],
                'state': arm['status'].get('state')}
        run = Path(arm['run_directory'])
        path = run / 'config.json'
        if not path.exists():
            result.append(item)
            continue
        config = json.loads(path.read_text())
        manifest_path = config.get('opencode_adapter_manifest')
        if not manifest_path or not Path(manifest_path).exists():
            result.append(item)
            continue
        manifest = json.loads(Path(manifest_path).read_text())
        item['manifest'] = manifest_path
        item['manifest_sha256'] = digest(manifest_path)
        item['changed_adapter_files'] = [path for path, value in manifest['files'].items()
                                         if not Path(path).exists() or digest(path) != value]
        item['binary_unchanged'] = digest(manifest['opencode_executable']) == manifest['opencode_sha256']
        item['expected_tools'] = manifest['expected_tools']
        requests = []
        for path in Path(manifest['host']).rglob('*.request.json'):
            record = json.loads(path.read_text())
            if 'body_sha256' not in record or 'endpoint' not in record:
                continue
            transport = path.with_name(path.name.replace('.request.json', '.transport.json'))
            response = json.loads(transport.read_text()) if transport.exists() else {}
            requests.append({key: record.get(key) for key in
                             ('id', 'at', 'endpoint', 'model', 'reasoning', 'tool_names', 'full_catalog', 'body_sha256')}
                            | {'http_status': response.get('status'), 'error_class': response.get('error_class')})
        item['requests'] = sorted(requests, key=lambda row: row['at'])
        item['successful_full_catalog_request'] = any(row['http_status'] == 200 and row['full_catalog']
                                                     for row in requests)
        item['tool_trace_count'] = len(list((Path(manifest['host'])/'tool-traces').glob('*.json')))
        events_path = run / 'private/learner-events.jsonl'
        if events_path.exists():
            completed = {}
            session_ids = set()
            for line in events_path.read_text().splitlines():
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a concurrently appended last line may be partial
                if event.get('sessionID'):
                    session_ids.add(event['sessionID'])
                part = event.get('part', {})
                if event.get('type') == 'tool_use' and part.get('state', {}).get('status') == 'completed':
                    name = part.get('tool', 'unknown')
                    completed[name] = completed.get(name, 0) + 1
            item['completed_learner_tools'] = completed
            item['learner_session_ids'] = sorted(session_ids)
        result.append(item)
    return {'observed_at': state['observed_at'], 'arms': result,
            'scope': 'Static manifests and outbound HTTP/tool records; HTTP 200 alone does not prove complete inference or successful learning.'}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
