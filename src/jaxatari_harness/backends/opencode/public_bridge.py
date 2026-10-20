"""Fixed public-only integration bridge executed inside the learner OS sandbox.

Uses original v4 public mailbox operations and exact v4 STOP validator. No
simulator imports, hidden state, search strategy, or privileged source access.
The trusted harness embeds this file into an inline Python invocation: it must
never import a mutable learner tool implementation into the host process.
"""
import ast
import base64
import hashlib
import json
from pathlib import Path
import sys
import time
import uuid

CAPSULE = Path.cwd().resolve()
# Replaced with a public-only declaration by native_plugin.mjs before the
# immutable source is executed inside Seatbelt. Never embed a private recipe.
BRIDGE_CONTRACT = None


def configure(contract):
    global BRIDGE_CONTRACT
    BRIDGE_CONTRACT = contract


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError("paths must stay inside the capsule")
    return path

EXCHANGE_TIMEOUT_SECONDS = 1800


def exchange(request):
    request_id = uuid.uuid4().hex
    requests = local_path("mailbox/requests")
    responses = local_path("mailbox/responses")
    receipts = local_path("research_native_requests")
    retained = local_path("research_native_responses")
    for directory in (requests, responses, receipts, retained):
        directory.mkdir(parents=True, exist_ok=True)
    destination = requests / (request_id + ".json")
    temporary = requests / (request_id + ".tmp")
    response = responses / (request_id + ".json")
    receipt_path = receipts / (request_id + ".json")
    receipt = {"request_id": request_id, "status": "pending", "op": request.get("op"),
               "method": request.get("method"), "submitted_at": time.time(),
               "request_path": str(destination.relative_to(CAPSULE)),
               "response_path": str(response.relative_to(CAPSULE)),
               "request_sha256": hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()}
    # Persist reconciliation identity BEFORE making the request visible to the broker.
    receipt_path.write_text(json.dumps(receipt) + "\n")
    temporary.write_text(json.dumps(request) + "\n")
    temporary.replace(destination)
    deadline = time.monotonic() + EXCHANGE_TIMEOUT_SECONDS
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError("Request may still run; do not resubmit blindly. Reconcile receipt "
                               + str(receipt_path.relative_to(CAPSULE)) + " and response "
                               + str(response.relative_to(CAPSULE)))
        time.sleep(0.005)
    result = json.loads(response.read_text())
    saved = retained / (request_id + ".json")
    saved.write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n")
    receipt.update(status="completed" if result.get("ok") else "failed",
                   retained_response=str(saved.relative_to(CAPSULE)),
                   response_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(), finished_at=time.time())
    receipt_path.write_text(json.dumps(receipt) + "\n")
    if result.get("ok"):
        destination.unlink(missing_ok=True)
        response.unlink(missing_ok=True)
    return result


def summarize(response):
    """Bounded public overview; use --output to retain a complete response."""
    if not response.get("ok"):
        return {"ok": False, "error": str(response.get("error", "request failed"))[:512]}
    result = response["result"]
    summary = {"ok": True}
    budget = result.get("budget", result)
    summary["budget"] = {key: budget[key] for key in (
        "seconds_remaining", "charged_native_frames", "completed_native_frames", "native_frame_budget") if key in budget}
    if "development_folds" in budget:
        summary["budget"]["development_folds"] = budget["development_folds"]
    if "episodes" in result:
        if "fold" in result:
            summary["fold"] = result["fold"]
        summary["episodes"] = []
        for episode in result["episodes"][:8]:
            record = {key: episode[key] for key in ("seed", "return", "decisions", "outcome", "history") if key in episode}
            summary["episodes"].append(record)
    if "branches" in result:
        summary["branches"] = [{"decisions": len(branch), "return": sum(row["reward"] for row in branch),
                                "terminated": bool(branch and branch[-1]["terminated"]),
                                "truncated": bool(branch and branch[-1]["truncated"])}
                               for branch in result["branches"][:8]]
    return summary

def stop_certificate_required(budget, learner_exit_code):
    """Require reflection only for a voluntary stop with useful time and frames."""
    remaining_frames = budget["native_frame_budget"] - budget["charged_native_frames"]
    return (learner_exit_code == 0 and remaining_frames >= budget["native_frame_budget"] * .10
            and budget["seconds_remaining"] >= 600)

def validate_stop_certificate(path):
    try:
        certificate = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("early voluntary stop requires a valid STOP.json") from None
    required = {"decision", "reason", "unresolved_high_value_uncertainties", "candidate_experiments"}
    if not isinstance(certificate, dict) or not required.issubset(certificate):
        raise RuntimeError("STOP.json is missing required fields")
    if certificate["decision"] != "stop" or not isinstance(certificate["reason"], str) or len(certificate["reason"].strip()) < 80:
        raise RuntimeError("STOP.json must explicitly justify the stop")
    uncertainties = certificate["unresolved_high_value_uncertainties"]
    experiments = certificate["candidate_experiments"]
    if (not isinstance(uncertainties, list) or any(not isinstance(item, str) or not item.strip() for item in uncertainties)
            or not isinstance(experiments, list)):
        raise RuntimeError("STOP.json uncertainties and experiments must be structured lists")
    fields = {"experiment", "estimated_native_frames", "expected_information", "reason_not_run"}
    for experiment in experiments:
        if not isinstance(experiment, dict) or not fields.issubset(experiment):
            raise RuntimeError("each STOP.json experiment needs cost, value and reason-not-run fields")
        if (not isinstance(experiment["experiment"], str) or not experiment["experiment"].strip()
                or type(experiment["estimated_native_frames"]) is not int
                or experiment["estimated_native_frames"] < 0
                or not isinstance(experiment["expected_information"], str)
                or not experiment["expected_information"].strip()
                or not isinstance(experiment["reason_not_run"], str)
                or not experiment["reason_not_run"].strip()):
            raise RuntimeError("invalid STOP.json candidate experiment")
    return certificate


def require_integer(value, name, low, high=None):
    if type(value) is not int or value < low or (high is not None and value > high):
        raise ValueError(name + ' is outside its declared integer range')
    return value


def policy_source(name):
    if not isinstance(name, str) or (CAPSULE / name).is_symlink():
        raise ValueError('policy must not be a symlink')
    path = local_path(name)
    if not path.is_file() or path.suffix != '.py':
        raise ValueError('policy must be a capsule-local Python source file')
    source = path.read_text()
    if len(source.encode()) > 200_000:
        raise ValueError('policy exceeds 200000 bytes')
    return source


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_response(operation, response):
    directory = local_path('research_native_results')
    directory.mkdir(exist_ok=True)
    relative = 'research_native_results/' + uuid.uuid4().hex + '.json'
    path = local_path(relative)
    path.write_text(json.dumps(response, separators=(',', ':'), allow_nan=False) + '\n')
    record = {'operation': operation, 'path': relative, 'sha256': digest(path), 'ok': response.get('ok')}
    with local_path('research_native_results/index.jsonl').open('a') as stream:
        stream.write(json.dumps(record, separators=(',', ':')) + '\n')
    return record


def project(response, record):
    if not response.get('ok'):
        return {'ok': False, 'error': response.get('error'), 'artifact': record}
    result = response.get('result', {})
    # Fixed structural projection; no inferred game meaning or recommendations.
    brief = {key: result[key] for key in ('job', 'policy_sha256', 'status', 'fold', 'history',
             'next_start', 'research_receipt', 'valid', 'errors', 'stop_required', 'research_artifacts', 'policy',
             'seconds_remaining', 'charged_native_frames', 'completed_native_frames',
             'native_frame_budget', 'development_folds', 'budget') if key in result}
    if 'episodes' in result:
        brief['episodes'] = [{k: row[k] for k in ('seed', 'return', 'decisions', 'outcome', 'history', 'status', 'error')
                              if k in row} for row in result['episodes']]
    if 'rows' in result:
        brief['rows'] = result['rows']
    if 'branches' in result:
        brief.update(summarize(response))
    if not brief:
        brief = result
    return {'ok': True, 'result': brief, 'artifact': record,
            'details': 'Complete public response saved in artifact.path; structural projection only.'}


def public_context():
    snapshot = exchange({'op': 'status'})
    if not snapshot.get('ok'):
        return snapshot
    state = {'budget': snapshot['result'], 'notes': {}, 'recent_native_operations': [],
             'scope': 'Public run state only. Notes are learner-authored; broker is authoritative for budgets and folds.'}
    for name in ('MEMORY.md', 'MODEL.md', 'FRONTIERS.md'):
        path = local_path(name)
        if path.is_file():
            text = path.read_text()
            state['notes'][name] = {'sha256': digest(path), 'characters': len(text),
                                    'excerpt': text[:6000], 'truncated': len(text) > 6000}
    index = local_path('research_native_results/index.jsonl')
    if index.exists():
        for line in index.read_text().splitlines()[-8:]:
            try:
                state['recent_native_operations'].append(json.loads(line))
            except json.JSONDecodeError:
                continue
    policy = local_path('policy.py')
    if policy.is_file():
        state['policy'] = {'path': 'policy.py', 'sha256': digest(policy), 'bytes': policy.stat().st_size}
    return {'ok': True, 'result': state}


def validate_submission(args):
    errors = []
    hashes = args.get('_initial_artifact_hashes', {})
    output = {'errors': errors, 'research_artifacts': {}}
    try:
        source = policy_source(args.get('policy', 'policy.py'))
        ast.parse(source)
        output['policy'] = {'path': args.get('policy', 'policy.py'),
                            'sha256': hashlib.sha256(source.encode()).hexdigest(), 'bytes': len(source.encode())}
    except (ValueError, OSError, SyntaxError) as error:
        errors.append(str(error))
    for name in BRIDGE_CONTRACT['required_research_artifacts']:
        path = local_path(name)
        if not path.is_file():
            errors.append('missing required artifact: ' + name)
        else:
            value = digest(path)
            output['research_artifacts'][name] = value
            if value == hashes.get(name):
                errors.append('required artifact still equals its clean template: ' + name)
    status = exchange({'op': 'status'})
    if not status.get('ok'):
        errors.append('broker status unavailable: ' + str(status.get('error')))
    else:
        budget = status['result']
        output['budget'] = budget
        if any(budget['development_folds'][name]['folds_consumed'] < 1
               for name in BRIDGE_CONTRACT['folds'] if name != 'exploration'):
            errors.append('one fold in each declared protected development role must be consumed')
        output['stop_required'] = (BRIDGE_CONTRACT['stop_rule'] == 'v4-voluntary' and stop_certificate_required(budget, 0))
        if output['stop_required']:
            try:
                validate_stop_certificate(local_path('STOP.json'))
            except RuntimeError as error:
                errors.append(str(error))
    output['valid'] = not errors
    output['scope'] = 'Zero-frame formal preflight. Does not execute a policy, prove its semantics, freeze a candidate, or end the run. Supervisor repeats authoritative validation after learning.'
    return {'ok': True, 'result': output}


def dispatch(operation, args):
    if BRIDGE_CONTRACT is None:
        raise ValueError('explicit public bridge contract required')
    if operation != 'context' and operation not in BRIDGE_CONTRACT['operations']:
        raise ValueError('operation outside declared native bridge contract')
    if operation == 'context':
        return public_context()
    if operation == 'status':
        request = {'op': 'status'}
    elif operation == 'evaluate':
        fold = args.get('fold', 'exploration')
        if fold not in BRIDGE_CONTRACT['folds']:
            raise ValueError('unknown development fold')
        seeds = args.get('seeds')
        if fold == 'exploration':
            if seeds is None:
                seeds = BRIDGE_CONTRACT['exploration_seeds'][:2]
            if not isinstance(seeds, list) or not 1 <= len(seeds) <= 8 or len(set(seeds)) != len(seeds):
                raise ValueError('exploration needs 1..8 distinct seeds')
            for seed in seeds:
                require_integer(seed, 'seed', 0)
                if seed not in BRIDGE_CONTRACT['exploration_seeds']:
                    raise ValueError('seed outside declared public exploration panel')
        elif seeds is not None:
            raise ValueError('protected folds choose their own seeds: omit seeds')
        request = {'op': 'evaluation', 'method': 'submit', 'source': policy_source(args.get('policy', 'policy.py')),
                   'fold': fold, 'seeds': seeds,
                   'max_decisions': require_integer(args.get('max_decisions', 3000), 'max_decisions', 1),
                   'workers': require_integer(args.get('workers', 2), 'workers', 1, 2)}
    elif operation == 'evaluation_job':
        action = args.get('action', 'result')
        if action not in ('result', 'cancel', 'release'):
            raise ValueError('invalid job action')
        request = {'op': 'evaluation', 'method': action, 'job': args['job']}
    elif operation == 'history':
        fields = args.get('fields')
        if fields is not None and (not isinstance(fields, list) or any(not isinstance(x, str) for x in fields)):
            raise ValueError('fields must be a list of public field names')
        request = {'op': 'experiment', 'method': 'history', 'history': args['history'],
                   'start': require_integer(args.get('start', 0), 'start', 0),
                   'count': require_integer(args.get('count', 32), 'count', 1, 128), 'fields': fields}
    elif operation == 'probe':
        actions = args['actions']
        if not isinstance(actions, list) or not actions:
            raise ValueError('actions must contain nonempty action sequences')
        for sequence in actions:
            if not isinstance(sequence, list) or not 1 <= len(sequence) <= 256:
                raise ValueError('each sequence must contain 1..256 actions')
            for action in sequence:
                require_integer(action, 'action', 0, 17)
        request = {'op': 'probe', 'checkpoint': args['checkpoint'], 'actions': actions}
    elif operation == 'validate_submission':
        return validate_submission(args)
    elif operation == 'write_stop':
        certificate = {'decision': 'stop', 'reason': args['reason'],
                       'unresolved_high_value_uncertainties': args['unresolved_high_value_uncertainties'],
                       'candidate_experiments': args['candidate_experiments']}
        # Validate before replacing the learner's existing document.
        scratch = local_path('STOP.preflight.' + uuid.uuid4().hex + '.json')
        try:
            scratch.write_text(json.dumps(certificate, indent=2) + '\n')
            validate_stop_certificate(scratch)
            scratch.replace(local_path('STOP.json'))
        finally:
            scratch.unlink(missing_ok=True)
        return {'ok': True, 'result': {'valid': True, 'policy': {'path': 'STOP.json', 'sha256': digest(local_path('STOP.json'))},
                'scope': 'Certificate structure accepted; this does not end learning or replace supervisor validation.'}}
    elif operation == 'research_extension':
        request = dict(args)
        if request.get('op') != 'research' or request.get('method') not in BRIDGE_CONTRACT['research_methods']:
            raise ValueError('extension dispatch only supports the separate research protocol')
        request.pop('_initial_artifact_hashes', None)
        if request.get('method') == 'submit' and 'policy' in request:
            if 'source' in request:
                raise ValueError('provide policy or source, not both')
            request['source'] = policy_source(request.pop('policy'))
    else:
        raise ValueError('unknown native operation')
    return exchange(request)


def main():
    try:
        envelope = json.loads(base64.b64decode(sys.argv[1]).decode())
        operation = envelope['operation']
        args = envelope.get('args', {})
        response = dispatch(operation, args)
        if operation in ('context', 'research_extension'):
            print(json.dumps(response, separators=(',', ':'), allow_nan=False))
        else:
            record = save_response(operation, response)
            print(json.dumps(project(response, record), separators=(',', ':'), allow_nan=False))
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, TimeoutError) as error:
        print(json.dumps({'ok': False, 'error': type(error).__name__ + ': ' + str(error)[:1500]}))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
