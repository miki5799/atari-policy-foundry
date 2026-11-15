# Frostbite / Ms. Pac-Man mod transfer: result note

Dated 15 November 2026. Written from the retained run directory
`.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01/` (`results.json`,
`queue-status.json`, per-episode JSON, logs) without any new simulation. Contract:
[README](README.md), [reservation](RESERVATION.json), [launch snapshot](LAUNCH.json).
This note is a dated record; it is not updated when the run directory changes.

## What was run

Six frozen policies per game (four Free/Rollout × fixed0/broad8 study cells, a v4.1.2
reference and an A3-family reference) were evaluated on one paired 20-seed panel per
game: Frostbite in `base`, `left_igloo`, `early_bear` (360 episodes), Ms. Pac-Man in
`base`, `set_maze_1` to `set_maze_4`, `random_ghost_navigation` (720 episodes), 1,080
reserved episodes in nine game/condition cells. Both qualifications passed. The queue
ran from 27 October 2026 15:15 UTC and its last progress write is 28 October 2026
15:46:37 UTC. Episodes consumed 63,983,831 native frames of the 864M reserved maximum.
Zero learning frames and model calls.

## Which cells finished

| Cell | State |
|---|---|
| Frostbite `base`, `left_igloo`, `early_bear` | all 120 episodes each attempted |
| Ms. Pac-Man `base`, `set_maze_1` to `set_maze_4` | all 120 episodes each attempted |
| Ms. Pac-Man `random_ghost_navigation` | **not finished**: seeds 100002510 to 100002514 completed for all six policies (30 episodes); seed 100002515 `fixed0_free` was started (60,000 native frames at the last write) and never finished; the remaining 89 episodes were never started |

Eight of nine cells were attempted to the end, but not all of their episodes completed:
8 of 960 episodes ended in `execution_failure`, every one with `PolicyError: Policy
response timeout` raised from the policy process (the record does not establish why the
policy did not answer in time):

| Cell | Policy | Failed episodes (seeds) |
|---|---|---|
| Frostbite `base` | broad8 Free | 1 (100002504) |
| Frostbite `base` | broad8 Rollout | 2 (100002500, 100002504) |
| Frostbite `early_bear` | broad8 Rollout | 2 (100002490, 100002502) |
| Frostbite `early_bear` | v4.1.2 | 1 (100002504) |
| Ms. Pac-Man `base` | fixed0 Rollout | 1 (100002513) |
| Ms. Pac-Man `base` | A3-family | 1 (100002516) |

Failures are preserved and were not replaced or retried (contract). A policy/condition
group with a failed episode has no primary mean. Six of the 48 groups in the finished
cells therefore have no mean, including both Frostbite `base` broad8 policies.

## Why the run stopped

The reserved panels (44 seeds including qualification, up to 864M evaluation frames) were
judged to take days on the local machine, and the run was stopped by hand with the final
cell unfinished. It is not continued; the contract makes execution one-shot, and no
resume or retry is attempted. The stop itself is not recorded in the run directory: the
last status write simply ends mid-episode. The reason above comes from the project
coordination record, not from run data.

## Stale `queue-status.json`

`queue-status.json` still reads `state: running` (pid 68248, `random_ghost_navigation`
task `running`, `updated_at` 2026-10-28T15:46:37Z). No supervisor or evaluation process
exists. Read it as the last snapshot before the stop, not as live state. `results.json`
(same timestamp) is the authority for episode counts; its `started_episodes` is 991 =
982 completed + 8 failed + the 1 unfinished episode.

## What the finished cells show

Descriptive means of raw returns over the 20 paired native seeds; seeds are native
environment replications of one frozen policy each, not independent learner replications.
Means exist only for groups with 20 completed episodes. `(n cap)` is the number of those
20 episodes that ended at the 800,000-frame horizon instead of natural game over; such
means are horizon-bounded.

**Frostbite**

| Condition | fixed0 Free | fixed0 Rollout | broad8 Free | broad8 Rollout | v4.1.2 | A3-family |
|---|---:|---:|---:|---:|---:|---:|
| base | 147,585.5 (2 cap) | 66,278 (2 cap) | no mean (1 failed) | no mean (2 failed) | 116,071.5 (16 cap) | 170,236 |
| left_igloo | 462 | 131 | 160 | 160 | 160 | 169.5 |
| early_bear | 77,673.5 (1 cap) | 132,033 (3 cap) | 333,969 (6 cap) | no mean (2 failed) | no mean (1 failed) | 167,756 |

**Ms. Pac-Man** (all episodes ended naturally)

| Condition | fixed0 Free | fixed0 Rollout | broad8 Free | broad8 Rollout | v4.1.2 | A3-family |
|---|---:|---:|---:|---:|---:|---:|
| base | 13,515.5 | no mean (1 failed) | 9,378 | 24,162.5 | 13,456.5 | no mean (1 failed) |
| set_maze_1 | 17,159 | 15,240.5 | 10,205.5 | 47,001.5 | 14,610 | 8,662.5 |
| set_maze_2 | 8,555 | 10,905.5 | 7,996.5 | 14,100.5 | 9,373 | 6,694 |
| set_maze_3 | 7,533.5 | 9,196 | 5,144 | 9,729 | 8,085.5 | 6,825.5 |
| set_maze_4 | 26,437 | 18,748 | 15,252.5 | 25,922 | 11,206 | 26,865 |

What the records support, and no more:

- Frostbite `left_igloo`: every policy's mean is between 131 and 462, all 120 episodes
  ending naturally, against means of 66,278 to 170,236 in the groups that have a `base`
  mean. Five of the six policies sit at 131 to 169.5 (three at exactly 160).
- Frostbite `early_bear`: the four groups with a mean range from 77,673.5 to 333,969.
  Without base means for broad8 and incomplete groups, no uniform direction relative to
  `base` is established; the only groups with both means (fixed0 Free, fixed0 Rollout,
  A3-family) go from 147,585.5 to 77,673.5, 66,278 to 132,033 and 170,236 to 167,756.
- Ms. Pac-Man: `set_maze_1`, a repeated-first-stage control initially identical to base,
  differs from `base` in every group that has both means (for example broad8 Rollout
  24,162.5 versus 47,001.5), so differences of this size arise without a maze change.
  Because seeds are not matched across mods, no `set_maze_2` to `set_maze_4` difference
  is interpreted against `base` here.
- `random_ghost_navigation` has no mean and no claim.

## Limits

- One panel of 20 native seeds per game, one frozen policy per cell, deterministic
  per-seed replications only; no learner replication, no confidence statement, no
  method-superiority claim.
- Failures cluster in long episodes (Frostbite) and are not diagnosed; they remove six
  group means and make the broad8 base comparison unavailable. Whether the timeout is a
  property of the policies, the sandbox or the machine is not established.
- `left_igloo` changes the target and collision location while the unchanged sensor omits
  its coordinate; the large drop may reflect that missing information rather than policy
  brittleness in general. Hazard, maze and difficulty mods were not isolated from one
  another (contract).
- Horizon-bounded Frostbite means (v4.1.2 `base`: 16 of 20 at the cap) understate the
  uncapped return and are not comparable to natural-termination means.
- Nothing here establishes invariance of any mod relative to `base`, and Ms. Pac-Man
  `set_maze_*` mods change maze, stage difficulty and fruit context together.
- The run directory is evidence; this note is not authority for it. A completed
  transfer finding is not claimed.
