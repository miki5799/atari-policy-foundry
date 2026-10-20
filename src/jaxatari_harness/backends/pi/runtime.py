"""Read-only Pi runtime/model inspection and the fixed shared source closure."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


DIRECTORY = Path(__file__).resolve().parent
PACKAGE = DIRECTORY.parents[1]
SOURCE_FILES = (
    "backends/pi/adapter.mjs", "backends/pi/runner.mjs", "backends/pi/runtime-pin.json",
    "backends/pi/os-qualification.json", "backends/pi/inspect_model.mjs",
    "backends/pi/events-v2.mjs", "backends/pi/event-bridge.mjs", "backends/pi/event_contract.py",
    "backends/pi/backend.py", "backends/pi/runtime.py", "backends/pi/contracts.py",
    "backends/pi/process_tree.py", "backends/pi/__init__.py", "backends/pi/PROVENANCE.json",
    "backends/learner_runtime.py", "autonomous.py", "broker.py", "recipes.py",
)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def pin():
    return json.loads((DIRECTORY / "runtime-pin.json").read_text())


def source_closure():
    return {name: sha(PACKAGE / name) for name in SOURCE_FILES}


def verify(config):
    if config.get("pi_source_closure") != source_closure():
        raise ValueError("Pi adapter/source gate changed after preparation")
    selected = pin()
    qualified = json.loads((DIRECTORY / "os-qualification.json").read_text())
    if sha(config["pi_node_executable"]) != selected["node"]["sha256"]:
        raise ValueError("Pi requires its exact pinned Node executable")
    if sha(config["codex_executable"]) != qualified["sandbox_cli_sha256"]:
        raise ValueError("Pi OS sandbox is not the qualified executable")
    if config.get("pi_models_path") or config.get("qualification_mode"):
        raise ValueError("custom Pi registries and qualification runtimes are unavailable")


def inspect_selection(node_executable, sdk_root, *, provider, model, reasoning_effort):
    """No credentials/network/model requests: source uses only in-memory stores.

    The caller freezes this result before allocation. Backend.prepare repeats
    it and refuses changes; it never manufactures a missing reservation pin.
    """
    value = {"pi_sdk_root": str(sdk_root), "provider": provider, "model": model,
             "reasoning_effort": reasoning_effort, "pi_models_path": None}
    environment = {key: os.environ[key] for key in ("PATH", "TMPDIR", "LANG", "LC_ALL")
                   if key in os.environ}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as stream:
        json.dump(value, stream); stream.flush()
        result = subprocess.run([str(node_executable), str(DIRECTORY / "inspect_model.mjs"), stream.name],
                                check=True, text=True, capture_output=True, timeout=60, env=environment)
    return json.loads(result.stdout)


def verify_selection(config):
    verify(config)
    actual = inspect_selection(config["pi_node_executable"], config["pi_sdk_root"],
        provider=config["provider"], model=config["model"], reasoning_effort=config["reasoning_effort"])
    if config.get("pi_pre_reservation_identity") != actual:
        raise ValueError("Pi runtime/model identity changed after pre-reservation qualification")
    return actual
