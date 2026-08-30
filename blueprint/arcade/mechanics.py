"""Lint MECHANICS.md, the world model the agent is required to produce.

Every rule must carry an evidence tag and a confidence.  The point is not
bureaucracy: in the reference run the load-bearing constants of the final
policy included a collision box measured on a single seed and an inclusive-AABB
rule inferred from a handful of frames.  Neither was marked as such, so neither
got revisited.  Tagging makes the shaky foundations visible.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

EVIDENCE = {"probe", "trace", "statistical", "manual", "assumed"}
CONFIDENCE = {"high", "medium", "low"}
RULE = re.compile(r"^\s*-\s+\*\*rule\*\*:\s*(.+)$")
FIELD = re.compile(r"^\s+-\s+(evidence|confidence|source):\s*(.+)$")


def lint(path: Path) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    counts = {"rules": 0, "assumed": 0, "low": 0}
    current: dict[str, str] | None = None
    line_number = 0
    start = 0

    def close() -> None:
        nonlocal current
        if current is None:
            return
        counts["rules"] += 1
        for field in ("evidence", "confidence"):
            if field not in current:
                problems.append(f"line {start}: rule missing `{field}`: {current['rule'][:60]}")
        evidence = current.get("evidence")
        if evidence and evidence not in EVIDENCE:
            problems.append(f"line {start}: evidence {evidence!r} not in {sorted(EVIDENCE)}")
        confidence = current.get("confidence")
        if confidence and confidence not in CONFIDENCE:
            problems.append(f"line {start}: confidence {confidence!r} not in {sorted(CONFIDENCE)}")
        if evidence == "assumed":
            counts["assumed"] += 1
        if confidence == "low":
            counts["low"] += 1
        current = None

    for line_number, line in enumerate(path.read_text().splitlines(), 1):
        match = RULE.match(line)
        if match:
            close()
            current = {"rule": match.group(1)}
            start = line_number
            continue
        field = FIELD.match(line)
        if field and current is not None:
            current[field.group(1)] = field.group(2).strip().lower()
    close()
    if counts["rules"] == 0:
        problems.append("no rules found; MECHANICS.md is the first deliverable")
    return problems, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("MECHANICS.md"))
    parser.add_argument("--strict", action="store_true",
                        help="also fail when any rule is still `assumed`")
    args = parser.parse_args()
    problems, counts = lint(args.path)
    print(
        f"{args.path}: {counts['rules']} rules, "
        f"{counts['assumed']} assumed, {counts['low']} low-confidence"
    )
    if counts["assumed"] or counts["low"]:
        print("  unverified rules are where the next counterexample usually lives")
    if problems:
        print("\n".join(f"  {p}" for p in problems))
    if problems or (args.strict and counts["assumed"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
