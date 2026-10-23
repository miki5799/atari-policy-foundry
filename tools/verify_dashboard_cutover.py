#!/usr/bin/env python3
"""Read-only acceptance of an already running dashboard after run-store cutover.

No server is started and no run, preference, media, catalog or PID file is
written. The report goes to stdout. Artifact checks compare logical original
bytes, including gzip JSON, rather than a newly serialized interpretation.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from jaxatari_harness import storage as run_storage

MAX_ARTIFACT = 2 * 1024 * 1024
MAX_API = 32 * 1024 * 1024
ACTIVE = {"learning", "evaluating", "preflight", "starting_learner", "running"}


class AcceptanceError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise AcceptanceError(message)


def digest(content):
    return hashlib.sha256(content).hexdigest()


class Client:
    def __init__(self, url, timeout=20):
        parsed = urlsplit(url)
        require(parsed.scheme in {"http", "https"} and parsed.netloc and not parsed.username
                and not parsed.password and not parsed.query and not parsed.fragment,
                "--url must be a dashboard HTTP(S) base URL without credentials, query or fragment")
        self.url = url.rstrip("/") + "/"
        self.timeout = timeout
        self.requests = 0

    def get(self, endpoint, limit=MAX_API):
        parsed = urlsplit(endpoint)
        require(not parsed.netloc and not parsed.scheme, "The API returned an external artifact URL")
        request = Request(urljoin(self.url, endpoint), headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"}, method="GET")
        with urlopen(request, timeout=self.timeout) as response:
            require(response.status == 200, f"Unexpected HTTP status for {endpoint}: {response.status}")
            content = response.read(limit + 1)
            require(len(content) <= limit, f"Response exceeds the read bound: {endpoint}")
        self.requests += 1
        return content

    def json(self, endpoint):
        result = json.loads(self.get(endpoint))
        require(isinstance(result, dict), f"Expected a JSON object from {endpoint}")
        return result


def record_id(row):
    return row.get("record_id") or row.get("catalog_id") or row.get("run_id")


def status_value(row):
    value = row.get("status", {})
    return str(value.get("value", "") if isinstance(value, dict) else value)


def original_path(row):
    return row.get("path") or row.get("original_path")


def reference_entries(row):
    return [entry for field in ("selected_policy_references", "support_policy_references")
            for entry in row.get(field, []) if entry.get("exists") is not False and str(entry.get("path", "")).endswith(".py")]


def representative_groups(records, api_rows):
    candidates = list(records)
    groups = {
        "standard": lambda r: r.get("kind") == "research_run" and "/.local/jaxatari/runs/" in str(original_path(r))
                              and "/worktrees/" not in str(original_path(r)),
        "controlled": lambda r: r.get("kind") == "controlled_search",
        "ocatari": lambda r: str(r.get("family", "")).lower().startswith("ocatari"),
        "retained_worktree": lambda r: "/worktrees/" in str(original_path(r)) and r.get("kind") == "research_run",
        "archived_run": lambda r: r.get("kind") == "archived_research_run",
    }
    result = []
    for name, matches in groups.items():
        rows = [r for r in candidates if matches(r)]
        require(rows, f"No catalog representative for {name}")
        # Prefer a bundle containing actual additional modules over a policy.py
        # source copy, then use stable catalog order. No score selection.
        rows.sort(key=lambda r: (not r.get("available"), not bool(reference_entries(r)), not bool(r.get("result_path")),
                                 -sum(Path(e["path"]).name != "policy.py" for e in r.get("support_policy_references", [])),
                                 -len(r.get("support_policy_references", [])), str(record_id(r))))
        result.append((name, rows[0]))
    return result


def verify_artifact(client, detail, row, path, repository, storage, expected_sha256=None):
    resolved = storage.resolve_path(path, repository=repository)
    current = Path(row["current_path"])
    logical = resolved.with_name(resolved.name.removesuffix(".gz"))
    require(logical.is_relative_to(current), f"Artifact leaves its catalog record: {record_id(row)}")
    name = logical.relative_to(current).as_posix()
    matches = [a for a in detail.get("artifacts", []) if a.get("name") == name]
    require(len(matches) == 1, f"Missing or ambiguous dashboard artifact {record_id(row)}: {name}")
    endpoint = matches[0].get("url", "")
    require(re.fullmatch(r"/api/runs/[0-9a-f]{16}/artifacts/\d{1,3}", endpoint), f"Unexpected artifact endpoint: {endpoint}")
    with storage.open_logical(path, mode="rb", repository=repository) as stream:
        original = stream.read(MAX_ARTIFACT + 1)
    require(len(original) <= MAX_ARTIFACT, f"Representative artifact exceeds the dashboard's documented read bound: {name}")
    sha = digest(original)
    require(expected_sha256 is None or sha == expected_sha256, f"Catalog hash differs from original bytes: {name}")
    served = client.get(endpoint, MAX_ARTIFACT)
    require(served == original, f"HTTP artifact differs from original logical bytes: {name}")
    if matches[0].get("kind") == "result":
        json.loads(served)
    return {"name": name, "kind": matches[0].get("kind"), "sha256": sha, "logical_bytes": len(served)}


def verify_oc02_support(client, records, api_rows, repository, storage):
    """Exercise the final-policy import that the original OC02 freeze binds."""
    rows = [r for r in records if r.get("catalog_id") == "ocatari-kingkong-v0-sol-xhigh-20260928-02"]
    if not rows:
        return []  # Small offline fixtures need not reproduce the real cohort.
    require(len(rows) == 1 and rows[0].get("available"), "The retained OC02 final-policy bundle is missing")
    row = rows[0]
    freeze = row.get("freeze_manifest", {})
    require(freeze.get("path") and freeze.get("sha256"), "OC02 lacks its original freeze identity")
    with storage.open_logical(freeze["path"], mode="rb", repository=repository) as stream:
        content = stream.read(MAX_ARTIFACT + 1)
    require(len(content) <= MAX_ARTIFACT and digest(content) == freeze["sha256"], "OC02 original freeze hash differs")
    frozen = json.loads(content)
    relative = "envs/kingkong/policies/jump_arc.py"
    expected = frozen.get("source_manifest", {}).get(relative)
    require(frozen.get("source_manifest_version") == 1 and expected == "d50324cae0eca1b0d3685789a1e2c75977476acbdd304c89705fa81bf7c7daf6",
            "OC02 final freeze no longer binds the retained jump_arc source")
    path = str(Path(original_path(row)) / "capsule" / relative)
    entries = [e for e in row.get("support_policy_references", []) if e.get("path") == path]
    require(len(entries) == 1 and entries[0].get("sha256") == expected,
            "OC02 normalized catalog support reference for jump_arc.py is missing or differs from its original freeze")
    selected = [e for e in row.get("selected_policy_references", []) if e.get("path") == frozen.get("policy")]
    require(len(selected) == 1 and selected[0].get("sha256") == frozen.get("sha256"), "OC02 selected policy differs from final freeze")
    with storage.open_logical(selected[0]["path"], mode="rb", repository=repository) as stream:
        policy = stream.read(MAX_ARTIFACT + 1)
    require(digest(policy) == selected[0]["sha256"] and b"from envs.kingkong.policies.jump_arc import Policy" in policy,
            "OC02 selected policy does not retain the hash-bound jump_arc import")
    key = api_rows[record_id(row)]["key"]
    detail = client.json("/api/runs?" + urlencode({"selected": key})).get("selected") or {}
    require(record_id(detail) == record_id(row), "OC02 support link resolves to another record")
    return [{"record_id": record_id(row), "catalog_id": row["catalog_id"], "key": key,
             "freeze_manifest": freeze, "source_manifest_relative_path": relative,
             "artifact": verify_artifact(client, detail, row, path, repository, storage, expected)}]


def verify(client, repository, expected_records=229, storage=run_storage):
    repository = storage.install_root(repository)
    index_path = repository / ".runs/index.json"
    index_bytes = index_path.read_bytes()
    index = json.loads(index_bytes)
    require(index.get("schema") == "foundry-run-index-v1", "The shared run catalog has an unsupported schema")
    records = index.get("records", [])
    require(isinstance(records, list) and records, "The shared run catalog has no records")
    require(not expected_records or len(records) == expected_records,
            f"Expected {expected_records} catalog records, found {len(records)}")
    catalog_ids = [record_id(r) for r in records]
    require(all(catalog_ids) and len(set(catalog_ids)) == len(catalog_ids), "Catalog record identities are missing or ambiguous")
    payload = client.json("/api/runs?view=games")
    require(payload.get("selected") is None, "Summary-only analysis request unexpectedly loaded a detail record")
    summaries = payload.get("analysis_runs", [])
    api_ids = [record_id(r) for r in summaries]
    require(len(api_ids) == len(catalog_ids) and len(set(api_ids)) == len(api_ids) and set(api_ids) == set(catalog_ids),
            f"Dashboard coverage differs from the catalog: missing={sorted(set(catalog_ids) - set(api_ids))}, extra={sorted(set(api_ids) - set(catalog_ids))}")
    api_rows = dict(zip(api_ids, summaries))
    keys = [r.get("key", "") for r in summaries]
    require(all(re.fullmatch(r"[0-9a-f]{16}", key) for key in keys) and len(set(keys)) == len(keys),
            "Dashboard keys are missing or ambiguous")
    require(payload.get("analysis_snapshot", {}).get("discovered_count") == len(records),
            "Dashboard discovery summary disagrees with its retained record list")
    reservations, tombstones, archived_incomplete, children = [], [], [], []
    for row in records:
        identity = record_id(row)
        summary = api_rows[identity]
        require(summary.get("kind") == row.get("kind"), f"Record kind changed in dashboard: {identity}")
        require(summary.get("available") == row.get("available"), f"Availability changed in dashboard: {identity}")
        require("episodes" not in summary.get("final", {}) and "development" not in summary,
                f"Summary request loaded an episode array or development history: {identity}")
        if not row.get("available"):
            require(not summary.get("successful") and summary.get("final", {}).get("count") == 0,
                    f"Unavailable record has an invented final result: {identity}")
        if row.get("kind") in {"deleted", "deleted_run"}:
            require(summary.get("state") == "deleted", f"Tombstone is not shown as deleted: {identity}")
            tombstones.append(identity)
        if any(token in status_value(row).lower() for token in ("reserved", "unstarted", "superseded")):
            require(summary.get("state") not in ACTIVE and not summary.get("successful"), f"Reservation appears executed: {identity}")
            reservations.append(identity)
        if row.get("kind") == "generation_attempt":
            require(not summary.get("successful") and summary.get("parent_id") == row.get("parent_id"),
                    f"Generation child appears as a scientific success or lost its parent: {identity}")
            children.append(identity)
        if row.get("storage_state") == "verified_archived":
            require(summary.get("state") not in ACTIVE and summary.get("process") != "alive",
                    f"Historical archive appears as a live learner: {identity}")
            if summary.get("recorded_state") in ACTIVE:
                require(summary.get("state") == "archived_incomplete", f"Historical active state was not marked incomplete: {identity}")
                archived_incomplete.append(identity)
    require(tombstones and reservations and children, "Acceptance cohort lacks tombstones, reservations or generation children")
    representatives = []
    support_count = 0
    for group, row in representative_groups(records, api_rows):
        identity = record_id(row)
        key = api_rows[identity]["key"]
        detail = client.json("/api/runs?" + urlencode({"selected": key})).get("selected") or {}
        require(record_id(detail) == identity, f"Stable dashboard link resolves to another record: {identity}")
        old_path = original_path(row)
        require(isinstance(old_path, str), f"No legacy absolute path retained for {identity}")
        old_key = hashlib.sha256(old_path.encode()).hexdigest()[:16]
        alias = client.json("/api/runs?" + urlencode({"selected": old_key})).get("selected") or {}
        require(record_id(alias) == identity and alias.get("key") == key, f"Legacy path-key link resolves incorrectly: {identity}")
        artifacts = []
        for entry in reference_entries(row) if row.get("available") else []:
            artifacts.append(verify_artifact(client, detail, row, entry["path"], repository, storage, entry.get("sha256")))
        support_count += len(row.get("support_policy_references", [])) if row.get("available") else 0
        if row.get("result_path") and row.get("available"):
            artifacts.append(verify_artifact(client, detail, row, row["result_path"], repository, storage))
        representatives.append({"group": group, "record_id": identity, "catalog_id": row.get("catalog_id"),
                                "key": key, "legacy_key": old_key, "overview_visible": api_rows[identity].get("overview_visible"),
                                "selected_policy_reference_count": len(reference_entries(row)),
                                "result_path_recorded": bool(row.get("result_path")), "available": row.get("available"),
                                "artifacts": artifacts})
    require(support_count > 0, "No original policy support source was exercised")
    required_support_checks = verify_oc02_support(client, records, api_rows, repository, storage)
    require(index_path.read_bytes() == index_bytes, "The catalog changed during acceptance; rerun against a stable cutover snapshot")
    return {"schema": "foundry-dashboard-cutover-acceptance-v1", "passed": True,
            "repository": str(repository), "url": client.url, "http_get_requests": client.requests,
            "catalog_sha256": digest(index_bytes),
            "record_count": len(records), "kind_counts": dict(Counter(r.get("kind") for r in records)),
            "family_counts": dict(Counter(r.get("family") for r in records)),
            "tombstones": tombstones, "reservations_and_superseded": reservations,
            "generation_children": len(children), "archived_incomplete": archived_incomplete,
            "representatives": representatives, "required_support_checks": required_support_checks,
            "scope": "Complete catalog/summary coverage and representative exact-byte HTTP policy/support/result/legacy-link checks; no gameplay, rerender, preference writes, server starts or media mutations."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Already running dashboard, e.g. http://127.0.0.1:8765")
    parser.add_argument("--repository", required=True, type=Path, help="Installation checkout or one of its Git worktrees")
    parser.add_argument("--expected-records", type=int, default=229, help="Expected catalog size; 0 uses the published catalog size")
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args()
    try:
        report = verify(Client(args.url, args.timeout), args.repository, args.expected_records)
    except Exception as error:
        print(json.dumps({"schema": "foundry-dashboard-cutover-acceptance-v1", "passed": False,
                          "error": f"{type(error).__name__}: {error}"}, indent=2))
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
