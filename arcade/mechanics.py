"""Lint MECHANICS.md, the world model the agent accumulates as it works.

Not a completeness check. A rule is written when a counterexample forces it, so
a young file is short by design and `assumed` entries are a working queue. What
the linter insists on is that each rule says *how it is known* and *where it
holds*, because the expensive failure is a rule true in general and quietly
false in one mode.

Fields: `rule`, `evidence` and `confidence` are required; `id`, `scope`,
`exceptions`, `anomaly`, `status` (active | superseded | retracted),
`superseded-by` and `source` are optional.

Evidence: `probe` (a clone experiment) | `trace` (read from frames) |
`statistical` | `manual` (stated in the game text, unverified) | `ram`
(privileged -- fine for validating an instrument, but a rule known only this way
may describe state the policy cannot see) | `assumed` (owed a probe).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

EVIDENCE = {"probe", "trace", "statistical", "manual", "ram", "assumed"}
CONFIDENCE = {"high", "medium", "low"}
STATUS = {"active", "superseded", "retracted"}
UNSETTLED_EVIDENCE = {"assumed", "manual"}
RULE = re.compile(r"^\s*-\s+\*\*rule\*\*:\s*(.+)$")
FIELD = re.compile(
    r"^\s+-\s+(id|evidence|confidence|scope|exceptions|anomaly|status|"
    r"superseded-by|source):\s*(.+)$"
)


def parse(path: Path) -> list[dict[str, str]]:
    rules: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for number, line in enumerate(path.read_text().splitlines(), 1):
        match = RULE.match(line)
        if match:
            current = {"rule": match.group(1).strip(), "line": str(number)}
            rules.append(current)
            continue
        field = FIELD.match(line)
        if field and current is not None:
            current[field.group(1)] = field.group(2).strip()
    return rules


def lint(path: Path) -> tuple[list[str], list[str], dict[str, int]]:
    rules = parse(path)
    problems: list[str] = []
    queue: list[str] = []
    known_ids = {r["id"] for r in rules if "id" in r}
    counts = {
        "rules": len(rules), "unsettled": 0, "low": 0,
        "anomalies": 0, "ram_only": 0, "superseded": 0, "scoped": 0,
    }
    for rule in rules:
        where = f"line {rule['line']}"
        headline = rule["rule"][:64]
        for field in ("evidence", "confidence"):
            if field not in rule:
                problems.append(f"{where}: missing `{field}`: {headline}")
        evidence = rule.get("evidence", "").lower()
        if evidence and evidence not in EVIDENCE:
            problems.append(f"{where}: evidence {evidence!r} not in {sorted(EVIDENCE)}")
        confidence = rule.get("confidence", "").lower()
        if confidence and confidence not in CONFIDENCE:
            problems.append(f"{where}: confidence {confidence!r} not in {sorted(CONFIDENCE)}")
        status = rule.get("status", "active").lower()
        if status not in STATUS:
            problems.append(f"{where}: status {status!r} not in {sorted(STATUS)}")
        if status != "active" and "superseded-by" not in rule:
            problems.append(f"{where}: status {status} needs `superseded-by`: {headline}")
        if status != "active":
            counts["superseded"] += 1
            continue
        for reference in re.split(r"[,\s]+", rule.get("exceptions", "").strip()):
            if reference and reference not in known_ids:
                problems.append(f"{where}: exceptions names unknown id {reference!r}")
        if "scope" in rule:
            counts["scoped"] += 1
        if evidence in UNSETTLED_EVIDENCE:
            counts["unsettled"] += 1
            queue.append(f"{where}: [{evidence}] {headline}")
        if confidence == "low":
            counts["low"] += 1
            queue.append(f"{where}: [low confidence] {headline}")
        if "anomaly" in rule:
            counts["anomalies"] += 1
            queue.append(f"{where}: [anomaly] {rule['anomaly'][:64]}")
        if evidence == "ram":
            counts["ram_only"] += 1
            queue.append(
                f"{where}: [ram-only] {headline} -- needs a public-observation "
                "counterpart before a policy may rely on it"
            )
    return problems, queue, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("MECHANICS.md"))
    parser.add_argument(
        "--strict", action="store_true",
        help="fail on unsettled or anomalous rules; for a final report, not "
             "for working -- an unsettled rule mid-loop is normal",
    )
    args = parser.parse_args()
    problems, queue, counts = lint(args.path)
    print(
        f"{args.path}: {counts['rules']} rules "
        f"({counts['scoped']} scoped, {counts['superseded']} superseded)"
    )
    if queue:
        print("\nopen questions -- this is the queue, not a list of errors:")
        for item in queue:
            print(f"  {item}")
        print(
            "  (an unsettled or anomalous rule is where the next counterexample "
            "usually lives; settle one when it blocks progress, not before)"
        )
    if problems:
        print("\nformat problems:")
        for item in problems:
            print(f"  {item}")
    if problems or (args.strict and queue):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
