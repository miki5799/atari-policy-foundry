"""English instructions and public values derived from the experiment."""
from .environments.actions import ACTION_NAMES
from .tool_offers import operations


def client_module(contract):
    values = {'STARTS': tuple(contract['panels'].get('train', ())), 'FOLDS': tuple(contract['panels']),
              'TEST_FRAMES': contract['test_frames'], 'OPERATIONS': operations(contract),
              'ACTION_REPEAT': contract['action_repeat']}
    return ('"""Generated public learning conditions."""\n'
            + ''.join(f'{key} = {value!r}\n' for key, value in values.items()))


def agents():
    return ('# Learning workspace\n\nRead RUN.md, GAME.md, CONDITIONS.md and TOOLS.md. '
            'SCHEMA.md describes policy observations. Use the public tools in this capsule.\n')


def _goal(value):
    if value['metric'] == 'episode_return':
        return 'raw return to the natural end of the episode'
    return f'raw return through {value["frames"]:,} native frames or earlier natural game-over'


def _test_scope(contract):
    """State plainly when policy tests measure less than the objective counts."""
    horizon, objective = contract['test_frames'], contract['objective']
    if horizon == 'chosen':
        counted = ('the whole episode' if objective['metric'] == 'episode_return'
                   else f'{objective["frames"]:,} native frames')
        return ('You set the length of every policy test (`decisions=N`, N decisions of four native '
                'frames each). Longer tests show more of an episode but use more of the learning '
                'budget; shorter tests leave budget for more and more varied experience. The '
                f'objective counts {counted}; a shorter test measures only its opening part.')
    if objective['metric'] == 'episode_return':
        return (f'Policy tests stop after {horizon:,} native frames, so their returns cover only the '
                'opening part of an episode. The objective counts the whole episode. A policy that '
                'scores early can lead in tests and still fall behind over a full episode.')
    if horizon < objective['frames']:
        return (f'Policy tests stop after {horizon:,} native frames; the objective counts '
                f'{objective["frames"]:,}. Test returns cover only the opening part of that horizon.')
    return None


def instructions(contract):
    objective = _goal(contract['objective'])
    parts = ['# Research task',
             f'Write a Python policy for {contract["game"]} that maximizes {objective}. '
             'Save your selected policy as policy.py, then run `python finish.py`.']
    mode = contract['instructions']
    if mode == 'model':
        parts.append('Develop a useful model of the game mechanics. Choose experiments that distinguish '
                     'plausible explanations and guide better decisions. Keep the model and tests as '
                     'simple as the evidence permits. Spend frames and time on uncertainty that can '
                     'change the policy, and stop a line of inquiry when further detail will not help.')
    if mode == 'repair':
        parts.append('Use the instrument and repair guides to reproduce a consequential failure from '
                     'a recorded public start, test a local decision contract, and check the proposed '
                     'repair against the baseline on matching starts. Preserve unknown outcomes.')
    if mode == 'hypothesis':
        parts.append('Use the hypothesis guide to implement competing forecasts, seek a public state '
                     'where they disagree, and record predictions before measuring matched alternatives. '
                     'Distinguish model forecasts, policy choices and observed results.')
    if contract['journal'] == 'notes':
        parts.append('Keep a short research journal. Before a measurement, record the question and your '
                     'prediction. Afterward, record the observed result and the decision it informs.')
    return '\n\n'.join(parts) + '\n'


def tools(contract):
    rpc = operations(contract)
    lines = ['# Public tools', '',
             'Run `python lab.py --help` for command examples or import `lab`. '
             'Only the operations below are admitted. Native OpenCode tools use this same mailbox.', '',
             'Save an entry point named policy.py or a policy/ directory with policy.py and local '
             'Python modules. Implement `make_policy()` or `Policy()`, then '
             '`act(observation)` and optionally `reset()`. Return an action ID or exact action name. '
             'See SCHEMA.md. The test and submission capture immutable policy sources.', '',
             ('Every policy test needs an explicit length: pass `--decisions N`.'
              if contract['test_frames'] == 'chosen' else 'The test length is fixed by the run.')]
    fresh = contract['panels'].get('fresh')
    if fresh:
        lines.append('`python lab.py test --fresh N` draws N new Train episodes.')
    else:
        lines.append('`python lab.py test --train all` tests the entire Train pool. Use `--train 0 1` '
                     'to select IDs or `--validation` to take the next available protected panel.')
    if 'evaluation' in rpc:
        lines.append('Tests return a background job. Use `python lab.py result ID` to retrieve it '
                     'or `python lab.py cancel ID` to stop pending work. Completed results remain retrievable.')
    else:
        lines.append('Tests wait for completion.')
    if contract['tools'] == 'policy-tests':
        feedback = {'blind': 'Feedback is admission and source identity.',
                    'scalar': 'Feedback includes scalar returns and episode completion for the selected panel.',
                    'trajectory': 'Feedback includes scalar results and public history handles.'}
        lines.append(feedback[contract['feedback']] + ' Status exposes remaining wall time.')
    else:
        lines += ['', 'Use `with environment.Environment() as env` to open a session. '
                  + ('Call `env.reset()` to draw a fresh start. ' if fresh else
                   'Call `env.reset(start_id)` to select a fixed Train start. ')
                  + 'Use `env.step(action)`, `env.observe()` or `env.history()`. '
                  'The action stream and adaptive `env.rollout` are also available.']
        if 'repeat' in rpc['experiment']:
            lines.append('`env.repeat(start_id)` replays an observed Train start and is charged normally. '
                         'Get the current start ID from `env.start_id`.')
        if 'clone' in rpc['experiment']:
            lines.append('Use `env.clone(policy=policy)` and `env.restore(checkpoint)` for repeatable '
                         'branches. Use `checkpoint.policy_copy()` to copy attached instance memory, '
                         '`env.replay_memory` to condition fresh memory on public observations and '
                         '`checkpoint.release()` when done.')
        if contract['tools'] in ('classic', 'instruments', 'hypotheses'):
            lines.append('Use `predictions.test_predictions` to test predeclared forecasts on '
                         'a restored checkpoint. The report distinguishes observed targets from unknown values.')
        if 'probe' in rpc:
            lines.append('Use `lab.request(op="probe", checkpoint=checkpoint.id, actions=[[0], [1]])` '
                         'to compare action-only branches from a checkpoint.')
        if contract['tools'] in ('instruments', 'hypotheses'):
            lines.append('See INSTRUMENTS.md and REPAIR.md for executable public helpers.')
        if contract['tools'] == 'hypotheses':
            lines.append('See HYPOTHESES.md for model comparison and repeatable experiments.')
    lines += ['', 'Use `reports.page(rows)` to inspect a bounded set of public records.']
    if 'experiment' in rpc:
        lines.append('Read a public history by handle using `reports.history_page(handle)`.')
    if contract['tools'] != 'policy-tests':
        lines.append('Use `reports.compare_evaluations(baseline, candidate)` for finished policy tests '
                     'with matching public starts, return metric and horizon.')
    if 'research' in rpc:
        lines += ['', 'For a structured journal, use `lab.request("declare", op="research", '
                  'hypothesis=..., prediction=..., test=...)`. Record a result with '
                  '`lab.request("result", op="research", id=..., observed=..., revision=..., '
                  'evidence_refs=[...])` using measured receipts from after declaration. '
                  'Retrieve records with `lab.request("context", op="research", id=...)`, '
                  'or omit the ID for recent evidence.']
    return '\n'.join(lines) + '\n'


def document(contract):
    startup = contract['startup']
    noop_frames = startup['noop_native_frames']
    lines = ['# Run conditions', '', f'Game: {contract["game"]}.',
             f'Learning budget: {contract["learning_native_frames"]:,} native frames and '
             f'{contract["learning_seconds"]:,} wall seconds.',
             f'Action repeat: {contract["action_repeat"]} native frames per decision. '
             f'Sticky-action probability: {contract["sticky_probability"]}. Rewards are unclipped.',
             'Public action IDs: ' + ', '.join(f'{i}={name}' for i, name in enumerate(ACTION_NAMES)) + '.',
             (f'Reset presses {startup["activation"]} for one native frame.'
              if startup['activation'] else 'Reset needs no activation action.'),
             (f'Before policy control, reset draws uniformly from {noop_frames[0]} to {noop_frames[1]} native NOOP frames.'
              if noop_frames else 'Reset has no automatic NOOPs.'),
             'Start actions are nonsticky. Start frames count toward the learning budget. '
             'The policy horizon and return begin after startup. A natural end during startup scores zero policy return.']
    if contract['controller'] == 'controlled-search':
        search = contract['search_contract']
        lines += [f'Generation is tool-free with {search["k"]} opportunities and '
                  f'{search["generation_stop_seconds"]} seconds per opportunity.',
                  f'The controller owns the {search["A"]}-episode A panel and the {search["V"]}-episode V panel.',
                  f'Candidate tests measure {_goal(contract["objective"])} on the assigned panels.']
    else:
        panels = contract['panels']
        validation = panels.get('validation', [])
        horizon = contract['test_frames']
        if panels.get('fresh'):
            lines += ['', 'Every new Train episode draws a fresh start. There is no separate Validation panel.']
        else:
            lines += ['', f'Train start IDs: {panels["train"]}. '
                      f'Validation: {len(validation)} optional one-use panels'
                      + (f' with {len(validation[0])} starts each.' if validation else '.')]
        lines += ['Policy test horizon: ' + ('chosen per test.' if horizon == 'chosen' else f'{horizon:,} native frames.')]
        scope = _test_scope(contract)
        if scope:
            lines.append(scope)
        lines.append('The final policy is captured on submission. At the deadline the supervisor checks '
                     'the last saved policy. Measured test prefixes and actual frame use are retained.')
    evaluation = contract['evaluation']
    lines += ['', '## Independent final evaluation', '']
    if evaluation:
        role, count = next(iter(evaluation['starts'].items()))
        lines += [f'After freeze: {count} {role} starts scored on {_goal(evaluation)}.']
        if (evaluation['metric'], evaluation.get('frames')) != (contract['objective']['metric'],
                                                                contract['objective'].get('frames')):
            lines.append('This final score differs from the learning objective stated above.')
        if 'cap_frames' in evaluation:
            lines.append(f'Episode cap: {evaluation["cap_frames"]:,} native policy frames. '
                         'Reaching the cap ends the episode; its return up to the cap counts in full.')
        lines.append('A complete fresh panel is needed for a primary mean. Development starts are diagnostic.')
        if 'sticky' in evaluation or 'startup' in evaluation:
            lines.append(f'Final sticky-action probability: {evaluation.get("sticky", contract["sticky_probability"])}. '
                         f'Final startup NOOPs: {evaluation.get("startup", "noops" if noop_frames else "none")}.')
    else:
        lines += ['This run learns and freezes a policy. A final evaluation can be selected separately.']
    return '\n'.join(lines) + '\n'
