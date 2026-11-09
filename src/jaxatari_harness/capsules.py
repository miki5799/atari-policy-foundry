"""Compose public method resources and effective conditions into a fresh capsule."""
from hashlib import sha256
from pathlib import Path

from .capsule_conditions import client_module, document
from .resources import text


def render(recipe):
    data = recipe.as_dict()
    profile = data['profile']
    specification = profile['capsule']
    names = tuple(specification['public_files'])
    if len(set(names)) != len(names) or any(Path(n).name != n or n in ('.', '..') for n in names):
        raise ValueError('invalid public file list')
    templates = {name: text(profile, name) for name in names}
    schema = text(profile, 'SCHEMA.md').strip() if 'SCHEMA.md' in specification['resources'] else ''
    rendered = {name: content.replace('{{SCHEMA}}', schema) for name, content in templates.items()}
    rendered['CONDITIONS.md'] = document(profile, data.get('run', {}).get('evaluation'))
    if profile['controller'] != 'controlled-search':
        rendered['run_conditions.py'] = client_module(profile)
    if rendered.get('MEMORY.md'):
        raise ValueError('fresh capsule memory must be empty')
    return rendered


def export(recipe, capsule_dir):
    """Export without reservations, private inputs, backend or simulator calls."""
    capsule = Path(capsule_dir).expanduser().absolute()
    if capsule.exists() or capsule.is_symlink():
        raise ValueError('capsule directory must be absent; never reuse a capsule')
    rendered = {name: content.encode('utf-8') for name, content in render(recipe).items()}
    capsule.mkdir(parents=True)
    for name, data in rendered.items():
        (capsule / name).write_bytes(data)
    return {name: sha256(data).hexdigest() for name, data in sorted(rendered.items())}
