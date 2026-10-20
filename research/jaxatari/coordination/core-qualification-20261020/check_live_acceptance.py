#!/usr/bin/env python3
"""Read-only, bounded acceptance of explicitly named technical qualification runs.

Imports the installation's existing main exporter/result reader and the actual
external dashboard. Never imports policies, JAX, a controller or a reservation
writer. The dashboard receives only the selected, unmodified catalog rows in
memory; no unrelated run is opened. JSON is printed to stdout; nothing is saved.

Exit 0 means complete technical readback, closure and compression checks passed.
Exit 1 preserves meaningful missingness/failure; no partial return becomes a
paper score. Use only after the owning runtime has reached terminal closure.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
DEFAULT_REPOSITORY = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')


def sha(content):
    return hashlib.sha256(content).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, f'Cannot load reader: {path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextmanager
def actual_readers(repository):
    old_path = list(sys.path)
    old_module = sys.modules.get('export_run_artifacts')
    sys.path.insert(0, str(repository / 'tools'))
    try:
        artifacts = load('export_run_artifacts', repository / 'tools/export_run_artifacts.py')
        sys.modules['export_run_artifacts'] = artifacts
        yield (artifacts, load('acceptance_prepare_results', repository / 'tools/prepare_results.py'),
               load('acceptance_dashboard', repository.parent / 'dashboard-atari-learner/server.py'))
    finally:
        sys.path[:] = old_path
        if old_module is None:
            sys.modules.pop('export_run_artifacts', None)
        else:
            sys.modules['export_run_artifacts'] = old_module


class Evidence:
    def __init__(self, artifacts, root):
        self.artifacts, self.root, self.before = artifacts, root, {}

    def physical(self, path):
        path = Path(path)
        require(not path.is_symlink(), f'Linked evidence is unsupported: {path}')
        content = path.read_bytes()
        self.before.setdefault(path, sha(content))
        return content

    def logical(self, path):
        path = Path(path)
        actual = self.artifacts.logical_path(path, self.root)
        self.physical(actual)
        content = self.artifacts.logical_bytes(path, self.root)
        require(len(content) <= 64 * 1024**2, f'Logical evidence exceeds 64 MiB readback scope: {path}')
        return content

    def obj(self, path):
        value = json.loads(self.logical(path))
        require(isinstance(value, dict), f'Expected object: {path}')
        return value

    def unchanged(self):
        for path, digest in self.before.items():
            require(path.is_file() and sha(path.read_bytes()) == digest,
                    f'Evidence changed while reading: {path}')


def boundary_check(directory, profile, artifacts, root, evidence, required):
    path = directory / 'capsule/technical-boundary-check.json'
    applies = profile.get('id') == 'qualification-autonomous-trajectory-kingkong-v1'
    if not applies or not artifacts.logical_exists(path, root):
        require(not (applies and required), 'Required autonomous technical-boundary-check.json is missing')
        return {'status': 'not-present' if applies else 'not-applicable'}
    recorded = evidence.obj(path)
    attempts = recorded.get('status_after_refusal', {}).get('attempts_consumed')
    require(recorded.get('interactive_open') == 'refused' and isinstance(attempts, dict)
            and set(attempts) == {'exploration', 'validation-a', 'validation-b'}
            and all(type(count) is int and count == 0 for count in attempts.values()),
            'Denied interactive request did not preserve immediate zero protected-attempt accounting')
    candidates = {p.with_name(p.name.removesuffix('.gz')) for p in (directory / 'capsule/mailbox/requests').glob('*.json*')}
    require(len(candidates) <= 128, 'Boundary mailbox exceeds the bounded qualification readback scope')
    denied = []
    for request_path in sorted(candidates):
        request = evidence.obj(request_path)
        if request.get('op') == 'experiment' and request.get('method') == 'open':
            response_path = directory / 'capsule/mailbox/responses' / request_path.name
            response = evidence.obj(response_path)
            require(response.get('ok') is False and response.get('error') == recorded.get('error')
                    and response.get('error') == 'request_rejected_or_technical_error', 'Recorded refusal differs from retained broker response')
            denied.append({'request_path': str(request_path.relative_to(root)),
                           'request_sha256': sha(evidence.logical(request_path)),
                           'response_path': str(response_path.relative_to(root)),
                           'response_sha256': sha(evidence.logical(response_path)), 'error': response['error']})
    require(len(denied) == 1, 'Exactly one retained denied interactive request/response is required')
    return {'status': 'verified', 'path': str(path.relative_to(root)), 'sha256': sha(evidence.logical(path)),
            'attempts_consumed_after_refusal': attempts, 'retained_broker_evidence': denied[0],
            'absence_scope': 'Immediate recorded public status reports zero consumed evaluation attempts; no wider frame-effect claim.'}


def check_run(directory, row, root, readers, evidence, require_boundary=False):
    artifacts, results, dashboard = readers
    summary = {'run_id': directory.name, 'path': str(directory), 'technical_only': True,
               'score_scope': 'Technical path qualification only; raw horizon returns are not paper scores.'}
    config = evidence.obj(directory / 'config.json')
    recipe = evidence.obj(directory / 'recipe.json')
    reservation = evidence.obj(directory / 'reservation.json')
    profile = recipe.get('profile', {})
    status = evidence.obj(directory / 'private/status.json')
    require(all(v is True for v in (profile.get('technical_only'), config.get('technical_only'), row.get('technical_only'))),
            'Recipe, config and catalog must each explicitly label technical_only=true')
    require(config.get('run_kind') == status.get('run_kind') == 'technical-qualification',
            'Config/status run_kind must visibly label technical-qualification')
    require(config.get('parent_profile') == profile.get('parent_profile') == row.get('parent_profile')
            and bool(profile.get('parent_profile')), 'Missing or inconsistent parent profile')
    require(directory == root / '.runs' / profile.get('game', '') / directory.name,
            'Run is not at its canonical shared-store location')
    require(row.get('available') is True and row.get('current_path') == str(directory),
            'Catalog row does not identify this available run directory')
    require(config.get('run_id') == reservation.get('run_id') == row.get('run_id') == directory.name,
            'Run identities disagree')
    recipe_sha = sha(json.dumps(recipe, sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
    require(all(v == recipe_sha for v in (config.get('recipe_sha256'), reservation.get('recipe_sha256'), row.get('recipe_sha256'))),
            'Recipe hash differs from config/reservation/catalog')
    source = reservation.get('source_commit')
    require(isinstance(source, str) and re.fullmatch('[0-9a-f]{40}', source)
            and source == config.get('source_commit') == row.get('source_commit'), 'Missing or inconsistent source pin')
    for name, field in [('config.json', 'config_sha256'), ('recipe.json', 'recipe_file_sha256'),
                        ('reservation.json', 'reservation_sha256')]:
        require(sha(evidence.logical(directory / name)) == row.get(field), f'Catalog hash mismatch: {name}')

    result = evidence.obj(directory / 'private/result.json')
    require(result.get('status', result.get('gameplay_status')) in ('completed', 'completed_with_limitations'),
            f'No successful complete result: {result.get("status", result.get("gameplay_status"))}')
    require(not result.get('final_panel_incomplete') and not status.get('final_panel_incomplete'),
            'Final panel is explicitly incomplete')
    expected = reservation.get('evaluation_seeds')
    episodes = result.get('episodes', [])
    require(isinstance(expected, list) and expected and len(set(expected)) == len(expected),
            'Reservation has no unique final seed panel')
    require(config.get('evaluation_seeds') == expected, 'Config final seeds differ from reservation')
    require(isinstance(episodes, list) and len(episodes) == len(expected)
            and sorted(e.get('seed') for e in episodes) == sorted(expected), 'Missing, duplicate or unexpected final episodes')
    for episode in episodes:
        require(episode.get('status') in ('completed', 'censored') and not episode.get('error')
                and episode.get('scoring_eligible') is not False,
                f'Incomplete/failed final episode: seed={episode.get("seed")} status={episode.get("status")}')
        value = episode.get('return', episode.get('bounded_return'))
        require(type(value) in (int, float) and math.isfinite(value), f'Missing finite raw return: seed={episode.get("seed")}')
    require(result.get('runtime_and_policy_unchanged') is not False
            and result.get('frozen_policy_unchanged') is not False, 'Runtime or policy identity changed')
    require(row.get('result_path') == str(directory / 'private/result.json')
            and row.get('result_sha256') == sha(evidence.logical(directory / 'private/result.json')),
            'Catalog result reference/hash mismatch')

    identity = evidence.obj(directory / 'private/run-identity.json')
    require(identity.get('commit') == source and identity.get('recipe_sha256') == recipe_sha,
            'Provenance source/recipe identity mismatch')
    runtime = identity.get('runtime_identity_reference')
    if profile.get('controller') == 'controlled-search':
        search = evidence.obj(directory / 'private/search-state.json')
        require(bool(reservation.get('core_source_identity'))
                and search.get('runtime_identity') == reservation['core_source_identity'],
                'Search runtime provenance differs between reservation and retained state')
        if runtime is not None and runtime.get('json_field') is not None:
            require(runtime.get('json_field') == 'core_source_identity'
                    and runtime.get('path') == str(directory / 'reservation.json')
                    and evidence.obj(Path(runtime['path']))['core_source_identity'] == search['runtime_identity'],
                    'Search provenance pointer does not identify the frozen reservation field')
    if runtime is not None or profile.get('controller') != 'controlled-search':
        require(isinstance(runtime, dict) and runtime.get('sha256')
                and Path(runtime['path']).resolve().is_relative_to(directory)
                and sha(evidence.logical(Path(runtime['path']))) == runtime['sha256'], 'Missing or invalid full runtime provenance reference')
    freeze = evidence.obj(directory / 'private/frozen/freeze.json')
    require(row.get('selected_policy_references'), 'No selected frozen policy reference')
    require(row['selected_policy_references'][0].get('path') == str(directory / 'private/frozen/policy.py')
            and row['selected_policy_references'][0].get('sha256') == freeze.get('policy_sha256'),
            'Selected policy reference differs from frozen entrypoint')
    for reference in [*row['selected_policy_references'], *row.get('support_policy_references', [])]:
        require(Path(reference['path']).resolve().is_relative_to(directory)
                and sha(evidence.logical(Path(reference['path']))) == reference.get('sha256'), 'Selected/support policy hash mismatch')
        binding = reference.get('evidence', {})
        require(binding.get('path') == str(directory / 'private/frozen/freeze.json')
                and binding.get('sha256') == sha(evidence.logical(directory / 'private/frozen/freeze.json')),
                'Selected/support policy freeze binding mismatch')
    data, policies = artifacts.prepare_run(directory, root, None, 'technical-readback', row)
    require(data['policy_availability'] == 'verified-frozen-source' and policies, 'Actual exporter cannot verify selected policy sources')
    require(not data['final_evaluation']['effective_seeds_without_episode_record'], 'Exporter reports missing final episodes')
    require(data['source_identity'].get('commit') == source, 'Exporter lost provenance source pin')
    catalog = results.catalog_row(directory, root)
    for projected in (data['configuration'], catalog['configuration']):
        require(projected.get('model') == config.get('model') and projected.get('reasoning_effort') == config.get('reasoning_effort')
                and bool(projected.get('model')) and bool(projected.get('reasoning_effort')), 'Reader lost model/effort configuration')
        require(projected.get('run_kind') == 'technical-qualification', 'Reader lost technical qualification label')
    require(catalog.get('recorded_episode_count') == len(expected), 'Result reader lost final episode records')

    report = evidence.obj(directory / 'terminal-report.json')
    require(report.get('run_id') == directory.name and report.get('recipe_sha256') == recipe_sha,
            'Terminal report identity mismatch')
    require(report.get('scientific_result', {}).get('returned') is True
            and report['scientific_result'].get('recorded_status') == result.get('status'),
            'Terminal receipt does not confirm this controller result returned')
    require(report.get('lifecycle', {}).get('status') == 'completed'
            and report['lifecycle'].get('owned_close_succeeded') is True, 'Owned lifecycle has not successfully closed')
    require(report.get('reporting_status') == 'completed' and report.get('metadata', {}).get('status') == 'completed'
            and not report.get('errors'), 'Terminal reporting/metadata failed or remains incomplete')
    compressed = report.get('compression', {})
    require(compressed.get('status') == 'completed', f'Compression incomplete: {compressed.get("status")}')
    require(row.get('terminal_report_path') == str(directory / 'terminal-report.json')
            and row.get('terminal_reporting_status') == 'completed' and row.get('storage_state') == 'terminal_compressed'
            and row.get('current_writer_state', {}).get('value') == 'adapter_owned_closed', 'Catalog closure/compression projection is incomplete')
    compressed_files = compressed.get('files', [])
    require(compressed_files, 'No bulk gzip receipt to establish actual compression readback')
    require(len({e.get('path') for e in compressed_files}) == len(compressed_files), 'Duplicate gzip receipt paths')
    require(row.get('compression', {}).get('status') == 'completed'
            and row['compression'].get('files') == len(compressed_files)
            and row['compression'].get('receipt') == str(directory / 'terminal-report.json'),
            'Catalog compression count/status/receipt differs from receipt')
    for entry in compressed_files:
        relative = Path(entry['path'])
        require(not relative.is_absolute() and '..' not in relative.parts, 'Unsafe gzip receipt path')
        logical = directory / relative
        physical = logical.with_name(logical.name + '.gz')
        require(not logical.exists() and physical.is_file(), f'Compression did not replace original: {relative}')
        content = evidence.logical(logical)  # The actual unchanged main logical gzip reader.
        with gzip.open(physical, 'rb') as stream:
            require(sha(stream.read()) == sha(content), f'Gzip transport/logical reader disagree: {relative}')
        require(sha(content) == entry.get('sha256') and len(content) == entry.get('original_bytes')
                and physical.stat().st_size == entry.get('compressed_bytes'), f'Gzip receipt hash/size mismatch: {relative}')

    board = dashboard.Dashboard(root, state_dir=Path('/tmp/jaxatari-readback-unused-state'),
                                media_dir=Path('/tmp/jaxatari-readback-unused-media'))
    original_obj = board.reader.obj
    selected_index = {'schema': 'foundry-run-index-v1', 'records': [row], 'technical_packages': [], 'studies': []}
    def bounded_obj(path, *args, **kwargs):
        return selected_index if Path(path) == root / '.runs/index.json' else original_obj(path, *args, **kwargs)
    board.reader.obj = bounded_obj
    payload = board.payload(include_detail=False)
    require(len(payload['analysis_runs']) == 1, 'Dashboard selection did not remain bounded to this run')
    visible = payload['analysis_runs'][0]
    detail = board.detail(visible['key'])
    require(detail.get('state') in ('completed', 'completed_with_limitations'), f'Dashboard cannot read terminal success: {detail.get("state")}')
    require(detail.get('model') == config['model'] and detail.get('reasoning_effort') == config['reasoning_effort']
            and detail.get('evaluation_total') == len(expected), 'Dashboard lost configuration/final panel identity')
    require(detail.get('protocol', {}).get('kind') == 'technical-qualification', 'Dashboard lost visible technical qualification label')
    served = {entry['name']: board.artifact_data(visible['key'], i)[0]
              for i, entry in enumerate(detail['artifacts'])}
    packed_name = 'private/frozen/policy.py'
    require(packed_name in served and sha(served[packed_name]) == freeze.get('policy_sha256'), 'Dashboard cannot serve verified selected policy')
    require(served.get('private/result.json') == evidence.logical(directory / 'private/result.json'), 'Dashboard result bytes differ from recorded result')
    summary.update(ok=True, controller=profile.get('controller'), profile=profile.get('id'), parent_profile=profile['parent_profile'],
        model=config['model'], reasoning_effort=config['reasoning_effort'], source_commit=source,
        result_status=result.get('status', result.get('gameplay_status')), dashboard_state=detail['state'],
        native_learner_exit_code=status.get('native_learner_exit_code', status.get('learner_exit_code')),
        legacy_learner_exit_code=status.get('learner_exit_code'),
        learner_exit_code_projection=status.get('learner_exit_code_projection'),
        raw_returns=[{'seed': e['seed'], 'return': e.get('return', e.get('bounded_return')), 'outcome': e.get('outcome')} for e in episodes],
        policy_sha256=freeze.get('policy_sha256'), exporter_policy_files=len(policies), compressed_files=len(compressed_files),
        technical_boundary=boundary_check(directory, profile, artifacts, root, evidence, require_boundary),
        ownership_scope='Adapter-owned writers only; receipt makes no host-wide process claim.')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=DEFAULT_REPOSITORY, help='Canonical main installation (read only)')
    parser.add_argument('--require-autonomous-boundary', action='store_true',
                        help='Require retained refused interactive-open evidence for the autonomous qualification profile')
    parser.add_argument('runs', type=Path, nargs='+', help='Explicit canonical .runs/<game>/<run-id> directories')
    args = parser.parse_args()
    report = {'schema': 'technical-live-readback-v1', 'technical_only': True, 'runs': [],
              'scope': 'Read-only technical path acceptance; no scientific paper score, model/game execution, reservation or file publication.'}
    evidence = None
    try:
        with actual_readers(args.repository.resolve()) as readers:
            artifacts = readers[0]
            root = artifacts.source_root(args.repository)
            evidence = Evidence(artifacts, root)
            index = json.loads(evidence.physical(root / '.runs/index.json'))
            registry = root / '.local/jaxatari/run-registry.json'
            evidence.physical(registry)  # Hash only; never parse or publish private reservation contents.
            require(index.get('schema') == 'foundry-run-index-v1', 'Existing authoritative run index required')
            for supplied in args.runs:
                try:
                    require(not supplied.is_symlink(), 'Run directory must not be a symlink')
                    directory = supplied.resolve(strict=True)
                    rows = [r for r in index['records'] if r.get('current_path') == str(directory) and r.get('run_id') == directory.name]
                    require(len(rows) == 1, 'Run must have exactly one matching authoritative catalog owner')
                    report['runs'].append(check_run(directory, rows[0], root, readers, evidence, args.require_autonomous_boundary))
                except Exception as error:
                    report['runs'].append({'run_id': supplied.name, 'path': str(supplied), 'ok': False,
                                           'error_type': type(error).__name__, 'error': str(error)})
            evidence.unchanged()
            report['read_evidence_unchanged'] = True
            report['authoritative_index_sha256'] = evidence.before[root / '.runs/index.json']
            report['authoritative_registry_sha256'] = evidence.before[registry]
    except Exception as error:
        report['error_type'], report['error'] = type(error).__name__, str(error)
    report['ok'] = bool(report['runs']) and all(r.get('ok') for r in report['runs']) and 'error' not in report
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
