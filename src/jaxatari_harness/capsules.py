"""Export pinned public inputs without reserving or starting a run.

The caller owns the run directory and persists the returned manifest outside
the capsule. Only the original profile's public file set enters the capsule;
the resolved recipe and source provenance remain coordinator inputs.
"""
from hashlib import sha256
import json
from pathlib import Path

from .recipes import ResolvedRecipe
from .resources import text


def _foundation_contract(profile):
    """Select only the two declared Foundation source-export compositions."""
    marker = profile.get("source_exporter_contract")
    if marker not in (None, "foundation-v1"):
        raise ValueError("unsupported source_exporter_contract")
    if profile.get("journal_contract") == "foundation-voluntary-journal-v2":
        if marker is not None:
            raise ValueError("Foundation journal has a distinct source export composition")
        selected = profile.get("foundation_contract")
        if selected is None:
            raise ValueError("Foundation journal requires foundation_contract")
    elif marker == "foundation-v1":
        if profile.get("foundation_contract") is not None:
            raise ValueError("Foundation source export requires its top-level composition")
        selected = profile
    else:
        if profile.get("foundation_contract") is not None:
            raise ValueError("Foundation composition requires an explicit source export contract")
        return None
    if not isinstance(selected, dict):
        raise ValueError("foundation_contract must be a mapping")
    for key in ("final_episode_native_frames", "final_panel_size", "public_history_bytes",
                "storage_contract", "storage_contract_sha256", "scaffold_revision"):
        if key not in selected:
            raise ValueError("Foundation export requires " + key)
    for key in ("final_episode_native_frames", "final_panel_size", "public_history_bytes"):
        if type(selected[key]) is not int or selected[key] <= 0:
            raise ValueError("Foundation export requires positive integer " + key)
    for key, expected in (
            ("final_episode_native_frames", profile["final_max_decisions"] * profile["action_repeat"]),
            ("final_panel_size", profile["final_panel_size"])):
        if selected[key] != expected:
            raise ValueError("Foundation export differs from profile: " + key)
    if selected is not profile:
        for key, profile_key in (("native_frame_budget", "learning_native_frames"),
                                 ("learning_seconds", "learning_seconds")):
            if selected.get(key) != profile[profile_key]:
                raise ValueError("Foundation export differs from profile: " + key)
    for key, schema in (("storage_contract", "foundry-bounded-storage-v1"),
                        ("telemetry_contract", "foundry-bounded-telemetry-v1")):
        contract = selected.get(key)
        if key == "telemetry_contract" and contract is None:
            if selected["scaffold_revision"] == "jaxatari-baseline-A3.2-foundation-telemetry.1":
                raise ValueError("Foundation export requires telemetry_contract")
            continue
        if (not isinstance(contract, dict) or contract.get("schema") != schema
                or contract.get("learning_frame_ceiling") != profile["learning_native_frames"]):
            raise ValueError("invalid Foundation export " + key)
        digest = sha256(json.dumps(contract, sort_keys=True, separators=(",", ":"),
                                  allow_nan=False).encode()).hexdigest()
        if selected.get(key + "_sha256") != digest:
            raise ValueError("Foundation export hash mismatch: " + key)
    if selected["public_history_bytes"] != selected["storage_contract"].get("history_bytes"):
        raise ValueError("Foundation export differs from storage history quota")
    return selected


def export(recipe: ResolvedRecipe, capsule_dir):
    """Create an absent capsule directory and return its filename/SHA-256 map.

    Substitutions match each pinned ``prepare.py``. This operation neither
    allocates seeds nor creates a private config, broker, environment or learner.
    """
    profile = recipe.as_dict()["profile"]
    specification = profile['capsule']
    capsule = Path(capsule_dir).expanduser().absolute()
    if capsule.exists() or capsule.is_symlink():
        raise ValueError('capsule directory must be absent; never reuse a capsule')
    names = tuple(specification['public_files'])
    if len(set(names)) != len(names) or any(Path(n).name != n or n in ('.', '..') for n in names):
        raise ValueError('invalid public file list')
    templates = {name: text(profile, name) for name in names}
    if 'SCHEMA.md' in specification['resources']:
        templates['SCHEMA.md'] = text(profile, 'SCHEMA.md')
    if recipe.as_dict().get('schema_version') == 2:
        from .configuration import method_profile
        from .capsule_conditions import bind
        templates = bind(templates, profile, method_profile(recipe.as_dict()['run']['experiment']['profile'], profile['game']))
    substitutions = {
        "GAME": profile["game"],
        "SCHEMA": templates.get("SCHEMA.md", "").strip(),
        "NATIVE_FRAME_BUDGET": profile["learning_native_frames"],
        "LEARNING_SECONDS": profile["learning_seconds"],
    }
    if "development_pool" in profile["panels"]:
        substitutions["DEVELOPMENT_SEEDS"] = ", ".join(
            map(str, profile["panels"]["development_pool"]))
    if "public_history_bytes" in profile:
        if type(profile["public_history_bytes"]) is not int or profile["public_history_bytes"] <= 0:
            raise ValueError("positive integer required: public_history_bytes")
        substitutions["PUBLIC_HISTORY_BYTES"] = profile["public_history_bytes"]
    elif any("{{PUBLIC_HISTORY_BYTES}}" in content for content in templates.values()):
        raise ValueError("public history template requires explicit public_history_bytes")
    foundation = _foundation_contract(profile)
    if foundation is not None:
        for name in ("RUN.md", "TOOLS.md"):
            if name not in names:
                raise ValueError("Foundation export requires public " + name)
        substitutions.update(FINAL_EPISODE_NATIVE_FRAMES=foundation["final_episode_native_frames"],
                             FINAL_PANEL_SIZE=foundation["final_panel_size"])
    elif any("{{FINAL_EPISODE_NATIVE_FRAMES}}" in content or "{{FINAL_PANEL_SIZE}}" in content
             for content in templates.values()):
        raise ValueError("Foundation templates require an explicit source export contract")

    rendered = {}
    for name in names:
        content = templates[name]
        for token, value in substitutions.items():
            content = content.replace("{{" + token + "}}", str(value))
        rendered[name] = content.encode("utf-8")
    if foundation is not None and profile.get('information_contract') is None:
        # Method components already contain their resource descriptions. Bind
        # the effective capacity without rebuilding historical appendices.
        rendered['TOOLS.md'] = rendered['TOOLS.md'].replace(
            b'512 MiB of compressed service-record storage',
            (str(foundation['public_history_bytes'] // 1024**2) +
             ' MiB of compressed service-record storage').encode())
    if "MEMORY.md" in rendered and rendered["MEMORY.md"]:
        raise ValueError("fresh capsule memory must be empty")

    capsule.mkdir(parents=True)
    for name, data in rendered.items():
        (capsule / name).write_bytes(data)
    return {name: sha256(rendered[name]).hexdigest() for name in sorted(rendered)}
