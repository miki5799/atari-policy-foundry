"""Canonical task specification and neutral instructions for progressive capability studies.

Scientific instructions (`M`) are identical across conditions and independent of
learner tools. Tool-specific guidance is isolated in a short appendix. Historical
Codex/Radix profiles do not use this module.
"""
import hashlib

from .capsules import render

SPEC_VERSION = 'apf-study-spec-v2'

NEUTRAL_SYSTEM_INSTRUCTIONS = (
    'You are an autonomous game-policy developer for Atari Policy Foundry.\n'
    'Your goal is to discover a single-file Python policy (`policy.py`) that maximizes '
    'the declared evaluation objective under the run conditions.\n'
    'Base every engineering decision on observed evidence from your permitted tools. '
    'Do not fabricate measurements, assume unobserved game mechanics, or claim results '
    'you did not measure. Use only the tools provided in this session, manage your '
    'native-frame budget and wall time deliberately, and submit your final policy when ready.'
)

_NATIVE_POLICY_TOOLS_APPENDIX = (
    '## Available tools\n\n'
    'You have seven native policy-development tools:\n'
    '- `read_policy`: read `policy.py` (optionally a line range).\n'
    '- `write_policy`: replace `policy.py` with complete UTF-8 Python source (<= 200,000 bytes).\n'
    '- `edit_policy`: apply one or more exact, atomic text replacements to `policy.py`.\n'
    '- `test_policy`: evaluate the current `policy.py` synchronously on permitted Train starts '
    'or a protected Validation panel; returns episode returns, outcomes, budget status, and '
    'authorized trajectory history handles.\n'
    '- `read_history`: retrieve complete public trajectory rows for an authorized history handle '
    'using pagination (`start`, `count <= 128`, optional `fields`). Follow `next_start` to read '
    'further pages without loss.\n'
    '- `get_status`: inspect remaining native learning frames, wall time, development folds, and '
    'history storage usage.\n'
    '- `submit_policy`: finalize the current `policy.py` and end learning.'
)

_SHELL_ADDON_APPENDIX = (
    '\n\nYou also have a sandboxed non-login shell in the capsule workspace:\n'
    '- `exec_command`: run shell commands and Python 3.12 standard-library scripts inside the '
    'capsule (login shells are disabled; no network or repository access).\n'
    '- `write_stdin`: interact with or poll a running shell session.\n'
    'Shell scripts share the exact same broker permissions as the native tools (for example, '
    '`reports.history_page` and `lab.py` read authorized policy-test histories and run policy '
    'tests; interactive simulator sessions are unavailable).'
)

_NO_SHELL_ADDON_APPENDIX = (
    '\n\nNo shell, arbitrary filesystem access, or interactive simulator sessions are available.'
)


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _objective_text(objective):
    if objective['metric'] == 'episode_return':
        return 'raw episode return to natural game-over (default independent evaluation cap: 108,000 native frames)'
    return f'raw return through {objective["frames"]:,} native frames or earlier natural game-over'


def canonical_task_spec(recipe):
    """Build the tool-independent canonical task specification M from the resolved recipe."""
    contract = recipe.contract
    rendered = render(recipe)
    sections = [
        '# Canonical Task Specification (`M`)',
        (
            f'Develop a standalone Python policy for `{contract["game"]}` that maximizes '
            f'{_objective_text(contract["objective"])}.'
        ),
        (
            '## Policy Contract (Single File)\n\n'
            '- Save the entire policy in one standalone file: `policy.py` (UTF-8, nonempty, <= 200,000 bytes).\n'
            '- Use Python 3.12 and the Python standard library only (no third-party packages, network, '
            'subprocesses, or filesystem access).\n'
            '- Define `make_policy()` or a zero-argument `Policy` class returning an object with '
            '`act(observation)` and optional `reset()`.\n'
            '- `act(observation)` receives `{"objects": [...], "episode_step": int}` and returns an '
            'integer action ID (`0..17`) or exact uppercase ALE action name.\n'
            '- Stateful policies using instance attributes are supported; each evaluation episode creates '
            'a fresh isolated policy instance and calls `reset()` before step 0.'
        ),
        (
            '## Selection and Submission\n\n'
            '- Every structurally admissible policy submitted to a policy test is archived immutably by SHA-256.\n'
            '- Explicit submission (`submit_policy`) of a valid `policy.py` is final and authoritative.\n'
            '- You may return to an earlier candidate by writing its source to `policy.py` and submitting it.\n'
            '- If learning ends for any reason without a submission, the supervisor falls back to the last '
            'candidate that completed at least one scoring-eligible episode in a policy test (`valid_n >= 1`). '
            'Untested files and tests with zero completed episodes (such as runtime crashes, cancellations, '
            'or budget-exhausted zero-episode tests) are never promoted.'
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
    """Return the versioned neutral system prompt, canonical M, tool appendix, hashes and opening items."""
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
        'spec_version': SPEC_VERSION,
        'system_instructions': system,
        'system_instructions_sha256': _sha256(system),
        'task_spec': spec,
        'task_spec_sha256': _sha256(spec),
        'tool_appendix': appendix,
        'tool_appendix_sha256': _sha256(appendix),
        'opening_items': opening_items,
    }
