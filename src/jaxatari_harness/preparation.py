"""Use the existing central registry for an installed, explicitly routed core.

No routing mutation or fallback to an empty registry. This implementation stays
inactive until the coordinator installs and selects its exact source commit.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from . import storage
from .recipes import ResolvedRecipe, canonical

REPOSITORY=Path(__file__).resolve().parents[2]


def qualified_source():
    root=storage.install_root(REPOSITORY)
    from .installation import source_path, resolve_source
    routes=json.loads((root/'.local/jaxatari/run-storage-routing.json').read_text())
    entries = routes.get('supported_sources', {})
    for name in ('run', 'evaluation', 'core', 'core-qualification', 'kangaroo', 'donkeykong', 'pong', 'kingkong-fixed0', 'seedbreadth-access', 'seedbreadth-mspacman'):
        entry = entries.get(name)
        if entry is not None and source_path(root, entry) == REPOSITORY.resolve():
            resolve_source(root, entry)
            return root, entry['commit']
    raise ValueError('core starts require an exact clean installed source on an explicitly selected route')


def _package_identity():
    from .runtime_package import MANIFEST
    path = REPOSITORY / MANIFEST
    return {'manifest_sha256': hashlib.sha256(path.read_bytes()).hexdigest()} if path.is_file() else None


def require_profile_route(root, commit, profile):
    entries = json.loads((root/'.local/jaxatari/run-storage-routing.json').read_text()).get('supported_sources', {})
    current = entries.get('run', {})
    if current.get('commit') == commit and profile.get('id', '').startswith('run-'):
        return
    successor = entries.get('kangaroo', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the deterministic Kangaroo route')
        return
    successor = entries.get('donkeykong', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the deterministic Donkey Kong route')
        return
    successor = entries.get('pong', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the deterministic Pong route')
        return
    successor = entries.get('kingkong-fixed0', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the fixed-seed King Kong route')
        return
    successor = entries.get('seedbreadth-access', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the seed-breadth/access route')
        return
    successor = entries.get('seedbreadth-mspacman', {})
    if successor.get('commit') == commit:
        if profile.get('id') not in successor.get('admitted_profiles', []):
            raise ValueError('Profile is not admitted by the MsPacman seed-breadth route')
        return
    production = entries.get('core', {})
    if production.get('commit') == commit:
        admitted = production.get('admitted_profiles')
        if admitted is not None and profile.get('id') not in admitted:
            raise ValueError('Profile is not admitted by the installed production route')
        return
    if (entries.get('core-qualification', {}).get('commit') == commit
            and profile.get('technical_only') is True
            and profile.get('id') in {
                'qualification-autonomous-trajectory-kingkong-v1',
                'qualification-search-independent-kingkong-v1',
                'qualification-search-revision-kingkong-v1'}):
        return
    raise ValueError('Qualification route permits only named technical profiles; production is not switched')


def reserve(recipe, run_id, *, executable, python, auth_file=None, pi_sandbox_executable=None, pi_sdk_root=None, pi_auth_source=None, learner_auth_home=None):
    if recipe.as_dict().get('schema_version') == 2:
        from .configuration import compile_run
        if compile_run(recipe.as_dict()['run']) != recipe:
            raise ValueError('generated runtime differs from run configuration')
    root,commit=qualified_source()
    profile=recipe.as_dict()['profile'];game=profile['game']
    require_profile_route(root, commit, profile)
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,79}',run_id):
        raise ValueError('invalid run ID')
    executable=Path(executable).resolve(strict=True)
    # Resolving a venv executable changes Python startup semantics. Preserve the
    # selected path while pinning its symlink target and executable bytes.
    python=Path(python).absolute()
    python_target=python.resolve(strict=True)
    search = profile.get('controller') == 'controlled-search'
    if auth_file is not None:
        if profile["backend"] != "opencode" and not search: raise ValueError("auth_file requires OpenCode or controlled search")
        auth_file = Path(auth_file).resolve(strict=True)
        if not auth_file.is_file(): raise ValueError("auth_file must be a file")
    pi_fields = {}
    if profile['backend'] == 'pi':
        from .backends.pi import runtime as pi_runtime
        if pi_sandbox_executable is None or pi_sdk_root is None:
            raise ValueError('Pi requires explicit sandbox executable and SDK root')
        sandbox = Path(pi_sandbox_executable).resolve(strict=True)
        sdk = Path(pi_sdk_root).resolve(strict=True)
        if not sandbox.is_file() or not sdk.is_dir():
            raise ValueError('invalid Pi sandbox or SDK path')
        pi_runtime.verify({'pi_source_closure':pi_runtime.source_closure(),
            'pi_node_executable':str(executable), 'codex_executable':str(sandbox),
            'pi_models_path':None})
        identity = pi_runtime.inspect_selection(executable, sdk,
            provider=profile['backend_options']['provider'], model=recipe.as_dict()['model'],
            reasoning_effort=recipe.as_dict()['reasoning_effort'])
        pi_fields = {'pi_sandbox_executable':str(sandbox),
            'pi_sandbox_sha256':hashlib.sha256(sandbox.read_bytes()).hexdigest(),
            'pi_sdk_root':str(sdk), 'pi_pre_reservation_identity':identity}
        if pi_auth_source is not None:
            auth = Path(pi_auth_source).resolve(strict=True)
            if not auth.is_file():raise ValueError('Pi auth source must be a file')
            pi_fields['pi_auth_source'] = str(auth)
    elif any(value is not None for value in (pi_sandbox_executable,pi_sdk_root,pi_auth_source)):
        raise ValueError('Pi options require Pi backend')
    generation_config = None
    search_identity = None
    if search:
        if auth_file is None:
            raise ValueError('Controlled search requires an explicit auth file')
        from .controllers.search_generation import inspect_selection
        from .identity import snapshot
        generation_config = inspect_selection(profile, executable=executable, auth_file=auth_file,
            model=recipe.as_dict()['model'], reasoning_effort=recipe.as_dict()['reasoning_effort'])
        search_identity = {**snapshot(), 'source_commit': commit}
    foundation_config = None
    if profile.get('learner_context', {}).get('kind') in ('isolated-codex-foundation-telemetry-9e4', 'isolated-codex-current-paper'):
        if learner_auth_home is None:
            raise ValueError('Foundation requires explicit learner auth home')
        from .identity import snapshot
        from .backends.foundation_instrumentation import FoundationInstrumentation, composition_for
        from .backends import foundation_codex_context
        source_identity = {**snapshot(), 'source_commit':commit}
        foundation_config = {**composition_for(profile),
            'codex_executable':str(executable), 'model':recipe.as_dict()['model'],
            'reasoning_effort':recipe.as_dict()['reasoning_effort'],
            'learner_auth_home':str(Path(learner_auth_home).resolve(strict=True)),
            'core_source_identity':source_identity}
        hooks = FoundationInstrumentation(profile, core_source_identity=source_identity)
        hooks.preflight(foundation_config, storage.run_path(game,run_id,root)/'private')
        foundation_config['learner_runtime_identity'] = foundation_codex_context.inspect(
            profile, foundation_config, require_auth=True, instrumentation=hooks)
    elif learner_auth_home is not None:
        raise ValueError('learner auth home is only supported by the Foundation context')
    directory=storage.run_path(game,run_id,root)
    registry=root/'.local/jaxatari/run-registry.json'
    with storage.starts_lock(root):
        storage.require_new_run_id(game,run_id,root)
        if directory.exists():raise ValueError('run directory already exists')
        register=json.loads(registry.read_text())
        start=register['next_seed'];count=7 if search else profile['final_panel_size']
        if type(start) is not int or not 100000000 <= start <= 2**32-count:
            raise ValueError('invalid or exhausted exclusive seed namespace')
        allocated=list(range(start,start+count))
        seeds=allocated[-2:] if search else allocated
        record={'run_id':run_id,'game':game,'path':str(directory),'source_commit':commit,
                'recipe_sha256':recipe.sha256,'evaluation_seeds':seeds,'status':'reserved',
                'backend':profile['backend'],'learner_executable':str(executable),'learner_sha256':hashlib.sha256(executable.read_bytes()).hexdigest(),
                'python':str(python),'python_target':str(python_target),'python_sha256':hashlib.sha256(python.read_bytes()).hexdigest()}
        package_identity = _package_identity()
        if package_identity is not None:
            record['source_package'] = package_identity
        if search:
            episode = lambda role, index, seed: {'episode_id': f'{run_id}-{role}-{index}', 'seed': seed}
            record.update(generation_config=generation_config, core_source_identity=search_identity,
                panel_starts={'A': [episode('A', i, seed) for i, seed in enumerate(allocated[:2])],
                              'V': [episode('V', i, seed) for i, seed in enumerate(allocated[2:5])]},
                f_starts=[episode('F', i, seed) for i, seed in enumerate(seeds)],
                generation_roots=[str(directory/'generations'/f'slot-{i:02d}') for i in range(1,5)])
        if profile.get('supplemental_final_development_seeds') is not None:
            record['supplemental_final_development_seeds'] = list(profile['supplemental_final_development_seeds'])
            record['supplemental_scope'] = 'Consumed development starts, separate from fresh final primary score; outside learning budget'
        record.update(pi_fields)
        if foundation_config is not None: record['foundation_config']=foundation_config
        if auth_file is not None: record['auth_file']=str(auth_file)
        register['next_seed']=start+count;register['runs'][run_id]=record
        storage.atomic_json(registry,register)
        # Every later failure preserves the allocated row and namespace.
        directory.mkdir(parents=True,exist_ok=False)
        storage.atomic_json(directory/'recipe.json',recipe.as_dict())
        storage.atomic_json(directory/'reservation.json',record)
        if recipe.as_dict().get('schema_version') == 2:
            from .configuration import split_recipe
            parts = split_recipe(recipe, reservation=record)
            storage.atomic_json(directory/'run-config.json', parts['run'])
            storage.atomic_json(directory/'runtime.json', parts['runtime'])
        from .run_metadata import register_prepared
        register_prepared(recipe, record, directory, repository=root)
    return directory


def load_reserved(directory):
    root,commit=qualified_source()
    directory=Path(directory).resolve()
    reservation=json.loads((directory/'reservation.json').read_text())
    if reservation.get('source_package') != _package_identity():
        raise ValueError('reservation runtime package changed')
    recipe=ResolvedRecipe(canonical(json.loads((directory/'recipe.json').read_text())))
    if recipe.as_dict().get('schema_version') == 2:
        from .configuration import compile_run
        if compile_run(recipe.as_dict()['run']) != recipe:
            raise ValueError('generated runtime changed')
        if json.loads((directory/'run-config.json').read_text()) != recipe.as_dict()['run']:
            raise ValueError('run configuration changed after reservation')
        runtime = json.loads((directory/'runtime.json').read_text())
        if (runtime.get('recipe_sha256') != recipe.sha256 or runtime.get('effective_recipe') != recipe.as_dict()
                or runtime.get('reservation') != reservation):
            raise ValueError('runtime record changed after reservation')
    game=recipe.as_dict()['profile']['game'];run_id=reservation['run_id']
    require_profile_route(root, commit, recipe.as_dict()['profile'])
    if directory != storage.run_path(game,run_id,root):raise ValueError('noncanonical run directory')
    with storage.starts_lock(root):
        storage.require_run_identity(game,run_id,root)
        register=json.loads((root/'.local/jaxatari/run-registry.json').read_text())
        if register['runs'].get(run_id)!=reservation or reservation['source_commit']!=commit:
            raise ValueError('reservation/source mismatch')
        if reservation['recipe_sha256']!=recipe.sha256:
            raise ValueError('recipe changed after reservation')
        if str(Path(reservation['python']).resolve(strict=True)) != reservation['python_target']:
            raise ValueError('reserved Python target changed')
        if reservation.get('backend', 'codex') != recipe.as_dict()['profile']['backend']:
            raise ValueError('reserved backend changed')
        learner_fields = ('learner_executable', 'learner_sha256') if 'learner_executable' in reservation else ('codex_executable', 'codex_sha256')
        for field,key in [learner_fields,('python','python_sha256')]:
            if hashlib.sha256(Path(reservation[field]).read_bytes()).hexdigest()!=reservation[key]:
                raise ValueError('reserved executable changed')
        if reservation.get('backend') == 'pi':
            if hashlib.sha256(Path(reservation['pi_sandbox_executable']).read_bytes()).hexdigest() != reservation['pi_sandbox_sha256']:
                raise ValueError('reserved Pi sandbox changed')
        if (directory/'capsule').exists() or (directory/'private').exists():
            raise ValueError('run already started; no implicit retry or resume')
    return recipe,reservation
