"""Independent stdlib-only readback of retained O13 native evidence.

Imports no policy, observer, collector, analyzer, runtime, SDK or worker.
This script never writes the raw root, ledger or registry and starts no game.
"""
import collections
import datetime
import gzip
import hashlib
import json
import pathlib
import subprocess
import sys

RAW = pathlib.Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/diagnostics/harness-o13-return-native-20261016')
OUT = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror')
SOURCE = '47dfea900c668865ccde4c707f4f4a5cf0b669a6'
ADAPTER = '051b250249eb275f169d4c21a6e5d9ac53b91ba9'
BASE = '40786dfbf43ae2ceb391d3915a3658a60e769469'
MAIN = '4635a4584f2c0197c9074db166009a29a921d69b'
AUTH = '3726002a8d7a2de718bc35b354f159ea5dce92eec2cdba3c9e22d3c2481b17e7'
FREEZE = '5ade945670bf6d583b81861e57298ab1649529561b53ef37161ae314317c4369'
SLOTS = [dict(index=i, pair=p, mode=m, seed=s) for i, p, m, s in [
    (0, 0, 'original', 100001796), (1, 0, 'bypass', 100001796),
    (2, 1, 'bypass', 100001797), (3, 1, 'original', 100001797)]]
buffers = {}
checks = 0
sources = []


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, label):
    global checks
    if not value:
        raise AssertionError(label)
    checks += 1


def read(path):
    path = pathlib.Path(path)
    if path not in buffers:
        raw = path.read_bytes()
        require(len(raw) <= 32 * 1024 * 1024, f'bounded raw file: {path}')
        buffers[path] = raw
    return buffers[path]


def obj(path):
    return json.loads(read(path), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def pin(ref):
    raw = read(ref['path'])
    require(sha(raw) == ref['sha256'], f"raw sha: {ref['path']}")
    if 'bytes' in ref:
        require(len(raw) == ref['bytes'], f"raw size: {ref['path']}")


def git(commit, rel):
    # Metadata-only Git read; no runtime or reviewed Python source is imported.
    return subprocess.check_output(['git', '-C', str(REPO), 'show', f'{commit}:{rel}'])


def source_file(root, rel, commit, expected, base_equal=False):
    path = pathlib.Path(root) / rel
    raw = read(path)
    require(sha(raw) == expected, f'selected source hash: {rel}')
    require(raw == git(commit, rel), f'selected source Git bytes: {rel}')
    if base_equal:
        require(raw == git(BASE, rel), f'unchanged family bytes: {rel}')
    sources.append(dict(path=str(path), git_commit=commit, sha256=sha(raw), bytes=len(raw), equal_to_base=base_equal))


def objects(obs):
    return {o['category']: o for o in obs['objects'] if o['category'] in
            ('Player', 'SurfaceSubmarine', 'OxygenBar', 'CollectedDivers', 'Lives')}


def public_events(rows, end):
    """Own direct public-state scan; finite source reconstruction, no method calls."""
    events, surface, cached, lives = [], False, False, 3
    for d, row in enumerate(rows):
        before, after = objects(row['observation_before']), objects(row['observation_after'])
        p = before.get('Player')
        activation = None
        if p is not None:
            current_lives = before['Lives']['value']
            if current_lives != lives:
                surface, cached = False, False
            lives = current_lives
            oxygen, carried = before['OxygenBar']['value'], before['CollectedDivers']['value']
            if carried == 6 or (oxygen < 10 and p['y'] > 46):
                surface = True
            if p['y'] <= 46 and oxygen >= 63:
                surface = False
            if not surface or p['y'] <= 46:
                cached = False
            if surface and not cached and p['y'] > 46:
                cached = True
                active = [e for e in events if e['outcome'] == 'open']
                group = active[0]['overlap_group'] if active else len({e['overlap_group'] for e in events})
                activation = dict(activation=len(events), decision=d, overlap_group=group,
                    outcome='open', transitions=0, x=p['x'], y=p['y'], oxygen=oxygen,
                    carried=carried, lives=lives, six_divers_trigger=carried == 6,
                    low_oxygen_trigger=oxygen < 10, patrol_present='SurfaceSubmarine' in before,
                    player_absent_samples=0, player_hidden_x0_samples=0,
                    surface_patrol_absent_samples=0, surface_patrol_visible_samples=0,
                    minimum_public_refill_patrol_gap=None)
                events.append(activation.copy())
        require(row['reconstructed_return_activation'] == activation, f'public activation row {d}')
        player, patrol = after.get('Player'), after.get('SurfaceSubmarine')
        loss = max(0, before['Lives']['value'] - after['Lives']['value'])
        for event in events:
            if event['outcome'] != 'open':
                continue
            event['transitions'] += 1
            event['player_absent_samples'] += player is None
            event['player_hidden_x0_samples'] += player is not None and player['x'] == 0
            if player is not None and player['y'] <= 46:
                if patrol is None:
                    event['surface_patrol_absent_samples'] += 1
                else:
                    event['surface_patrol_visible_samples'] += 1
                    gap = max(0, patrol['x'] - player['x'] - player['width'], player['x'] - patrol['x'] - patrol['width'])
                    old = event['minimum_public_refill_patrol_gap']
                    event['minimum_public_refill_patrol_gap'] = gap if old is None else min(old, gap)
            success = player is not None and player['y'] <= 46 and after['OxygenBar']['value'] >= 63 and after['CollectedDivers']['value'] == 0
            if loss:
                event.update(outcome='life_loss', end_decision=d, life_loss=loss)
            elif success:
                event.update(outcome='refill_success', end_decision=d)
            elif event['transitions'] == 256:
                event.update(outcome='window_expired', end_decision=d)
    for e in events:
        if e['outcome'] == 'open':
            e.update(outcome='right_censored', censor=end)
    return events


def main():
    authority, binding, reservation, freeze = [obj(RAW / n) for n in ['authority.json', 'binding.json', 'reservation.json', 'runtime-freeze.json']]
    require(sha(read(RAW / 'authority.json')) == AUTH, 'selected authority')
    require(sha(read(RAW / 'runtime-freeze.json')) == FREEZE, 'selected freeze')
    for key in ['binding', 'reservation', 'runtime_freeze']:
        pin(authority[key])
    require(binding['cases'] == reservation['cases'] == SLOTS, 'fixed ordered four slots')
    require(authority['source_commit'] == binding['source']['execution_commit'] == freeze['source_commit'] == SOURCE, 'collector source')
    require(authority['adapter']['source_commit'] == authority['root_controller']['source_commit'] == freeze['adapter_commit'] == ADAPTER, 'controller source')
    require(authority['series_deadline_unix'] - authority['series_started_unix'] == 600, 'original absolute deadline')
    require(authority['case_indices'] == [0, 1, 2, 3] and authority['maximum_total_native_frames'] == 65536, 'finite series limit')
    require(reservation['development_reuse_declared'] and reservation['new_seeds'] == [] and reservation['guards_or_finals'] is False, 'development reuse, no fresh panel')
    allocation = authority['canonical_allocation_evidence']
    pin(allocation['claim']); pin(allocation['qualification'])
    require(allocation['canonical_main_commit'] == MAIN, 'preexecution Main')
    ledger = git(MAIN, 'consolidation/CONSUMED_PANELS.json')
    require(sha(ledger) == allocation['canonical_ledger_sha256'], 'canonical preexecution ledger exact Git bytes')
    claim = obj(allocation['claim']['path'])
    require(claim['record']['allocation_consumed'] is True, 'consumed before attempt')
    source_root = pathlib.Path(freeze['source_root'])
    relbase = pathlib.Path('research/jaxatari/analyses/seaquest-return-skill-20261016')
    closure_path = source_root / relbase / 'SOURCE_CLOSURE.json'
    require(sha(read(closure_path)) == freeze['files'][str(closure_path)], 'source closure frozen')
    require(read(closure_path) == git(SOURCE, str(relbase / 'SOURCE_CLOSURE.json')), 'source closure Git bytes')
    closure = obj(closure_path)
    for name, expected in closure['new_source_files'].items():
        source_file(source_root, str(relbase / name), SOURCE, expected['sha256'])
    for rel, expected in closure['unchanged_selected_family_files'].items():
        source_file(source_root, rel, SOURCE, expected['sha256'], True)
    for key in ['adapter', 'root_controller']:
        for path, expected in authority[key]['files'].items():
            rel = str(pathlib.Path(path).relative_to(freeze['adapter_root']))
            source_file(freeze['adapter_root'], rel, ADAPTER, expected)
            require(freeze['files'][path] == expected, 'runtime source in selected freeze')
    original, bypass = [read(source_root / relbase / name) for name in ['original_policy.py', 'bypass_policy.py']]
    header = b'    def return_position(self,x,y,oxygen,carried,patrol):\n'
    start = original.index(header) + len(header)
    stop = original.index(b'    def act(self, observation):', start)
    require(original[:start] + b'        return x\n\n' + original[stop:] == bypass, 'exact sole method-body replacement')
    require(sha(original) == binding['policy_sha256']['original'] and sha(bypass) == binding['policy_sha256']['bypass'], 'normative policy bytes')
    terminal, view, execution = [obj(RAW / p) for p in ['root-series/ROOT_TERMINAL.json', 'root-series/OPERATION_COSTS.json', 'ROOT_EXECUTION.json']]
    invocation = obj(RAW / 'ROOT_INVOCATION.json')
    series_claim = obj(RAW / 'SERIES_CLAIM.json')
    require(series_claim['authority_sha256'] == AUTH and series_claim['case_indices'] == [0, 1, 2, 3], 'single series claim')
    require(terminal['status'] == view['status'] == 'completed', 'terminal completed')
    require(terminal['adapter_launch_attempted'] == [True] * 4 and terminal['adapter_exit_codes'] == [0] * 4, 'four successful adapter exits')
    require(terminal['primary_error'] is None and terminal['extra_errors'] == [], 'no terminal errors')
    require(execution['actual_controller_exit_code'] == 0 and execution['launch_exception'] is None and execution['authority_sha256'] == AUTH, 'actual outer controller exit')
    pin(execution['stdout']); pin(execution['stderr'])
    require(read(execution['stderr']['path']) == b'', 'empty controller stderr')
    require(view['series']['raw_root_sha256'] == sha(read(RAW / 'root-series/ROOT_TERMINAL.json')), 'series time raw hash')
    require(view['series']['outer_elapsed_seconds'] == terminal['elapsed_seconds'] <= execution['elapsed_seconds'] < 600, 'series raw time')
    require(invocation['series_deadline_unix'] == authority['series_deadline_unix'], 'invocation original deadline')
    require(len(list((RAW / 'root-commits').glob('*ROOT_COMMIT.json'))) == 4, 'exact four commits')
    cases, all_rows = [], []
    for slot in SLOTS:
        i, mode = slot['index'], slot['mode']
        leaf = RAW / 'cases' / f'case-{i}-{mode}'
        result = obj(leaf / 'result.json')
        progress = [json.loads(s) for s in read(leaf / 'progress.jsonl').splitlines()]
        plain = gzip.decompress(read(leaf / 'public_trace.jsonl.gz'))
        require(len(plain) < 128 * 1024 * 1024, 'bounded decompressed trace')
        data = [json.loads(s) for s in plain.splitlines()]
        initial, rows = data[0]['initial_observation'], data[1:]
        all_rows.append(rows)
        require(all(result[k] == v for k, v in slot.items()), 'leaf fixed slot')
        require(result['series_deadline_unix'] == authority['series_deadline_unix'] and result['started_unix'] < authority['series_deadline_unix'], 'leaf original deadline')
        require(len(progress) == 2 * len(rows) and len(rows) == result['decisions'] <= 4096, 'trace/progress decision extent')
        previous, frames, reward, repeats = initial, 0, 0.0, collections.Counter()
        partials = []
        for d, row in enumerate(rows):
            before, after, t = row['observation_before'], row['observation_after'], row['transition']
            require(before == previous and before['episode_step'] == d and after['episode_step'] == d + 1, f'chronology {i}/{d}')
            require(type(row['action']) is int and 0 <= row['action'] <= 17, f'public action {i}/{d}')
            n = t['native_frames']
            require(type(n) is int and 1 <= n <= 4, f'actual repeat {i}/{d}')
            expected_before = dict(phase='before_step', decision=d, action=row['action'], confirmed_frames_before=frames, maximum_additional_native_frames=4)
            require(progress[2 * d] == expected_before, f'progress before {i}/{d}')
            frames += n; reward += t['reward']; repeats[n] += 1
            end = t['termination_reason']
            require(t['episode_native_frames'] == frames, f'cumulative native frames {i}/{d}')
            require(progress[2 * d + 1] == dict(phase='after_step', decision=d, confirmed_native_frames=frames, episode_end=end, observed_prefix_return=reward), f'progress after {i}/{d}')
            require(d == len(rows) - 1 or not (t['terminated'] or t['truncated'] or end), f'no rows after endpoint {i}/{d}')
            if n < 4:
                partials.append(dict(decision=d, native_frames=n, terminated=t['terminated'], termination_reason=end))
            previous = after
        last = rows[-1]['transition']
        require(frames == result['confirmed_native_frames'] and reward == result['observed_prefix_return'] == result['bounded_return'], 'actual frames/rewards equal leaf')
        eligible = ((last['terminated'] is True and last['termination_reason'] == 'game_over') or
                    (last['termination_reason'] == 'decision_guard' and len(rows) == 4096 and frames == 16384))
        require(eligible and result['return_eligible'] is True and result['gameplay_status'] == 'completed', 'natural/full-horizon bounded return eligible')
        require(result['episode_end'] == last['termination_reason'] and result['pending_effect'] is None and result['uncertain_native_frames_upper_bound'] == 0, 'no unanswered effects')
        require(result['primary_error'] is None and result['extra_errors'] == [] and result['cleanup_status'] == 'complete', 'leaf no errors')
        events = public_events(rows, result['episode_end'])
        require(events == result['observer']['events'], 'independently scanned event windows match producer')
        outer = obj(RAW / 'outer' / f'outer-case-{i}' / 'outer-result.json')
        ack_path = RAW / 'outer' / f'outer-case-{i}' / 'stdout.txt'
        ack, commit, candidate = [obj(p) for p in [ack_path, RAW / 'root-commits' / f'case-{i}-ROOT_COMMIT.json', RAW / 'outer' / f'case-{i}-COMMIT_CANDIDATE.json']]
        postpath = RAW / 'outer' / f'case-{i}-POSTFREEZE.json'
        post = obj(postpath)
        require(outer['status'] == 'exited' and outer['evaluator_exit_code'] == 0 and outer['known_process_group_empty'] is True and outer['remaining_live_process_group_members'] == [], 'actual collector exit and finite PG closure')
        require(not outer['hardkill_performed'] and not outer['deadline_reached'] and outer['automatic_retry'] is False, 'no kill/retry/deadline')
        require(outer['identity']['source_commit'] == SOURCE and outer['identity']['root_authority_sha256'] == AUTH, 'outer selected source/authority')
        require(outer['command'][outer['command'].index('--execute-case') + 1] == str(i), 'actual collector case command')
        require(ack['leaf_result_write_acknowledged'] is True and ack['result_sha256'] == sha(read(leaf / 'result.json')), 'actual write ACK result bytes')
        require(all(ack[k] == v for k, v in result.items() if k != 'reporting_status') and ack['reporting_status'] == 'complete', 'ACK all persisted fields, reporting completion')
        require(commit == candidate['proposed_root_commit'] and commit['child_exit_code'] == 0 and commit['known_worker_closure'] is True, 'actual Rootcommit candidate/exits')
        require(commit['leaf_write_ack_sha256'] == sha(read(ack_path)) and commit['result_sha256'] == sha(read(leaf / 'result.json')) and commit['postfreeze_receipt_sha256'] == sha(read(postpath)), 'Root seals ACK/result/post bytes')
        require(commit['root_authority_sha256'] == AUTH and commit['source_commit'] == SOURCE and commit['runtime_manifest_sha256'] == FREEZE, 'Root selected identity')
        require(commit['leaf_result_write_acknowledged'] and commit['source_runtime_postcheck_passed'] and post['status'] == 'passed' and post['frozen_path_count'] == len(freeze['files']), 'finite postfreeze passed')
        require(result['next_case_allowed'] is False and result['technical_status'] == 'awaiting_root_commit' and result['reporting_status'] == 'pending_write_ack', 'leaf cannot authorize successor')
        pin(candidate['raw_outer'])
        adapter_ack = obj(RAW / 'root-series' / f'adapter-case-{i}.stdout.txt')
        require(adapter_ack['candidate_sha256'] == sha(read(RAW / 'outer' / f'case-{i}-COMMIT_CANDIDATE.json')), 'adapter output binds candidate')
        costpath = RAW / 'root-series' / f'case-{i}-COST.json'
        cost = obj(costpath)
        for ref in cost['raw'].values():
            pin(ref)
        accounting = dict(charged_native_frames=frames, observed_native_frames=frames, completed_native_frames=frames, uncertain_native_frames_upper_bound=0)
        require(cost['accounting'] == accounting and cost['status'] == 'started-verified-prefix' and cost['evidence_errors'] == [], 'independent complete-prefix cost mapping')
        require(cost['adapter_exit_code'] == cost['collector_exit_code'] == 0 and cost['authority_sha256'] == AUTH, 'cost actual exits/authority')
        viewrow = view['cases'][i]
        require(viewrow['raw_root_sha256'] == sha(read(costpath)) and all(viewrow[k] == v for k, v in accounting.items()), 'cost view raw binding')
        require(cost['outer_elapsed_seconds'] == viewrow['outer_elapsed_seconds'] == outer['elapsed_seconds'] < 120, 'outer raw timing')
        stderr = read(RAW / 'outer' / f'outer-case-{i}' / 'stderr.txt')
        read(RAW / 'root-series' / f'adapter-case-{i}.stderr.txt')
        cases.append(dict(**slot, **accounting, decisions=len(rows), return_eligible=eligible,
            bounded_return=reward, episode_end=result['episode_end'], repeat_histogram=dict(repeats),
            partial_repeats=partials, trace_rows_including_initial=len(data), progress_rows=len(progress),
            compressed_trace_bytes=len(read(leaf / 'public_trace.jsonl.gz')), uncompressed_trace_bytes=len(plain),
            independently_reconstructed_public_events=events,
            outcomes=dict(collections.Counter(e['outcome'] for e in events)),
            outer_elapsed_seconds=outer['elapsed_seconds'], collector_stderr_bytes=len(stderr),
            root_commit_sha256=sha(read(RAW / 'root-commits' / f'case-{i}-ROOT_COMMIT.json'))))
    pairs = []
    for p, oi, bi in [(0, 0, 1), (1, 3, 2)]:
        a, b = all_rows[oi], all_rows[bi]
        first_action = next((d for d, (x, y) in enumerate(zip(a, b)) if x['action'] != y['action']), None)
        first_before = next((d for d, (x, y) in enumerate(zip(a, b)) if x['observation_before'] != y['observation_before']), None)
        pairs.append(dict(pair=p, seed=SLOTS[oi]['seed'], original_case=oi, bypass_case=bi,
            original_return=cases[oi]['bounded_return'], bypass_return=cases[bi]['bounded_return'],
            original_minus_bypass=cases[oi]['bounded_return'] - cases[bi]['bounded_return'],
            first_action_difference=first_action, first_public_input_difference=first_before,
            same_public_input_at_first_action_difference=(first_action is not None and a[first_action]['observation_before'] == b[first_action]['observation_before'])))
    total = sum(c['observed_native_frames'] for c in cases)
    require(total <= 65536, 'series frame ceiling')
    for path, raw in buffers.items():
        require(path.read_bytes() == raw, f'readback unchanged: {path}')
    return dict(schema='o13-independent-operations-raw-review-v1', status='verified-finite-retained-run',
        at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), raw_root=str(RAW),
        independence='No Research native analysis read; no reviewed code imported or executed. Own stdlib scan of all four traces/progress journals.',
        source_commit=SOURCE, adapter_controller_commit=ADAPTER, authority_sha256=AUTH, runtime_freeze_sha256=FREEZE,
        canonical_preexecution_main=MAIN, canonical_preexecution_ledger_sha256=sha(ledger),
        cases=cases, pairs=pairs, fixed_two_pair_mean_original_minus_bypass=sum(p['original_minus_bypass'] for p in pairs) / 2,
        total_native_frames=dict(charged=total, observed=total, completed=total, uncertain=0, maximum=65536),
        total_decisions=sum(c['decisions'] for c in cases), total_progress_rows=sum(c['progress_rows'] for c in cases),
        total_trace_rows=sum(c['trace_rows_including_initial'] for c in cases),
        terminal_controller_exit_code=0, four_root_commits=True, known_process_groups_empty=True,
        controller_series_elapsed_seconds=terminal['elapsed_seconds'], root_invocation_elapsed_seconds=execution['elapsed_seconds'],
        selected_source_comparisons=sources, raw_files=[dict(path=str(p), bytes=len(raw), sha256=sha(raw)) for p, raw in sorted(buffers.items()) if p.is_relative_to(RAW)],
        checks_passed=checks, no_new_execution=dict(native_frames=0, runtime=0, policy_worker=0, sdk=0, models=0, auth=0, registry_writes=0),
        limitations=[
            'Exactly two reused development starts, four fixed slots; no fresh/final/independent-learner inference.',
            'Finite selected source/Git byte comparisons and existing postfreeze receipts; no repeated 18044-path package/runtime hash sweep or universal host claim.',
            'Return difference is the declared bounded/natural descriptive paired diagnostic, not a causal estimate from matched states after trajectory divergence.',
            'Reconstructed activations and nested windows are not method-call telemetry, independent replicates or learned-skill utility proof by themselves.',
            'Leaf stored pending statuses are intentionally subordinate to successful actual ACK/Rootcommit; leaf charged=null is not zero.',
            'Registry terminal settlement reported separately by Root after this run; no new Registry read or mutation in this review.'
        ])


if __name__ == '__main__':
    target = OUT / 'CALCULATION.json'
    try:
        result = main()
    except BaseException as error:
        (OUT / 'FAILED_READBACK.json').write_text(json.dumps(dict(error_class=type(error).__name__, error=str(error), checks_passed=checks), indent=2) + '\n')
        raise
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in ['status', 'total_native_frames', 'total_decisions', 'pairs', 'fixed_two_pair_mean_original_minus_bypass', 'checks_passed']}))
