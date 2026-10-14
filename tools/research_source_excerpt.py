#!/usr/bin/env python3
"""Bounded, traceable coordinator reading; never exported to learners.

Register a text snapshot obtained through the appropriate source connector, then
search/view it repeatedly without another fetch. Renew mutable snapshots with a
reason; --max-age-days makes stale evidence fail explicitly. Output truncation
never truncates the retained source and --offset permits further inspection.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_source(index, key, max_age):
    records = json.loads(index.read_text(encoding="utf-8"))
    record = records[key]
    path = (index.parent / record["snapshot"]).resolve()
    data = path.read_bytes()
    if digest(data) != record["sha256"]:
        raise ValueError("Snapshot changed; register the new version and reason")
    retrieved = dt.datetime.fromisoformat(record["retrieved_at"])
    age = (dt.datetime.now(dt.timezone.utc) - retrieved).total_seconds() / 86400
    if max_age is not None and age > max_age:
        raise ValueError(f"Source is {age:.2f} days old; verify freshness and renew with a reason")
    return record, data.decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    register = sub.add_parser("register")
    register.add_argument("key")
    register.add_argument("snapshot", type=Path)
    register.add_argument("--source", required=True)
    register.add_argument("--version", required=True)
    register.add_argument("--reason", required=True)
    register.add_argument("--immutable", action="store_true")
    for command in ("view", "search"):
        p = sub.add_parser(command)
        p.add_argument("key")
        p.add_argument("--max-age-days", type=float)
        p.add_argument("--max-chars", type=int, default=3000)
        p.add_argument("--offset", type=int, default=0)
        p.add_argument("--match", help="Literal substring, case insensitive")
        p.add_argument("--section", help="Exact ATX Markdown heading text; fenced code is ignored")
        p.add_argument("--context-lines", type=int, default=2)
        p.add_argument("--max-hits", type=int, default=5)
    args = parser.parse_args()
    index = args.index.resolve()
    if args.command == "register":
        snapshot = args.snapshot.resolve()
        if not snapshot.is_relative_to(index.parent):
            parser.error("Snapshot must be under the index directory")
        data = snapshot.read_bytes()
        data.decode("utf-8")
        records = json.loads(index.read_text()) if index.exists() else {}
        previous = records.get(args.key)
        if previous and previous["immutable"] and (
                previous["sha256"] != digest(data) or previous["source"] != args.source
                or previous["version"] != args.version or not args.immutable):
            parser.error("Immutable source identity changed; use a new version/key")
        record = dict(source=args.source, version=args.version, immutable=args.immutable,
                      snapshot=str(snapshot.relative_to(index.parent)), sha256=digest(data),
                      retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                      reason=args.reason)
        if previous:
            record["previous_checks"] = previous.get("previous_checks", []) + [
                {k: previous[k] for k in ("retrieved_at", "reason", "sha256", "version", "source", "snapshot")}]
        records[args.key] = record
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(dict(key=args.key, **record), ensure_ascii=False))
        return
    if min(args.max_chars, args.max_hits) < 1 or min(args.offset, args.context_lines) < 0:
        parser.error("Positive limits and nonnegative offsets/context are required")
    if args.max_age_days is not None and args.max_age_days < 0:
        parser.error("Age limit must be nonnegative")
    try:
        record, content = read_source(index, args.key, args.max_age_days)
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    lines = content.splitlines(keepends=True)
    numbered = list(enumerate(lines, start=1))
    if args.section:
        found = False
        selected = []
        fence = None
        for number, line in numbered:
            marker = re.match(r"^ {0,3}(`{3,}|~{3,})([^\n]*)", line)
            in_code = fence is not None
            if fence:
                if marker and marker[1][0] == fence[0] and len(marker[1]) >= fence[1] and not marker[2].strip():
                    fence = None
            elif marker and (marker[1][0] != "`" or "`" not in marker[2]):
                fence = (marker[1][0], len(marker[1]))
                in_code = True
            heading = None if in_code else re.match(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$", line)
            title = re.sub(r"[ \t]+#+[ \t]*$", "", heading[2]).strip() if heading else None
            if not found and heading and title == args.section:
                found = True
                depth = len(heading[1])
            elif found and heading and len(heading[1]) <= depth:
                break
            if found:
                selected.append((number, line))
        if not found:
            parser.error("Section not found; search headings or expand the view")
        numbered = selected
    hit_count = None
    if args.command == "search":
        if not args.match:
            parser.error("search requires --match")
        hits = [i for i, (_, line) in enumerate(numbered) if args.match.lower() in line.lower()]
        hit_count = len(hits)
        positions = set()
        for i in hits[:args.max_hits]:
            positions.update(range(max(0, i - args.context_lines), min(len(numbered), i + args.context_lines + 1)))
        numbered = [numbered[i] for i in sorted(positions)]
    elif args.match:
        parser.error("--match requires search")
    selected = "".join(f"{n}: {line}" for n, line in numbered)
    excerpt = selected[args.offset:args.offset + args.max_chars]
    print(json.dumps(dict(key=args.key, source=record["source"], version=record["version"],
                         sha256=record["sha256"], retrieved_at=record["retrieved_at"],
                         selected_chars=len(selected), returned_chars=len(excerpt),
                         offset=args.offset, truncated=args.offset + len(excerpt) < len(selected),
                         next_offset=args.offset + len(excerpt), total_hits=hit_count,
                         excerpt=excerpt), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
