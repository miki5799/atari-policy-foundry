# Publication preview state

As of 12 October 2026, this branch is a private supervisor review surface for
Atari Policy Foundry. The selected run results retain their 8 October snapshot.

- [Results and their current scope](results/README.md)
- [Method and scientific work remaining](docs/METHOD.md)
- [Pinned implementation selections](implementations/README.md)
- [History, provenance and maintenance record](archive/README.md)
- [Selected historical Foundry documents and prototypes from NUDGE](archive/nudge-foundry/README.md)
- [Research lineage and project boundaries](docs/RESEARCH_LINEAGE.md)
- [Manuscript drafts and their scope](paper/README.md)

The original coordination state, consumed-panel ledger and all 99 original
branch tips are retained under `history/2026-10-08/…`. In particular:

```sh
git show history/2026-10-08/main:PROJECT_STATE.md
git show history/2026-10-08/main:consolidation/CONSUMED_PANELS.json
```

The [12 October manifest](archive/history-20261012.json) also preserves the
current 100 ordinary heads, eight original tags and selected dirty worktree
snapshots. Updated coordination is at `history/2026-10-12/main`. Read its
consumed-panel ledger and subsequent implementation reservations before any
continuation; the older ledger above is historical.

The private working-state snapshot `history/2026-10-12/worktree/main` also
preserves coordination edits and the diagnostic state present during preparation.
The latest completed publication entry and consumed-panel ledger are at
`history/2026-10-12/publication-coordination@c3aa67b`. They include the concurrently
completed skull diagnostic, retained at
`history/2026-10-12/montezuma-finalized-diagnostic@f142a9f`.
Consult these and newer retained-source records when checking panel freshness.

The private GitHub publication and its exact preserved refs were verified.
The [publication receipt](archive/publication-20261012.json) records the first
published commit, source boundaries and checks.

NUDGE and symbolic-ce-repair remain independent. Imported documents and
prototypes retain their original contracts and are not current run instructions.

The preview contains no new learner run or policy evaluation. It is not an
execution base. To continue research, select the original implementation branch
and read its run contract together with the current coordination ledger.
