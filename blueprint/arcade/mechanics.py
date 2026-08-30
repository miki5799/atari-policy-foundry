"""Lint MECHANICS.md, the world model the agent accumulates as it works.

This is not a completeness check.  A rule is written when a counterexample
forces it, so a young file is short by design and `assumed` entries are a
working queue rather than a debt.  What the linter does insist on is that each
rule says *how it is known* and *where it holds*, because the expensive failure
is a rule that is true in general and quietly false in one mode.

Fields
------
`rule` (required)     the claim, in one line
`evidence` (required) how it is known; see EVIDENCE
`confidence` (req.)   high | medium | low
`id`                  short dotted name so other rules can refer to it
`scope`               where it holds: categories, phases, levels
`exceptions`          rule ids that override it in some mode
`anomaly`             an observation that contradicts it and is unexplained
`status`              active (default) | superseded | retracted
`superseded-by`       required once status is not active
`source`              the probe, trace window, or measurement behind it

Evidence values
---------------
`probe`       a clone experiment
`trace`       read directly from complete frames
`statistical` bounded from many frames
`manual`      stated in the supplied game text, not yet verified
`ram`         established from privileged RAM. Legitimate for validating an
              instrument, but a rule known only this way may describe state the
              policy cannot observe, so it needs a public-observation
              counterpart before a controller may lean on it.
`assumed`     guessed; owed a probe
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
