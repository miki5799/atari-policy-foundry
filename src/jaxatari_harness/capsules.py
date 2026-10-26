"""Export pinned public inputs without reserving or starting a run.

The caller owns the run directory and persists the returned manifest outside
the capsule. Only the original profile's public file set enters the capsule;
the resolved recipe and source provenance remain coordinator inputs.
"""
from hashlib import sha256
import json
from pathlib import Path

from .recipes import ResolvedRecipe, catalog


_FOUNDATION_STORAGE_NOTE = (
    "\n\nThis export selects jaxatari-baseline-A3.2-foundation.1: "
    "a3.2-bounded-storage.1 / foundry-bounded-storage-v1 together with "
    "jaxatari-bounded-raw-return-v1. Independent technical quotas may bind before "
    "the frame budget. Zero-frame resets/branches and requests also consume "
    "storage; no eviction or frame-budget refund. Durable receipts use lossless "
    "compressed JSON; this does not enable public restore or automatic CLI recovery.\n\n"
)
_FOUNDATION_TELEMETRY_NOTE = (
    ". Independent private telemetry event/byte/stream quotas may stop learning "
    "before its frame ceiling, including zero-frame requests. Unused admission "
    "is not refunded. Native output has separate byte ceilings. Disk admission "
    "checks current free space conservatively; it does not reserve disk exclusively "
    "across concurrent runs or promise that all learning frames fit. These quotas "
    "cover typed metadata and captured native stdout/stderr. CLI session state, "
    "final-answer files, capsule and policy artifacts are separate resources; "
    "public history and the budget ledger retain their own authoritative contracts. "
    "The selected typed hooks record request/dispatch/replay/budget/run boundaries; "
    "historical per-candidate and per-episode diagnostic metadata are outside this "
    "telemetry stream.\n"
)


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


def _append_foundation_source(content, appendix, record, *, name):
    # The voluntary-journal assets retain two explicitly derived files. Verify
    # their exact source append instead of appending it a second time. Pi's raw
    # templates receive that same source append here for the first time.
    if "source_sha256" in record:
        if not content.endswith(appendix):
            raise ValueError("derived Foundation asset differs from contract: " + name)
        return content
    return content + appendix


def export(recipe: ResolvedRecipe, capsule_dir, *, assets_root=None):
    """Create an absent capsule directory and return its filename/SHA-256 map.

    Substitutions match each pinned ``prepare.py``. This operation neither
    allocates seeds nor creates a private config, broker, environment or learner.
    """
    if recipe.as_dict().get('schema_version') == 2:
        from .simple_capsule import export as export_current
        return export_current(recipe, capsule_dir)
    profile = recipe.as_dict()["profile"]
    profile_id = profile["id"]
    entry = catalog().get(profile_id)
    if entry is None or profile.get("source_commit") != entry["source_commit"]:
        raise ValueError("capsule requires a registered profile and exact source commit")
    specification = profile["capsule"]
    asset_id = specification["assets"]
    if not isinstance(asset_id, str) or Path(asset_id).name != asset_id or asset_id in (".", ".."):
        raise ValueError("invalid public asset identifier")

    capsule = Path(capsule_dir).expanduser().absolute()
    if capsule.exists() or capsule.is_symlink():
        raise ValueError("capsule directory must be absent; never reuse a capsule")

    root = (Path(assets_root) if assets_root is not None else
            Path(__file__).resolve().parents[2] / "configs/scaffolds/assets")
    assets = root / asset_id
    provenance = json.loads((assets / "PROVENANCE.json").read_text(encoding="utf-8"))
    names = tuple(specification["public_files"])
    if len(set(names)) != len(names) or any(Path(n).name != n or n in (".", "..") for n in names):
        raise ValueError("invalid public file list")
    if (provenance.get("schema_version") != 1 or
            provenance.get("profile_id") != profile_id or
            provenance.get("source_commit") != entry["source_commit"] or
            provenance.get("public_files") != list(names)):
        raise ValueError("public asset provenance identity mismatch")

    templates = {}
    for name in (*names, "SCHEMA.md"):
        data = (assets / name).read_bytes()
        if sha256(data).hexdigest() != provenance["files"][name]["sha256"]:
            raise ValueError("public asset hash mismatch: " + name)
        templates[name] = data.decode("utf-8")

    substitutions = {
        "GAME": profile["game"],
        "SCHEMA": templates["SCHEMA.md"].strip(),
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
        if any("source_sha256" in provenance["files"][name] for name in ("RUN.md", "TOOLS.md")):
            if foundation != provenance.get("method_contract", {}).get("source_composition"):
                raise ValueError("derived Foundation assets require their exact source composition")
    elif any("{{FINAL_EPISODE_NATIVE_FRAMES}}" in content or "{{FINAL_PANEL_SIZE}}" in content
             for content in templates.values()):
        raise ValueError("Foundation templates require an explicit source export contract")

    rendered = {}
    for name in names:
        content = templates[name]
        for token, value in substitutions.items():
            content = content.replace("{{" + token + "}}", str(value))
        rendered[name] = content.encode("utf-8")
    prerendered_information = (profile.get('source_runtime_commit') ==
        '393103abec904160477d7af1774167aa7024caa6' and profile.get('information_contract') is not None)
    if prerendered_information and (foundation is None or any(
            'source_sha256' not in provenance['files'][name] for name in ('RUN.md', 'TOOLS.md'))):
        raise ValueError('Current information export requires pinned pre-rendered assets')
    if foundation is not None and not prerendered_information:
        storage_appendix = (_FOUNDATION_STORAGE_NOTE + json.dumps(
            foundation["storage_contract"], sort_keys=True, indent=2) + "\n")
        if foundation.get("telemetry_contract") is not None:
            storage_appendix += ("\nThis export also selects " + foundation["scaffold_revision"]
                + _FOUNDATION_TELEMETRY_NOTE
                + json.dumps(foundation["telemetry_contract"], sort_keys=True, indent=2) + "\n")
        tools = rendered["TOOLS.md"].decode().replace("512 MiB of compressed service-record storage",
            str(foundation["public_history_bytes"] // 1024**2) + " MiB of compressed service-record storage")
        rendered["TOOLS.md"] = _append_foundation_source(tools.encode(), storage_appendix.encode(),
            provenance["files"]["TOOLS.md"], name="TOOLS.md")
    if profile.get("journal_contract") == "foundation-voluntary-journal-v2":
        from .capabilities.journal import FOUNDATION_JOURNAL_INSTRUCTION
        if provenance.get("source_journal_instruction", {}).get("sha256") != sha256(FOUNDATION_JOURNAL_INSTRUCTION).hexdigest():
            raise ValueError("Foundation journal instruction provenance mismatch")
        rendered["RUN.md"] = _append_foundation_source(rendered["RUN.md"], FOUNDATION_JOURNAL_INSTRUCTION,
            provenance["files"]["RUN.md"], name="RUN.md")
    if "MEMORY.md" in rendered and rendered["MEMORY.md"]:
        raise ValueError("fresh capsule memory must be empty")

    capsule.mkdir(parents=True)
    for name, data in rendered.items():
        (capsule / name).write_bytes(data)
    return {name: sha256(rendered[name]).hexdigest() for name in sorted(rendered)}
