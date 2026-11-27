"""The `codex-0.160` learner profile: Codex 0.160's base instructions and opening context.

The base instructions are the pinned catalog's `instructions_template` for the model, as
Codex sends them. The opening items follow what Codex 0.160 sent in our Codex runs
(`exec --ignore-user-config`, `approval_policy=never`, `workspace-write` with the capsule
as the writable root): a developer message with the permissions and default collaboration
mode, a user message with the environment context, and the same task prompt as the Codex
backend. Values describe this run's capsule and Seatbelt profile.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the permission instructions
(`prompts/templates/permissions/`), the environment context (`core/src/context/`) and the
compaction threshold and token estimate (`protocol/src/openai_models.rs`
`auto_compact_token_limit`, `core/src/context_manager/history.rs`).
"""
import hashlib
import json
import os
import time
from pathlib import Path

from ..foundation_codex_context import CATALOG_SHA256, PROMPT
from ...resources import SHARED, TRUSTED
from .unified_exec import SHELL

CATALOG = SHARED / TRUSTED['trusted/learner-model-catalog.json']
# A model missing from the catalog on an OpenAI-compatible provider (`allow_fallback`) gets this
# model's profile, including its context threshold.
DEFAULT_MODEL = 'gpt-6.1-sol'


def _catalog_entries():
    data = CATALOG.read_bytes()
    if hashlib.sha256(data).hexdigest() != CATALOG_SHA256:
        raise ValueError('pinned Codex model catalog changed')
    return json.loads(data)['models']


def _catalog_model(model, *, allow_fallback=False):
    models = _catalog_entries()
    entries = [entry for entry in models if entry['slug'] == model]
    if len(entries) == 1:
        return entries[0]
    if allow_fallback and not entries:
        fallback = [entry for entry in models if entry['slug'] == DEFAULT_MODEL]
        if len(fallback) == 1:
            return fallback[0]
    raise ValueError('codex-0.160 profile requires a single pinned catalog entry for ' + model)


def base_instructions(model, *, allow_fallback=False):
    return _catalog_model(model, allow_fallback=allow_fallback)['model_messages']['instructions_template']


# The study profiles compact every model at the threshold gpt-6.1-sol has in the pinned catalog
# (90% of 272,000), so context does not differ between models; newer Codex catalogs give some
# models 500,000 tokens. Every model they run needs a window of at least this size.
STUDY_COMPACTION_LIMIT = 244_800


def compaction_limit(model, *, allow_fallback=False, study=False):
    """Codex 0.160's auto-compaction threshold (`ModelInfo::auto_compact_token_limit`): 90% of
    the catalog context window, which lies below the 95% effective window. Codex compacts once
    the context reaches it (`compaction.py`). The study profiles use `STUDY_COMPACTION_LIMIT`."""
    if study:
        return STUDY_COMPACTION_LIMIT
    return _catalog_model(model, allow_fallback=allow_fallback)['context_window'] * 9 // 10


def context_tokens(last_total_tokens, items_since):
    """Codex 0.160's `get_total_token_usage`: the last response's reported `total_tokens` plus
    an estimate of the items added since (model-visible bytes / 4, rounded up), with the
    items' serialized JSON standing in for Codex's model-visible byte estimate."""
    estimate = sum(len(json.dumps(item, separators=(',', ':')).encode()) for item in items_since)
    return last_total_tokens + (estimate + 3) // 4


def _denied(identity):
    return [('path', str(Path(identity['base_prefix']) / 'lib/python3.12/site-packages')),
            ('glob', '/private/tmp/**'), ('glob', '/tmp/**')]


def permissions(capsule, identity):
    denied = '\n'.join(f'- {kind} `{value}`' for kind, value in _denied(identity))
    return ('<permissions instructions>\n'
            'Filesystem sandboxing defines which files can be read or written. `sandbox_mode` is '
            '`workspace-write`: The sandbox permits reading files, and editing files in `cwd` and '
            '`writable_roots`. Editing files in other directories requires approval. Network access is '
            'restricted.\n'
            'Approval policy is currently never. Do not provide the `sandbox_permissions` for any reason, '
            'commands will be rejected.\n'
            f' The writable root is `{capsule}`.\n'
            '## Denied filesystem reads\n'
            'The active permission profile denies reading these paths/globs. Do not request escalation or '
            'additional permissions to read them; these denials are policy restrictions.\n'
            f'{denied}\n'
            '</permissions instructions>')


def collaboration(model, *, allow_fallback=False):
    text = _catalog_model(model, allow_fallback=allow_fallback)['model_messages']['collaboration_modes']['default']
    return f'<collaboration_mode>{text}</collaboration_mode>'


def _timezone():
    zone = os.path.realpath('/etc/localtime')
    return zone.split('/zoneinfo/', 1)[1] if '/zoneinfo/' in zone else time.strftime('%Z')


def environment(capsule, identity, *, today=None, timezone=None):
    prefix = Path(identity['base_prefix'])
    entries = [('write', 'path', capsule)]
    entries += [('read', 'path', prefix / name) for name in ('Python', 'bin/python3.12', 'lib/python3.12')]
    entries += [('deny', kind, value) for kind, value in _denied(identity)]
    entries += [('read', 'special', ':minimal'), ('deny', 'special', ':root'), ('read', 'path', SHELL)]
    flag = {'deny': ' escalatable="false"'}
    rendered = ''.join(f'<entry access="{access}"{flag.get(access, "")}><{kind}>{value}</{kind}></entry>'
                       for access, kind, value in entries)
    return ('<environment_context>\n'
            f'  <cwd>{capsule}</cwd>\n'
            f'  <shell>{Path(SHELL).name}</shell>\n'
            f'  <current_date>{today or time.strftime("%Y-%m-%d")}</current_date>\n'
            f'  <timezone>{timezone or _timezone()}</timezone>\n'
            f'  <filesystem><workspace_roots><root>{capsule}</root></workspace_roots>'
            f'<permission_profile type="managed"><file_system type="restricted">{rendered}'
            '</file_system></permission_profile></filesystem>\n'
            '</environment_context>')


def opening(model, capsule, identity, *, allow_fallback=False, **values):
    """The first input items of a `codex-0.160` run."""
    text = lambda value: {'type': 'input_text', 'text': value}
    return [
        {'type': 'message', 'role': 'developer',
         'content': [text(permissions(capsule, identity)),
                     text(collaboration(model, allow_fallback=allow_fallback))]},
        {'type': 'message', 'role': 'user', 'content': [text(environment(capsule, identity, **values))]},
        {'type': 'message', 'role': 'user', 'content': [text(PROMPT)]},
    ]
