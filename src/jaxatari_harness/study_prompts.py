"""Canonical task specification and neutral instructions for progressive capability studies.

Scientific instructions (`M`) are identical across conditions and independent of
learner tools. Tool-specific guidance is isolated in a short appendix. Historical
Codex/Radix profiles do not use this module.
"""
import hashlib

from .capsules import render

# Says what the task and the working mode are, not how to research: the October capsules' RUN.md left the
# approach to the learner, and method guidance would be a condition of its own.
NEUTRAL_SYSTEM_INSTRUCTIONS = (
    'You are an autonomous game-policy developer.\n'
    'Your goal is to develop a single-file Python policy (`policy.py`) that maximizes '
    'the declared evaluation objective under the run conditions.\n'
    'Implement, test and improve your policy within the available budget. How you approach this '
    'is up to you. Use only the provided information and the tools of this session.\n'
    'You work autonomously: no user is available to answer questions or approve actions, so do not '
    'stop to ask. Submit your final policy when you are done.'
)

_NATIVE_POLICY_TOOLS = (
    '## Available tools\n\n'
    'You have seven native policy-development tools:\n'
    '- `read_policy`: read `policy.py` (optionally a line range).\n'
    '- `write_policy`: replace `policy.py` with complete UTF-8 Python source (<= 200,000 bytes).\n'
    '- `edit_policy`: apply one or more exact, atomic text replacements to `policy.py`.\n'
    '- `test_policy`: evaluate the current `policy.py` synchronously on Train starts '
    'or a protected Validation panel. It returns episode returns, outcomes, budget status, and '
    'trajectory history handles.\n'
    '- `read_history`: retrieve complete public trajectory rows for a history handle '
    'using pagination (`start`, `count <= 128`, optional `fields`). Follow `next_start` to read '
    'further pages without loss.\n'
    '- `get_status`: read `seconds_remaining`, `native_frame_budget` and `charged_native_frames` (remaining frames are the difference), the Train starts and Validation panels (under `development_folds`), and history storage usage.\n'
    '- `submit_policy`: finalize the current `policy.py` and end learning.\n\n'
)

_TEST_RESULT_KEYS = (
    '`test_policy` returns `fold`, `status`, `policy_sha256`, `episodes`, `scoring`, `max_decisions` and `budget`. '
    'Each episode reports `status`, `scoring_eligible`, `return` (an incomplete prefix if the episode did not '
    'finish validly, or null) and `return_scope`. `decisions`, `native_frames`, `episode_end`, `error` and a '
    '`history` handle appear when available, and Train episodes carry `seed` (their Train start ID). An episode '
    'is valid when it reached game-over or the test length without error. `scoring.valid_n` counts valid '
    'episodes, and `scoring.primary_mean` is their mean return only if every planned episode is valid, '
    'otherwise null.\n'
)

_HISTORY_ROW_KEYS = (
    '`read_history` returns `rows`, `next_start` and `total`. Row 0 is the reset record '
    '(`initial_observation` and startup frame costs). Each later row is one decision: `observation` '
    '(before the action), `action`, `next_observation`, `reward`, `terminated`, `truncated` and '
    '`native_frames`.'
)

_NATIVE_POLICY_TOOLS_APPENDIX = _NATIVE_POLICY_TOOLS + _TEST_RESULT_KEYS + _HISTORY_ROW_KEYS

_SHELL_ADDON_APPENDIX = (
    '\n\nYou also have a sandboxed non-login shell in the capsule workspace:\n'
    '- `exec_command`: run shell commands and Python 3.12 standard-library scripts inside the '
    'capsule (login shells are disabled, no network or repository access).\n'
    '- `write_stdin`: send input to a running command or read its further output.\n\n'
    'The capsule holds CONDITIONS.md, GAME.md and SCHEMA.md (the texts above), lab.py and reports.py. '
    'Scripts use the same service and budget as the native tools:\n'
    '- `lab.status()` returns what `get_status` returns.\n'
    '- `lab.test(policy=None, train=None, validation=False, decisions=None)` tests a fixed copy of '
    'policy.py (or the file given as `policy`) and returns what `test_policy` returns. Give `train` '
    '(a list of Train start IDs, or "all") or `validation=True`, and `decisions`.\n'
    '- `reports.history_rows(handle, start=0, stop=None, fields=None)` yields every row of a history. '
    '`reports.history_page(handle, start=0, limit=16, max_bytes=8192)` returns one bounded page.\n'
    '- `python lab.py status`, `python lab.py test --train 0 1 --decisions N` (or `--validation`) and '
    '`python lab.py finish` do the same from the command line and print the complete JSON response.\n'
    'No simulator is available.'
)

_NO_SHELL_ADDON_APPENDIX = (
    '\n\nNo shell, arbitrary filesystem access, or interactive simulator sessions are available.'
)

_GAME_TOOLS_ADDON = (
    '\n\nYou also have native tools for interactive game sessions on Train starts. Every native frame they '
    'execute, startup frames included, is charged to the same learning budget as policy tests:\n'
    '- `game_open`: open a session (at most 16 at once) and return its `session` handle.\n'
    '- `game_reset`: start the session at a Train start (`start`), with an optional decision guard '
    '`max_decisions`.\n'
    '- `game_observe`: return the current observation and state.\n'
    '- `game_step`: execute a list of 1..256 actions (IDs or ALE names), stopping at the episode end.\n'
    '- `game_rollout`: let a fresh, reset instance of the current `policy.py` act from the current state '
    'for up to `decisions` decisions or the episode end, in the same isolated process as policy tests.\n'
    '- `game_clone`: save the exact state, including the game\'s random state, as a `checkpoint` '
    '(at most 256 at once); `game_restore` continues a session exactly from it, and `game_release` frees it.\n'
    '- `game_close`: close a session.\n'
    'Game tools return `observation` (in the policy format), `terminated`, `truncated`, `decisions` (taken in '
    'this episode), `start_id` and a `history` handle; `game_step` and `game_rollout` also return `steps`, '
    '`rewards` and `reward_total`. `read_history` reads a session history in the row format above.'
)

_NO_SHELL_GAME_ADDON = '\n\nNo shell or arbitrary filesystem access is available.'

_SHELL_GAME_ADDON = (
    _SHELL_ADDON_APPENDIX.replace('lab.py and reports.py', 'lab.py, reports.py and environment.py')
    .removesuffix('No simulator is available.')
    + '- `environment.Environment()` opens a game session from Python with the same broker and budget: '
    '`env.reset(start_id)`, `env.step(action)`, `env.actions(actions)`, `env.rollout(policy, max_steps=N)` '
    '(the policy runs in your script), `env.observe()`, `env.history()`, `env.clone(policy=policy)` and '
    '`env.restore(checkpoint)` (exact continuation; `checkpoint.policy_copy()` copies attached policy memory), '
    '`checkpoint.release()` and `env.close()`.'
)

_HOST_OUTPUT_L0 = (
    '## Your reply\n\n'
    'No tools are available and there are no policy tests. Reply once with the complete `policy.py` in a '
    'fenced code block (```python ... ```). The last fenced code block of your reply is saved as `policy.py` '
    'and submitted unchanged as your final policy. A reply without a fenced code block submits no policy.\n'
)


def _host_rounds_l1(contract):
    decisions = contract['test_frames'] // 4
    return (
        '## How learning proceeds\n\n'
        'No tools are available. You work in rounds. Each reply holds the complete `policy.py` in a fenced '
        'code block (```python ... ```); the last fenced code block of your reply is saved as `policy.py`. '
        f'The host then tests it on all Train starts with a test length of {decisions:,} decisions and replies '
        'with the tested source, the test result and the trajectory of the episode with the lowest return. Instead of a new '
        'policy you can reply with SUBMIT alone to submit the current `policy.py`. Learning ends at '
        'submission or when the remaining budget can no longer pay for a test; the policy rule of the run '
        'conditions then applies. Three replies in a row without a fenced code block or SUBMIT end learning.\n\n'
        + _TEST_RESULT_KEYS.replace('`test_policy` returns', 'The test result has')
        + 'The trajectory has `rows` and `total` (the episode\'s row count). Row 0 is the reset record '
        '(`initial_observation` and startup frame costs). Each later row is one decision: `observation` '
        '(before the action), `action`, `reward`, `terminated`, `truncated` and `native_frames`; only the last '
        'row also has `next_observation`, which in every other row is the next row\'s `observation`. A '
        'trajectory over 64 KB is cut to its final rows, which the report states.\n'
    )


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _objective_text(objective):
    if objective['metric'] == 'episode_return':
        return 'raw episode return to natural game-over'
    return f'raw return through {objective["frames"]:,} native frames or earlier natural game-over'


def canonical_task_spec(recipe):
    """Build the tool-independent canonical task specification M from the resolved recipe."""
    contract = recipe.contract
    rendered = render(recipe)
    sections = [
        '# Task',
        (
            f'Develop a standalone Python policy for `{contract["game"]}` that maximizes '
            f'{_objective_text(contract["objective"])}.'
        ),
        (
            '## Policy\n\n'
            '- Save the entire policy in one standalone file: `policy.py` (UTF-8, nonempty, <= 200,000 bytes).\n'
            '- Use Python 3.12 and the Python standard library only (no third-party packages, network, '
            'subprocesses, or filesystem access).\n'
            '- Define `make_policy()` or a zero-argument `Policy` class returning an object with '
            '`act(observation)` and optional `reset()`.\n'
            '- `act(observation)` receives `{"objects": [...], "episode_step": int}` and returns an '
            'integer action ID (`0..17`) or exact uppercase ALE action name.\n'
            '- Each entry of `objects` is a dict with the keys `category`, `x`, `y`, `width`, `height`, '
            '`hud`, `orientation` and `value`. Only active objects are listed. The observation schema '
            'below names the categories. Game objects (`hud` False) have an integer box and `value` '
            'None. HUD entries (`hud` True) have a zero-size box at (0, 0) and their number in `value`. '
            '`orientation` is None unless the schema names a facing.\n'
            '- During evaluation the policy receives only the supplied observations and its own instance '
            'state, without file, network or development-service access.\n'
            '- Stateful policies using instance attributes are supported. Each evaluation episode creates '
            'a fresh isolated policy instance and calls `reset()` before step 0.'
        ),
        rendered['CONDITIONS.md'].strip(),
        '## Game Description (`GAME.md`)\n\n' + rendered['GAME.md'].strip(),
        '## Public Observation Schema (`SCHEMA.md`)\n\n' + rendered['SCHEMA.md'].strip(),
    ]
    return '\n\n'.join(sections) + '\n'


def tool_appendix(profile, contract):
    """Concise tool-specific guidance strictly matching the profile's permitted surface."""
    if profile == 'apf-a-native':
        return _NATIVE_POLICY_TOOLS_APPENDIX + _NO_SHELL_ADDON_APPENDIX + '\n'
    if profile == 'apf-b-shell':
        return _NATIVE_POLICY_TOOLS_APPENDIX + _SHELL_ADDON_APPENDIX + '\n'
    if profile == 'apf-c-native-game':
        return _NATIVE_POLICY_TOOLS_APPENDIX + _GAME_TOOLS_ADDON + _NO_SHELL_GAME_ADDON + '\n'
    if profile == 'apf-d-shell-game':
        return _NATIVE_POLICY_TOOLS_APPENDIX + _GAME_TOOLS_ADDON + _SHELL_GAME_ADDON + '\n'
    if profile == 'apf-l0-prior':
        return _HOST_OUTPUT_L0
    if profile == 'apf-l1-iterative':
        return _host_rounds_l1(contract)
    raise ValueError('unsupported study prompt profile: ' + str(profile))


def build_study_prompt_bundle(recipe):
    """Return the neutral system prompt, canonical M, tool appendix, hashes and opening items."""
    contract = recipe.contract
    profile = contract['learner_profile']
    system = NEUTRAL_SYSTEM_INSTRUCTIONS
    spec = canonical_task_spec(recipe)
    appendix = tool_appendix(profile, contract)
    opening_items = [
        {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': spec}]},
        {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': appendix}]},
    ]
    return {
        'system_instructions': system,
        'system_instructions_sha256': _sha256(system),
        'task_spec': spec,
        'task_spec_sha256': _sha256(spec),
        'tool_appendix': appendix,
        'tool_appendix_sha256': _sha256(appendix),
        'opening_items': opening_items,
    }
