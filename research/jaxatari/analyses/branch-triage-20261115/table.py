#!/usr/bin/env python3
"""Render the per-branch appendix of the branch triage record from rows.json."""
import json, sys

rows = json.load(open(sys.argv[1]))
HOME = "/Users/mikaelhailu/"

GROUPS = [
    ("G1", "Legacy run and scaffold branches (aliases of history refs)"),
    ("G2", "Seaquest 100M trio (history tip plus one export-removal commit)"),
    ("G3", "Harness development program, 14 to 16 October"),
    ("G4", "Paper study, run storage and core consolidation, 16 to 20 October"),
    ("G5", "Evaluation and diagnostic runners, 20 to 27 October"),
    ("G6", "Patch-equivalent to main"),
    ("G7", "Publication design exploration"),
    ("G8", "Dispatched today (15 November), in flight"),
]


def group(x):
    n = x["name"]
    if n.endswith("20261115"):
        return "G8"
    if x["hist_same"]:
        return "G1"
    if n.startswith("seaquest-v4.1.4-"):
        return "G2"
    if n.startswith(("work/harness-", "work/kingkong-", "work/seaquest-")):
        return "G3"
    if n.startswith(("work/paper-", "work/run-storage-", "work/run-automatic-", "work/jaxatari-core-")):
        return "G4"
    if n in ("eval/frozen-noop-20261020", "work/kangaroo-mod-transfer-20261027", "work/frostbite-mspacman-mod-transfer-20261027"):
        return "G5"
    if n in ("work/runtime-packaging-20261023", "work/sqlite-archive-20261022"):
        return "G6"
    if n == "publication/supervisor-review-20261008":
        return "G7"
    raise SystemExit("unassigned " + n)


def klass(x, g):
    n = x["name"]
    if g == "G8":
        if n == "work/residue-cleanup-20261115":
            return "REVIEWED, ready to merge"
        return "OPEN for review"
    if g == "G6":
        return "SUPERSEDED (patch-equivalent)"
    if g == "G7":
        return "UNFINISHED (abandoned exploration)"
    if n == "work/run-automatic-finish-foundation-20261019":
        return "HISTORICAL (unintegrated prototype)"
    if n == "work/jaxatari-core-consolidation-20261019":
        return "HISTORICAL (content on main by copy)"
    if n == "work/kingkong-freshness-audit-20261015":
        return "HISTORICAL (68/70 files on main)"
    if g == "G1":
        return "HISTORICAL (alias)"
    return "HISTORICAL"


WORK = {
    "work/harness-pi-adapter-20261014": "done; Pi backend not on main (out of scope)",
    "work/harness-pi-events-20261015": "done; Pi backend not on main (out of scope)",
    "work/harness-foundation-pi-20261016": "done; Pi backend not on main (out of scope)",
    "work/harness-foundation-pi-conformance-20261016": "done; Pi backend not on main (out of scope)",
    "work/harness-workspace-seal-20261016": "done; no module of that name on main",
    "work/harness-production-resume-20261015": "done; no module of that name on main",
    "work/harness-research-20261014": "done; journal pilot closed, O02 left unmet",
    "work/kingkong-freshness-audit-20261015": "done; 68/70 files on main",
    "work/paper-feedback-core-20261016": "done (study stopped); search arm B not on main",
    "work/paper-sbr-reservation-20261017": "done (study stopped); search arm B not on main",
    "work/paper-regime-bridge-20261017": "done (study stopped); C4 bridge not on main",
    "work/paper-info-ablation-20261018": "done (study stopped); info arms on main, C4 base not",
    "work/paper-blind-scalar-20261018": "done (study stopped); info arms on main, C4 base not",
    "work/run-storage-information-20261019": "done; info arms on main, C4 base not",
    "work/paper-independent-revision-20261018": "done (study stopped); S/R-K4 on main",
    "work/paper-search-storage-20261019": "done (study stopped); S/R-K4 on main",
    "work/paper-scaffold-consolidation-20261019": "done; S/R-K4 profiles on main",
    "work/run-storage-foundation-20261019": "done; storage successor (matrix: implemented)",
    "work/run-storage-standard-20261019": "done; storage successor (matrix: implemented)",
    "work/run-automatic-finish-foundation-20261019": "UNFINISHED: fork guard not integrated, not on main",
    "work/jaxatari-core-consolidation-20261019": "done; src/ on main by copy (at 33b228a7)",
    "work/kangaroo-mod-transfer-20261027": "done; intervention adapter not on main",
    "work/frostbite-mspacman-mod-transfer-20261027": "stopped (8 of 9 cells); adapter not on main",
    "eval/frozen-noop-20261020": "done; results on main, runner not on main",
    "work/residue-cleanup-20261115": "reviewed: merge",
}


def work_state(x, g):
    if x["name"] in WORK:
        return WORK[x["name"]]
    return {
        "G1": "closed; content held by history ref",
        "G2": "closed; adds export removal only",
        "G3": "done; program closed 16 Oct; code on main not established",
        "G6": "done; patches on main",
        "G7": "UNFINISHED exploration",
        "G8": "open",
    }[g]


def wt(x):
    if not x["worktree"]:
        return "none"
    p = x["worktree"].replace(HOME, "~/")
    p = p.replace("~/dev/atari_policy_foundry_mirror/", "")
    state = "dirty " + str(x["dirty"]) if x["dirty"] else ("clean" if x["dirty"] == 0 else "missing")
    return f"`{p}` ({state})"


for x in rows:
    x["group"] = group(x)
    x["class"] = klass(x, x["group"])

if len(sys.argv) > 2 and sys.argv[2] == "summary":
    import collections
    c = collections.Counter((x["group"], x["class"]) for x in rows)
    for k, v in sorted(c.items()):
        print(k, v)
    raise SystemExit

out = []
for gid, title in GROUPS:
    rs = sorted((x for x in rows if x["group"] == gid), key=lambda x: x["name"])
    out.append(f"### {gid}. {title} ({len(rs)})\n")
    out.append("| Branch | Tip | Tip date | Ahead / behind main | `git cherry` + / − | Squash probe | Contained in other heads/tags | Recorded commits (via / only via) | Worktree | Class | Work state |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for x in rs:
        out.append(
            f"| `{x['name']}` | `{x['sha'][:8]}` | {x['date']} | {x['ahead']} / {x['behind']} | "
            f"{x['cherry_plus']} / {x['cherry_minus']} | {'on main' if x['squash'] == 'on-main' else 'not on main'} | "
            f"{x['n_other_cont']} | {x['recorded_reach']} / {x['recorded_unique']} | {wt(x)} | {x['class']} | "
            f"{work_state(x, x['group'])} |"
        )
    out.append("")
print("\n".join(out))
