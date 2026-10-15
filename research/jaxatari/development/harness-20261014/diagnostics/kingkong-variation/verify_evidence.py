"""Verify only retained synthetic evidence bytes; no runtime imports or effects."""
import hashlib
import json
from pathlib import Path

base = Path(__file__).resolve().parent / "evidence"
manifest = json.loads((base / "manifest.json").read_bytes())
count = 0
for relative, item in manifest["files"].items():
    path = base / relative
    data = path.read_bytes()
    assert len(data) == item["bytes"], relative
    assert hashlib.sha256(data).hexdigest() == item["sha256"], relative
    attempt, rest = relative.split("/", 1)
    if rest != "QUALIFICATION.json":
        qualification = json.loads((base / attempt / "QUALIFICATION.json").read_bytes())
        assert qualification["files_sha256"][rest] == item["sha256"], relative
    count += 1
final = json.loads((base / "attempt03/QUALIFICATION.json").read_bytes())
assert final["source_commit"] == manifest["qualification_source_commit"]
assert final["status"] == "passed"
assert final["actual_native_game_frames"] == final["actual_native_resets"] == 0
assert final["model_requests"] == final["provider_requests"] == final["reservations_created"] == 0
assert final["auth_imported"] is False
print(json.dumps({"verified_files": count, "source_commit": final["source_commit"],
                  "actual_native_game_frames": 0, "actual_native_resets": 0}))
