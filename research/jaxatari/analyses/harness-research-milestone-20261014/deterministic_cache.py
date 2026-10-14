#!/usr/bin/env python3
"""Conservative cache primitive for a new, explicit deterministic revision.

No existing broker/scaffold is changed. Server-derived identities, policy
determinism and full effective start/RNG equivalence are prerequisites. Matching
public observations or finite identical-action samples alone are insufficient.
Root must claim panels/folds and check accounting before lookup, including hits.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def cache_identity(request, qualification):
    """Request is derived by the trusted broker, never caller-supplied claims."""
    required = ("game", "policy_sha256", "source_commit", "runtime_manifest_sha256", "evaluator_sha256",
                "observation_projection_sha256", "action_contract", "native_frame_horizon",
                "max_decisions", "operational_timeout_seconds", "termination_contract",
                "requested_seed", "effective_start_identity", "access_partition", "variant_id", "run_id")
    if any(k not in request for k in required):
        raise ValueError("Incomplete deterministic episode identity")
    for field in ("max_decisions", "native_frame_horizon"):
        if type(request[field]) is not int or request[field] <= 0:
            raise ValueError("Positive integer episode bound required: " + field)
    timeout = request["operational_timeout_seconds"]
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Positive finite operational timeout required")
    if request.get("remaining_frame_budget") is not None and (type(request["remaining_frame_budget"]) is not int or request["remaining_frame_budget"] < 0):
        raise ValueError("Remaining budget must be a nonnegative integer")
    if type(request["requested_seed"]) is not int or not 0 <= request["requested_seed"] < 2**32:
        raise ValueError("Requested seed must be a uint32 integer")
    for field in ("policy_sha256", "source_commit", "runtime_manifest_sha256", "evaluator_sha256", "observation_projection_sha256"):
        length = 40 if field == "source_commit" else 64
        if not isinstance(request[field], str) or not re.fullmatch(r"[0-9a-f]{" + str(length) + r"}", request[field]):
            raise ValueError("Invalid frozen identity hash: " + field)
    if qualification.get("status") != "qualified":
        raise ValueError("Deterministic cache qualification is missing")
    if qualification.get("proof_kind") != "effective-native-start-and-all-randomness-equivalence":
        raise ValueError("Finite public trace equality is not full cache equivalence proof")
    for field in ("game", "source_commit", "runtime_manifest_sha256", "effective_start_identity"):
        if qualification.get(field) != request[field]:
            raise ValueError("Equivalence qualification mismatch: " + field)
    if request["requested_seed"] not in qualification.get("qualified_seed_labels", []):
        raise ValueError("This seedlabel has not been included in the equivalence proof")
    if qualification.get("policy_sha256") != request["policy_sha256"] or qualification.get("policy_determinism_assured") is not True:
        raise ValueError("The specific frozen policy has not been qualified as deterministic")
    if any(not isinstance(qualification.get(k), str) or not re.fullmatch(r"[0-9a-f]{64}", qualification[k])
           for k in ("proof_record_sha256", "policy_assurance_record_sha256")):
        raise ValueError("Source/runtime and policy assurance records must be provenance-bound")
    action = request["action_contract"]
    if action.get("sticky_probability") != 0 or action.get("startup_noop_frames") != 0:
        raise ValueError("Prepared fixed-start cache revision supports sticky0/no startup actions only")
    if type(action.get("action_repeat")) is not int or action["action_repeat"] <= 0:
        raise ValueError("Explicit action repeat required")
    if not isinstance(action.get("action_map_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", action["action_map_sha256"]):
        raise ValueError("Frozen action mapping identity required")
    if request["max_decisions"] * action["action_repeat"] != request["native_frame_horizon"]:
        raise ValueError("Horizon/action semantics mismatch")
    if request.get("fold_or_panel_claimed_before_lookup") is not True:
        raise ValueError("Panel/fold obligations apply even on a cache hit")
    sharing = request.get("shared_panel")
    reuse_scope = {"variant": request["variant_id"], "run_id": request["run_id"]}
    if sharing is not None:
        if (sharing.get("declared_before_execution") is not True
                or not sharing.get("id")
                or not isinstance(sharing.get("root_reservation_record_sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", sharing["root_reservation_record_sha256"])
                or request["run_id"] not in sharing.get("participant_run_ids", [])
                or request["variant_id"] not in sharing.get("participant_variants", [])
                or request["requested_seed"] not in sharing.get("seeds", [])
                or sharing.get("access_partition") != request["access_partition"]):
            raise ValueError("Cross-variant/run reuse requires a matching predeclared root shared-panel contract")
        reuse_scope = {"shared_panel_id": sharing["id"],
                       "root_reservation_record_sha256": sharing["root_reservation_record_sha256"]}
    # Seed label and actor metadata are intentionally outside physical identity;
    # equivalence proof membership and explicit access/reuse scope cover them.
    payload = {k: request[k] for k in required if k not in {"requested_seed", "variant_id", "run_id"}}
    payload.update(reuse_scope=reuse_scope, equivalence_qualification_sha256=canonical_sha(qualification),
                   cache_contract="deterministic-episode-cache-v1")
    return canonical_sha(payload), payload


class DeterministicEpisodeCache:
    def __init__(self, directory, *, charge_mode):
        if charge_mode not in {"actual-frames", "equivalent-frame-charge"}:
            raise ValueError("Choose and declare a cache accounting mode")
        self.directory = Path(directory)
        self.charge_mode = charge_mode

    def put(self, request, qualification, result):
        key, identity = cache_identity(request, qualification)
        if result.get("technical_status") != "completed" or result.get("episode_end") not in {"game_over", "decision_guard"}:
            raise ValueError("Operational failures/censors cannot be cached as deterministic game outcomes")
        value = result.get("bounded_return")
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError("Finite observed bounded return required")
        if type(result.get("native_frames")) is not int or not 0 < result["native_frames"] <= request["native_frame_horizon"]:
            raise ValueError("Invalid actual episode frame count")
        if type(result.get("decisions")) is not int or not 0 < result["decisions"] <= request["max_decisions"]:
            raise ValueError("Invalid actual episode decision count")
        if result["episode_end"] == "decision_guard" and (result["native_frames"] != request["native_frame_horizon"] or result["decisions"] != request["max_decisions"]):
            raise ValueError("Declared horizon ending is an incomplete prefix, not a completed cache episode")
        if any(not isinstance(result.get(k), str) or not re.fullmatch(r"[0-9a-f]{64}", result[k])
               for k in ("source_episode_record_sha256", "public_trace_sha256")):
            raise ValueError("Original episode and trace provenance are required")
        stored = {"schema": 1, "cache_key": key, "identity": identity,
                  "source_actor": {"run_id": request["run_id"], "variant_id": request["variant_id"], "seed": request["requested_seed"]},
                  "result": result}
        stored["entry_payload_sha256"] = canonical_sha(stored)
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / (key + ".json")
        if path.exists():
            old = json.loads(path.read_text())
            payload_hash = old.pop("entry_payload_sha256", None)
            if payload_hash != canonical_sha(old) or old.get("identity") != identity:
                raise ValueError("Existing cache entry integrity/identity mismatch")
            physical_fields = ("bounded_return", "native_frames", "decisions", "episode_end", "public_trace_sha256")
            if any(old["result"].get(k) != result.get(k) for k in physical_fields):
                raise ValueError("Immutable cache key already contains a different record; preserve and diagnose")
            # Parallel identical work can finish before the first miss is stored.
            # Keep the original citation; the second real call remains separately
            # charged/archived by its broker rather than overwritten as a hit.
            return key
        # Exclusive creation preserves collisions/crashes as visible evidence.
        # A partial entry fails integrity validation rather than being reused.
        with path.open("x") as stream:
            json.dump(stored, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        return key

    def lookup(self, request, qualification):
        key, identity = cache_identity(request, qualification)
        path = self.directory / (key + ".json")
        if not path.exists():
            return None
        stored = json.loads(path.read_text())
        expected = stored.pop("entry_payload_sha256", None)
        if expected != canonical_sha(stored) or stored.get("identity") != identity or stored.get("cache_key") != key:
            raise ValueError("Cache entry integrity/identity mismatch; no result returned")
        result = stored["result"]
        charged = 0 if self.charge_mode == "actual-frames" else result["native_frames"]
        if request.get("remaining_frame_budget") is not None and charged > request["remaining_frame_budget"]:
            raise ValueError("Declared equivalent-frame charge exceeds remaining budget")
        return {"cached_episode": result, "cache_key": key, "entry_payload_sha256": expected,
                "source_actor": stored["source_actor"], "requested_actor": {"run_id": request["run_id"], "variant_id": request["variant_id"], "seed": request["requested_seed"]},
                "executed_native_frames_this_call": 0, "charged_native_frames_this_call": charged,
                "cache_accounting_mode": self.charge_mode,
                "scope": "Reuse of a qualified deterministic trajectory, not a fresh independent episode or learner",
                "broker_obligation": "Commit the declared charge and record consumed claim/cache provenance atomically before responding"}


if __name__ == "__main__":
    print(json.dumps({"status": "prepared-primitive-only", "frames_executed": 0,
                      "implementation_base": "A3.2-pilot.1@ee7fe749692107f20bfc4d3956f57666a991fa70",
                      "training_revision_required": True,
                      "cache_requires": "full effective start/RNG and specific policy determinism proof, not public seed labels"}))
