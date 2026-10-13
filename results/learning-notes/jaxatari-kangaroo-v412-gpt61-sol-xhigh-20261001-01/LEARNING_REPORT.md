# Final policy and evidence

`policy.py` is the selected entry point, using public object observations and
instance memory: observed ladder/stair routes, landing checks, a short grounded
combat pause, and projectile responses. It needs no external modules or resources.
Its immutable evaluator hash is
`c3f7ac2c0a966aa6056bd1aa81a7189a2a628a6ba0916a8f702069f9a6407ac3`.

| Policy / experiment | Seeds | Decision guard | Observed return | Endpoint |
| --- | --- | ---: | ---: | --- |
| Initial ladder + fire baseline | 0, 1 | 5,000 | 400 each | Native game over |
| Hopping baseline | 0–3 | 5,000 | 600 each | Native game over |
| Grounded route, v6 | 0, 1 | 10,000 | 4,100 each | Native game over |
| Repeated room-1 delay, v11 | 0, 1 | 20,000 | 8,500 each | Native game over |
| Height-matched combat, v16 | 0, 1 | 20,000 | 12,400 each | Native game over |
| Combat pause 1 | 0 | 20,000 | 70,900 | Guard, game active |
| **Selected combat pause 2** | **0** | **20,000** | **72,200** | **Guard, game active** |
| Selected, broader check | 5, 11, 23 | 10,000 | 36,200 each | Guard, game active |
| Selected, long check | 17 | 50,000 | 178,400 | Guard, game active |

Candidate and retained v16 incumbent were compared on seed 0 with the same
20,000 guard. Broader matched checks on seeds 5 and 11 used a 10,000 guard:
v16 ended at 12,400 after 4,451 decisions; selected reached 36,200 and remained
active. Observed difference: +23,800 on each seed. These pairs are incomplete
because the candidate did not terminate. Pause 1 and 2 also remain incomplete;
their eventual complete-episode ordering has not been established. Selection
favors pause 2's higher observed return, survival, and subsequent broader checks.

The 50,000-decision trace was read completely: 99 room changes, zero public life
decrements, zero entries below the screen, reserve Lives=2 throughout. Its score
is 178,400. The selected policy never reached native game over in the available
long test, so a complete episode return is unknown. Earlier incumbents and failed
candidates were evaluated through native game over. All data are adaptive
development data; hidden final seeds were inaccessible.

## Repairs and rejected mechanisms

`cases.json` and `repair_tests.py` form nine versioned executable recipes.
`regression_policy.jsonl` and `natural_regression.jsonl` retain outcomes and
public history references. All setups reproduced; no unknown or mismatch was
treated as passing. Selected passes the room-2 entry, room-3 climb, and its own
natural room-2 monkey arrival. It regresses the old v9 monkey prefix versus v16
and retains several old ladder/projectile/farming failures. Counterexamples
remain available instead of being hidden by aggregate return.

Declared action rankings are retained in the physics, ladder, entry, facing,
low-shot, combat, and stair probe JSON files. Late ladder detours failed because
the player stayed locked on the ladder. Facing changes at the last instant did
not prevent the bell-shot death. Earlier high-shot ducking succeeded. The first
low-shot timing prediction was wrong; a later jump survived. Indiscriminate
flattening near monkeys, early waypoint promotion, and naive bell farming
regressed full episodes and did not replace their incumbents.

The selected combat pause changes later arrival phases. Its failure on an old
prefix and success on its own natural arrival limit the causal claim: the
improvement does not demonstrate a universally better attack response.

## Stop

995,982 of 1,000,000 native frames were charged. Only 4,018 remain. New bell
farming routes, transition timing, or projectile/landing memory changes could
still help, but they alter later arrivals and need matched long checks before
replacement. The remaining frame budget cannot support those checks. Selected
source is unchanged from its isolated evaluations.

Detailed records: `selection.json`, `validation_broad.json`,
`validation_incumbent_broad.json`, `validation_long.json`, and
`validation_long_summary.json`. Final-panel results belong to the supervisor.
