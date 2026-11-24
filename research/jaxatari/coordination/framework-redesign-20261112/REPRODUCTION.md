# Replaying historical evaluations under the current runtime

16 November 2026. `tools/migrate_runs.py reproduce` replayed recorded final
evaluation episodes of historical frozen policies with the current runtime
(JAXAtari `c805a3db`, the commit every kept historical run used, and the current
observation projection and game bindings). It compares the return and the number
of decisions with the recorded episode. An exact match on both shows that the
policy saw the same observations, took the same actions and the game evolved the
same way; any difference in observation code, action mapping, start protocol or
sticky actions makes episodes diverge within a few hundred decisions.

Interpreter: `.local/jaxatari/venv`, an editable install of
`.local/jaxatari/upstream` whose `jaxatari` sources are byte-identical to the
`c805a3db` package that `jaxatari-setup` locks. Four replays (Frostbite, Seaquest
v4.1.4, King Kong A3, Seaquest A2 at 0.25) were repeated in the locked
environment with the same exact matches. After `pygame` 2.6.1 was added to the
lock (17 November), two Donkey Kong replays (A2 at 0.25 and v4.1.2-20M) matched
exactly in the locked environment too.

## Migration closed

The migration gave 127 historical runs the current format; 61 carry an
`ATTENTION.md` with differences, and the replaced originals are in `legacy/`.
The six zero-score King Kong information-arm runs are kept, because their zero
score is a result of the condition. Three King Kong search runs
(`paper-regime-bridge-v1-controlled-20261018`,
`paper-search-baseline-v1-{s,r}-20261018`) stay unmigrated, and all runs the
triage would have dropped are kept as they are. The migration tool (including its
`undo`), the triage and the crosswalk were removed on 24 November 2026; Git has
them at `86b6dc97`.

## One run per game and observation-code version

The observation code is identified by the hash of `projection.py` and the game's
sensor in the run's source snapshot; "unknown source" means no snapshot exists.
The shortest recorded episode was replayed.

| Game | Code version | Run | Return | Decisions | Match |
|---|---|---|---|---|---|
| Donkey Kong | 7cf796a79f (current) | expdesign-donkeykong-free-20261020-01 | 64400 | 6834 | yes |
| Donkey Kong | 7cf796a79f (current) | expdesign-donkeykong-rollout-20261020-01 | 981900 | 110567 | yes |
| Donkey Kong | 67f403e103 | jaxatari-donkeykong-v412-gpt61-sol-xhigh-20261001-01 | 66200 | 6857 | yes |
| Donkey Kong | c60d2097a2 | jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01 | 56900 | 5158 | yes |
| Frostbite | 7cf796a79f (current) | seedaccess-frostbite-broad8-free-20261021-01 | 140 | 746 | yes |
| Frostbite | 4f3c4361ba | jaxatari-frostbite-v412-gpt61-sol-xhigh-20261001-01 | 3190 | 729 | yes |
| Frostbite | 69213f61af | jaxatari-frostbite-a32-sol56-high-20261005-01 | 3640 | 1026 | yes |
| Frostbite | unknown source | jaxatari-frostbite-v412-sol-xhigh-20260915-01 | 3610 | 822 | yes |
| Kangaroo | 7cf796a79f (current) | expdesign-kangaroo-free-20261020-01 | 1023100 | 200000 | yes |
| Kangaroo | 4f3c4361ba | jaxatari-kangaroo-v412-gpt6-luna-max-20260930-01 | 4100 | 1096 | yes |
| Kangaroo | 69213f61af | jaxatari-kangaroo-a31-sol61-xhigh-20261004-01 | 739300 | 160541 | yes |
| King Kong | 7cf796a79f (current) | core-qual-autonomous-20261020-01 | 0 | 25 | yes |
| King Kong | 69213f61af | jaxatari-kingkong-a3-sol61-xhigh-20261004-01 | 275 | 1464 | yes |
| King Kong | c5fec5195c | jaxatari-kingkong-v412-gpt61-sol-xhigh-20261002-01 | 1325 | 3212 | yes |
| King Kong | c60d2097a2 | jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01 | 1600 | 4082 | yes |
| King Kong | cfa0ced8be | jaxatari-kingkong-v4-sol-xhigh-20260924-01 | 525 | 1882 | yes |
| King Kong | unknown source | paper-blind-scalar-v1-5dd78080d0da-20261018 | 25 | 1200 | yes |
| Ms. Pac-Man | 7cf796a79f (current) | seedaccess-mspacman-fixed0-free-20261021-01 | 7790 | 1129 | yes |
| Ms. Pac-Man | 4f3c4361ba | jaxatari-mspacman-v412-gpt6-luna-max-20260930-02 | 430 | 299 | yes |
| Ms. Pac-Man | 69213f61af | jaxatari-mspacman-a3-sol61-xhigh-20261002-01 | 2570 | 1071 | yes |
| Ms. Pac-Man | c60d2097a2 | jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01 | 2560 | 485 | yes |
| Seaquest | 7cf796a79f (current) | seedaccess-seaquest-fixed0-free-20261021-01 | 74100 | 5354 | yes |
| Seaquest | 69213f61af | jaxatari-seaquest-a32-sol56-xhigh-20261005-01 | 3790 | 2276 | yes |
| Seaquest | unknown source | jaxatari-seaquest-v414-sol-xhigh-20260915-01 | 400 | 970 | yes |

Donkey Kong runs replay without the activation press that the current start
protocol adds; the runtime accepts that protocol for migrated runs.

## Runs without a recorded sticky probability

28 runs (A2, the v4 scaffolds and the OpenCode Ms. Pac-Man runs of September)
record no sticky probability in `config.json`; their learner capsules
(`TOOLS.md`) state 0.25. Replayed with 0.0, every A2 run diverged (for example
Seaquest A2: 440 recorded, 1490 replayed). Replayed with 0.25, all 27 runs with
recorded episodes match exactly in return and decisions, across all six games.
`jaxatari-seaquest-baseline-a2-sol-xhigh-20260923-01` has no recorded episodes
(its final evaluation crashed) and needs a new evaluation. The migration takes
0.25 for these runs from the triage.

## The real evaluation path

On migrated copies of five runs, one per historical config shape (schema 2 with
and without development starts, the core run metadata of October, Donkey Kong
and others), `assessments.reserve` and `execute` ran in a disposable
installation with the real runtime and policy sandbox on a 4,000-frame horizon:
a fresh held-out evaluation (two starts) and a development evaluation (one
start) completed for each and were registered. Runs that recorded no
development starts reject development evaluations. Frostbite ran in the locked
environment, Donkey Kong in the old one.

## Limits

One episode per run, the shortest recorded one; long episodes were covered by the
Kangaroo and Donkey Kong rows (up to 200,000 decisions). Runs with the
uniform 0–30 no-op start (the three Ms. Pac-Man 5.x runs of 8 September) learned under a
start protocol the current runtime does not reproduce exactly; they evaluate under
the current protocol. The JAXtari v0.2.0 migration (#15) changes Seaquest and
Ms. Pac-Man dynamics, so these equalities hold only on `c805a3db`.
