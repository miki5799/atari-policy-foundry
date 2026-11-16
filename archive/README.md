# History & provenance

Dated records of the October 2026 publication and consolidation. They describe
what was prepared, exported and preserved on 8 to 13 October; they are not
maintained and do not describe the current repository.

## What was removed on 15 November

The `history/` and `history-local/` branches, the branches of the old
harness, King Kong and run-storage lines, and the old per-run branches were
deleted locally and on `github-review`. The repository keeps `main`,
short-lived `work/` branches for current tasks, two unmerged branches
(`eval/frozen-noop-20261020`, `publication/supervisor-review-20261008`) and the
tags. The manifests in this directory (`branches.json`, `history-20261012.json`,
`preservation-20261013.json`, `working-trees.json` and others) name refs that no
longer exist; their commit identifiers resolve only while a clone, or GitHub,
still holds the commits. Commits that were reachable only from deleted branches
may be removed by `git gc` and are not preserved elsewhere.

## What stays here

- [Manifests](branches.json) of the 8 to 13 October exports, with their original
  scope: branch tips, dirty-worktree snapshots, the hygiene scan and the
  publication event. They record what the export contained, not what is on any
  branch today.
- The [run-artifact collection](../results/runs/README.md).
- The JAXAtari fork-change archive, removed from the tree on 16 November 2026,
  is at [published main `8f1b19b3`](https://github.com/miki5799/atari-policy-foundry/tree/8f1b19b3d9c0ecf4c76575761fb6e660796b8b06/archive/source-workspaces/jaxatari-fidelity).
- Selected NUDGE material removed from the tree on 13 November 2026 is at
  [published main `32f24def`](https://github.com/miki5799/atari-policy-foundry/tree/32f24def43c638ed712a70247b07219a3529e55c/archive/nudge-foundry).
  NUDGE and symbolic-ce-repair remain independent repositories.

The central raw run store, retained archives, dependency environments, source
checkouts and the original Seaquest checkout are not part of the repository.
Compact result metadata records source hashes; operational paths and full
transcripts stay local. A later public release needs the licensing and material
review described in [NOTICE.md](../NOTICE.md).
