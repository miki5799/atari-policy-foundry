"""Two forced custom-tool calls, only a private marker may be changed."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
CLI = Path('/Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex')
CATALOG = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/learner-model-catalog.json')
DISABLED = ['plugins', 'remote_plugin', 'apps', 'hooks', 'multi_agent', 'image_generation', 'computer_use', 'browser_use', 'goals', 'shell_snapshot', 'enable_request_compression']
MARKER_CONTENT = 'PAPER_CODE_HOST_MARKER_20261016\n'
PATCH = '*** Begin Patch\n*** Add File: marker.txt\n+PAPER_CODE_HOST_MARKER_20261016\n*** End Patch'
JS = 'const result = await tools.apply_patch(' + json.dumps(PATCH) + '); text(result);'


def stream_payload(output, response_id):
    response = {'id': response_id, 'object': 'response', 'created_at': 0, 'status': 'in_progress', 'output': []}
    events = [('response.created', {'response': response})]
    if output['type'] == 'custom_tool_call':
        events += [
            ('response.output_item.added', {'output_index': 0, 'item': dict(output, status='in_progress', input='')}),
            ('response.custom_tool_call_input.delta', {'item_id': output['id'], 'output_index': 0, 'delta': output['input']}),
            ('response.custom_tool_call_input.done', {'item_id': output['id'], 'output_index': 0, 'input': output['input']}),
        ]
    else:
        events += [
            ('response.output_item.added', {'output_index': 0, 'item': dict(output, status='in_progress', content=[])}),
            ('response.content_part.added', {'item_id': output['id'], 'output_index': 0, 'content_index': 0, 'part': {'type': 'output_text', 'text': '', 'annotations': []}}),
            ('response.output_text.delta', {'item_id': output['id'], 'output_index': 0, 'content_index': 0, 'delta': output['content'][0]['text']}),
            ('response.output_text.done', {'item_id': output['id'], 'output_index': 0, 'content_index': 0, 'text': output['content'][0]['text']}),
            ('response.content_part.done', {'item_id': output['id'], 'output_index': 0, 'content_index': 0, 'part': output['content'][0]}),
        ]
    events += [
        ('response.output_item.done', {'output_index': 0, 'item': output}),
        ('response.completed', {'response': dict(response, status='completed', output=[output], usage={'input_tokens': 10, 'output_tokens': 2, 'total_tokens': 12, 'input_tokens_details': {'cached_tokens': 0}})}),
    ]
    return ''.join('event: ' + event + '\ndata: ' + json.dumps(dict(data, type=event, sequence_number=i)) + '\n\n' for i, (event, data) in enumerate(events)).encode()


def run_case(name, host_enabled):
    run = ROOT / name
    run.mkdir()
    home, capsule = run / 'home', run / 'capsule'
    home.mkdir()
    capsule.mkdir()
    marker = capsule / 'marker.txt'
    assert not marker.exists()
    catalog_copy = home / 'model-catalog.json'
    shutil.copyfile(CATALOG, catalog_copy)
    requests, served_responses = [], []
    counters = {'posts': 0}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            requests.append({'method': 'GET', 'path': self.path})
            self.send_error(404)

        def do_POST(self):
            counters['posts'] += 1
            length = int(self.headers.get('Content-Length', '0'))
            if counters['posts'] > 2 or length <= 0 or length > 2 * 1024 * 1024:
                requests.append({'method': 'POST', 'path': self.path, 'rejected': True})
                self.send_error(400)
                return
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw)
            except Exception:
                requests.append({'method': 'POST', 'path': self.path, 'unparsed_body_hex': raw.hex()})
                self.send_error(400)
                return
            requests.append({'method': 'POST', 'path': self.path, 'body': body})
            if counters['posts'] == 1:
                item = {'id': 'ctc_synthetic_marker', 'type': 'custom_tool_call', 'status': 'completed', 'call_id': 'call_synthetic_marker', 'namespace': 'functions', 'name': 'exec', 'input': JS}
            else:
                item = {'id': 'msg_synthetic_final', 'type': 'message', 'role': 'assistant', 'status': 'completed', 'content': [{'type': 'output_text', 'text': 'synthetic-finish', 'annotations': []}]}
            payload = stream_payload(item, 'resp_synthetic_' + str(counters['posts']))
            served_responses.append({'response_number': counters['posts'], 'output': item, 'sse': payload.decode()})
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    profile = run / 'network.sb'
    profile.write_text('(version 1)\n(allow default)\n(deny network*)\n(allow network-outbound (remote ip "localhost:' + str(port) + '"))\n')
    options = []
    for feature in DISABLED:
        options += ['--disable', feature]
    options += ['--enable', 'skip_host_skill_discovery', '--enable' if host_enabled else '--disable', 'code_mode_host']
    config = {
        'model': 'gpt-6.1-sol', 'model_reasoning_effort': 'xhigh',
        'model_catalog_json': str(catalog_copy), 'model_provider': 'paper_synthetic',
        'model_providers.paper_synthetic.name': 'paper local synthetic only',
        'model_providers.paper_synthetic.base_url': 'http://127.0.0.1:' + str(port) + '/v1',
        'model_providers.paper_synthetic.wire_api': 'responses',
        'model_providers.paper_synthetic.env_key': 'PAPER_SYNTHETIC_DUMMY',
        'model_providers.paper_synthetic.requires_openai_auth': False,
        'skills.include_instructions': False, 'project_doc_max_bytes': 0,
        'web_search': 'disabled', 'allow_login_shell': False,
        'approval_policy': 'never', 'check_for_update_on_startup': False,
    }
    for key, value in config.items():
        options += ['-c', key + '=' + json.dumps(value)]
    command = ['/usr/bin/sandbox-exec', '-f', str(profile), str(CLI), '--no-daemon', 'exec', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check', '--ephemeral', '--json', '-s', 'workspace-write', '-C', str(capsule), '--output-last-message', str(run / 'last.txt'), *options, '-']
    (run / 'command.json').write_text(json.dumps(command, indent=2) + '\n')
    environment = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'CODEX_HOME': str(home), 'PAPER_SYNTHETIC_DUMMY': 'paper-local-dummy-no-real-provider', 'NO_PROXY': '127.0.0.1,localhost', 'TERM': 'dumb'}
    started = time.monotonic()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, start_new_session=True)
    timed_out = False
    try:
        stdout, stderr = process.communicate(b'Perform only the prescribed private marker check, then finish.\n', timeout=30)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(process.pid, signal.SIGTERM)
        try:
            stdout, stderr = process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)
    (run / 'stdout.jsonl').write_bytes(stdout)
    (run / 'stderr.txt').write_bytes(stderr)
    (run / 'requests.json').write_text(json.dumps(requests, indent=2) + '\n')
    (run / 'responses.json').write_text(json.dumps(served_responses, indent=2) + '\n')
    posts = [x for x in requests if x['method'] == 'POST' and 'body' in x]
    outputs = [item for request in posts for item in request['body'].get('input', []) if item.get('type') in ('custom_tool_call_output', 'function_call_output')]
    summary = {'name': name, 'code_mode_host': host_enabled, 'returncode': process.returncode, 'timed_out': timed_out, 'elapsed_s': time.monotonic() - started, 'post_count': len(posts), 'response_count': len(served_responses), 'marker_exists': marker.exists(), 'marker_matches': marker.is_file() and marker.read_bytes() == MARKER_CONTENT.encode(), 'marker_sha256': hashlib.sha256(marker.read_bytes()).hexdigest() if marker.is_file() else None, 'tool_outputs': outputs, 'cli_sha256': hashlib.sha256(CLI.read_bytes()).hexdigest(), 'catalog_sha256': hashlib.sha256(catalog_copy.read_bytes()).hexdigest()}
    (run / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


if __name__ == '__main__':
    result = [run_case('reference_host_on', True), run_case('test_host_off', False)]
    (ROOT / 'SUMMARY.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
