"""Two bounded native-CLI request captures against a dummy loopback server."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
CLI = Path('/Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex')
CATALOG = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/learner-model-catalog.json')
DISABLED = ['plugins', 'remote_plugin', 'apps', 'hooks', 'multi_agent', 'image_generation', 'computer_use', 'browser_use', 'goals', 'shell_snapshot', 'enable_request_compression']
EXTRA = ['shell_tool', 'view_image', 'sleep_tool', 'skill_search', 'tool_suggest', 'code_mode_host', 'workspace_dependencies']


def tool_names(items):
    found = []
    for item in items:
        found.append({'type': item.get('type'), 'name': item.get('name'), 'namespace': item.get('namespace')})
        for key in ('tools', 'functions'):
            if isinstance(item.get(key), list):
                found.extend(tool_names(item[key]))
    return found


def tool_evidence(body):
    additional = [tool for item in body.get('input', []) if item.get('type') == 'additional_tools' for tool in item.get('tools', [])]
    descriptions = []
    def visit(items):
        for item in items:
            descriptions.append(item.get('description', ''))
            for key in ('tools', 'functions'):
                if isinstance(item.get(key), list):
                    visit(item[key])
    visit(body.get('tools', []) + additional)
    declared = sorted(set(re.findall(r'declare const tools: \{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(', '\n'.join(descriptions))))
    return {'top_level_tools': tool_names(body.get('tools', [])), 'additional_tools': tool_names(additional), 'declared_nested_tools': declared}


def run_case(name, extra):
    run = ROOT / name
    run.mkdir()
    home = run / 'home'
    capsule = run / 'capsule'
    home.mkdir()
    capsule.mkdir()
    catalog_copy = home / 'model-catalog.json'
    shutil.copyfile(CATALOG, catalog_copy)
    requests = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            requests.append({'method': 'GET', 'path': self.path})
            self.send_error(404)

        def do_POST(self):
            length = int(self.headers.get('Content-Length', '0'))
            if length <= 0 or length > 2 * 1024 * 1024 or len(requests) >= 1:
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
            message = {'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'status': 'completed', 'content': [{'type': 'output_text', 'text': 'ok', 'annotations': []}]}
            response = {'id': 'resp_synthetic', 'object': 'response', 'created_at': 0, 'status': 'in_progress', 'output': []}
            events = [
                ('response.created', {'response': response}),
                ('response.output_item.added', {'output_index': 0, 'item': dict(message, status='in_progress', content=[])}),
                ('response.content_part.added', {'item_id': 'msg_synthetic', 'output_index': 0, 'content_index': 0, 'part': {'type': 'output_text', 'text': '', 'annotations': []}}),
                ('response.output_text.delta', {'item_id': 'msg_synthetic', 'output_index': 0, 'content_index': 0, 'delta': 'ok'}),
                ('response.output_text.done', {'item_id': 'msg_synthetic', 'output_index': 0, 'content_index': 0, 'text': 'ok'}),
                ('response.content_part.done', {'item_id': 'msg_synthetic', 'output_index': 0, 'content_index': 0, 'part': message['content'][0]}),
                ('response.output_item.done', {'output_index': 0, 'item': message}),
                ('response.completed', {'response': dict(response, status='completed', output=[message], usage={'input_tokens': 10, 'output_tokens': 2, 'total_tokens': 12, 'input_tokens_details': {'cached_tokens': 0}})}),
            ]
            payload = ''.join('event: ' + event + '\ndata: ' + json.dumps(dict(data, type=event, sequence_number=i)) + '\n\n' for i, (event, data) in enumerate(events)).encode()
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
    for feature in DISABLED + extra:
        options += ['--disable', feature]
    options += ['--enable', 'skip_host_skill_discovery']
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
    command = ['/usr/bin/sandbox-exec', '-f', str(profile), str(CLI), '--no-daemon', 'exec', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check', '--ephemeral', '--json', '-s', 'read-only', '-C', str(capsule), '--output-last-message', str(run / 'last.txt'), *options, '-']
    (run / 'command.json').write_text(json.dumps(command, indent=2) + '\n')
    environment = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'CODEX_HOME': str(home), 'PAPER_SYNTHETIC_DUMMY': 'paper-local-dummy-no-real-provider', 'NO_PROXY': '127.0.0.1,localhost', 'TERM': 'dumb'}
    started = time.monotonic()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, start_new_session=True)
    timed_out = False
    try:
        stdout, stderr = process.communicate(b'Reply with exactly ok. Do not call any tools.\n', timeout=35)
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
    posts = [x for x in requests if x['method'] == 'POST' and 'body' in x]
    summary = {'name': name, 'returncode': process.returncode, 'timed_out': timed_out, 'elapsed_s': time.monotonic() - started, 'request_count': len(requests), 'tool_evidence': tool_evidence(posts[0]['body']) if posts else None, 'cli_sha256': hashlib.sha256(CLI.read_bytes()).hexdigest(), 'catalog_sha256': hashlib.sha256(catalog_copy.read_bytes()).hexdigest()}
    (run / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


if __name__ == '__main__':
    summaries = [run_case('existing_features', []), run_case('builtin_off_candidate', EXTRA)]
    (ROOT / 'SUMMARY.json').write_text(json.dumps(summaries, indent=2) + '\n')
    print(json.dumps(summaries, indent=2))
