"""Reserve from an immutable runtime in the existing shared installation.

Allocation never reconstructs a missing registry or reuses a failed claim.
"""
import hashlib
import json
from pathlib import Path
import re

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


def reserve(recipe, run_id, *, executable=None, python, auth_file=None, learner_auth_home=None):
    if recipe.as_dict().get('schema_version') != 3:
        raise ValueError('New reservations require a compiled run configuration')
    root,commit=qualified_source()
    contract=recipe.contract;game=contract['game']
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,79}',run_id):
        raise ValueError('invalid run ID')
    radix = contract['backend'] == 'radix'
    if radix:
        if executable is not None:
            raise ValueError('radix backend runs with the reserved Python interpreter')
    else:
        executable = Path(executable).resolve(strict=True)
    # Resolving a venv executable changes Python startup semantics. Preserve the
    # selected path while pinning its symlink target and executable bytes.
    python=Path(python).absolute()
    python_target=python.resolve(strict=True)
    search = contract.get('controller') == 'controlled-search'
    if auth_file is not None:
        if contract["backend"] != "opencode" and not search: raise ValueError("auth_file requires OpenCode or controlled search")
        auth_file = Path(auth_file).resolve(strict=True)
        if not auth_file.is_file(): raise ValueError("auth_file must be a file")
    generation_config = None
    search_identity = None
    if search:
        from .controllers.search import validate_search_contract
        validate_search_contract(contract)
        if auth_file is None:
            import os
            auth_file = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'auth.json'
            auth_file = auth_file.resolve(strict=True)
        from .controllers.search_generation import inspect_selection
        from .identity import snapshot
        generation_config = inspect_selection(contract, executable=executable, auth_file=auth_file,
            model=contract['model'], reasoning_effort=contract['reasoning_effort'])
        search_identity = {**snapshot(), 'source_commit': commit}
    foundation_config = None
    radix_runtime = None
    if radix:
        from .backends.radix.transport import runtime_identity
        from .foundation_telemetry import telemetry_contract
        from .runtime_resources import bounded_resources
        selected_storage, selected_telemetry = bounded_resources(contract)
        telemetry_contract.ensure_disk(storage.run_path(game, run_id, root), selected_telemetry, selected_storage)
        radix_runtime = runtime_identity(contract, python, root)
    if contract.get('context') == 'foundation':
        import os
        from .identity import snapshot
        from .backends import foundation_codex_context
        from .foundation_telemetry import telemetry_contract
        from .runtime_resources import bounded_resources
        if learner_auth_home is None:
            learner_auth_home = os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))
        selected_storage, selected_telemetry = bounded_resources(contract)
        telemetry_contract.ensure_disk(storage.run_path(game, run_id, root), selected_telemetry, selected_storage)
        foundation_config = {
            'codex_executable': str(executable), 'model': contract['model'],
            'reasoning_effort': contract['reasoning_effort'],
            'learner_auth_home': str(Path(learner_auth_home).expanduser().resolve()),
            'core_source_identity': snapshot(),
        }
        foundation_config['learner_runtime_identity'] = foundation_codex_context.inspect(
            contract, foundation_config, require_auth=True)
    elif learner_auth_home is not None:
        raise ValueError('learner_auth_home requires the Foundation learner')
    directory=storage.run_path(game,run_id,root)
    registry=root/'.local/jaxatari/run-registry.json'
    with storage.starts_lock(root):
        storage.require_new_run_id(game,run_id,root)
        if directory.exists():raise ValueError('run directory already exists')
        register=json.loads(registry.read_text())
        allocated=list(storage.take_seeds(register, 5 if search else 0))
        seeds=[]
        record={'run_id':run_id,'game':game,'path':str(directory),'source_commit':commit,
                'recipe_sha256':recipe.sha256,'evaluation_seeds':seeds,'status':'reserved',
                'backend':contract['backend'],
                'python':str(python),'python_target':str(python_target),'python_sha256':hashlib.sha256(python.read_bytes()).hexdigest()}
        if radix:
            record['radix_runtime'] = radix_runtime
        else:
            record.update(learner_executable=str(executable),
                          learner_sha256=hashlib.sha256(executable.read_bytes()).hexdigest())
        package_identity = _package_identity()
        if package_identity is not None:
            record['source_package'] = package_identity
        if search:
            episode = lambda role, index, seed: {'episode_id': f'{run_id}-{role}-{index}', 'seed': seed}
            record.update(generation_config=generation_config, core_source_identity=search_identity,
                panel_starts={'A': [episode('A', i, seed) for i, seed in enumerate(allocated[:2])],
                              'V': [episode('V', i, seed) for i, seed in enumerate(allocated[2:5])]},
                generation_roots=[str(directory/'generations'/f'slot-{i:02d}') for i in range(1,5)])
        if foundation_config is not None: record['foundation_config']=foundation_config
        if auth_file is not None: record['auth_file']=str(auth_file)
        if learner_auth_home is not None: record['learner_auth_home']=str(learner_auth_home)
        register['runs'][run_id]=record
        storage.atomic_json(registry,register)
        # Every later failure preserves the allocated row and namespace.
        directory.mkdir(parents=True,exist_ok=False)
        storage.atomic_json(directory/'recipe.json',recipe.as_dict())
        storage.atomic_json(directory/'reservation.json',record)
        from .run_metadata import register_prepared
        register_prepared(recipe, record, directory, repository=root)
    return directory


def load_reserved(directory, *, resume=False):
    """A reserved run before its start, or (`resume`) an interrupted radix run to continue. A
    resumed run may execute from a later source than it was reserved with; the recipe stays."""
    root,commit=qualified_source()
    directory=Path(directory).resolve()
    reservation=json.loads((directory/'reservation.json').read_text())
    if resume and reservation['backend'] != 'radix':
        raise ValueError('only radix runs can be resumed')
    if not resume and reservation.get('source_package') != _package_identity():
        raise ValueError('reservation runtime package changed')
    recipe=ResolvedRecipe(canonical(json.loads((directory/'recipe.json').read_text())))
    if recipe.as_dict().get('schema_version') != 3:
        raise ValueError('Historical reservations require their original runtime')
    game=recipe.contract['game'];run_id=reservation['run_id']
    if directory != storage.run_path(game,run_id,root):raise ValueError('noncanonical run directory')
    with storage.starts_lock(root):
        storage.require_run_identity(game,run_id,root)
        register=json.loads((root/'.local/jaxatari/run-registry.json').read_text())
        if register['runs'].get(run_id)!=reservation or (reservation['source_commit']!=commit and not resume):
            raise ValueError('reservation/source mismatch')
        if reservation['recipe_sha256']!=recipe.sha256:
            raise ValueError('recipe changed after reservation')
        if str(Path(reservation['python']).resolve(strict=True)) != reservation['python_target']:
            raise ValueError('reserved Python target changed')
        if reservation['backend'] != recipe.contract['backend']:
            raise ValueError('reserved backend changed')
        if recipe.contract.get('context') == 'foundation':
            from .identity import snapshot
            if reservation['foundation_config']['core_source_identity'] != snapshot():
                raise ValueError('runtime changed after Foundation reservation')
        executable_fields = [('python','python_sha256')]
        if recipe.contract['backend'] == 'radix':
            import sys
            from .backends.radix.transport import runtime_identity
            current = runtime_identity(recipe.contract, reservation['python'], root)
            if not resume and (Path(sys.executable).absolute() != Path(reservation['python'])
                               or reservation['radix_runtime'] != current):
                raise ValueError('reserved radix runtime changed')
        else:
            executable_fields.insert(0, ('learner_executable', 'learner_sha256'))
        for field,key in executable_fields:
            if hashlib.sha256(Path(reservation[field]).read_bytes()).hexdigest()!=reservation[key]:
                raise ValueError('reserved executable changed')
        started = (directory/'capsule').exists() or (directory/'private').exists()
        if started and not resume:
            raise ValueError('run already started; resume it explicitly (tools/run.py resume)')
        if resume and not started:
            raise ValueError('run never started; execute it instead of resuming')
        status = directory/'private/learner-status.json'
        if resume and status.is_file() and json.loads(status.read_text()).get('stop_reason') == 'accepted_submission':
            raise ValueError('the learner submitted its policy; nothing to resume')
    return recipe,reservation
