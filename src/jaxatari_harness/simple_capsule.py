"""Generate the current learner interface without study or final-panel text."""
from hashlib import sha256
import json
from pathlib import Path

from .configuration import ROOT, compile_run


EVALUATION_INTERFACE = '''"""Completed policy rollouts and own public histories."""
from lab import exchange, local_path, ROLLOUT_DECISIONS, STARTS

def _call(request):
    response = exchange(request)
    if not response.get('ok'):
        raise RuntimeError(response.get('error', 'request failed'))
    return response['result']

def evaluate(policy='policy.py', *, seeds=None, fold='exploration', max_decisions=None):
    if seeds is None and fold == 'exploration':
        seeds = list(STARTS)
    return _call({'op':'evaluate', 'source':local_path(policy).read_text(),
        'seeds':seeds, 'fold':fold,
        'max_decisions':(ROLLOUT_DECISIONS or 3000) if max_decisions is None else max_decisions})

def history(handle, start=0, stop=None, fields=None):
    while stop is None or start < stop:
        count = 256 if stop is None else min(256, stop-start)
        result = _call({'op':'experiment', 'method':'history', 'history':handle,
            'start':start, 'count':count, 'fields':fields})
        yield from result['rows']
        next_start = result.get('next_start')
        if next_start is None or next_start <= start:
            break
        start = next_start

def status():
    return _call({'op':'status'})
'''


def export(recipe, directory):
    data = recipe.as_dict()
    # Never let a hand-edited generated profile grant additional capabilities.
    if compile_run(data['run']) != recipe:
        raise ValueError('generated runtime differs from run configuration')
    p = data['profile']
    assets = ROOT / 'configs/scaffolds/assets' / p['capsule']['assets']
    provenance = json.loads((assets / 'PROVENANCE.json').read_text())
    def original(name):
        content = (assets / name).read_bytes()
        if sha256(content).hexdigest() != provenance['files'][name]['sha256']:
            raise ValueError('source asset changed: ' + name)
        return content
    rollout = p.get('interaction_contract', {}).get('arm') == 'rollout'
    limit = p.get('interaction_contract', {}).get('rollout_max_decisions') if rollout else None
    header = ('STARTS = ' + repr(p['panels']['exploration']) + '\nGROUPS = ' +
              repr([n for n in p['panels'] if n != 'exploration']) +
              '\nROLLOUT_DECISIONS = ' + repr(limit) + '\n')
    client = ROOT / 'src/jaxatari_harness/public_tools/run_client.py'
    # The client has no future import; a configured header is safe.
    environment = EVALUATION_INTERFACE
    if not rollout:
        # Bind historical convenience defaults to the actual configured pool.
        # Frozen assets remain unchanged; the generated result is manifested.
        environment = original('environment.py').decode().replace(
            'from lab import exchange', 'from lab import exchange, STARTS').replace(
            'seeds = (0, 1)', 'seeds = tuple(STARTS)').replace(
            'def reset(self, seed=0,', 'def reset(self, seed=STARTS[0],')
        environment += '\n\n' + EVALUATION_INTERFACE
    files = {'AGENTS.md': original('AGENTS.md'), 'GAME.md': original('GAME.md'),
        'lab.py': header.encode() + client.read_bytes(),
        'environment.py': environment.encode()}
    method = data['run']['method']['profile']
    text = (f'Develop a policy for {p["game"]}. Read GAME.md and TOOLS.md.\n\n'
        f'Method: {method}. Native-frame budget: {p["learning_native_frames"]}. '
        f'Time safety limit: {p["learning_seconds"]} seconds.\n'
        'Learning interval: {{LEARNING_START_UTC}} to {{LEARNING_DEADLINE_UTC}}.\n'
        'Use semantic public observations and your own experiments. '
        'Leave policy.py with Policy(), optional reset(), and act(observation). '
        'Only Python standard-library imports; at most 200 KB. '
        'The last saved policy is frozen when learning ends.\n'
        'Evaluation is a separate operation after learning; no evaluation feedback enters this run.\n')
    files['RUN.md'] = text.encode()
    tools = (f'Action repeat: 4; sticky probability: {p["sticky_probability"]}; no startup actions.\n'
        'Rewards are unclipped native sums. All simulation consumes the common learning budget.\n'
        f'Reusable exploration starts: {p["panels"]["exploration"]}.\n'
        f'Protected folds: {json.dumps({k:v for k,v in p["panels"].items() if k != "exploration"})}.\n'
        f'Completion rules: {json.dumps(p["completion"])}.\n'
        'Public-history capacity: 512 MiB. Failed work remains charged; no automatic retry.\n'
        'CLI: python lab.py status; python lab.py evaluate --seeds SEED.\n')
    if rollout:
        tools += (f'Only synchronous policy rollouts, exactly {limit} decisions or natural game over. '
            'No sessions, partial results, cancellation or checkpoints. '
            'Use environment.evaluate, environment.history and environment.status.\n')
    else:
        tools += ('Use the public environment.py API: Environment for interactive sessions, evaluate, '
            'history and status. Capability availability is enforced by the broker.\n')
        # The source tool reference documents the rich API. Remove obsolete
        # resource/start/final/submission sections; generated rules above win.
        reference = original('TOOLS.md').decode()
        start = reference.find('## Python API')
        if start >= 0:
            end = reference.find('\n## ', start + 4)
            tools += reference[start:end if end >= 0 else len(reference)] + '\n'
    tools += '\nGame observation schema:\n' + original('SCHEMA.md').decode()
    files['TOOLS.md'] = tools.encode()
    if method == 'system-identification':
        files['TOOLS.md'] += (b'\nBefore voluntary early exit with at least 10% frames and 600 seconds left, '
            b'write STOP.json: decision="stop", reason (at least 80 characters), '
            b'unresolved_high_value_uncertainties (list of text), candidate_experiments (list). '
            b'Each candidate needs experiment (text), estimated_native_frames (nonnegative integer), '
            b'expected_information (text), reason_not_run (text).\n')
        for name in ('MODEL.md', 'FRONTIERS.md', 'STOP.json'):
            files[name] = original(name)
    if method in ('sessions', 'system-identification'):
        files['MEMORY.md'] = b''
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (directory / name).write_bytes(content)
    return {name: sha256(content).hexdigest() for name, content in sorted(files.items())}
