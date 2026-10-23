"""Resolve committed named profiles without reserving or starting a run."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

PROFILE_ROOT = Path(__file__).resolve().parents[2] / "configs/scaffolds"


def catalog(profile_root=None):
    root = Path(profile_root) if profile_root is not None else PROFILE_ROOT
    value = json.loads((root / "catalog.json").read_text())
    if value.get("schema_version") != 1 or not isinstance(value.get("profiles"), dict):
        raise ValueError("invalid profile catalog")
    for name, entry in value["profiles"].items():
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or
                entry.get("file") != name + ".json" or
                not re.fullmatch(r"[0-9a-f]{40}", entry.get("source_commit", ""))):
            raise ValueError("invalid profile catalog entry")
    if profile_root is None:
        from .runtime_package import selected_profiles
        selected = selected_profiles(root.parents[1])
        if selected is not None:
            if not selected <= value['profiles'].keys():
                raise ValueError('Package selected unknown profiles')
            return {name: entry for name, entry in value['profiles'].items() if name in selected}
    return value["profiles"]


PROFILE_IDS = frozenset(catalog())

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

@dataclass(frozen=True)
class ResolvedRecipe:
    """Immutable canonical bytes; callers receive independent decoded values."""
    canonical_json: str

    @property
    def sha256(self):
        return sha256(self.canonical_json.encode()).hexdigest()

    def as_dict(self):
        return json.loads(self.canonical_json)

def validate_profile(profile):
    """Reject declarations the current execution core cannot actually honor.

    Extend these contracts together with the implementing consumer, never by
    adding a catalog entry alone. This is not a general combination API.
    """
    if profile.get('id') in ('current-search-independent-kingkong-v1', 'current-search-revision-kingkong-v1',
            'qualification-search-independent-kingkong-v1', 'qualification-search-revision-kingkong-v1'):
        from .controllers.search import validate_profile as validate_search
        validate_search(profile)
        return
    study_interaction = profile.get('interaction_contract')
    if study_interaction is not None:
        name=profile.get('id','')
        allowed={f'study-experiment-{arm}-{game}-v1'
                 for arm in ('free','rollout') for game in ('kangaroo','donkeykong','kingkong')}
        allowed |= {f'study-experiment-{arm}-kingkong-fixed0-v1' for arm in ('free','rollout')}
        allowed |= {f'study-experiment-{arm}-{game}-{condition}-v2'
                    for arm in ('free','rollout') for game in ('seaquest','frostbite','donkeykong','mspacman')
                    for condition in ('fixed0','broad8')}
        allowed |= {f'study-experiment-{arm}-{game}-deterministic-v1'
                    for arm in ('free','rollout') for game in ('kangaroo','donkeykong')}
        if name not in allowed or profile != json.loads((PROFILE_ROOT/(name+'.json')).read_text()):
            raise ValueError('Experiment study requires its complete named profile')
        expected={'kind':'experiment-design-v1','arm':name.split('-')[2], 'rollout_max_decisions':25000}
        if study_interaction != expected:
            raise ValueError('unsupported experiment interaction contract')
    current_information = profile.get('id') in {
        'paper-autonomous-blind-kingkong-v1', 'paper-autonomous-scalar-kingkong-v1',
        'paper-autonomous-trajectory-kingkong-v1', 'qualification-autonomous-trajectory-kingkong-v1'}
    if current_information:
        selected = json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
        if profile != selected:
            raise ValueError('Current information requires its complete named profile')
    fixed = {"controller": "autonomous",
             "action_repeat": 4,
             "selection": "current-submitted-policy" if current_information else "learner-submitted"}
    backend = profile.get('backend')
    if backend not in ('codex','opencode','pi'):
        raise ValueError('unsupported backend')
    if backend == 'pi':
        from .backends.pi.contracts import options as pi_options
        selected = pi_options(profile, require_identity=False)
        if 'pi_pre_reservation_identity' in selected:
            raise ValueError('Pi runtime identity belongs in reservation, not profile')
        if profile.get('public_api') != 'instruments-v412':
            raise ValueError('Pi Foundation composition is not yet integrated')
    if backend == 'opencode':
        options = profile.get('backend_options', {})
        if (profile.get('public_api') != 'classic-v4' or options.get('transport') not in ('shell','native')
                or options.get('context_profile') not in ('legacy','integrated','full','compact') or profile.get('learner_context') is not None):
            raise ValueError('unsupported OpenCode profile contract')
        if options['transport'] == 'native':
            from .backends.opencode.contracts import bridge_contract
            contract = bridge_contract(options.get('bridge_contract'))
            if (set(contract['folds']) != set(profile['panels'])
                    or contract['exploration_seeds'] != profile['panels']['exploration']
                    or contract['required_research_artifacts'] != profile['completion']['required_artifacts']):
                raise ValueError('OpenCode public contract differs from method')
            enforced = profile.get('journal_contract') == 'opencode-reimagined-v1'
            if enforced:
                if (options['context_profile'] not in ('integrated','full','compact')
                        or set(contract['research_methods']) != {'declare','result','context','submit'}
                        or set(contract['operations']) != {'status','evaluate','evaluation_job','history','probe','research_extension'}
                        or contract['stop_rule'] != 'none'
                        or profile.get('journal_failure') != 'descriptive-current-policy'
                        or profile['completion'] != {'required_artifacts':[], 'required_folds':{}, 'stop_certificate':'none'}):
                    raise ValueError('unsupported enforced journal composition')
            elif contract['research_methods'] or options['context_profile'] != 'legacy':
                raise ValueError('journal context requires enforced journal capability')
        elif options['context_profile'] != 'legacy' or profile.get('journal_contract') is not None:
            raise ValueError('journal context requires native OpenCode transport')
    if profile.get('journal_contract') is not None and not (
            backend == 'opencode' and profile['journal_contract'] == 'opencode-reimagined-v1'):
        raise ValueError('unsupported journal composition')
    if profile.get("learner_context") is not None:
        from .backends.codex_context import validate_contract
        validate_contract(profile)
    for field, expected in fixed.items():
        if field not in profile or profile[field] != expected:
            raise ValueError(f"unsupported profile contract: {field}")
    for field in ("learning_seconds", "learning_native_frames", "final_max_decisions",
                  "final_timeout_seconds", "final_panel_size"):
        if type(profile.get(field)) is not int or profile[field] <= 0:
            raise ValueError(f"positive integer required: {field}")
    if profile.get('final_panel_contract', {'kind':'fresh'}) != {'kind':'fresh'}:
        raise ValueError('historical fixed final panels require explicit reservation support')
    if profile.get("research_artifacts_required") != bool(profile.get("completion", {}).get("required_artifacts")):
        raise ValueError("inconsistent research artifact contract")
    contracts = {
        "minimal-v1": ("single-file", {"exploration"}, {"evaluation", "probe"}),
        "baseline-a": ("single-file", {"exploration", "validation-a", "validation-b"},
                       {"evaluation", "sessions"}),
        "sessions-v3": ("single-file", {"exploration"},
                        {"evaluation", "sessions", "public-history", "checkpoints", "probe"}),
        "classic-v4": ("single-file", {"exploration", "model-validation", "promotion"},
                       {"evaluation", "sessions", "public-history", "checkpoints", "predictions", "probe"}),
        "baseline-a2": ("single-file", {"exploration", "validation-a", "validation-b"},
                        {"evaluation", "sessions", "public-history"}),
        "instruments-v412": ("python-bundle", {"development_pool"},
                             {"evaluation", "sessions", "public-history", "checkpoints",
                              "instruments", "repair", "policy-bundle"}),
    }
    for api, capability in (("discovery-v413", "discovery"), ("hypotheses-v414", "hypotheses")):
        policy, panels, capabilities = contracts["instruments-v412"]
        contracts[api] = (policy, panels, capabilities | {capability})
    expected_history = "per-million-frames" if profile.get("public_api") == "hypotheses-v414" else "fixed-512mib"
    allowed_history = {"fixed-256mib","fixed-512mib"} if profile.get("public_api") == "sessions-v3" else {expected_history}
    if profile.get("public_api") == "sessions-v3" and (type(profile.get("asynchronous_evaluation")) is not bool or profile.get("evaluation_protocol") != "pool-retained"):
        raise ValueError("invalid session evaluation contract")
    if profile.get('public_api') == 'minimal-v1':
        allowed_history = {None}
        minimal = profile.get('minimal_contract')
        if (not isinstance(minimal, dict) or set(minimal) != {'checkpoint_windows','isolated_preflight'}
                or minimal['checkpoint_windows'] not in ('fixed','selectable')
                or type(minimal['isolated_preflight']) is not bool):
            raise ValueError('invalid minimal capability contract')
    if current_information:
        allowed_history = {'bounded-durable-foundation'}
    if profile.get("history_capacity") not in allowed_history:
        raise ValueError("unsupported history capacity contract")
    contract = contracts.get(profile.get("public_api"))
    if contract is None:
        raise ValueError("unsupported public API contract")
    policy, panels, capabilities = contract
    actual_panels = set(profile.get('panels', {}))
    if profile.get('public_api') == 'classic-v4' and actual_panels == {'exploration','promotion'}:
        panels = actual_panels  # v5.2 removes model-validation and its prerequisite.
    startup = profile.get('startup_noops')
    if startup is None:
        if profile.get('native_seed_mapping') != 'v4-split-first':
            raise ValueError('unsupported seed mapping without natural startup')
    else:
        if (profile.get('public_api') != 'classic-v4' or startup !=
                {'min':0,'max':30,'distribution':'uniform','seed_xor':2776244262}
                or profile.get('native_seed_mapping') != 'direct'
                or profile.get('sticky_probability') != 0
                or profile.get('return_aggregation') != 'natural-only'
                or profile.get('iqm_required_count') not in (20,100,'at-least-four-natural')):
            raise ValueError('unsupported natural-control contract')
    if profile.get('seedbreadth_contract') is not None:
        selected = profile['seedbreadth_contract']
        allowed = {f'study-experiment-{arm}-{game}-{condition}-v2'
                   for arm in ('free','rollout') for game in ('seaquest','frostbite','donkeykong','mspacman')
                   for condition in ('fixed0','broad8')}
        if (profile.get('id') not in allowed
                or profile != json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
                or selected.get('kind') != 'seedbreadth-access-v1'
                or profile['panels'] != {'exploration': [0] if selected['condition']=='fixed0' else list(range(8))}
                or profile['completion']['required_folds']
                or profile['sticky_probability'] != 0 or profile['startup_noops'] is not None
                or profile['final_panel_size'] != (1 if profile['game']=='donkeykong' else 20)
                or profile.get('supplemental_final_development_seeds') != (None if profile['game']=='donkeykong' else [0])):
            raise ValueError('unsupported seed-breadth/access contract')
        panels = {'exploration'}
    if profile.get('fixed_development_kingkong_contract') is not None:
        allowed = {f'study-experiment-{arm}-kingkong-fixed0-v1' for arm in ('free','rollout')}
        if (profile.get('id') not in allowed
                or profile != json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
                or profile['game'] != 'kingkong' or profile['sticky_probability'] != 0
                or profile['startup_noops'] is not None
                or profile['fixed_development_kingkong_contract'] != 'seed0-with-fresh-final-v1'
                or profile['final_panel_size'] != 20
                or profile['panels'] != {'exploration': [0]}
                or profile['completion']['required_folds']
                or profile.get('supplemental_final_development_seeds') != [0]):
            raise ValueError('unsupported fixed-development King Kong contract')
        panels = {'exploration'}
    elif profile.get('supplemental_final_development_seeds') is not None and not profile.get('seedbreadth_contract'):
        raise ValueError('supplemental development evaluation requires an explicit contract')
    if profile.get('deterministic_kangaroo_contract') is not None:
        allowed = {'a32-kangaroo-deterministic-v1',
                   'study-experiment-free-kangaroo-deterministic-v1',
                   'study-experiment-rollout-kangaroo-deterministic-v1'}
        if (profile.get('id') not in allowed
                or profile != json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
                or profile['game'] != 'kangaroo' or profile['sticky_probability'] != 0
                or profile['startup_noops'] is not None
                or profile['deterministic_kangaroo_contract'] != 'single-start-v1'
                or profile['final_panel_size'] != 1
                or profile['panels'] != {'exploration': [0]}
                or profile['completion']['required_folds']):
            raise ValueError('unsupported deterministic Kangaroo contract')
        panels = {'exploration'}
    if profile.get('deterministic_donkeykong_contract') is not None:
        allowed = {'a32-donkeykong-deterministic-v1',
                   'study-experiment-free-donkeykong-deterministic-v1',
                   'study-experiment-rollout-donkeykong-deterministic-v1'}
        if (profile.get('id') not in allowed
                or profile != json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
                or profile['game'] != 'donkeykong' or profile['sticky_probability'] != 0
                or profile['startup_noops'] is not None
                or profile['deterministic_donkeykong_contract'] != 'single-start-v1'
                or profile['final_panel_size'] != 1
                or profile['panels'] != {'exploration': [0]}
                or profile['completion']['required_folds']):
            raise ValueError('unsupported deterministic Donkey Kong contract')
        panels = {'exploration'}
    if profile.get('deterministic_pong_contract') is not None:
        allowed = {f'{family}-pong-deterministic-v1' for family in ('v42','v412','v413','v414')}
        kind = 'exploration' if profile.get('public_api') == 'classic-v4' else 'development_pool'
        if (profile.get('id') not in allowed
                or profile != json.loads((PROFILE_ROOT / (profile['id'] + '.json')).read_text())
                or profile['game'] != 'pong' or profile['sticky_probability'] != 0
                or profile['startup_noops'] is not None
                or profile['deterministic_pong_contract'] != 'single-start-v1'
                or profile['final_panel_size'] != 1
                or profile['panels'] != {kind: [0]}
                or profile['completion']['required_folds']):
            raise ValueError('unsupported deterministic Pong contract')
        panels = {kind}
    if (profile.get("policy_format") != policy or set(profile.get("panels", {})) != panels
            or set(profile.get("capabilities", [])) != capabilities):
        raise ValueError("inconsistent API, policy, panels or capabilities")
    from .contracts import DevelopmentPanels, normalize_completion_contract
    panels = DevelopmentPanels(profile["panels"], **profile["panel_contract"])
    completion = normalize_completion_contract(profile["completion"])
    for name, count in completion["required_folds"].items():
        if name not in panels.protected or count > len(panels.protected[name]):
            raise ValueError("completion requires unavailable panel")
    for name in profile.get('frozen_research_artifacts', []):
        if not isinstance(name, str) or Path(name).name != name or name in ('.', '..', 'policy.py', 'freeze.json'):
            raise ValueError('invalid frozen research artifact')
    if profile.get('upstream_commit') is not None and not re.fullmatch(r'[0-9a-f]{40}', profile['upstream_commit']):
        raise ValueError('invalid simulator pin')
    if profile.get('post_final_identity_drift', 'fail') not in ('fail', 'report-limitations'):
        raise ValueError('invalid final identity contract')
    probability = profile.get("sticky_probability")
    if type(probability) not in (int, float) or not 0 <= probability <= 1:
        raise ValueError("invalid sticky probability")


def resolve(profile_id, *, model, reasoning_effort, profile_root=None):
    entries = catalog(profile_root)
    if profile_id not in entries:
        raise ValueError("unknown or unqualified profile")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be explicit")
    if not isinstance(reasoning_effort, str) or not reasoning_effort.strip():
        raise ValueError("reasoning effort must be explicit")
    root = Path(profile_root) if profile_root is not None else PROFILE_ROOT
    profile = json.loads((root / (profile_id + ".json")).read_text())
    if profile["schema_version"] != 1 or profile["id"] != profile_id:
        raise ValueError("profile identity mismatch")
    if profile["source_commit"] != entries[profile_id]["source_commit"]:
        raise ValueError("profile requires an exact source commit")
    validate_profile(profile)
    if (profile_id.startswith('paper-autonomous-') or profile_id.startswith('current-search-') or profile_id.startswith('qualification-') or profile_id.startswith('study-experiment-')) and (
            model != 'gpt-6.1-sol' or reasoning_effort != 'xhigh'):
        raise ValueError('Named current paper profiles require gpt-6.1-sol/xhigh')
    return ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
                                    "model": model, "reasoning_effort": reasoning_effort}))
