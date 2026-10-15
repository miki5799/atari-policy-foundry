"""Fixed coordinator diagnosis; stdlib only, never imports a simulator."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re

REVISION = "kingkong-public-variation-six-phase-v1"
FOUNDATION = "1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc"
POLICY_SHA = "cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be"
PROCESS_SHA = "8d0151172287bb15bce5a1480ec42ccb6b7b151704a424551f1470dd04d5f03f"
WORKER_SHA = "fa9a3c96da6143989313a55ec36dce716f4080462e3d703c536f2e0769c29818"
PYTHON_SHA = "30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e"
NATIVE_SHA = "41109b8ec8d6b98082c7deec370ed9b1cce49db2f97cf96e2486c6bf3fe1aa9b"
PUBLIC_FILES = {"AGENTS.md", "RUN.md", "GAME.md", "TOOLS.md", "lab.py", "environment.py"}
OBJECT_FIELDS = {"category", "x", "y", "width", "height", "hud", "orientation", "value"}
PHASES = (("reference-policy-R", "R", "policy"), ("reset-policy-R", "R", "policy"),
          ("replay-R", "R", "replay"), ("replay-A", "A", "replay"),
          ("repeat-replay-A", "A", "replay"), ("replay-B", "B", "replay"))
MAX_DECISIONS = 1024
MAX_FRAMES = 24576


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def is_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def public_observation(value):
    """Exact public payload, without privileged filtering or added policy hints."""
    if not isinstance(value, dict) or set(value) != {"objects", "episode_step"}:
        raise ValueError("Only public objects/episode_step allowed")
    if type(value["episode_step"]) is not int or value["episode_step"] < 0 or not isinstance(value["objects"], list):
        raise ValueError("Invalid public observation")
    for item in value["objects"]:
        if not isinstance(item, dict) or set(item) != OBJECT_FIELDS:
            raise ValueError("Unexpected public object fields")
        if not isinstance(item["category"], str) or type(item["hud"]) is not bool:
            raise ValueError("Invalid public object category/HUD")
        if any(type(item[k]) is not int for k in ("x", "y", "width", "height")):
            raise ValueError("Expected decoded integer public geometry")
        if item["width"] < 0 or item["height"] < 0:
            raise ValueError("Invalid public geometry")
        if any(item[k] is not None and type(item[k]) is not int for k in ("orientation", "value")):
            raise ValueError("Unexpected public optional value")
    return json.loads(encoded(value))  # Independent copy; preserves object order.


def canonical_observation(value):
    result = public_observation(value)
    result["objects"].sort(key=encoded)
    return result


def replay_source(actions):
    if not actions or any(type(a) is not int or not 0 <= a < 18 for a in actions):
        raise ValueError("Nonempty legal reference actions required")
    return ("class Policy:\n"
            f"    actions = {tuple(actions)!r}\n"
            "    def __init__(self): self.reset()\n"
            "    def reset(self): self.index = 0\n"
            "    def act(self, observation):\n"
            "        a = self.actions[self.index] if self.index < len(self.actions) else 0\n"
            "        self.index += 1\n"
            "        return a\n")


def tree_identity(root):
    """Byte closure without importing modules. Directory symlinks fail closed.

    File symlinks bind both link text and actual target bytes. No runtime/OS
    completeness claim follows merely from choosing a directory for hashing.
    """
    root = Path(root)
    if root.is_symlink() or not root.is_dir() or not root.is_absolute():
        raise ValueError("A real absolute dependency directory is required")
    rows = []
    for path in sorted(root.rglob("*"), key=lambda p: str(p.relative_to(root)).encode()):
        relative = str(path.relative_to(root))
        if path.is_symlink():
            if not path.is_file():
                raise ValueError("Directory or broken dependency symlink requires an explicit separate closure")
            rows.append([relative, "symlink-file", str(path.readlink()), file_sha(path.resolve(strict=True))])
        elif path.is_file():
            rows.append([relative, "file", file_sha(path)])
        elif not path.is_dir():
            raise ValueError("Unexpected dependency entry")
    return {"sha256": digest(rows), "entries": len(rows)}


def verify_manifest(manifest):
    if not isinstance(manifest.get("files"), dict) or not manifest["files"]:
        raise ValueError("Nonempty explicit file closure required")
    for name, expected in manifest["files"].items():
        path = Path(name)
        if not path.is_absolute() or not is_sha(expected) or not path.is_file() or file_sha(path) != expected:
            raise ValueError("Frozen runtime/loading file changed: " + name)
    for item in manifest.get("trees", {}).values():
        if tree_identity(Path(item["path"])) != {k: item[k] for k in ("sha256", "entries")}:
            raise ValueError("Frozen dependency tree changed")


def validate_binding(binding, reservation):
    fixed = {"revision": REVISION, "foundation_commit": FOUNDATION, "game": "kingkong",
             "action_repeat": 4, "sticky_probability": 0, "startup_noop_frames": 0,
             "max_decisions": MAX_DECISIONS, "max_native_frames": MAX_FRAMES,
             "padding_action": 0, "case_safety_seconds": 120, "series_safety_seconds": 600,
             "policy_sha256": POLICY_SHA, "policy_process_sha256": PROCESS_SHA,
             "policy_worker_sha256": WORKER_SHA, "policy_python_sha256": PYTHON_SHA,
             "native_source_sha256": NATIVE_SHA}
    if binding.get("status") != "frozen" or binding.get("execution_authorized") is not True:
        raise ValueError("No frozen Root execution contract")
    for field, expected in fixed.items():
        actual = binding.get(field)
        if type(actual) is not type(expected) or actual != expected:
            raise ValueError("Fixed diagnostic contract mismatch: " + field)
    if not isinstance(binding.get("diagnostic_id"), str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,79}", binding["diagnostic_id"]):
        raise ValueError("Invalid diagnostic ID")
    if not isinstance(binding.get("source_commit"), str) or not re.fullmatch(r"[a-f0-9]{40}", binding["source_commit"]):
        raise ValueError("Exact source commit required")
    for name in ("runner_sha256", "contract_sha256", "capsule_manifest_sha256", "runtime_manifest_sha256",
                 "loading_manifest_sha256", "root_runtime_qualification_sha256", "reservation_sha256"):
        if not is_sha(binding.get(name)):
            raise ValueError("Actual SHA256 required: " + name)
    seeds = binding.get("seeds")
    if not isinstance(seeds, dict) or set(seeds) != {"R", "A", "B"} or any(type(s) is not int or not 0 <= s < 2**32 for s in seeds.values()) or len(set(seeds.values())) != 3:
        raise ValueError("Exactly three distinct uint32 exploration starts required")
    for key in ("diagnostic_id", "revision", "game", "source_commit", "seeds", "max_native_frames", "runner_sha256", "contract_sha256"):
        if reservation.get(key) != binding[key]:
            raise ValueError("Reservation mismatch: " + key)
    if reservation.get("state") != "reserved-unused" or not isinstance(reservation.get("reserved_at"), str) or not reservation["reserved_at"]:
        raise ValueError("Prior unused Root reservation required")
    guards = reservation.get("protected_reserved_unused_seeds", [])
    if not isinstance(guards, list) or any(type(s) is not int or not 0 <= s < 2**32 for s in guards) or len(set(guards + list(seeds.values()))) != len(guards) + 3:
        raise ValueError("Protected guards must remain distinct and unused")
    return [{"case_id": name, "seed_label": label, "seed": seeds[label], "mode": mode} for name, label, mode in PHASES]


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)
