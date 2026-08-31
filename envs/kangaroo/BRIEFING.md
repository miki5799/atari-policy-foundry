# Briefing: kangaroo

Written before the run by a meta-agent that has read the three completed runs
in this repo and their retrospectives. It carries **method and plumbing, not
strategy**: nothing here says how to play Kangaroo, and the inferences you can
draw from the manual are left for you to draw.

Note in your journal that you had this briefing, so the result can be read
against it.

## Already established — don't spend time re-measuring

- The environment loads; clone/restore is continuation-exact under sticky.
- The intro ignores input for 35 decisions (`Probe.wait_for_control`).
- Death lag is 16 decisions under random play, against a slack of 96 in
  `game.json`. Random play is only a lower bound — re-measure with
  `newenv --check --policy` once you have an artifact.
- Categories: Bell, Child, FallingCoconut, Fruit, Ladder, Lives, Monkey,
  Platform, Player, Score, ThrownCoconut, Time.

## Vocabulary

The manual and the object stream disagree, and the mapping is yours to trust or
check: the manual's *apples* are `FallingCoconut` and `ThrownCoconut`, its
*baby* is `Child`, its *bonus timer* is `Time`. Terrain is reported here —
`Platform` and `Ladder` are real objects — which is not true of every game in
this repo, so a map is one thing you probably do not have to build.

## Two things measured against the example policy

**Death attribution will tell you nothing at first.** 18 of 18 deaths come back
unattributed, nearest hostile a median of 225px away. That is the instrument
being honest: at that range whatever kills you is not in the object stream, and
widening `contact_radius` is not the answer. Establish the cause from
`arcade.timeline` and `frames.window` rather than assuming it.

**It spends 49% of its episode stuck** — long spans with almost no movement.
`python -m arcade.timeline --game kangaroo --policy <p> --stuck-only` lists
them. Every livelock in the previous two runs was invisible in aggregates and
obvious there.

## The mistake all three previous runs made

They optimised what they were already looking at instead of what pays. Venture
read its manual's own scoring tip, wrote it into its notes, then spent hours on
navigation with the score pinned flat on every seed before trying it —
establishing it took fifteen minutes and more than tripled the score. Frostbite
and Bank Heist each lost a sweep to the same reflex.

Your manual has a scoring table. Probe every line of it — what does this pay,
and under what precondition — before you write a controller. It is the single
highest-value half hour available to you, and it is the one thing this briefing
would most like you to actually do.
