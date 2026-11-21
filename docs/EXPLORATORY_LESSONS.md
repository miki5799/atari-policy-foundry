# Lessons from the exploratory runs

13 November 2026. A short summary of what earlier exploratory work taught us,
written when its source reports were removed from the current tree. All runs
behind it are exploratory: conditions, models, budgets and panels differed, and
most conditions had a single learning run. Nothing here is a controlled
comparison. The original reports remain unchanged at published main
[`32f24def`](https://github.com/miki5799/atari-policy-foundry/tree/32f24def43c638ed712a70247b07219a3529e55c):

- `research/synthesis/2026-09-12/BERICHT.md`: synthesis up to 12 September 2026
- `research/jaxatari/analyses/frostbite-seaquest-predecessors-20260914/BERICHT.md`: Frostbite and Seaquest v4.2 against earlier JAX runs
- `archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/REPORT.md`: NUDGE mechanics-first report, 7 September 2026

The sections on start variation, skill reuse, the journal pilot and simulator
fidelity summarise the October harness programme and its analyses, removed from
the tree on 17 November 2026; they remain in Git history before that date under
`research/jaxatari/analyses/` and `research/jaxatari/development/harness-20261014/`.

## Capability is better supported than reliability

Coding agents produced executable and sometimes strong policies. Examples are a
JAX Seaquest policy with a final mean of 152,897.5, a Pong policy that won all 20
final episodes, and two independent Ms. Pac-Man v4 discoveries with means of
6,565.5 and 6,062. Strong results did not reproduce reliably across contract
versions and setups: Seaquest v4.2 reached 24,886.5, Ms. Pac-Man v4.2 reached
1,850.5, and the three v5.x runs reached 1,394.9 to 1,744.5. Results also did
not improve monotonically across contract versions: Frostbite v4.2 (5,406.5)
beat every earlier JAX Frostbite run, while Seaquest v4.2 fell far below its
first JAX run.

Twenty final episodes measure one frozen policy. They are not twenty
discoveries. Confirmatory claims about a learning condition need several
independent learning runs; single runs remain useful for exploratory orientation
and spotting large effects, not for settling smaller differences. In early A3.2
replications the spread between learners was large in Donkey Kong (coefficient
of variation 54.9%) and smaller in King Kong (11.1%), on very few runs.
Deterministic games make some evaluation episodes redundant: non-sticky Kangaroo
was evaluated on a single start from 5 October.

## Development scores overstate final performance

The Ms. Pac-Man v3.0.1 policy selected on development starts scored 4,013.75
there and 2,468.5 in the final evaluation. In the NUDGE work, a Montezuma's
Revenge policy fell from a search IQM of 34,256 to a held-out IQM of 9,490: 27.7%
retention, with 10 of 20 held-out episodes censored by the guard. Different
panels and episode variance contribute, so neither gap alone proves
overfitting. Both show why the framework keeps one-use Validation panels, freezes
the policy before evaluation and evaluates on freshly reserved starts.

## Score and intended behaviour can diverge

A Kangaroo policy scored 30,600 by repeatedly punching monkeys without completing
screen 2. Return alone did not measure progress through the game. Behavioural
measures such as cleared mazes, rooms reached, rescues and avoidable collisions
belong next to the return.

## Representation is a plausible bottleneck

The strong Ms. Pac-Man v4 policies planned on a graph of walkable pellet positions.
The v5.x policies recomputed pixel routes from approximate wall rectangles, which
proved fragile: a free path is not yet a turn that executes at four frames per
action. Frostbite v4.2 predicted landing positions on moving floes. In the NUDGE
work, the largest gains followed discrete mechanics discoveries. Modelling the
Seaquest surfacing restock raised IQM from 64,958 to 104,416, and entering the
finished Frostbite igloo raised it from 240 to 2,989. This is an explanatory
hypothesis supported by code and learning notes, not a tested cause. The
successful Seaquest policies of October were stateful heuristic short-horizon
planners with diver interception and a persistent surfacing mode (analysis
`research/jaxatari/analyses/seaquest-sol-policies-20261001/`, removed on 17 November 2026
and still in Git history).

## More scaffold is not automatically more success

The strong v4 runs had mandatory model and frontier documents, but those documents
were not shown to cause the result. v5.2 removed them and stayed weak, so the
documentation load does not explain the weak runs either. Many conditions changed
between versions at once. The current framework makes such documents optional;
their effect is an open question. The A2 to A3.2 baselines also differed in
several fields at once, sticky actions among them (0.25 in A2, 0 afterwards), so
no single change explains their differences.

## Sticky actions did not explain the weak runs

Both fixed Ms. Pac-Man v4 policies were evaluated on the same 20 fresh starts with
and without sticky actions (0.25). Means were 5,389 against 4,901 and 5,560.5
against 5,523. The paired 95% bootstrap intervals both include zero. Strong play
without sticky actions is possible. Whether stickiness during learning helps
discovery remains open.

## Extra interaction alone did not explain the gaps

Cumulative continuations improved the final mean by 31.0% (v3.0.1 to v3.0.2) and
28.5% (v4.2 to its continuation), on different panels. The second v4 discovery
used 586,183 learning frames and stayed well ahead of the v4.2 line after
1,472,372 charged frames.

## Human-normalised scores need a narrow reading

Frostbite v4.2 reached 125.10% HNS and Seaquest v4.2 59.11% on the original Atari
reference scale. JAXAtari differs from ALE in dynamics, sensors and run
conditions. HNS therefore places a result on a familiar scale. It does not make
it a comparison under identical conditions.

## Start variation matters, and policies react to what they see

On Kangaroo, three fresh seeds produced identical public traces under a NOOP and
a fixed movement sequence (12 cases): a new seed label alone did not vary the
start there. In King Kong it did. A frozen replay of the actions one policy took
on its own start reproduced that start exactly (475), but scored 0 and 50 on two
other starts, where the policy itself scored 450 and 350. The policy used its
observations rather than a memorised action sequence, and a study's start
protocol has to produce real variation in each game.

## Reusing a learned skill gave mixed results

In one controlled comparison, a learner-written Seaquest return planner was
replaced by a simple bypass on two development starts. Original minus bypass was
−6,000 and +14,560 (mean +4,280). Two pairs establish no effect in either
direction.

## The first journal pilot was inconclusive

Six King Kong learners (100,000 frames each) were paired into journal and control
arms; one journal run failed before its final evaluation. Journal minus control
was +412.5 and −275 in the two complete pairs, so the pre-declared primary is
missing and no effect is established. Both arms wrote working notes; only the
journal arm kept memory files.

## The simulator is not the original game

JAXAtari matches ALE neither in dynamics nor in every reward rule. At the pinned
commit `c805a3d`, King Kong never adds the rescue timer bonus (initially 990), so
no King Kong score in this project includes it ([JAXtari #392](https://github.com/k4ntz/JAXtari/issues/392))
([reward alignment](../research/jaxatari/analyses/reward-alignment-20260928/)).
Montezuma's Revenge changed its collision maps when the sprite assets were
switched on 8 September
([fidelity audit](../research/jaxatari/analyses/ocatari-fidelity-20260926/)).
A Frostbite igloo-entry/bear-collision deadlock stopped an evaluation in October
and is tracked on GitHub.

## Infrastructure failures are results

The v4 supervisor rejected sensible stop requests because the exact JSON field
names were not published. Ms. Pac-Man v3.0.1 stopped at its history quota before
its game budget was used. Neither is a policy weakness or a completed attempt.
The framework now publishes its operation contract and accounts frames and
failures explicitly. The October harness programme set 27 objectives for the old
runtime; 23 closed as bounded technical results (most of them qualifications,
not experiments) and 4 stayed open, among them independent discovery
repetitions and the journal comparison. A hard kill and resume reproduced the
committed prefix of a Seaquest run exactly, the basis for checkpoint offers.
