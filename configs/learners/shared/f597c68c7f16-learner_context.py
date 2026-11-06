"""A3.2's isolated Codex startup. No model, simulator or broker execution.

The versioned model catalog preserves model instructions and capabilities,
changing only multi_agent_version. Authentication is the sole user-state import.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import telemetry_contract as instrumentation


CLI_VERSION = "codex-cli 0.160.0"
REVISION = "jaxatari-baseline-A3.2-foundation.1"
CATALOG = Path(__file__).resolve().parent.parent / "learner-model-catalog.json"
QUALIFICATION = CATALOG.parent / "learner-context-qualification.json"
PROMPT = "Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in this capsule and carry out RUN.md."
DISABLED_FEATURES = (
    "plugins", "remote_plugin", "apps", "hooks", "multi_agent",
    "image_generation", "computer_use", "browser_use", "goals",
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def default_cli():
    """Use the preserved release, never the desktop's automatically replaced CLI."""
    return str(Path.home() / ".codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex")


def inspect(config, *, require_auth=False, parent_environment=None):
    """Read-only identity gate before reservation and again before startup."""
    instrumentation.validate_config(config)
    executable = Path(config["codex_executable"]).expanduser().resolve(strict=True)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError("Codex executable is not an executable file: " + str(executable))
    version = subprocess.check_output([str(executable), "--version"], text=True, timeout=10).strip()
    if version != CLI_VERSION:
        raise ValueError("A3.2 Codex/model catalog requires " + CLI_VERSION + "; found " + version)
    selected = [m for m in json.loads(CATALOG.read_text())["models"] if m["slug"] == config["model"]]
    if len(selected) != 1 or selected[0].get("multi_agent_version") is not None:
        raise ValueError("A3.2 requires a pinned single-agent catalog entry for " + config["model"])
    identity = {"cli_version": version, "cli_path": str(executable), "cli_sha256": sha(executable),
                "model_catalog_sha256": sha(CATALOG), "model": config["model"]}
    accepted = json.loads(QUALIFICATION.read_text())
    for key in ("cli_version", "cli_sha256", "model_catalog_sha256"):
        if identity[key] != accepted[key]:
            raise ValueError("Unqualified learner runtime identity: " + key)
    if config["model"] not in accepted["models"]:
        raise ValueError("Model has no request qualification: " + config["model"])
    identity["qualification_sha256"] = sha(QUALIFICATION)
    pinned = config.get("learner_runtime_identity")
    if pinned is not None and pinned != identity:
        raise ValueError("Learner runtime changed after pre-reservation inspection")
    parent = dict(os.environ if parent_environment is None else parent_environment)
    if require_auth and not (Path(config["learner_auth_home"]).expanduser() / "auth.json").is_file() and not parent.get("OPENAI_API_KEY"):
        raise ValueError("Authenticate in learner_auth_home with file credential storage, or supply OPENAI_API_KEY before reservation")
    return identity


def prepare(config, private, *, parent_environment=None, copy_auth=True):
    """Create a fresh run home; import only file authentication when requested.

    copy_auth=False is for unauthenticated local request capture only. Production
    uses a copied auth.json or an explicitly supplied OPENAI_API_KEY. Auth contents
    and hashes are never included in diagnostics or runtime manifests.
    """
    instrumentation.preflight(config,private)
    parent = dict(os.environ if parent_environment is None else parent_environment)
    identity = inspect(config, require_auth=copy_auth, parent_environment=parent)
    home = Path(private).resolve() / "codex-home"
    home.mkdir(mode=0o700, parents=False, exist_ok=False)
    copied_catalog = home / "model-catalog.json"
    shutil.copyfile(CATALOG, copied_catalog)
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
    environment = {k: v for k, v in parent.items()
                   if not k.startswith(("CODEX_", "NODE_REPL_"))}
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
                "skills_include_instructions": False,
                "model_instructions_file": None,
                "session_protocol": "persistent-private-session-v1",
                "source_manifest": {
                    "general_model_instructions": {"source": "pinned model catalog", "overridden": False},
                    "catalog": {"sha256": sha(copied_catalog), "sole_record_change": "multi_agent_version=null"},
                    "skills_plugins": {"imported": False, "host_skill_discovery": False},
                    "delegation": {"catalog_version": None, "feature_enabled": False},
                    "launcher": {"sha256": sha(__file__), "prompt": PROMPT},
                    "environment": {"fresh_home": True, "scrubbed_prefixes": ["CODEX_", "NODE_REPL_"]},
                    "capsule": {"automatic_document_injection": False, "reading": "explicit learner tool calls"},
                    "authentication": {"file_copied": copied_auth, "contents_recorded": False}}}
    return {"environment": environment, "cli_options": options, "metadata": metadata}


def launch(config, capsule, private, public_python, context):
    """Build the exact command/environment used by the supervisor and audit."""
    instrumentation.preflight(config,private,opening_stream=False)
    command = [config["codex_executable"], "exec", "--ignore-user-config", "--ignore-rules",
               "--skip-git-repo-check", "-C", str(capsule),
               "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
               "-c", "project_doc_max_bytes=0", *public_python["cli_options"],
               *context["cli_options"], "-c", "model=" + json.dumps(config["model"]),
               "-c", "model_reasoning_effort=" + json.dumps(config["reasoning_effort"]),
               "--json", "--output-last-message", str(Path(private) / "learner-final.txt"), "-"]
    environment = dict(context["environment"], **public_python["environment"])
    return command, environment
