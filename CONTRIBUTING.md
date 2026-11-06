# Working together

**The private repository is the shared research record. `main` coordinates the
same work locally and on GitHub. Experiments currently run on one local machine.**

## Choose the branch

1. Read [PROJECT_STATE.md](PROJECT_STATE.md) and [BRANCHES.md](BRANCHES.md).
2. Documentation, evidence indexing and coordination belong on `main`; they do
   not require a separate checkout.
3. For common-core changes, start from main. For historical
   runtime or policy changes, branch from the matching implementation tip,
   pin that commit and record the inherited contract. Use `work/<topic>`. Carry
   current onboarding into a branch whose base predates it.
4. Commit code and relevant artifacts. Merge tested common-core changes into
   local main; normal new starts automatically select that committed source.
   Publish only when explicitly requested. Historical runtime changes belong
   on their matching implementation branch.

Keep the two original foundries and historical source contracts separate. The
adopted current scaffolds share the core on main. `history/`
and `history-local/` preserve exact old states; create new branches from them.

## Local execution

The designated research machine owns installed runtimes, Atari assets, capsules,
the authoritative run registry and raw evidence. Other environments can review,
edit code and prepare proposals; they do not allocate panels or launch runs.

The local coordinator reserves before execution, freezes code, sensor, data,
evaluator and runtime identities, and consults the current ledger plus newer
reservations. Preserve failures and interruptions. Independent learners receive
only their fresh capsule and budget, without this overview or retained findings.

## Publish completed work

- Keep code, prompts, schemas and configuration on their implementation branch.
  Capture external source changes with exact commits, patches and manifests.
- Retain run evidence in the shared `.runs/` store; verified closed histories
  may be archived on Hugging Face with local manifests. Export frozen policies, final episode outcomes,
  essential configuration, status, identities and checksums to
  [results/runs/](results/runs/README.md). Exports are dated snapshots;
  recorded `learning` status is not a live process claim.
- Record results and limitations on the appropriate branch. Update `main`'s
  PROJECT_STATE and consumed-panel ledger with pointers. Registry snapshots
  are read-only evidence and cannot replace the authoritative local registry.
- When explicitly publishing, push completed branches and tags. Use the [synchronization helper](tools/README.md)
  to check the full local branch set. It never force-pushes or deletes remote refs.

A fresh clone normally uses remote `origin`; the original research checkout uses
`github-review`. Publish a new working branch with `git push -u <remote> HEAD`
to establish its upstream. Fetch before choosing a base. Review divergent changes rather
than forcing a rejected non-fast-forward push.

[docs/STORAGE.md](docs/STORAGE.md) lists shared artifacts and development-specific
paths. Essential outputs need a deliberate destination outside `.local/`.
