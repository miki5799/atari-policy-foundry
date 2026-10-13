#!/usr/bin/env python3
"""Check or atomically publish all local branches and tags to the private Foundry."""
import argparse
import json
import subprocess
from pathlib import Path

REPOSITORY = "miki5799/atari-policy-foundry"


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def local_refs(root):
    output = command("git", "-C", str(root), "for-each-ref",
                     "--format=%(refname) %(objectname)", "refs/heads", "refs/tags")
    return dict(line.split(" ", 1) for line in output.splitlines())


def remote_refs(root, remote):
    output = command("git", "-C", str(root), "ls-remote", "--refs", remote)
    return {ref: oid for oid, ref in (line.split("\t", 1) for line in output.splitlines())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remote", required=True)
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    root = Path(command("git", "rev-parse", "--show-toplevel"))
    urls = command("git", "-C", str(root), "remote", "get-url", "--push", "--all", args.remote).splitlines()
    if len(urls) != 1:
        raise SystemExit("Use a remote with exactly one explicit push destination.")
    url = urls[0]
    if url.rstrip("/").removesuffix(".git") not in {
        "https://github.com/" + REPOSITORY, "git@github.com:" + REPOSITORY
    }:
        raise SystemExit("Remote must target the private Atari Policy Foundry repository.")
    repo = json.loads(command("gh", "api", "--hostname", "github.com", "repos/" + REPOSITORY))
    if repo.get("private") is not True:
        raise SystemExit("Refusing to publish to a repository whose private visibility is unconfirmed.")
    expected = local_refs(root)
    advertised = remote_refs(root, url)
    changed = [ref for ref, oid in expected.items() if advertised.get(ref) != oid]
    for ref in changed:
        previous = advertised.get(ref)
        if previous is None:
            continue
        if ref.startswith(("refs/tags/", "refs/heads/history/", "refs/heads/history-local/")):
            raise SystemExit("Refusing to move a retained snapshot/tag: " + ref)
        ancestry = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor",
                                   previous, expected[ref]], capture_output=True)
        if ancestry.returncode != 0:
            raise SystemExit("Remote ref diverged or is unknown; fetch and review: " + ref)
    report = {"repository": REPOSITORY, "private": True,
              "local_heads": sum(ref.startswith("refs/heads/") for ref in expected),
              "local_tags": sum(ref.startswith("refs/tags/") for ref in expected),
              "refs_needing_update": len(changed), "push_requested": args.push}
    if args.push and changed:
        if local_refs(root) != expected:
            raise SystemExit("Local refs changed during preparation; rerun the check.")
        subprocess.run(["git", "-C", str(root), "push", "--atomic", url,
                        *(expected[ref] + ":" + ref for ref in changed)], check=True)
    if args.push:
        final = remote_refs(root, url)
        mismatches = [ref for ref, oid in expected.items() if final.get(ref) != oid]
        if mismatches:
            raise SystemExit("Remote object identity mismatch: " + ", ".join(mismatches))
        if local_refs(root) != expected:
            raise SystemExit("Published snapshot verified; local refs advanced meanwhile. Rerun to publish newer work.")
        report["all_local_ref_identities_verified"] = True
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
