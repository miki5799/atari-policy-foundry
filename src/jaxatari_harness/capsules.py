"""Compose one fresh public workspace from the experiment contract."""
from hashlib import sha256
from pathlib import Path

from .capsule_conditions import agents, client_module, document, instructions, tools
from .resources import public_assets, text


def render(recipe):
    contract = recipe.contract
    rendered = {name: text(contract, name) for name in public_assets(contract)}
    rendered['CONDITIONS.md'] = document(contract)
    if contract['controller'] == 'autonomous':
        rendered['run_conditions.py'] = client_module(contract)
        if contract.get('information_projection') != 'study-v1':
            rendered.update({'AGENTS.md': agents(), 'RUN.md': instructions(contract),
                             'TOOLS.md': tools(contract)})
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
