"""Pinned Codex contexts; never a public capsule module.

The original isolated A3.2 implementation below is adapted from
common/learner_context.py at
5bf7f669a7a6cdc128c3db3031f3c51c844e436e. Authentication is the only user
state imported. The later Foundation source variant dispatches to its own
helper. Authentication contents and hashes never enter context metadata.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


CLI_VERSION = "codex-cli 0.160.0"
CATALOG_SHA256 = "b7fef442e226094d6c532d813fafec20dd9860c5844e74940369081a224dae57"
ADAPTER_SHA256 = "db945a137494de51b385f28d98389209e2c3b9c8f45d1aed91b93ccf4f397b2f"
DISABLED_FEATURES = (
    "plugins", "remote_plugin", "apps", "hooks", "multi_agent",
    "image_generation", "computer_use", "browser_use", "goals",
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _foundation_variant(profile):
    contract = profile.get("learner_context")
    return isinstance(contract, dict) and contract.get("kind") in ("isolated-codex-foundation-telemetry-9e4", "isolated-codex-current-paper")


def _assets(profile):
    contract = profile.get("learner_context")
    if not isinstance(contract, dict) or contract.get("kind") != "isolated-codex-a32":
        raise ValueError("unsupported Codex learner context")
    if contract.get("cli_version") != CLI_VERSION:
        raise ValueError("A3.2 requires the exact declared CLI version")
    asset_id = contract.get('assets', profile["capsule"]["assets"])
    if not isinstance(asset_id, str) or Path(asset_id).name != asset_id or asset_id in (".", ".."):
        raise ValueError("invalid context asset identifier")
    root = Path(__file__).resolve().parents[3] / "configs/scaffolds/assets" / asset_id
    expected = {
        "model_catalog": ("trusted/learner-model-catalog.json",
                          "research/jaxatari/scaffolds/learner-model-catalog.json", CATALOG_SHA256),
        "source_adapter": ("trusted/learner_context.py",
                           "research/jaxatari/scaffolds/common/learner_context.py", ADAPTER_SHA256),
    }
    paths = {}
    for key, (asset, source_path, digest) in expected.items():
        if contract.get(key) != {"asset": asset, "source_path": source_path, "sha256": digest}:
            raise ValueError("A3.2 requires its exact pinned " + key)
        path = root / asset
        if not path.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
            raise ValueError("context asset escaped its profile")
        paths[key] = path
    return paths


def validate_contract(profile):
    """Read-only admission: exact declared assets; no CLI or authentication."""
    if _foundation_variant(profile):
        from . import foundation_codex_context
        return foundation_codex_context.validate_contract(profile)
    paths = _assets(profile)
    if sha(paths['model_catalog']) != CATALOG_SHA256 or sha(paths['source_adapter']) != ADAPTER_SHA256:
        raise ValueError('A3.2 pinned context asset changed')


def prepare(profile, config, private, *, parent_environment=None, instrumentation=None):
    """Create the source context before sandbox preflight or the learning clock.

    config contains the selected executable/model and the authentication source
    home. Only auth.json may be copied from that home; OPENAI_API_KEY remains
    the source-compatible alternative.
    """
    if _foundation_variant(profile):
        from . import foundation_codex_context
        return foundation_codex_context.prepare(profile, config, private,
            parent_environment=parent_environment, instrumentation=instrumentation)
    paths = _assets(profile)
    parent = dict(os.environ if parent_environment is None else parent_environment)
    version = subprocess.check_output([config["codex_executable"], "--version"],
                                      text=True, timeout=10).strip()
    if version != CLI_VERSION:
        raise ValueError("A3.2 Codex/model catalog requires " + CLI_VERSION + "; found " + version)
    if sha(paths["model_catalog"]) != CATALOG_SHA256 or sha(paths["source_adapter"]) != ADAPTER_SHA256:
        raise ValueError("A3.2 pinned context asset changed")
    catalog = json.loads(paths["model_catalog"].read_text())
    selected = [model for model in catalog["models"] if model["slug"] == config["model"]]
    if len(selected) != 1 or selected[0].get("multi_agent_version") is not None:
        raise ValueError("A3.2 requires a pinned single-agent catalog entry for " + config["model"])
    home = Path(private) / "codex-home"
    home.mkdir(mode=0o700, parents=False, exist_ok=False)
    copied_catalog = home / "model-catalog.json"
    shutil.copyfile(paths["model_catalog"], copied_catalog)
    copied_auth = False
    auth = Path(config["learner_auth_home"]).expanduser() / "auth.json"
    if auth.is_file():
        shutil.copyfile(auth, home / "auth.json")
        (home / "auth.json").chmod(0o600)
        copied_auth = True
    elif not parent.get("OPENAI_API_KEY"):
        raise ValueError("Authenticate in learner_auth_home with file credential storage, "
                         "or supply OPENAI_API_KEY before launching A3.2")
    from ..installation import learner_environment
    environment = {key: value for key, value in learner_environment(parent).items()
                   if not key.startswith(("CODEX_", "NODE_REPL_"))}
    environment["CODEX_HOME"] = str(home)
    options = [item for feature in DISABLED_FEATURES for item in ("--disable", feature)]
    options += ["--enable", "skip_host_skill_discovery", "-c", "skills.include_instructions=false",
                "-c", "tools.experimental_request_user_input.enabled=false",
                "-c", 'cli_auth_credentials_store="file"',
                "-c", "model_catalog_json=" + json.dumps(str(copied_catalog))]
    metadata = {"codex_home": str(home), "cli_version": version,
                "model_catalog_sha256": sha(copied_catalog), "model": config["model"],
                "multi_agent_version": None, "auth_file_copied": copied_auth,
                "disabled_features": list(DISABLED_FEATURES),
                "skills_include_instructions": False, "model_instructions_file": None}
    context = {"environment": environment, "cli_options": options, "metadata": metadata}
    validate(context)
    return context


def validate(context):
    """Keep the prepared model instructions pinned until launch; never hash auth."""
    if context["metadata"].get("session_protocol") == "persistent-private-session-v1":
        from . import foundation_codex_context
        return foundation_codex_context.validate(context)
    metadata = context["metadata"]
    if (metadata["model_catalog_sha256"] != CATALOG_SHA256 or
            sha(Path(metadata["codex_home"]) / "model-catalog.json") != CATALOG_SHA256):
        raise ValueError("A3.2 prepared model catalog changed")


def launch(config, capsule, private, public_python, context, *, instrumentation=None):
    """Build the source command and environment without launching a process."""
    if context["metadata"].get("session_protocol") == "persistent-private-session-v1":
        from . import foundation_codex_context
        return foundation_codex_context.launch(config, capsule, private, public_python, context,
            instrumentation=instrumentation)
    command = [config["codex_executable"], "exec", "--ignore-user-config", "--ignore-rules",
               "--ephemeral", "--skip-git-repo-check", "-C", str(capsule),
               "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
               "-c", "project_doc_max_bytes=0", *public_python["cli_options"],
               *context["cli_options"], "-c", "model=" + json.dumps(config["model"]),
               "-c", "model_reasoning_effort=" + json.dumps(config["reasoning_effort"]),
               "--json", "--output-last-message", str(Path(private) / "learner-final.txt"), "-"]
    environment = dict(context["environment"], **public_python["environment"])
    return command, environment
