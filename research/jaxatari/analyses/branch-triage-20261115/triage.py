#!/usr/bin/env python3
"""Read-only branch triage table. Writes JSON to argv[2]. Repo path argv[1]."""
import json, subprocess, sys, os

REPO = sys.argv[1]
OUT = sys.argv[2]


def git(*a, check=True):
    r = subprocess.run(["git", "--no-optional-locks", "-C", REPO, *a], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r.stdout.strip(), r.returncode


main_tree = git("rev-parse", "main^{tree}")[0]
heads = git("for-each-ref", "refs/heads", "--format=%(refname:short)\t%(objectname)\t%(committerdate:short)\t%(worktreepath)\t%(subject)")[0].splitlines()
hist = {}
for line in git("for-each-ref", "refs/heads/history", "refs/heads/history-local", "--format=%(objectname) %(refname:short)")[0].splitlines():
    sha, ref = line.split(" ", 1)
    hist.setdefault(sha, []).append(ref)
remote = {}
for line in git("for-each-ref", "refs/remotes", "--format=%(objectname) %(refname:short)")[0].splitlines():
    sha, ref = line.split(" ", 1)
    remote.setdefault(sha, []).append(ref)
tags = {}
for line in git("for-each-ref", "refs/tags", "--format=%(objectname) %(*objectname) %(refname:short)")[0].splitlines():
    parts = line.split(" ")
    sha = parts[1] if len(parts) == 3 and parts[1] else parts[0]
    tags.setdefault(sha, []).append(parts[-1])

rows = []
for line in heads:
    name, sha, date, wt, subj = (line.split("\t") + [""] * 5)[:5]
    if name == "main" or name.startswith("history/") or name.startswith("history-local/"):
        continue
    merged = git("merge-base", "--is-ancestor", sha, "main", check=False)[1] == 0
    if merged:
        continue
    behind, ahead = git("rev-list", "--left-right", "--count", f"main...{sha}")[0].split()
    mb, rc = git("merge-base", "main", sha, check=False)
    cherry = git("cherry", "main", sha)[0].splitlines()
    plus = sum(1 for c in cherry if c.startswith("+"))
    minus = sum(1 for c in cherry if c.startswith("-"))
    squash = "n/a"
    if mb:
        synth = git("commit-tree", f"{sha}^{{tree}}", "-p", mb, "-m", "squash-probe")[0]
        sc = git("cherry", "main", synth)[0]
        squash = "on-main" if sc.startswith("-") else "not-on-main"
    mt, mrc = git("merge-tree", "--write-tree", "main", sha, check=False)
    first = mt.splitlines()[0] if mt else ""
    noop = (mrc == 0 and first == main_tree)
    conflict = mrc == 1
    reflog = git("reflog", "show", "--date=short", "--format=%gd|%gs", f"refs/heads/{name}", check=False)[0].splitlines()
    created = reflog[-1] if reflog else ""
    created_date = created.split("@{")[1].split("}")[0] if "@{" in created else ""
    created_how = created.split("|", 1)[1] if "|" in created else ""
    dirty = None
    wt_exists = None
    if wt:
        wt_exists = os.path.isdir(wt)
        if wt_exists:
            st = subprocess.run(["git", "--no-optional-locks", "-C", wt, "status", "--porcelain"], capture_output=True, text=True).stdout
            dirty = len(st.splitlines())
    # containment in other heads (non-history) and history
    cont = git("for-each-ref", "--contains", sha, "--format=%(refname:short)", "refs/heads", "refs/tags")[0].splitlines()
    cont = [c for c in cont if c != name]
    hist_cont = [c for c in cont if c.startswith("history")]
    other_cont = [c for c in cont if not c.startswith("history")]
    nfiles = git("diff", "--name-only", f"{mb}..{sha}")[0].splitlines() if mb else []
    rows.append(dict(name=name, sha=sha, date=date, subject=subj, worktree=wt, wt_exists=wt_exists, dirty=dirty,
                     ahead=int(ahead), behind=int(behind), merge_base=mb, cherry_plus=plus, cherry_minus=minus,
                     squash=squash, noop_merge=noop, merge_conflict=conflict, created=created_date, created_how=created_how,
                     hist_same=hist.get(sha, []), remote_same=remote.get(sha, []), tag_same=tags.get(sha, []),
                     contained_in_history=hist_cont[:5], n_hist_cont=len(hist_cont),
                     contained_in_other=other_cont[:8], n_other_cont=len(other_cont), files_changed=len(nfiles),
                     top_dirs=sorted({"/".join(f.split("/")[:3]) for f in nfiles})[:12]))
json.dump(rows, open(OUT, "w"), indent=1)
print(len(rows))
