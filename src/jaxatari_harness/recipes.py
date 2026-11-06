"""Immutable resolved inputs and structural method validation; no name routing."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


@dataclass(frozen=True)
class ResolvedRecipe:
    canonical_json: str

    @property
    def sha256(self):
        return sha256(self.canonical_json.encode()).hexdigest()

    def as_dict(self):
        return json.loads(self.canonical_json)


APIS = {
    'baseline-a2': ('single-file', {'evaluation', 'sessions', 'public-history'}),
    'sessions-v3': ('single-file', {'evaluation', 'sessions', 'public-history', 'checkpoints', 'probe'}),
    'classic-v4': ('single-file', {'evaluation', 'sessions', 'public-history', 'checkpoints', 'predictions', 'probe'}),
    'instruments-v412': ('python-bundle', {'evaluation', 'sessions', 'public-history', 'checkpoints', 'instruments', 'repair', 'policy-bundle'}),
    'hypotheses-v414': ('python-bundle', {'evaluation', 'sessions', 'public-history', 'checkpoints', 'instruments', 'repair', 'policy-bundle', 'hypotheses'}),
}


def validate_profile(profile):
    from .contracts import DevelopmentPanels, normalize_completion_contract
    if profile.get('backend') not in ('codex', 'opencode'):
        raise ValueError('supported learner backends are codex and opencode')
    if profile.get('controller') == 'controlled-search':
        from .controllers.search import validate_profile as validate_search
        validate_search(profile)
        return
    if profile.get('controller') != 'autonomous':
        raise ValueError('unsupported learning controller')
    policy, capabilities = APIS[profile['public_api']]
    if profile['policy_format'] != policy or set(profile['capabilities']) != capabilities:
        raise ValueError('inconsistent tools and policy format')
    for key in ('learning_seconds', 'learning_native_frames', 'final_max_decisions', 'final_timeout_seconds', 'final_panel_size'):
        if type(profile.get(key)) is not int or profile[key] <= 0:
            raise ValueError('positive integer required: ' + key)
    panels = DevelopmentPanels(profile['panels'], **profile['panel_contract'])
    completion = normalize_completion_contract(profile['completion'])
    for name, count in completion['required_folds'].items():
        if name not in panels.protected or count > len(panels.protected[name]):
            raise ValueError('completion requires unavailable validation folds')
    if type(profile['sticky_probability']) not in (int, float) or not 0 <= profile['sticky_probability'] <= 1:
        raise ValueError('invalid sticky probability')
    if profile.get('learner_context'):
        from .backends.codex_context import validate_contract
        validate_contract(profile)
    if profile.get('interaction_contract'):
        from .capabilities.interaction import validate
        validate(profile['interaction_contract'])
    if profile.get('information_contract'):
        from .capabilities.information import validate
        validate(profile['information_contract'], profile['panels'], profile['learning_native_frames'], profile=profile)
    if profile['backend'] == 'opencode':
        options = profile['backend_options']
        if options['transport'] not in ('shell', 'native') or options['context_profile'] not in ('legacy', 'integrated', 'full', 'compact'):
            raise ValueError('unsupported OpenCode transport/context')
        if options['transport'] == 'native':
            from .backends.opencode.contracts import bridge_contract
            selected = bridge_contract(options['bridge_contract'])
            if set(selected['folds']) != set(profile['panels']) or selected['exploration_seeds'] != list(panels.reusable):
                raise ValueError('native tool contract differs from development distribution')
    for name in profile.get('frozen_research_artifacts', []):
        if Path(name).name != name or name in ('.', '..', 'policy.py', 'freeze.json'):
            raise ValueError('invalid research artifact')
