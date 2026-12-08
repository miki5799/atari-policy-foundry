# Game challenges: what each game makes a learner discover (8 December 2026)

## Question

Atari research usually treats games as interchangeable benchmark tasks and averages
normalised scores across them. Our conditions differ in what a learner can do:
L0 writes a policy from prior knowledge alone, A and B learn from policy tests
and their trajectories, and C and D can also play the game interactively, with
checkpoints. So the questions here are which learning problem each game poses
under our sensors and starts, and in which games each capability should matter.
The aim is to read differences between games as information rather than noise, and
to choose the games for the GPT-6.1-sol comparisons by contrast, not by coverage.

## Method and scope

Each label comes from three sources: the game's manual (`GAME.md`), its observation schema
(`SCHEMA.md`) and its `game.json` (`native_variation`), plus two recorded measurements:
the [start-order analysis](../start-order-20261126/README.md) and the
[reward-alignment audit](../reward-alignment-20260928/README.md). No arm's score
was used to assign a label. The scores below were seen while this record was
prepared, so the labels are not blind; they are prospective only for runs that
start after this record. The labels are working hypotheses about the main
bottleneck, not measurements. Most games have several challenges. A label names
the one that should limit a learner first, given what it observes and how its
starts vary.

Pong is listed for completeness. It has no cell in the six-condition study.

## Axes

The axes are challenges, not genres. Two of them, what the observation omits and
how starts vary, are specific to our setup. They often decide more than the game's
mechanics do.

- **Reward density.** How often an imperfect policy earns reward. *Dense*: within
  seconds of ordinary play. *Staged*: small rewards along the way, with most of
  the return behind a completed sequence. *Sparse*: almost nothing until a
  sequence succeeds.
- **Coverage.** Whether a weak policy reaches the states that a better one needs.
  If it does, a learner can improve from test trajectories (A, B). If it does
  not, the evidence has to be produced deliberately, by playing or resuming from
  checkpoints (C, D).
- **Dynamics to identify.** Motion, timing or physics that the observation does
  not state and the learner has to infer: velocities, gravity, jump arcs, which
  ladders can be climbed.
- **Start variation.** `native_variation: false` means that starts differ only by
  the number of startup NOOPs. In such a game a fixed action sequence that works
  from one start may also work from the evaluation starts, so a memorised script
  can score like a closed-loop policy. A high score there shows that a route was
  found. It does not show that the policy reacts to what it observes.

## Classification

| Game | Main bottleneck | Also | Reward | Coverage by a weak policy | Dynamics to identify (from the schema) | Starts |
|---|---|---|---|---|---|---|
| Asterix | Reactive avoidance | collection | dense | yes | low; velocities omitted | native |
| Asteroids | Reactive control | dynamics (rotation, thrust, wrap-around) | dense | yes | medium; velocities omitted | native |
| Bank Heist | Adversarial navigation | fuel; leaving town to progress | dense | partly: exits and refuelling need deliberate routes | low | native, but fixed play did not diverge within 1,200 frames |
| Breakout | Physical system identification | precision | dense | yes | high; ball speed and direction omitted | NOOP only |
| Donkey Kong | Precise sequential execution | timing against barrels | staged (jumps and rivets; the bonus only at the top) | no: upper ramps and the rivet screen need a working route | high; no climbability bit for broken ladders, no jump arc | NOOP only (16 distinct starts with FIRE first) |
| Enduro | Reactive control | pacing under a daily quota | dense | yes | medium; weather and the road edge omitted | NOOP only |
| Frostbite | Resource management (temperature) | subgoal composition: 15 blocks, then entering the igloo | staged | partly: entering the igloo must be discovered | medium; floe landings, no collision oracle | native, but only 3 distinct NOOP starts |
| Gravitar | Physical system identification | hierarchy (map, planet, exit); fuel | staged | partly | high; gravity, velocities and the tractor beam omitted | native, but fixed play did not diverge within 1,200 frames |
| Kangaroo | Precise sequential execution | reactive (apples, monkeys) | staged; punching gives score without progress | partly: screen 2 needs Super Leaps | high; jump and leap arcs | NOOP only |
| King Kong | Precise sequential execution | reactive (bombs) | sparse: bomb jumps only, no rescue bonus in JAXtari | no | high; running jumps over holes | native (closed-loop use confirmed) |
| Montezuma's Revenge | Sparse-reward exploration | sequential execution; inventory | sparse; JAXtari's amounts differ from the manual | no | high; no room identifier, timing of lasers and floors | NOOP only |
| Ms. Pac-Man | Adversarial navigation | timing of energy pills | dense | yes | low; walls observed, ghost modes partly | native |
| Phoenix | Reactive control | wave structure; timing the boss hull | dense | yes, up to the boss | medium | NOOP only (native variation cosmetic) |
| Pong | Physical system identification | reactive | dense | yes | medium | NOOP only |
| Seaquest | Resource management (oxygen, six divers, surfacing) | reactive threats | dense | yes | low | native |
| Skiing | Route optimisation on a fixed course | ski-angle dynamics | dense, time penalty every frame | yes | medium | NOOP only; the course is fixed |
| Venture | Hierarchical composition (hall, then four room subtasks) | adversarial navigation | staged | partly: each room must be entered and solved | medium; the rows are replaced on entering a room | native |

The main bottlenecks group the games as follows:

- **Reactive control:** Asterix, Asteroids, Enduro, Phoenix.
- **Physical system identification:** Breakout, Gravitar, Pong.
- **Resource management:** Seaquest, Frostbite.
- **Precise sequential execution:** Donkey Kong, Kangaroo, King Kong.
- **Sparse-reward exploration:** Montezuma's Revenge.
- **Hierarchical composition:** Venture.
- **Adversarial navigation:** Ms. Pac-Man, Bank Heist.
- **Route optimisation:** Skiing.

## Deviations that change the challenge

- **Montezuma's Revenge:** the reward amounts for the sword, amulet and kills
  differ from the manual, and JAXtari has no extra life every 10,000 points. Which
  events pay therefore differs from what the learner reads.
- **King Kong:** JAXtari adds no rescue bonus. Bomb jumps are the only reward, so
  return need not reward climbing. Under JAXtari this makes the game a
  reactive-timing task with a misleading manual.
- **Kangaroo:** punching monkeys scores without clearing the screen. An earlier
  policy reached 30,600 that way ([lessons](../../../EXPLORATORY_LESSONS.md)). Return alone does not show
  progress here.
- **Frostbite:** a six-digit score rollover can produce a large negative reward.
- **Venture:** evaluations are held (`HELD_GAMES`). Slow planning policies survive
  in the hall until the episode timeout.
- **Ceiling and floor:** GPT-6.1-sol L0 reaches the 800,000-frame cap in Asterix.
  In Asteroids, triggering hyperspace (62 invulnerable frames in JAXtari) on
  imminent collision crosses the 5,000-point extra-life threshold and runs to the
  frame cap — a trivial survival hack rather than a learning signal, so we drop
  Asteroids. In Skiing every DeepSeek arm from L1 to D scores between about -3,500
  and -3,700. None of these games can tell the arms apart at these budgets.

## Hypotheses: when each capability should matter

These predictions are directional and follow from the axes above. They are not
measured effects.

| Main bottleneck | Learning from tests (A − L1) | Shell computation (B − A) | Interactive play and checkpoints (C − A, D − B) |
|---|---|---|---|
| Reactive control, resource management | large: the useful situations recur in every test | moderate: aggregates over many episodes | small: tests already cover the states |
| Physical system identification | moderate | large: fitting dynamics is computation over data | moderate: controlled probes |
| Sequential execution, sparse exploration | small: weak policies never reach the states | small | large: checkpoints make deep states reachable |
| Hierarchical composition | small | moderate | large: room subtasks can be developed one at a time from checkpoints |
| Adversarial navigation | moderate | large: maze graphs and opponent statistics | moderate |

A rule follows from the start axis: **in games whose starts vary only by NOOPs,
an interactive gain may be a route that was found and memorised, not a
closed-loop policy.** The Montezuma's Revenge D policy of 7 December starts with
a hard-coded action list (`KEY_PLAN`). It also checks rooms and the skull's
position, so it is not purely open-loop. Two checks can tell these cases apart
without new learner runs:

1. Evaluate the frozen policy with sticky actions (0.25), or on a JAXtari mod
   that changes the layout ([MODS.md](../../../../configs/games/MODS.md)).
2. Compare Donkey Kong (NOOP only) with King Kong (native variation, closed-loop
   use already confirmed). Both are about climbing, so a capability effect that
   appears in only one of them points to the starts, not to the challenge.

## Measures beyond return

These can be extracted afterwards from evaluation trajectories and policy code.
None of them becomes a learner objective.

| Game | Measures |
|---|---|
| Seaquest | surfacings with six divers, oxygen deaths, rescue cycles per life |
| Frostbite | igloos completed and entered, temperature deaths, level reached |
| Breakout, Pong | missed balls per episode, interception error |
| Gravitar | planets cleared, crashes into terrain or the sun, fuel per bunker |
| Donkey Kong, King Kong, Kangaroo | screens cleared, highest floor or ramp, deaths per screen |
| Montezuma's Revenge | distinct rooms, items collected, doors opened, levels completed |
| Venture | rooms completed, deaths in the hall and in rooms |
| Ms. Pac-Man, Bank Heist | mazes or towns cleared, deaths per maze, ghosts or cops destroyed |

Each measure needs its game's observation categories and a short extractor. None
is built.

## Proposed contrast set for GPT-6.1-sol

This is a research decision for the user. The proposal is one game per main
bottleneck, plus the pair that separates the challenge from the starts:

| Game | Why it is in the set |
|---|---|
| Seaquest | resource management with native starts; the reference game of all earlier work |
| Ms. Pac-Man | adversarial navigation with native starts |
| Gravitar or Breakout | physical system identification (Gravitar also has a hierarchy) |
| Montezuma's Revenge | sparse-reward exploration with NOOP-only starts |
| Donkey Kong and King Kong | sequential execution, with starts that vary only by NOOPs in one and natively in the other |
| Venture | hierarchical composition, once its evaluation timeout is decided |

Left out: Asterix and Asteroids (ceiling/hack), Skiing (floor and fixed course),
and Enduro and Phoenix (reactive control, already represented by Seaquest).

## Scores seen so far

These are exploratory, single runs that were not designed for this question.
GPT-6.1-sol mean return over 20 fresh starts:

| Game | L0 (5 Dec) | Other arms |
|---|---|---|
| Montezuma's Revenge | 0 | L1 2,500, C 9,100 (28 Nov); D 1,326,090 (7 Dec, every episode reached the frame cap) |
| Donkey Kong | 0 | B 83,800 (`apf6t-donkeykong-b-sol-ptc`); D 1,373,505 (7 Dec) |
| Frostbite | 7,721 | D 326,123 (7 Dec) |
| Ms. Pac-Man | 1,236 | D 18,327 (7 Dec) |
| Seaquest | 22,510 | — |
| Asterix | 4.87M (cap) | — |

In the three games where sol L0 scored 0 (Donkey Kong, King Kong, Montezuma's
Revenge), the gap between knowing the game and acting on it under our sensors is
largest. This fits the split between knowledge, grounding and discovery: a model
can know how Montezuma's Revenge is played and still be unable to write a working
controller without experiments. Two open checks come before reading the two D
scores above one million as discovery:

- Whether the returns come from a reward loop, for example repeated kills or
  pickups under JAXtari's amounts.
- Whether the policies are memorised routes (see the rule above).

In the DeepSeek cohort (`apf6t-*`, n = 1 to 4 per cell), the arms' ranges
overlap in most games. In Phoenix, B and D score highest, and in Montezuma's
Revenge every arm stays near the floor. Its runs
differ between arms in learning commits and transport (see the study record on
`work/review-consolidation-20261204`).

## Limitations

- The labels rest on manuals of the original cartridges. JAXtari's dynamics and
  rewards differ in places, and only the reward-alignment audit has checked them.
- Coverage is judged from game structure, not measured. A random-play or L0
  trajectory census per game (rooms, screens and items reached) would turn it into
  data. It needs a game run and so the user's mandate.
- One main bottleneck per game is a simplification. Read the "Also" column with it.
