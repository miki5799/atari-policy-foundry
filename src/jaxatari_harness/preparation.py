"""Reserve from an immutable runtime in the existing shared installation.

Allocation never reconstructs a missing registry or reuses a failed claim.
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
    from .runtime_package import available
    root = storage.install_root(REPOSITORY)
    manifest = available(REPOSITORY)
    return root, manifest['source_commit']


def _package_identity():
    from .runtime_package import MANIFEST
    path = REPOSITORY / MANIFEST
    return {'path': str(REPOSITORY), 'manifest_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def reserve(recipe, run_id, *, executable, python, auth_file=None, learner_auth_home=None):
    if recipe.as_dict().get('schema_version') != 2:
        raise ValueError('New reservations require a compiled run configuration')
    root,commit=qualified_source()
    profile=recipe.as_dict()['profile'];game=profile['game']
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
    generation_config = None
    search_identity = None
    if search:
        if auth_file is None:
            import os
            auth_file = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'auth.json'
            auth_file = auth_file.resolve(strict=True)
        from .controllers.search_generation import inspect_selection
        from .identity import snapshot
        generation_config = inspect_selection(profile, executable=executable, auth_file=auth_file,
            model=recipe.as_dict()['model'], reasoning_effort=recipe.as_dict()['reasoning_effort'])
        search_identity = {**snapshot(), 'source_commit': commit}
    foundation_config = None
    if profile.get('learner_context', {}).get('kind') in ('isolated-codex-foundation-telemetry-9e4', 'isolated-codex-current-paper'):
        if learner_auth_home is None:
            import os
            learner_auth_home = os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))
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
        learner_auth_home = str(Path(learner_auth_home).resolve(strict=True))
    directory=storage.run_path(game,run_id,root)
    registry=root/'.local/jaxatari/run-registry.json'
    with storage.starts_lock(root):
        storage.require_new_run_id(game,run_id,root)
        if directory.exists():raise ValueError('run directory already exists')
        register=json.loads(registry.read_text())
        start=register['next_seed'];count=5 if search else 0
        if type(start) is not int or not 100000000 <= start <= 2**32-count:
            raise ValueError('invalid or exhausted exclusive seed namespace')
        allocated=list(range(start,start+count))
        seeds=[]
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
        if foundation_config is not None: record['foundation_config']=foundation_config
        if auth_file is not None: record['auth_file']=str(auth_file)
        if learner_auth_home is not None: record['learner_auth_home']=str(learner_auth_home)
        register['next_seed']=start+count;register['runs'][run_id]=record
        storage.atomic_json(registry,register)
        # Every later failure preserves the allocated row and namespace.
        directory.mkdir(parents=True,exist_ok=False)
        storage.atomic_json(directory/'recipe.json',recipe.as_dict())
        storage.atomic_json(directory/'reservation.json',record)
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
    game=recipe.as_dict()['profile']['game'];run_id=reservation['run_id']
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
        if reservation['backend'] != recipe.as_dict()['profile']['backend']:
            raise ValueError('reserved backend changed')
        learner_fields = ('learner_executable', 'learner_sha256')
        for field,key in [learner_fields,('python','python_sha256')]:
            if hashlib.sha256(Path(reservation[field]).read_bytes()).hexdigest()!=reservation[key]:
                raise ValueError('reserved executable changed')
        if (directory/'capsule').exists() or (directory/'private').exists():
            raise ValueError('run already started; no implicit retry or resume')
    return recipe,reservation
