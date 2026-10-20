"""Foundation admission against the frozen common core, not the old scaffold.

The selected 22-field composition and its original source hashes remain source
provenance. This adapter ports the 9e4 telemetry validate_config/preflight gates
to the independently frozen common-core file identity. It never relabels common
modules with the original scaffold hashes and never creates a telemetry stream.
"""
import copy
import hashlib
import json
from pathlib import Path
import re

from ..foundation_storage import storage_contract as storage
from ..foundation_telemetry import telemetry_contract as telemetry
from . import foundation_codex_context as context


ROOT = Path(__file__).resolve().parents[3]
PROFILE_ID = "foundation-voluntary-journal-frostbite-source-v1"
FIELDS = (
    "scaffold_version", "scaffold_revision", "resource_contract", "native_frame_budget",
    "learning_seconds", "evaluation_max_decisions", "final_episode_native_frames",
    "final_panel_size", "action_repeat", "sticky_probability", "startup_noop_frames",
    "storage_revision", "storage_contract", "storage_contract_sha256", "storage_source_closure",
    "public_history_bytes", "broker_state_contract", "scoring_contract", "telemetry_revision",
    "telemetry_contract", "telemetry_contract_sha256", "telemetry_source_closure",
)


def composition_for(profile):
    if 'foundation_contract' in profile:
        return copy.deepcopy(profile['foundation_contract'])
    selected = {key: copy.deepcopy(profile.get(key)) for key in FIELDS}
    selected.update(native_frame_budget=profile['learning_native_frames'],
                    evaluation_max_decisions=profile['final_max_decisions'],
                    startup_noop_frames=0)
    return selected


def _required_paths(profile):
    """Mandatory executable glue and selected assets must exist in the freeze."""
    modules = (
        "backends/codex.py", "backends/codex_context.py", "backends/foundation_codex_context.py",
        "backends/foundation_instrumentation.py", "backends/learner_runtime.py",
        "backends/pi/process_tree.py", "backends/factory.py", "broker.py", "autonomous.py", "preparation.py",
        "evaluation.py", "evaluation_foundation.py", "identity.py", "recipes.py", "storage.py",
        "capabilities/experiments.py", "capabilities/evaluations.py", "capabilities/minimal.py", "policies/policy_bundle.py",
        "policies/policy_process.py", "policies/policy_worker.py", "contracts/panels.py",
        "foundation_storage/__init__.py", "foundation_storage/storage_contract.py",
        "foundation_storage/history.py", "foundation_storage/ledger.py", "foundation_storage/durable.py",
        "foundation_telemetry/__init__.py", "foundation_telemetry/telemetry.py",
        "foundation_telemetry/telemetry_contract.py", "foundation_telemetry/telemetry_capture.py",
        "foundation_telemetry/transport_observer.py",
    )
    paths = {ROOT / "src/jaxatari_harness" / name for name in modules}
    paths.update((ROOT / "src/jaxatari_harness").rglob("*.py"))
    paths.add(ROOT / "configs/scaffolds" / (profile["id"] + ".json"))
    assets = ROOT / "configs/scaffolds/assets" / profile["capsule"]["assets"]
    paths.update(assets / name for name in profile["capsule"]["public_files"])
    paths.update(assets / profile["learner_context"][key]["asset"]
                 for key in ("source_adapter", "model_catalog", "qualification"))
    return paths


class FoundationInstrumentation:
    def __init__(self, profile, *, core_source_identity):
        self.profile = copy.deepcopy(profile)
        self.core_source_identity = copy.deepcopy(core_source_identity)

    def _source(self, config):
        frozen = self.core_source_identity
        if config.get("core_source_identity") != frozen:
            raise ValueError("Foundation core identity differs from its pre-reservation freeze")
        if (not isinstance(frozen, dict)
                or not {"files", "source_commit", "upstream_commit", "python", "python_sha256", "packages", "limitation"} <= frozen.keys()
                or not isinstance(frozen.get("files"), dict)
                or not frozen["files"] or not re.fullmatch(r"[0-9a-f]{40}", str(frozen.get("source_commit", "")))):
            raise ValueError("Foundation requires an explicit frozen installed core source identity")
        files = frozen["files"]
        if not {str(path) for path in _required_paths(self.profile)} <= files.keys():
            raise ValueError("Foundation core freeze omitted required modules or selected assets")
        for name, expected in files.items():
            path = Path(name)
            if (not path.is_absolute() or str(path.absolute()) != name or not path.is_file()
                    or not re.fullmatch(r"[0-9a-f]{64}", str(expected))
                    or hashlib.sha256(path.read_bytes()).hexdigest() != expected):
                raise ValueError("Foundation frozen core file changed: " + name)

    def validate_config(self, config):
        selected = json.loads((ROOT / "configs/scaffolds" / (self.profile["id"] + ".json")).read_text())
        if self.profile != selected:
            raise ValueError("Foundation requires its exact explicit source profile")
        context.validate_contract(self.profile)
        composition = composition_for(self.profile)
        if not isinstance(composition, dict) or set(composition) != set(FIELDS):
            raise ValueError("Foundation requires the complete 22-field source composition")
        if any(config.get(key) != composition[key] for key in FIELDS):
            raise ValueError("Foundation runtime composition differs from the selected profile")
        current = self.profile.get("learner_context", {}).get("kind") == "isolated-codex-current-paper"
        revision = "jaxatari-baseline-A3.2-foundation-telemetry-completion.1" if current else telemetry.SCAFFOLD_REVISION
        if (config["scaffold_version"] != revision
                or config["scaffold_revision"] != revision
                or config["telemetry_revision"] != telemetry.REVISION
                or config["storage_revision"] != "a3.2-bounded-storage.1"):
            raise ValueError("Foundation source revision changed")
        telemetry.validate_contract(config["telemetry_contract"], config["native_frame_budget"])
        storage.validate(config["storage_contract"], config["native_frame_budget"])
        if (config["telemetry_contract_sha256"] != telemetry.identity(config["telemetry_contract"])
                or config["storage_contract_sha256"] != storage.identity(config["storage_contract"])):
            raise ValueError("Foundation resource contract hash changed")
        self._source(config)

    def preflight(self, config, private, *, opening_stream=True):
        """Original read-only disk and lifecycle capacity gates, before effects."""
        self.validate_config(config)
        selected = config["telemetry_contract"]
        result = telemetry.ensure_disk(private, selected, config["storage_contract"])
        state = Path(private) / "telemetry-v2/budget.json"
        if state.exists():
            if state.is_symlink() or state.stat().st_size > selected["control_bytes"] // 2:
                raise telemetry.TelemetryQuotaError("Invalid existing telemetry budget")
            record = telemetry.validate_record(json.loads(state.read_bytes()), selected)
            extra = 3 if opening_stream else 0
            if (record["streams"] + int(opening_stream) > selected["streams"]
                    or record["admitted_slots"] + extra > selected["event_slots"]
                    or (record["admitted_slots"] + extra) * selected["max_event_bytes"] > selected["log_bytes"]):
                raise telemetry.TelemetryQuotaError("No telemetry lifecycle capacity remains")
        return result
