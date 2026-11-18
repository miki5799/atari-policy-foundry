# Frostbite / Ms. Pac-Man frozen-policy mod transfer

User-authorized on 27 October 2026. Six policies per game: the four
Free/Rollout × fixed0/broad8 study cells, strongest retained complete-panel
v4.1.2 reference and strongest retained complete-panel A3-family reference.
Exact run IDs and SHA256s are pinned in `evaluate.py` and the reservation.
The Frostbite broad8-Free original final remains incomplete; its separately
complete technical repeat is historical candidate-selection evidence only.

| Game | Conditions including new base control | Episodes |
|---|---|---:|
| Frostbite | base, left_igloo, early_bear | 360 |
| Ms. Pac-Man | base, set_maze_1, set_maze_2, set_maze_3, set_maze_4, random_ghost_navigation | 720 |

Each game has one jointly reserved panel of 20 fresh native seeds, intentionally
paired across its six frozen policies and all conditions. The two game panels
and two qualification seeds per game are disjoint. Every episode has an
800,000-native-frame / 200,000-decision cap, repeat4, sticky0, no startup NOOPs,
the historical `v4-split-first` native seed mapping and unchanged single-file
Seatbelt policy contract. Reset policy memory each episode. Zero learning frames
or model calls; one active native episode across the queue. Evaluation maximum
864M native frames; qualification maximum4,608 frames, accounted separately.
Seeds are native environment replications, not independent learner replications.

`left_igloo` is an explicit user-requested exception to the earlier direct
object-change criterion: it changes the real target and collision location, but
the unchanged sensor omits its coordinate. No extra target hint is added.
`early_bear` changes the observed hazard. `set_maze_1` is a repeated-first-stage
control, initially identical to base. The other maze mods force levels3/5/7,
changing maze, stage difficulty and fruit context together. Random ghost
navigation changes native stochastic trajectories; hidden ghost modes are not
new policy inputs. Native RNG is preserved; equal seeds across mods need not
produce identical random events. A 256-frame qualification prefix can miss
later stochastic or intervention differences and never establishes invariance.

This standalone diagnostic uses the adopted common runtime from main with a
local, allowlisted mod adapter. It starts no learner and changes no production
route. Common sensors, action maps, upstream source/assets, interpreter, package
versions and all frozen policy bytes are recorded before execution and verified
between tasks and at completion. Freeze is scoped, not a complete OS image.
The execution worktree must remain at its recorded source commit while active.

Failures are preserved without replacement or automatic retry. An incomplete
20-seed panel has no primary mean. Individual episode failures allow remaining
cells to continue; qualification, task infrastructure or identity failure stops
the queue. An8GiB disk floor stops unstarted work. Sampled full public inputs
(first256 decisions and every1000 thereafter), every action/reward/frame count
and every public-input SHA256 are compressed per episode. This is not a full
public-observation recording. Atomic progress and results distinguish natural
termination, horizon, execution failure and unstarted reservations.

Run with the shared installation Python, outside the terminal's outer sandbox
so the unchanged Seatbelt sandbox can initialize:

```sh
python evaluate.py reserve
python evaluate.py supervise
```

Reservation is exclusive and execution is one-shot. These commands cannot
resume or retry an existing attempt. Live authoritative evidence belongs to
`.runs/_diagnostics/frostbite-mspacman-mod-transfer-20261027-01/` in the shared
installation. Main's consumed-panel ledger and PROJECT_STATE carry the routing
pointer; portable reservation/launch records belong beside this README.

Execution source is commit `1f11535702674d066e8e78b932d3f20206afef4c` on local branch
`work/frostbite-mspacman-mod-transfer-20261027`, in the retained evaluation
worktree. The executable is retained on that branch; this main directory is the
coordination/evidence export. See [reservation](RESERVATION.json).

Both game qualifications passed (4,608 native frames total); see
[launch and qualification evidence](LAUNCH.json). The local queue was stopped on
28 October 2026 with 42 of 54 policy × condition groups complete, six groups
missing a primary mean due to `Policy response timeout`, and Ms. Pac-Man
`random_ghost_navigation` stopped after 30 of 120 episodes; see the
[result note](RESULT.md) and the
[17 November remote completion follow-up](../mod-transfer-remote-20261117/README.md).
