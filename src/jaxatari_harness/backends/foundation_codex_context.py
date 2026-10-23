"""The qualified Foundation Codex context from 9e4afc0452305f2c.

Source context semantics remain separate from the older isolated A3.2 adapter.
The integration supplies the selected Foundation instrumentation implementation;
missing validate_config/preflight hooks fail before CLI or private-home creation.
Owned termination reuses the byte-identical, pinned source process-tree helper.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from .pi import process_tree


SOURCE_COMMIT = "9e4afc0452305f2cf712a25a36833309c4c8a6ac"
KIND = "isolated-codex-foundation-telemetry-9e4"
TERMINATION_CONTRACT = "verified-known-owned-tree-9e4"
SESSION_PROTOCOL = "persistent-private-session-v1"
CLI_VERSION = "codex-cli 0.160.0"
CLI_SHA256 = "112fae7a5a1223e673c8a1791d32338f37df8b527ff1159bb8adac6c4dbf1b4b"
CATALOG_SHA256 = "b7fef442e226094d6c532d813fafec20dd9860c5844e74940369081a224dae57"
ADAPTER_SHA256 = "f597c68c7f16619dddc1b146223915b9fc4584f3d8af17177a0409d7031f31f7"
QUALIFICATION_SHA256 = "17060f391b86192f54d0e9f0fa01b480c570d077f2e4d20d836b34adc6839a1b"
PROCESS_TREE_SHA256 = "841901ecf025594d9aa258e0c212f180433b4e695e59a767f08fe0b249d2e1c8"
PROMPT = "Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in this capsule and carry out RUN.md."
DISABLED_FEATURES = (
    "plugins", "remote_plugin", "apps", "hooks", "multi_agent",
    "image_generation", "computer_use", "browser_use", "goals",
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _source_variant(profile):
    contract = profile.get("learner_context")
    current = isinstance(contract, dict) and contract.get("kind") == "isolated-codex-current-paper"
    source = "393103abec904160477d7af1774167aa7024caa6" if current else SOURCE_COMMIT
    termination = "verified-known-owned-tree-current-paper" if current else TERMINATION_CONTRACT
    if (not isinstance(contract, dict) or contract.get("kind") not in (KIND, "isolated-codex-current-paper")
            or profile.get("source_runtime_commit") != source
            or profile.get("termination_contract") != termination):
        raise ValueError("Foundation requires its exact context/runtime/termination source variant")


def _assets(profile):
    _source_variant(profile)
    contract = profile["learner_context"]
    if contract.get("cli_version") != CLI_VERSION:
        raise ValueError("Foundation requires its exact declared CLI version")
    asset_id = profile["capsule"]["assets"]
    if not isinstance(asset_id, str) or Path(asset_id).name != asset_id or asset_id in (".", ".."):
        raise ValueError("invalid context asset identifier")
    root = Path(__file__).resolve().parents[3] / "configs/scaffolds/assets" / asset_id
    expected = {
        "model_catalog": {"asset": "trusted/learner-model-catalog.json",
            "source_path": "research/jaxatari/scaffolds/learner-model-catalog.json", "sha256": CATALOG_SHA256},
        "source_adapter": {"asset": "trusted/learner_context.py",
            "source_path": "research/jaxatari/scaffolds/common/learner_context.py", "sha256": ADAPTER_SHA256},
        "qualification": {"asset": "trusted/learner-context-qualification.json", "source_commit": profile["source_runtime_commit"],
            "source_path": "research/jaxatari/scaffolds/learner-context-qualification.json", "sha256": QUALIFICATION_SHA256},
    }
    paths = {}
    for key, record in expected.items():
        if contract.get(key) != record:
            raise ValueError("Foundation requires its exact pinned " + key)
        path = root / record["asset"]
        if not path.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
            raise ValueError("context asset escaped its profile")
        if sha(path) != record["sha256"]:
            raise ValueError("Foundation pinned context asset changed: " + key)
        paths[key] = path
    return paths


def validate_contract(profile):
    """Read-only declaration/assets gate; no CLI, auth or process enumeration."""
    _assets(profile)
    if sha(process_tree.__file__) != PROCESS_TREE_SHA256:
        raise ValueError("Foundation pinned process-tree implementation changed")


def _instrumentation(hooks):
    if hooks is None or any(not callable(getattr(hooks, name, None))
                            for name in ("validate_config", "preflight")):
        raise ValueError("Foundation context requires instrumentation validate_config/preflight hooks")
    return hooks


def inspect(profile, config, *, require_auth=False, parent_environment=None, instrumentation=None):
    """Source identity gate before allocation and again during preparation."""
    paths = _assets(profile)
    _instrumentation(instrumentation).validate_config(config)
    executable = Path(config["codex_executable"]).expanduser().resolve(strict=True)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError("Codex executable is not an executable file: " + str(executable))
    version = subprocess.check_output([str(executable), "--version"], text=True, timeout=10).strip()
    if version != CLI_VERSION:
        raise ValueError("A3.2 Codex/model catalog requires " + CLI_VERSION + "; found " + version)
    selected = [model for model in json.loads(paths["model_catalog"].read_text())["models"]
                if model["slug"] == config["model"]]
    if len(selected) != 1 or selected[0].get("multi_agent_version") is not None:
        raise ValueError("A3.2 requires a pinned single-agent catalog entry for " + config["model"])
    identity = {"cli_version": version, "cli_path": str(executable), "cli_sha256": sha(executable),
                "model_catalog_sha256": sha(paths["model_catalog"]), "model": config["model"]}
    accepted = json.loads(paths["qualification"].read_text())
    for key in ("cli_version", "cli_sha256", "model_catalog_sha256"):
        if identity[key] != accepted[key]:
            raise ValueError("Unqualified learner runtime identity: " + key)
    if config["model"] not in accepted["models"]:
        raise ValueError("Model has no request qualification: " + config["model"])
    identity["qualification_sha256"] = sha(paths["qualification"])
    pinned = config.get("learner_runtime_identity")
    if pinned is not None and pinned != identity:
        raise ValueError("Learner runtime changed after pre-reservation inspection")
    parent = dict(os.environ if parent_environment is None else parent_environment)
    if require_auth and not (Path(config["learner_auth_home"]).expanduser() / "auth.json").is_file() and not parent.get("OPENAI_API_KEY"):
        raise ValueError("Authenticate in learner_auth_home with file credential storage, or supply OPENAI_API_KEY before reservation")
    return identity


def prepare(profile, config, private, *, parent_environment=None, copy_auth=True, instrumentation=None):
    """Source fresh private CODEX_HOME and persistent session; auth is never hashed."""
    paths = _assets(profile)
    hooks = _instrumentation(instrumentation)
    hooks.preflight(config, private)
    parent = dict(os.environ if parent_environment is None else parent_environment)
    identity = inspect(profile, config, require_auth=copy_auth, parent_environment=parent, instrumentation=hooks)
    home = Path(private).resolve() / "codex-home"
    home.mkdir(mode=0o700, parents=False, exist_ok=False)
    copied_catalog = home / "model-catalog.json"
    shutil.copyfile(paths["model_catalog"], copied_catalog)
    copied_auth = False
    if copy_auth:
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
    metadata = {**identity, "codex_home": str(home),
                "model_catalog_sha256": sha(copied_catalog), "model": config["model"],
                "multi_agent_version": None, "auth_file_copied": copied_auth,
                "disabled_features": list(DISABLED_FEATURES),
                "skills_include_instructions": False, "model_instructions_file": None,
                "session_protocol": SESSION_PROTOCOL,
                "source_manifest": {
                    "general_model_instructions": {"source": "pinned model catalog", "overridden": False},
                    "catalog": {"sha256": sha(copied_catalog), "sole_record_change": "multi_agent_version=null"},
                    "skills_plugins": {"imported": False, "host_skill_discovery": False},
                    "delegation": {"catalog_version": None, "feature_enabled": False},
                    # Original launcher identity is source provenance; the common
                    # implementation is separately frozen in the runtime closure.
                    "launcher": {"sha256": sha(paths["source_adapter"]), "prompt": PROMPT},
                    "environment": {"fresh_home": True, "scrubbed_prefixes": ["CODEX_", "NODE_REPL_"]},
                    "capsule": {"automatic_document_injection": False, "reading": "explicit learner tool calls"},
                    "authentication": {"file_copied": copied_auth, "contents_recorded": False}}}
    return {"environment": environment, "cli_options": options, "metadata": metadata}


def validate(context):
    """Recheck the prepared catalog/qualified CLI immediately before launch."""
    metadata = context["metadata"]
    if (metadata.get("session_protocol") != SESSION_PROTOCOL
            or metadata.get("cli_version") != CLI_VERSION
            or metadata.get("cli_sha256") != CLI_SHA256
            or sha(metadata["cli_path"]) != CLI_SHA256
            or metadata.get("qualification_sha256") != QUALIFICATION_SHA256
            or metadata.get("model_catalog_sha256") != CATALOG_SHA256
            or sha(Path(metadata["codex_home"]) / "model-catalog.json") != CATALOG_SHA256
            or metadata.get("source_manifest", {}).get("launcher") != {"sha256": ADAPTER_SHA256, "prompt": PROMPT}):
        raise ValueError("Foundation prepared qualified context changed")


def launch(config, capsule, private, public_python, context, *, instrumentation=None):
    """Build the source persistent-session command; never execute the learner."""
    _instrumentation(instrumentation).preflight(config, private, opening_stream=False)
    command = [config["codex_executable"], "exec", "--ignore-user-config", "--ignore-rules",
               "--skip-git-repo-check", "-C", str(capsule),
               "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
               "-c", "project_doc_max_bytes=0", *public_python["cli_options"],
               *context["cli_options"], "-c", "model=" + json.dumps(config["model"]),
               "-c", "model_reasoning_effort=" + json.dumps(config["reasoning_effort"]),
               "--json", "--output-last-message", str(Path(private) / "learner-final.txt"), "-"]
    environment = dict(context["environment"], **public_python["environment"])
    return command, environment


def stop_owned(profile, proc):
    """Return source termination evidence; persist it before require_verified."""
    _source_variant(profile)
    if sha(process_tree.__file__) != PROCESS_TREE_SHA256:
        raise ValueError("Foundation pinned process-tree implementation changed")
    return process_tree.stop(proc, force=True)


def require_verified_termination(profile, receipt):
    """Natural root exit is unqualified in this source revision; refuse freeze."""
    _source_variant(profile)
    process_tree.require_verified(receipt)
