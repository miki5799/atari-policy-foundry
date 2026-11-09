"""Public client for the structured research journal; transport only."""
import argparse
import json
from pathlib import Path
from lab import exchange, local_path


def request(method, **fields):
    response = exchange(dict(op="research", method=method, **fields))
    if not response.get("ok"):
        raise RuntimeError(response.get("error", "research request failed"))
    return response["result"]


def context(id=None):
    return request("context", **({"id": id} if id else {}))


def declare(hypothesis, prediction, test):
    return request("declare", hypothesis=hypothesis, prediction=prediction, test=test)


def result(id, observed, revision, evidence_refs):
    return request("result", id=id, observed=observed, revision=revision, evidence_refs=evidence_refs)


def submit(policy="policy.py", *, rationale, unresolved, next_experiments):
    return request("submit", source=local_path(policy).read_text(), rationale=rationale,
                   unresolved=unresolved, next_experiments=next_experiments)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("request", help="JSON object with method and fields; submit uses source text")
    args = p.parse_args()
    data = json.loads(args.request)
    print(json.dumps(request(**data), indent=2))
