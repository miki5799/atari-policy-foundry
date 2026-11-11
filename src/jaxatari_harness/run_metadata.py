"""Reader-compatible metadata for new core-owned runs, never historical repair.

The recipe/reservation remain execution authority. ``config.json`` is a bounded
projection for existing readers; it does not replace or authorize that contract.
These hooks neither allocate seeds nor attest writer closure or archive success.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from .recipes import recorded_contract
from . import storage

SCHEMA = "jaxatari-core-run-metadata-v1"
MAX_METADATA_BYTES = 2 * 1024**2


def _now():
    return datetime.now(timezone.utc).isoformat()


def _read(path, *, optional=False, limit=MAX_METADATA_BYTES):
    path = Path(path)
    if optional and not path.exists():
        return {}
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError(f"Missing, linked or oversized run metadata: {path.name}")
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"Run metadata must be an object: {path.name}")
    return value


def _sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _inside(path, directory):
    path = Path(path).absolute()
    if path.is_symlink() or not path.resolve().is_relative_to(directory.resolve()):
        raise ValueError("Run metadata reference leaves its canonical owner")
    return path


def _existing(root, directory, run_id):
    index = _read(root / ".runs/index.json", limit=64 * 1024**2)
    if index.get("schema") != "foundry-run-index-v1" or not isinstance(index.get("records"), list):
        raise ValueError("Existing shared run catalog is required")
    matches = [row for row in index["records"] if row.get("run_id") == run_id]
    if len(matches) > 1 or any(row.get("current_path") != str(directory) for row in matches):
        raise ValueError("Run metadata identity has another catalog owner")
    row = matches[0] if matches else {}
    if (row.get("migration") or row.get("inventory_origin") or
            row.get("storage_state") == "verified_archived" or
            row.get("metadata_schema") not in (None, SCHEMA)):
        raise ValueError("Historical records are read-only; metadata hooks accept new core runs only")
    return row


def _owner(recipe, reservation, directory, repository):
    root = storage.install_root(repository or directory)
    directory = Path(directory).absolute()
    resolved = recipe.as_dict()
    profile = recorded_contract(resolved)
    run_id, game = reservation["run_id"], profile["game"]
    if (directory != storage.run_path(game, run_id, root) or directory.is_symlink() or
            not directory.is_dir() or not directory.resolve().is_relative_to((root / ".runs").resolve())):
        raise ValueError("Run metadata requires the canonical existing core owner")
    if (reservation.get("recipe_sha256") != recipe.sha256 or reservation.get("game") != game or
            reservation.get("path") != str(directory) or
            not re.fullmatch(r"[0-9a-f]{40}", reservation.get("source_commit", ""))):
        raise ValueError("Run metadata recipe/reservation identity mismatch")
    if _read(directory / "recipe.json") != resolved or _read(directory / "reservation.json") != reservation:
        raise ValueError("Run metadata cannot replace changed execution inputs")
    row = _existing(root, directory, run_id)
    config = _read(directory / "config.json", optional=True)
    if config and (config.get("metadata_schema") != SCHEMA or
                   config.get("recipe_sha256") != recipe.sha256 or
                   config.get("source_commit") != reservation["source_commit"]):
        raise ValueError("Refusing to overwrite a historical or conflicting config")
    return root, directory, resolved, profile, row, config


def _seeds(value):
    if isinstance(value, dict):
        return [seed for part in value.values() for seed in _seeds(part)]
    if isinstance(value, list):
        return [seed for part in value for seed in _seeds(part)]
    return [value] if type(value) is int else []


def _config(resolved, profile, reservation):
    startup = profile.get("startup_noops")
    panels = profile.get("panels", {})
    if profile["controller"] == "controlled-search":
        # Named profile panels are placeholders. Only the atomically reserved
        # starts describe the experiment that actually executes.
        assigned = reservation.get("panel_starts", {})
        panels = {role: [row["seed"] for row in assigned[role]] for role in ("A", "V")}
    config = {
        "schema": SCHEMA, "metadata_schema": SCHEMA,
        "run_id": reservation["run_id"], "game": profile["game"],
        "source_commit": reservation["source_commit"],
        "scaffold_base_commit": profile.get("source_commit"),
        "scaffold_version": profile["id"], "recipe_sha256": reservation["recipe_sha256"],
        "backend": profile["backend"], "model": profile.get("model"),
        "reasoning_effort": profile.get("reasoning_effort"),
        "controller": profile["controller"], "selection": profile.get("selection"),
        "run_kind": "technical-qualification" if profile.get("technical_only") else profile.get("run_kind", "core-research-attempt"),
        "technical_only": profile.get("technical_only", False),
        "parent_profile": profile.get("parent_profile"),
        "learning_seconds": profile["learning_seconds"],
        "native_frame_budget": profile["learning_native_frames"],
        "development_folds": panels,
        "development_seeds": sorted(set(_seeds(panels))),
        "evaluation_seeds": list(reservation["evaluation_seeds"]),
        "evaluation_max_decisions": profile.get("final_max_decisions"),
        "evaluation_episode_timeout_seconds": profile.get("final_timeout_seconds"),
        "final_panel_size": profile.get("final_panel_size"),
        "action_repeat": profile["action_repeat"],
        "sticky_probability": profile["sticky_probability"],
        "startup_noop_frames": startup,
        # The existing dashboard accepts scalar no-op counts only. A random
        # distribution remains unknown there, and its full contract is retained.
        "random_noop_start": 0 if startup is None else None,
        "native_seed_mapping": profile.get("native_seed_mapping"),
        "observation_version": profile.get("observation_version",
            "jaxatari-" + profile["game"] + "-semantic-objects-v1"),
        "upstream_commit": profile.get("upstream_commit"),
        "require_research_artifacts": profile.get("research_artifacts_required", False),
    }
    # Explicit selected scientific/resource contracts only; never copy auth or
    # native launch configuration out of the private reservation.
    for key in ("supplemental_final_development_seeds",
                "tools", "feedback", "instructions", "objective", "test_mode", "test_frames", "policy_format",
                "final_episode_native_frames", "resource_contract", "scoring_contract",
                "storage_contract", "telemetry_contract", "public_history_bytes", "search_contract", "paper_profile"):
        if key in profile:
            config[key] = profile[key]
    if profile["controller"] == "controlled-search":
        config["panel_starts"] = reservation["panel_starts"]
    return config


def register_prepared(recipe, reservation, directory, *, repository=None):
    """Project a reserved core run for readers, without creating ``private/``.

    Call after recipe/reservation publication while the caller owns reservation
    admission. A preexisting minimal core catalog row is upgraded in place.
    Existing registry bytes and historical records are never written.
    """
    root, directory, resolved, profile, row, config = _owner(recipe, reservation, directory, repository)
    projected = _config(resolved, profile, reservation)
    controller = profile["controller"]
    if controller not in ("autonomous", "controlled-search"):
        raise ValueError("Unsupported run metadata controller")
    if config and config != projected:
        raise ValueError("Core reader config changed after publication")
    if not config:
        storage.atomic_json(directory / "config.json", projected)
    row = {**row, "metadata_schema": SCHEMA, "record_id": reservation["run_id"],
        "catalog_id": reservation["run_id"], "run_id": reservation["run_id"],
        "game": profile["game"], "family": profile["id"],
        "kind": "research_run" if controller == "autonomous" else "controlled_search",
        "technical_only": profile.get("technical_only", False),
        "parent_profile": profile.get("parent_profile"),
        "current_path": str(directory), "source_commit": reservation["source_commit"],
        "source_profile_commit": profile.get("source_commit"), "controller": controller,
        "model": profile.get("model"), "reasoning_effort": profile.get("reasoning_effort"),
        "recipe_sha256": recipe.sha256, "recipe_path": str(directory / "recipe.json"),
        "recipe_file_sha256": _sha(directory / "recipe.json"),
        "config_path": str(directory / "config.json"), "config_sha256": _sha(directory / "config.json"),
        "reservation_path": str(directory / "reservation.json"),
        "reservation_sha256": _sha(directory / "reservation.json"),
        "registration_state": row.get("registration_state", "prepared"),
        "status": row.get("status", {"value": "reserved", "source": str(directory / "reservation.json")}),
        "selected_policy_references": row.get("selected_policy_references", []),
        "support_policy_references": row.get("support_policy_references", []),
        "result_path": row.get("result_path"),
    }
    return storage.register_run(row, root)


def _reference(path, directory, **fields):
    path = _inside(path, directory)
    if not path.is_file():
        raise ValueError("Referenced run artifact is missing")
    return {"path": str(path), "sha256": _sha(path), "exists": True, **fields}


def update_terminal(recipe, reservation, directory, *, policy=None, result=None,
                    budget=None, failure=None, runtime_identity=None, completion=None,
                    learner_exit_code=None, deadline_reached=False, started_at=None,
                    learning_finished_at=None, finished_at=None, repository=None):
    """Publish terminal reader metadata after the attempt's owned work stops.

    ``policy`` is FrozenPolicy (or a path/sha256 mapping); ``result`` is the
    recorded result object, optionally already published by the controller.
    ``failure`` is an exception or a phase/error_type/message dictionary. It
    forces operational failure while retaining any existing scientific result.
    Missing artifacts stay missing. No closure/compression attestation is made.
    """
    root, directory, resolved, profile, row, config = _owner(recipe, reservation, directory, repository)
    if not config or row.get("metadata_schema") != SCHEMA:
        raise ValueError("register_prepared must publish core ownership first")
    private = _inside(directory / "private", directory)
    result_path = private / "result.json"
    recorded_result = _read(result_path, optional=True)
    if result is not None:
        if not isinstance(result, dict):
            raise TypeError("Result metadata must be an object")
        if recorded_result and any(recorded_result.get(key) != value for key, value in result.items()):
            raise ValueError("Result metadata differs from the controller's recorded result")
        recorded_result = recorded_result or result
    if not failure and not recorded_result:
        raise ValueError("A successful terminal attempt requires its recorded result")
    status = _read(private / "status.json", optional=True)
    learner = _read(private / "learner-status.json", optional=True)
    launch = _read(private / "learner-launch.json", optional=True)
    now = finished_at or status.get("finished_at") or _now()
    freeze_path = private / "frozen/freeze.json"
    freeze = _read(freeze_path, optional=True)
    selected = list(row.get("selected_policy_references", []))
    support = list(row.get("support_policy_references", []))
    if policy is not None:
        selected, support = [], []
        fields = policy if isinstance(policy, dict) else vars(policy)
        entry = _reference(fields["path"], directory, role="selected-frozen-entrypoint")
        if entry["sha256"] != fields["sha256"] or entry["sha256"] != freeze.get("policy_sha256", freeze.get("candidate_sha")):
            raise ValueError("Selected policy differs from its frozen identity")
        if Path(entry["path"]).parent != freeze_path.parent:
            raise ValueError("Selected policy is outside the declared frozen directory")
        selected.append(entry)
        manifest = freeze.get("policy_manifest", {})
        for name, expected in manifest.get("files", {}).items():
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe frozen support path")
            source = freeze_path.parent / "policy-sources" / relative
            if not source.exists():
                source = freeze_path.parent / relative
            reference = _reference(source, directory, role="frozen-source")
            if reference["sha256"] != expected:
                raise ValueError("Frozen support source hash mismatch")
            if reference["path"] != entry["path"]:
                support.append(reference)
    notes = freeze.get("research_artifact_sha256", {})
    if notes:
        if not isinstance(notes, dict) or freeze.get("research_artifacts", notes) != notes:
            raise ValueError("Conflicting frozen research artifact identities")
        for name, expected in notes.items():
            if Path(name).name != name or _reference(freeze_path.parent / name, directory)["sha256"] != expected:
                raise ValueError("Frozen research artifact hash mismatch")
        # This is a new core metadata document, not a historical freeze. Keep
        # its native field and provide the legacy reader's exact hash alias.
        freeze = {**freeze, "research_artifacts": notes}
    final_budget = budget if budget is not None else learner.get("budget",
        freeze.get("learning_budget", freeze.get("prefinal_budget", recorded_result.get("prefinal_budget", status.get("budget")))))
    if final_budget is not None and not isinstance(final_budget, dict):
        raise TypeError("Budget metadata must be an object")
    completion = completion if completion is not None else freeze.get("completion", {})
    exit_code = learner_exit_code if learner_exit_code is not None else learner.get("learner_exit_code",
        status.get("native_learner_exit_code", status.get("learner_exit_code")))
    failure_record = ({"error_type": type(failure).__name__, "message": str(failure)}
                      if isinstance(failure, BaseException) else failure)
    if failure_record is not None and not isinstance(failure_record, dict):
        raise TypeError("Failure metadata must be an exception or object")
    result_state = recorded_result.get("status", recorded_result.get("gameplay_status"))
    state = "failed" if failure_record is not None else result_state or status.get("state")
    if state == "no_eligible_policy":
        # The controller finished its opportunities, with no policy and no F2
        # effect. Legacy readers need a terminal category; result bytes retain
        # the scientific no_eligible_policy status and incomplete panel.
        state = "completed_with_limitations"
    if state not in ("completed", "completed_with_limitations", "failed", "cancelled", "interrupted", "finished"):
        raise ValueError("An explicit terminal result/status is required")
    status.update(run_id=reservation["run_id"], run_kind=config["run_kind"], state=state,
                  learner_exit_code=exit_code, finished_at=now, updated_at=now)
    status.pop("native_learner_exit_code", None)
    status.pop("learner_exit_code_projection", None)
    if status.get("completion_source") == "verified-held-finish":
        status.pop("completion_source", None)
        status.pop("completion_protocol", None)
    if result_state is not None:
        status["result_status"] = result_state
    if result_state == "no_eligible_policy":
        status["note"] = "Controller finished; no eligible policy, no F2 evaluation and no complete score"
        status["final_panel_incomplete"] = True
    if final_budget is not None:
        status["budget"] = final_budget
    for key, value in (("started_at", started_at or status.get("started_at") or launch.get("started_at")),
                       ("learning_finished_at", learning_finished_at or status.get("learning_finished_at") or learner.get("finished_at"))):
        if value is not None:
            status[key] = value
    status["learning_budget_exhausted"] = bool(deadline_reached or learner.get("deadline_reached"))
    if completion:
        status["completion_reason"] = completion.get("completion_reason")
        if completion.get("status") == "accepted":
            status["research_contract_status"] = "accepted"
    held = freeze.get("held_finish")
    if held and held.get("state") == "ready-stopped-and-closed":
        request = held.get("held_request") or {}
        if (not request or request.get("protocol") != held.get("protocol") or
                request.get("policy_sha256") != freeze.get("policy_sha256") or
                request.get("accounting") != held.get("closed_accounting")):
            raise ValueError("Held finish projection differs from its verified frozen evidence")
        # Exact compatibility aliases for the retained dashboard's qualified
        # stop. The proof remains in freeze.json; this is no new stop authority.
        status.update(research_contract_status="accepted", completion_reason="accepted_submission",
                      completion_source="verified-held-finish", completion_protocol=held["protocol"])
        if exit_code not in (None, 0, -15):
            # The retained dashboard only recognizes accepted native -15. An
            # owned held-finish may require SIGKILL after its grace period. Do
            # not fabricate a successful/TERM exit or budget exhaustion: expose
            # the native code separately and leave the legacy classifier field
            # explicitly unknown. Immutable learner-status/freeze evidence keeps
            # its original native code; unqualified failures never enter here.
            status.update(native_learner_exit_code=exit_code, learner_exit_code=None,
                learner_exit_code_projection={"reason": "verified-held-finish-owned-stop",
                    "scope": "Legacy reader classifier only; null is not a native exit code",
                    "native_exit_field": "native_learner_exit_code",
                    "native_evidence": "Unchanged private/learner-status.json and private/frozen/freeze.json"})
    episodes = recorded_result.get("episodes", [])
    if recorded_result:
        status["evaluation_total"] = len(reservation["evaluation_seeds"])
        status["evaluation_completed"] = sum(e.get("status") == "completed" for e in episodes)
        for key in ("gameplay_status", "learner_status", "controller_status", "policy_status", "reporting_status", "reporting_errors", "final_panel_incomplete"):
            if key in recorded_result:
                status[key] = recorded_result[key]
    if failure_record is not None:
        status["error"] = str(failure_record.get("message", failure_record.get("error", failure_record.get("error_type", "failure"))))
        status["phase"] = failure_record.get("phase", status.get("phase"))
    identity = None
    if runtime_identity is None:
        runtime_identity = _read(private / "runtime-before.json", optional=True)
    if runtime_identity:
        identity = {"metadata_schema": SCHEMA, "commit": reservation["source_commit"],
                    "dirty": runtime_identity.get("dirty"), "recipe_sha256": recipe.sha256,
                    **{key: runtime_identity[key] for key in ("upstream_commit", "python", "python_sha256", "limitation") if key in runtime_identity}}
        if (private / "runtime-before.json").is_file():
            identity["runtime_identity_reference"] = _reference(private / "runtime-before.json", directory)
        elif (profile["controller"] == "controlled-search" and
                runtime_identity == reservation.get("core_source_identity")):
            identity["runtime_identity_reference"] = {
                **_reference(directory / "reservation.json", directory), "json_field": "core_source_identity"}
    # Validate all source bindings before publishing any terminal projection.
    private.mkdir(exist_ok=True)
    if recorded_result and not result_path.exists():
        storage.atomic_json(result_path, recorded_result)
    if notes and freeze != _read(freeze_path):
        storage.atomic_json(freeze_path, freeze)
    if identity is not None:
        existing_identity = _read(private / "run-identity.json", optional=True)
        if existing_identity and existing_identity != identity:
            raise ValueError("Conflicting source identity projection")
        storage.atomic_json(private / "run-identity.json", identity)
    storage.atomic_json(private / "status.json", status)
    if failure_record is not None and not (private / "failure.json").exists():
        storage.atomic_json(private / "failure.json", failure_record)
    if selected:
        evidence = _reference(freeze_path, directory)
        for reference in [*selected, *support]:
            reference["evidence"] = {"path": evidence["path"], "sha256": evidence["sha256"]}
    row.update(registration_state="terminal", status={"value": state, "source": str(private / "status.json"), "updated_at": now},
        selected_policy_references=selected, support_policy_references=support,
        result_path=str(result_path) if recorded_result else None,
        result_sha256=_sha(result_path) if recorded_result else None,
        missing_results=[] if recorded_result else ["No final result was produced by this attempt"],
        storage_state="terminal_unarchived", current_writer_state={"value": "not_attested"},
        terminal_metadata_path=str(private / "status.json"))
    if freeze:
        row["freeze_manifest"] = _reference(freeze_path, directory)
    if identity is not None:
        row["source_identity_path"] = str(private / "run-identity.json")
    if failure_record is not None:
        row["failure_path"] = str(private / "failure.json")
    return storage.register_run(row, root)


def publish_terminal_report(recipe, reservation, directory, report, *, repository=None):
    """Publish a written receipt's adapter-scoped closure/archive projection.

    This catalog update does not alter controller status/result or attest any
    host-wide process state. Its own failure is reported by the caller.
    """
    root, directory, _, _, row, config = _owner(recipe, reservation, directory, repository)
    if not config or row.get("metadata_schema") != SCHEMA:
        raise ValueError("Terminal reporting requires the prepared core owner")
    receipt = directory / "terminal-report.json"
    if (_read(receipt) != report or report.get("schema") != "jaxatari-core-terminal-report-v1" or
            report.get("run_id") != reservation["run_id"] or report.get("recipe_sha256") != recipe.sha256):
        raise ValueError("Terminal report differs from its registered owner")
    closed = report["lifecycle"]["owned_close_succeeded"] is True
    compression = report["compression"]["status"]
    if compression == "completed" and not closed:
        raise ValueError("Compression cannot attest successful close without evidence")
    row.update(terminal_report_path=str(receipt),
        terminal_reporting_status=report["reporting_status"],
        storage_state="terminal_compressed" if compression == "completed" else "terminal_unarchived",
        current_writer_state={"value": "adapter_owned_closed" if closed else "adapter_owned_close_failed",
            "scope": "adapter-owned writers only; no host-wide process attestation", "checked_at": _now()},
        compression={"status": compression, "files": len(report["compression"].get("files", [])),
                     "receipt": str(receipt)})
    return storage.register_run(row, root)


def register_evaluation(recipe, reservation, directory, *, state, result=None, repository=None):
    """The same reader layout for an evaluation; execution inputs remain untouched."""
    from copy import deepcopy
    directory = Path(directory)
    resolved = deepcopy(recipe)
    profile = recorded_contract(resolved)
    profile.update(controller='autonomous', run_kind='frozen-policy-evaluation',
                   learning_seconds=0, learning_native_frames=0, panels={})
    projected = _config(resolved, profile, reservation)
    projected['parent_run'] = reservation['parent']
    storage.atomic_json(directory / 'config.json', projected)
    record = {**reservation, 'record_id': reservation['run_id'],
        'catalog_id': reservation['run_id'], 'family': 'evaluation',
        'kind': 'frozen_policy_evaluation', 'record_type': 'evaluation',
        'parent_id': Path(reservation['parent']).name, 'parent_path': reservation['parent'],
        'current_path': str(directory), 'status': {'value':state, 'source':str(directory / 'private/status.json')},
        'original_status':state, 'config_path':str(directory / 'config.json'),
        'recipe_path':str(directory / 'recipe.json'), 'model':recipe.get('model'),
        'reasoning_effort':recipe.get('reasoning_effort')}
    if result is not None:
        record.update(result_path=str(directory / 'private/result.json'),
                      result_sha256=_sha(directory / 'private/result.json'))
    return storage.register_run(record, repository)
