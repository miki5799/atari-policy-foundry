"""Pure mapping of common async Broker snapshots to private search panels."""

from .search_rules import SchemaError, candidate_sha as source_sha
from .search_contracts import limits_for
from ..evaluation_foundation import scored_panel


MAX_DECISIONS = 2500
NATIVE_FRAME_HORIZON = 10000
WORKERS = 1
PANEL_COUNTS = {"A": 2, "V": 3}
JOB_STATUSES = {"queued", "running", "completed", "failed", "cancelled"}


def _require(condition, message):
    if not condition:
        raise SchemaError(message)


def _seed(value):
    _require(type(value) is int and 0 <= value < 2**32,
             "panel seeds must be explicit uint32 integers, not bool")
    return value


def _plan(panel_starts, role):
    _require(type(role) is str and role in PANEL_COUNTS, "panel role must be A or V")
    _require(type(panel_starts) is dict and set(panel_starts) == set(PANEL_COUNTS),
             "declare both A2 and V3 start rosters")
    seeds, identifiers, normalized = set(), set(), {}
    for name, count in PANEL_COUNTS.items():
        starts = panel_starts[name]
        _require(type(starts) in (list, tuple) and len(starts) == count,
                 name + " requires exactly " + str(count) + " starts")
        normalized[name] = []
        for start in starts:
            _require(type(start) is dict and set(start) == {"episode_id", "seed"},
                     "each start needs an explicit episode_id and seed")
            identifier, seed = start["episode_id"], _seed(start["seed"])
            _require(type(identifier) is str and identifier and identifier not in identifiers,
                     "episode IDs must be nonempty and globally distinct")
            _require(seed not in seeds, "A/V starts must be globally disjoint")
            identifiers.add(identifier)
            seeds.add(seed)
            normalized[name].append({"episode_id": identifier, "seed": seed})
    return normalized[role]


def build_request(role, *, code, candidate_sha, panel_starts, profile=None):
    """Build only the fixed A2/V3 exploration job; never submit it."""
    starts = _plan(panel_starts, role)
    limits = limits_for(profile)
    digest = source_sha(code)
    _require(candidate_sha == digest, "candidate_sha must bind the frozen source")
    _require(code.strip() and len(code.encode("utf-8")) <= 200_000,
             "nonempty source of at most 200000 UTF-8 bytes required")
    return {"op": "evaluation", "method": "submit", "source": code,
            "fold": "exploration", "seeds": [start["seed"] for start in starts],
            "max_decisions": limits.panel_decisions, "workers": WORKERS}


def _seed_roster(value, expected, label):
    _require(type(value) is list, label + " must be an explicit list")
    for seed in value:
        _seed(seed)
    _require(value == expected, label + " differs from the ordered assigned starts")


def adapt_job_result(snapshot, *, role, code, candidate_sha, panel_starts, expected_job, profile=None):
    """Validate a native Evaluations.result snapshot and produce a private panel.

    The caller supplies the frozen source/hash, assigned A/V plan and job receipt.
    Identity/schema conflicts raise SchemaError. Observed execution/scoring or
    reporting failures become technical_error; their raw/prefix returns are
    never scores. Missing episodes remain absent, never synthesized as zeros.
    """
    limits = limits_for(profile)
    request = build_request(role, code=code, candidate_sha=candidate_sha,
                            panel_starts=panel_starts, profile=profile)
    starts = _plan(panel_starts, role)
    expected_seeds = request["seeds"]
    _require(type(expected_job) is str and bool(expected_job), "expected job receipt required")
    _require(type(snapshot) is dict, "native job snapshot must be an object")
    _require(snapshot.get("job") == expected_job, "job does not match the submission receipt")
    _require(snapshot.get("policy_sha256") == candidate_sha, "job policy_sha256 mismatch")
    _require(snapshot.get("fold") == "exploration", "only reusable exploration jobs are allowed")
    for name, expected in (("max_decisions", limits.panel_decisions), ("workers", WORKERS)):
        _require(type(snapshot.get(name)) is int and snapshot[name] == expected,
                 "job " + name + " violates the fixed panel contract")
    _seed_roster(snapshot.get("seeds"), expected_seeds, "job seeds")
    status = snapshot.get("status")
    _require(type(status) is str and status in JOB_STATUSES, "unknown native job status")
    episodes = snapshot.get("episodes")
    _require(type(episodes) is list, "native episodes must be a list")
    seen = set()
    for row in episodes:
        _require(type(row) is dict, "native episode must be an object")
        seed = _seed(row.get("seed"))
        _require(seed in expected_seeds and seed not in seen,
                 "unexpected or duplicate native episode seed")
        seen.add(seed)
    reporting_errors = [row["cleanup_error"] for row in episodes if row.get("cleanup_error")]
    try:
        # Do not trust primary/available-case means or a pre-labelled eligibility
        # bit. Reuse the actual runtime's pure accounting/end/scoring rules.
        checked = scored_panel(episodes, expected_seeds=expected_seeds,
                               native_frame_horizon=limits.panel_frames,
                               max_decisions=limits.panel_decisions)
    except (TypeError, ValueError, OverflowError) as error:
        raise SchemaError("malformed native scoring evidence") from error
    mapped = {row["seed"]: row for row in checked["episodes"]}
    results = []
    for start in starts:
        if start["seed"] not in mapped:
            continue
        row = mapped[start["seed"]]
        valid = row["scoring_eligible"] is True
        results.append({"episode_id": start["episode_id"],
                        "status": "valid" if valid else "technical_error",
                        "return": row["bounded_return"] if valid else None})
    technical = (status in {"failed", "cancelled"}
                 or snapshot.get("reporting_status") == "failed" or bool(reporting_errors)
                 or checked["reporting_status"] == "failed"
                 or any(row["status"] == "technical_error" for row in results))
    panel_status = ("technical_error" if technical else "complete"
                    if status == "completed" and checked["scoring"]["status"] == "complete"
                    else "incomplete")
    return {"candidate_sha": candidate_sha, "status": panel_status, "results": results,
            "panel_role": role, "job": expected_job, "expected_starts": starts,
            "max_decisions": limits.panel_decisions, "native_frame_horizon": limits.panel_frames,
            "workers": WORKERS}
