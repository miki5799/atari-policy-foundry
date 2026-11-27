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

_NATIVE_POLICY_TOOLS_APPENDIX = (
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
    '`test_policy` returns `fold`, `status`, `policy_sha256`, `episodes`, `scoring`, `max_decisions` and `budget`. '
    'Each episode reports `status`, `scoring_eligible`, `return` (an incomplete prefix if the episode did not '
    'finish validly, or null) and `return_scope`. `decisions`, `native_frames`, `episode_end`, `error` and a '
    '`history` handle appear when available, and Train episodes carry `seed` (their Train start ID). An episode '
    'is valid when it reached game-over or the test length without error. `scoring.valid_n` counts valid '
    'episodes, and `scoring.primary_mean` is their mean return only if every planned episode is valid, '
    'otherwise null.\n'
    '`read_history` returns `rows`, `next_start` and `total`. Row 0 is the reset record '
    '(`initial_observation` and startup frame costs). Each later row is one decision: `observation` '
    '(before the action), `action`, `next_observation`, `reward`, `terminated`, `truncated` and '
    '`native_frames`.'
)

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
