#!/usr/bin/env python3
"""Audit all four retained public trajectories; execute no game or policy."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def analyze(root):
    binding = json.loads((root/'binding.json').read_bytes())
    cases, traces = [], {}
    for index, mode in enumerate(('original','candidate','candidate','original')):
        directory = root/'cases'/f'case-{index}-{mode}'
        result = json.loads((directory/'result.json').read_bytes())
        claim = json.loads((directory/'CLAIM.json').read_bytes())
        terminal = json.loads((root/f'root-case-{index}-terminal.json').read_bytes())
        expected = dict(case_index=index, pair=index//2, mode=mode,
                        seed=binding['design']['fresh_exploration_seeds'][index//2], maximum_native_frames=32768,
                        contract_id=binding['contract_id'])
        assert binding['design']['mode_order_by_pair'][index//2][index%2] == mode
        for key, value in expected.items():
            assert result[key] == claim[key] == value
        assert terminal['case'] == index and terminal['contract_id'] == binding['contract_id']
        assert terminal['binding_sha256'] == sha(root/'binding.json')
        assert terminal['closure_verified'] is True
        outer = terminal['supervisor']
        assert outer['evaluator_exit_code'] == 0 and not outer['deadline_reached']
        assert outer['known_process_group_empty'] is True and outer['remaining_live_process_group_members'] == []
        with gzip.open(directory/'public_trace.jsonl.gz','rt') as stream:
            trace = [json.loads(line) for line in stream]
        progress = [json.loads(line) for line in (directory/'progress.jsonl').read_text().splitlines()]
        steps = trace[1:]
        assert len(steps) == result['decisions'] and len(progress) == 2*len(steps)
        frames, reward = 0, 0
        life_losses = hide_onsets = window_losses = window_decisions = 0
        previous = trace[0]['initial_observation']
        encounters = []
        for decision, row in enumerate(steps):
            assert row['observation_before'] == previous
            previous = row['observation_after']
            transition = row['transition']
            if decision < len(steps)-1:
                assert not transition['terminated'] and not transition['truncated']
            assert type(transition['native_frames']) is int and 0 < transition['native_frames'] <= 4
            before, after = progress[2*decision:2*decision+2]
            assert before['phase'] == 'before_step' and after['phase'] == 'after_step'
            assert before['decision'] == after['decision'] == decision
            assert before['known_native_frames'] == frames and before['requested_action'] == row['action']
            frames += transition['native_frames']; reward += transition['reward']
            assert after['known_native_frames'] == frames and after['observed_prefix_return'] == reward
            if row['public_moving_shark_encounters']:encounters.append(decision)
            before_objects, after_objects = row['observation_before']['objects'], row['observation_after']['objects']
            before_lives = next(o['value'] for o in before_objects if o['category']=='Lives')
            after_lives = next(o['value'] for o in after_objects if o['category']=='Lives')
            loss = max(0, before_lives-after_lives); life_losses += loss
            players = [next((o for o in objects if o['category']=='Player'),None)
                       for objects in (before_objects,after_objects)]
            hide_onsets += bool(all(players) and players[0]['x']>0 and players[1]['x']==0)
            if encounters and decision < encounters[0]+80:
                window_decisions += 1; window_losses += loss
        assert frames == result['known_native_frames'] <= 32768
        assert reward == result['bounded_return'] == result['observed_prefix_return']
        assert result['technical_status'] == 'completed' and result['episode_end'] == 'game_over'
        assert not result['error_dimensions'] and not steps[-1]['transition']['truncated']
        assert steps[-1]['transition']['terminated'] is True
        assert len(encounters) == result['public_encounter_eligible_rows']
        assert encounters[0] == result['first_public_encounter_decision']
        assert (life_losses,hide_onsets,window_losses,window_decisions) == (
            result['public_life_losses'],result['public_death_hide_onsets'],
            result['encounter_window_public_life_losses'],result['encounter_window_decisions'])
        traces[index] = trace
        cases.append({key: result[key] for key in ('case_index','pair','mode','seed','technical_status','episode_end',
            'known_native_frames','decisions','bounded_return','public_life_losses','public_death_hide_onsets',
            'first_public_encounter_decision','encounter_window_decisions','encounter_window_public_life_losses',
            'public_encounter_eligible_rows','error_dimensions')} | dict(closure_verified=True,
            elapsed_seconds=outer['elapsed_seconds'],full_progress_and_trace_accounting_verified=True,
            evidence_sha256={name:sha(directory/name) for name in ('CLAIM.json','progress.jsonl','public_trace.jsonl.gz','result.json')},
            root_terminal_sha256=sha(root/f'root-case-{index}-terminal.json')))
    pairs = []
    for original, candidate in ((0,1),(3,2)):
        a,b = traces[original],traces[candidate]
        assert a[0] == b[0]
        first_difference = None
        for decision,(x,y) in enumerate(zip(a[1:],b[1:])):
            assert x['observation_before'] == y['observation_before']
            if x['action'] != y['action']:
                first_difference = dict(decision_zero_index=decision,common_observation=True,
                    original_action=x['action'],candidate_action=y['action'],
                    public_encounters=x['public_moving_shark_encounters'])
                break
        assert first_difference is not None
        pairs.append(dict(pair=cases[original]['pair'],seed=cases[original]['seed'],
            original_return=cases[original]['bounded_return'],candidate_return=cases[candidate]['bounded_return'],
            return_difference_descriptive_only=cases[candidate]['bounded_return']-cases[original]['bounded_return'],
            first_action_difference=first_difference))
    variation = []
    for first,second in ((0,3),(1,2)):
        a,b = traces[first],traces[second];prior_same=True
        for decision,(x,y) in enumerate(zip(a[1:],b[1:])):
            if x['observation_before'] != y['observation_before']:
                variation.append(dict(mode=cases[first]['mode'],first_public_difference_decision_zero_index=decision,
                                      all_prior_actions_identical=prior_same))
                break
            prior_same = prior_same and x['action'] == y['action']
    return dict(schema='seaquest-local-repair-analysis-v1',status='all-four-predeclared-cases-completed',
        analysis_tool_sha256=sha(Path(__file__)),
        binding_sha256=sha(root/'binding.json'),source_commit=binding['source']['frozen_execution_commit'],
        runtime_freeze_sha256=sha(root/'runtime-freeze.json'),reservation_sha256=sha(root/'reservation.json'),
        native_frames=sum(row['known_native_frames'] for row in cases),maximum_native_frames=131072,
        cases=cases,paired_starts=pairs,between_seed_public_variation=variation,
        original_return_mean_descriptive=sum(cases[i]['bounded_return'] for i in (0,3))/2,
        candidate_return_mean_descriptive=sum(cases[i]['bounded_return'] for i in (1,2))/2,
        provider_requests=0,new_learner_runs=0,independent_discovery_replications=0,
        conclusion='Public moving-shark-dependent action change reproduced before trajectory divergence; no demonstrated avoidance advantage in the predeclared first80-decision windows; paired total-return directions conflict.',
        limitations=['Two intentionally paired starts of one existing controller repair; no statistical superiority or independent learner claim.',
                     'First encounter windows have no life loss in either arm; later exposure counts differ after action divergence.',
                     'Both early mechanism observations are the same common shark configuration before between-seed variation at decision103, not two distinct threat situations.',
                     'Public life/proximity/death-hide indicators do not identify a causal shark collision.',
                     'Positive between-seed trace variation is finite evidence for these two starts and policies; no full state/RNG determinism proof.',
                     'No automatic retry, extension, additional seed or policy revision follows this result.'])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=analyze(args.root)
    with args.output.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({key:result[key] for key in ('status','native_frames','original_return_mean_descriptive','candidate_return_mean_descriptive','conclusion')}))
