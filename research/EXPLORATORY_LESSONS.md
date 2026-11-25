# Lessons from the exploratory runs

13 November 2026 (consolidated 21 November 2026). A short summary of what
earlier exploratory work taught us, written when its source reports were removed
from the current tree. All runs behind it are exploratory: conditions, models,
budgets and panels differed, and most conditions had a single learning run.
Nothing here is a controlled comparison. The original reports remain in Git
history at published main
[`32f24def`](https://github.com/miki5799/atari-policy-foundry/tree/32f24def43c638ed712a70247b07219a3529e55c)
(`research/synthesis/2026-09-12/BERICHT.md`,
`research/jaxatari/analyses/frostbite-seaquest-predecessors-20260914/BERICHT.md`,
`archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/REPORT.md`)
and before 17 November 2026 (`research/jaxatari/analyses/` and
`research/jaxatari/development/harness-20261014/`).

## Evaluation, start variation, and replication

Coding agents produced executable and sometimes strong policies — e.g. a JAX
Seaquest policy with a final mean of 152,897.5, a Pong policy that won all 20
final episodes, and two independent Ms. Pac-Man v4 discoveries at 6,565.5 and
6,062. Strong results did not reproduce reliably across contract versions and
setups (Seaquest v4.2 reached 24,886.5, Ms. Pac-Man v4.2 reached 1,850.5, and
v5.x reached 1,394.9–1,744.5), nor improve monotonically (Frostbite v4.2 at
5,406.5 beat earlier JAX runs while Seaquest v4.2 dropped).

Twenty final episodes measure one frozen policy, not twenty discoveries.
Confirmatory claims about a learning condition need several independent learning
runs; single runs remain useful for exploratory orientation and spotting large
effects, not for settling smaller differences. In early A3.2 replications,
between-learner CV was 54.9% in Donkey Kong and 11.1% in King Kong on very few
runs.

Development scores overstate final performance: Ms. Pac-Man v3.0.1 scored
4,013.75 on development starts and 2,468.5 in final evaluation; in NUDGE, a
Montezuma's Revenge policy fell from a search IQM of 34,256 to a held-out IQM of
9,490 (27.7% retention, 10 of 20 episodes guard-censored). Different panels and
episode variance contribute, so neither gap alone proves overfitting, but both
motivate one-use Validation panels, freezing before evaluation, and freshly
reserved evaluation starts.

Start variation must be verified per game. On non-sticky Kangaroo, three fresh
seeds gave identical traces under NOOP and a fixed movement sequence (12 cases),
so a new seed label alone did not vary the start (non-sticky Kangaroo was
evaluated on one start from 5 October). In King Kong it did: replaying one
policy's recorded actions reproduced its own start (475) but scored 0 and 50 on
two other starts where the policy itself scored 450 and 350, confirming
closed-loop use of observations.

## Representation and behaviour

Representation is a plausible bottleneck (an explanatory hypothesis supported by
code and notes, not a tested cause). The strong Ms. Pac-Man v4 policies planned
on a graph of walkable pellet positions, whereas v5.x recomputed pixel routes
from approximate wall rectangles that broke at four frames per action. Frostbite
v4.2 predicted moving-floe landings; October's strong Seaquest policies were
stateful short-horizon planners with diver interception and persistent
surfacing. In NUDGE, the largest jumps followed discrete mechanics discoveries
(Seaquest surfacing restock: IQM 64,958 → 104,416; entering the finished
Frostbite igloo: 240 → 2,989).

Score and intended behaviour can also diverge: a Kangaroo policy reached 30,600
by repeatedly punching monkeys without clearing screen 2. Behavioural measures
(cleared mazes, rooms reached, rescues, avoidable collisions) belong alongside
return.

## What did not explain the gaps

- **Scaffold load:** Strong v4 runs had mandatory model and frontier documents,
  but v5.2 removed them and stayed weak; many conditions changed together across
  versions (and across A2 → A3.2 baselines, including sticky actions). The
  framework now makes such documents optional.
- **Sticky actions:** Evaluating both Ms. Pac-Man v4 policies on the same 20
  fresh starts with vs. without sticky actions (0.25) gave 5,389 vs. 4,901 and
  5,560.5 vs. 5,523 (paired 95% bootstrap intervals both include zero). Strong
  play without sticky actions is possible; whether stickiness during learning
  helps discovery remains open.
- **Extra interaction alone:** Cumulative continuations raised final mean by
  31.0% (v3.0.1 → v3.0.2) and 28.5% (v4.2 → continuation) on different panels,
  yet the second v4 discovery (586,183 frames) stayed well ahead of v4.2 after
  1,472,372 charged frames.

## Simulator fidelity and HNS

JAXAtari matches ALE neither in dynamics nor in every reward rule. At the pinned
commit `c805a3d`, King Kong never adds the rescue timer bonus (initially 990)
([JAXtari #392](https://github.com/k4ntz/JAXtari/issues/392),
[reward alignment](jaxatari/analyses/reward-alignment-20260928/)).
Montezuma's Revenge changed collision maps when sprite assets switched on 8
September ([fidelity audit](jaxatari/analyses/ocatari-fidelity-20260926/)).
A Frostbite igloo-entry/bear-collision deadlock stopped an October evaluation
and is tracked on GitHub.

Because JAXAtari differs from ALE in dynamics, sensors and run conditions,
human-normalised scores on the original Atari scale (e.g. Frostbite v4.2 at
125.10% HNS, Seaquest v4.2 at 59.11%) only place a result on a familiar scale —
they are not comparisons under identical conditions.

## Long runs on a small non-OpenAI model

A radix learner on TUDA GPT (glm-5.3-flash) looped on 149 identical answers and
ended on the transcript ceiling at about 486k tokens. Keeping reasoning across
turns looked like a possible cause but is unlikely: the same radix setup keeps
reasoning for gpt-6.1-sol over hundreds of turns without such loops, and this
run had no context bound at all, because the model is missing from the pinned
Codex catalog and so no compaction threshold applied. Unmanaged context growth
in a small model explains the loop better, so reasoning stays in the condition
as in Codex. This rests on one run, and whether compaction removes the loop has
not been tested.

## Infrastructure failures are distinct from policy weakness

The v4 supervisor rejected valid stop requests because exact JSON field names
were unpublished, and Ms. Pac-Man v3.0.1 hit its history quota before exhausting
its game budget. Neither is a policy weakness or a completed attempt. The
current framework publishes its operation contract and accounts frames and
failures explicitly; hard kill/resume also reproduced the committed prefix of a
Seaquest run exactly, establishing the basis for checkpoint offers.
