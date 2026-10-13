# Preliminary results

**Supervisor review snapshot · 8 October 2026.** These are exploratory results,
provided as placeholders for a later scientific evaluation protocol. They show
what the current policies did under their recorded contracts; they do not
establish a benchmark ranking or a causal advantage of one scaffold.

![Six-game final-return distributions](../assets/results/cohort.png)

The displayed cohort contains the latest completed **v4.1.2–20M / GPT-6.1-Sol /
xhigh** run for each of six games, selected by run date rather than score.
Each learner had a maximum of two hours and 20 million charged native learning
frames. Evaluation used CPU JAXAtari semantic observations, action repeat four,
zero sticky actions, no random startup NOOPs, and a 20-million-frame / two-hour
limit per episode. The caps are allowances, not actual compute spent.

| Game | Final mean | Final median | Natural / horizon | Learning frames used |
| --- | ---: | ---: | ---: | ---: |
| [Frostbite](frostbite/README.md) | 52,123 | 47,370 | 20 / 0 | 3,691,043 |
| [Seaquest](seaquest/README.md) | 52,028 | 54,525 | 20 / 0 | 6,037,801 |
| [Ms. Pac-Man](mspacman/README.md) | 5,759.5 | 5,080 | 20 / 0 | 1,260,637 |
| [Donkey Kong](donkeykong/README.md) | 56,900 | 56,900 | 20 / 0 | 2,263,634 |
| [King Kong](kingkong/README.md) | 1,332.5 | 1,375 | 20 / 0 | 3,916,220 |
| [Kangaroo](kangaroo/README.md) | 24,846,100 | 24,846,100 | 0 / 1 | 4,004,531 |

**Two qualifications belong next to the numbers.** Frostbite uses an unchanged
frozen policy evaluated after a simulator repair; its already consumed original
20-seed panel was deliberately replayed. Kangaroo reports a single deterministic
20-million-frame horizon return after a retrospective panel reduction. It is not
a natural complete-game score; original timeouts and cancellations remain in the
retained evidence. These two revisions are explicit in the per-game records.

Each game has one learner run in this cohort. Twenty evaluation seeds do not
mean twenty independent learner replications, and deterministic games can repeat
the same trajectory. Game score scales differ. Original Atari / ALE parity has
not been established, so no human normalization or external leaderboard is used.
Concurrent CPU load and different simulator revisions also limit comparisons.

## Context and evidence

- [Essential artifacts for all 76 recorded runs](runs/README.md) provide 65
  frozen policy sets, complete available final outcomes and original-record
  checksums. The export also retains failed attempts and the original Kangaroo
  panel separately. Eleven runs have no recorded frozen policy.
- [Frozen learner notes](learning-notes/README.md) preserve small model, memory,
  frontier and learning reports. They are original agent-authored artifacts,
  including possible templates and unvalidated claims, not new scientific findings.
- [Latest A3.2 context](context/README.md) keeps every matching completed Sol61
  replication, including all three Donkey Kong and King Kong runs. Different
  budgets and contracts make this descriptive context only.
- [Selected cohort JSON](selected-cohort.json) contains complete final score arrays,
  episode outcomes, frozen source identities and metadata checksums.
- [Complete central-run catalog](catalog.json) retains all recorded statuses,
  including failed and cancelled attempts. It covers the central run store,
  not every historical branch, archive or retained source repository.
- Per-game folders contain small, byte-verified frozen policy copies. They are
  readable research artifacts; the raw runtime installations are not bundled.
- [Montezuma transfer diagnosis](montezumarevenge/README.md) is a separate
  environment-fidelity investigation, outside the six-game learner cohort.

Catalog scope: **76 recorded runs** — 63 completed, 6 failed, 4 cancelled, and 3 recorded as active/unknown. Status labels are retained metadata, not proof that a process is currently running. Missing fields remain null. Historical score summaries may include horizon-limited episodes; their outcome counts remain explicit.
