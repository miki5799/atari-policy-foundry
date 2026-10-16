#!/usr/bin/env python3
"""Byte-only evidence check; no analyzer, project import, scan or gameplay."""
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def hashed(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024*1024):
            h.update(block)
    return h.hexdigest()


def main():
    manifest = json.loads((HERE/"manifest.json").read_bytes())
    for name, sha in manifest["files"].items():
        assert hashed(HERE/name) == sha, name
    raw = json.loads((HERE/"RAW_MANIFEST.json").read_bytes())
    for row in raw["records"]:
        path = HERE/row["file"]
        assert hashed(path) == row["sha256"]
        if row.get("compression"):
            h, count = hashlib.sha256(), 0
            with gzip.open(path, "rb") as stream:
                while block := stream.read(1024*1024):
                    h.update(block); count += len(block)
            assert h.hexdigest() == row["uncompressed_sha256"] and count == row["uncompressed_bytes"]
    assert raw["raw_inputs_unchanged_between_both_analysis_attempts"] is True
    before = json.loads((HERE/"evidence/analysis-01-analyzer-error.json").read_bytes())
    after = json.loads((HERE/"analysis.json").read_bytes())
    assert before["analysis"]["error"] == "KeyError: 'common_executed_actions'"
    assert before["inputs"] == after["inputs"]
    assert after["analysis"]["status"] == "six-phase-evidence-validated"
    cases = after["analysis"]["case_reports"]
    assert [c["bounded_return"] for c in cases] == [475,475,475,0,0,50]
    assert all(c["known_native_frames"] == 4096 and c["decisions"] == 1024 for c in cases)
    assert [c["first_relevant_bomb_difference_with_following_observation"] for c in after["analysis"]["comparisons"]] == [336,352]
    root = json.loads((HERE/"evidence/root-result.json").read_bytes())
    assert root["status"] == "completed" and root["closure_verified"] is True and root["post_identity_verified"] is True
    assert all(root["accounting"][key] == 24576 for key in
               ("charged_native_frames", "execution_observed_native_frames", "completed_native_frames"))
    assert root["accounting"]["uncertain_charged_native_frames"] == 0
    assert root["model_requests"] == 0 and root["authentication_imported"] is False
    source = json.loads((HERE/"SOURCE_COMPARISON.json").read_bytes())
    for name, commit in (("source-cef8000-metadata-qualification.json", source["initial_source"]),
                         ("source-95fd2d9-metadata-qualification.json", source["corrected_source"])):
        qualification = json.loads((HERE/"evidence"/name).read_bytes())
        assert qualification["source_commit"] == commit and qualification["status"] == "passed"
        assert qualification["analyzer_sha256"] == source["analyzer_sha256"][commit]
    assert after["analyzer_sha256"] == source["analyzer_sha256"][source["corrected_source"]]
    impact = json.loads((HERE/"PLAN_IMPACT.json").read_bytes())
    assert [i["id"] for i in impact["items"]] == [f"O{i:02}" for i in range(1,28)]
    print(json.dumps({"status":"passed","files":len(manifest["files"]),"compressed_originals":2,
                      "objective_assessments":27,"new_analysis_or_gameplay":False}))


if __name__ == "__main__":
    main()
