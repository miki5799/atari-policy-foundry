# What L0 policies contain: GPT-6.1-sol and DeepSeek (8 December 2026)

## Question

L0 is one reply with no tools, so its policy is the model's prior turned into code.
Three questions follow:

1. **Mechanisms.** Which computational mechanisms do the two models write before any
   interaction?
2. **Adaptation.** Do the policies adapt within an episode? If they do, is that memory,
   state estimation, system identification or online learning?
3. **Knowledge and grounding.** Where the policies fail, did the model lack knowledge
   of the game, or did it fail to ground that knowledge in our observations and
   actions?

This record also discusses the proposed contribution: an account of which forms of
intelligence appear when the model chooses them itself.

## Material and method

- **Policies.** All frozen L0 policies in the run store on 8 December:
  - 17 from GPT-6.1-sol xhigh (`apf6-*`), one per game except two for
    Montezuma's Revenge.
  - 47 from DeepSeek-v4.1-flash xhigh through TUDA GPT (`apf6t-*`), one to eight per
    game; the `rep*` replicates of 8 December are not yet evaluated.
  - One from GLM-5.3 (Seaquest).
- **Evaluation.** Each evaluated policy's own result: 20 fresh starts with an
  800,000-frame cap.
- **Same prompt.** The prompt is the same for both models. For Seaquest the system
  or developer message (506 characters), the task (6,210) and the closing request
  (320) are byte-identical; only the role name differs (`developer` or `system`).
- **Static scan, all 65 policies.** Category literals against `SCHEMA.md`, attributes
  that persist across steps, and online estimates of the form
  `x = a*x + b*observation`.
  *(Follow-up note: this pattern scan under-detects leading-dot decimals, local/dict
  EMAs, and sliding-window estimators, particularly in feedback-arm policies; see the
  sensitive source audit and within-run revision verification in
  [p0-mechanism-verification-20261208](../p0-mechanism-verification-20261208/README.md).)*
- **Reading by rubric, 24 policies.** Sonnet 5.5 subagents read the policies of eight
  games against [RUBRIC.md](RUBRIC.md):
  - Ms. Pac-Man, Bank Heist, Venture, Gravitar:
    [coded-search-games.json](coded-search-games.json).
  - Donkey Kong, Kangaroo, King Kong, Montezuma's Revenge:
    [coded-sequential-games.json](coded-sequential-games.json).

  I spot-checked their key claims against the code and the episode records. The
  readers of the other games and of the feedback arms were stopped before they
  finished, so those games rest on the scan and on my own reading of Seaquest and
  Frostbite.

Everything below is exploratory. Sol has one sample per game, and "likely failure"
statements are hypotheses read from code, not observed deaths.

## Results

### 1. Scores: sol's advantage depends on the game

| Game | sol L0 | DeepSeek L0 (evaluated samples) |
|---|---|---|
| Asterix | 4,869,595 (cap) | 608; 1,055 |
| Seaquest | 22,510 | 420; 1,857; 2,140 |
| Frostbite | 7,721 | 100; 160; 0 |
| Enduro | 663 | 6; 4 |
| Skiing | -4,405 | -7,789; -5,292 |
| Breakout | 180 | 64; 129 |
| Venture | 730 | 0 |
| Kangaroo | 1,725 | — |
| Gravitar | 175 | 0; 0; 580 |
| Asteroids | 2,413 | 1,466; 747,553; 3,024 |
| Ms. Pac-Man | 1,236 | 2,004 |
| Bank Heist | 52 (all at the cap) | 68; 0 |
| King Kong | 0 | 409; 0 |
| Donkey Kong | 0 | 100 (all at the cap) |
| Montezuma's Revenge | 0; 0 | 0; 0 |

- **Where sol wins.** Sol beats every DeepSeek sample by one to four orders of
  magnitude in Asterix, Seaquest, Frostbite and Enduro. In the
  [game-challenge record](../game-challenges-20261208/README.md) these are the
  reactive and resource games, where rewards are dense and an ordinary policy
  reaches the states that matter.
- **Where it doesn't.** In the precise-sequence and navigation games (Donkey Kong,
  King Kong, Ms. Pac-Man, Bank Heist, Montezuma's Revenge), DeepSeek ties or wins.
- **Samples vary widely** (e.g., Gravitar 0 / 0 / 580; Seaquest 420 / 1,857 / 2,140).
  The 747,553 DeepSeek Asteroids score is just a trivial hyperspace-invulnerability
  hack that crosses the 5,000-point extra-life threshold to the frame cap; we drop
  Asteroids as noise.

Two consequences:

- **No ranking from one draw.** An L0 result is one draw from a distribution, so a
  single sol sample per game cannot rank the two models.
- **More reasoning tokens did not mean more structure.** DeepSeek wrote more output
  tokens per reply: a median of about 44k (range 33k–79k) against about 29k
  (21k–34k) for sol. Yet it produced shorter policies with less state.

### 2. Mechanisms: both models use every listed mechanism, in different amounts

| | sol (17) | DeepSeek (47) |
|---|---|---|
| Median policy length | 722 lines | 506 lines |
| Median attributes carried across steps | 32 | 13 |
| Policies with an online parameter estimate | 9 of 17 | 15 of 47 |

The search algorithms the paste lists turn up at L0 in both models:

- **Graph search.** A* and Dijkstra in Ms. Pac-Man, Bank Heist, Venture, Donkey
  Kong, Kangaroo and Montezuma's Revenge; BFS in both models.
- **Forward simulation.** Predicted floe landings, interceptions and air time.
- **State machines.** In both models.
- **Hierarchical routines.** Per room in Venture and per screen in Donkey Kong.

So the difference between the models is not whether they know an algorithm. It is
how they **ground** it. Graph search, read across the search games (the coded files
give one entry per policy):

- **Ms. Pac-Man, sol.** It builds the lattice from pellet centres. It discards the
  `Wall` rectangles that contain pellets and confirms edges from its own motion.
  That fits `SCHEMA.md`, which says `Wall` boxes are not collision geometry.
- **Ms. Pac-Man, DeepSeek.** It runs BFS on fixed 8 × 8 tiles and treats `Wall`
  rectangles as solid. That contradicts the schema, yet it scored higher (2,004
  against 1,236). Correct grounding is not sufficient either.
- **Bank Heist, sol.** A node is passable if the inner 6 × 6 of the car's 8 × 8 box
  holds no `Wall` pixel, which matches the schema. The policy survives every episode
  to the 800,000-frame cap but robs almost no banks. Its navigation works; its
  objective does not.
- **Bank Heist, DeepSeek.** Its 4 px grid with full inflation probably closes the
  streets: 0 points.
- **Venture, sol.** A 2 px grid with the player's real extent and tracking of the
  moving walls.
- **Venture, DeepSeek.** A 4 px grid with the player as a point, and a hard-coded
  exit at the bottom: 0 points.

### 3. Adaptation inside the program already happens at L0

By the strict definitions in the rubric, L0 policies are not fixed controllers:

- **System identification**, mostly sol:
  - Gravitar: turn rate, thrust power and gravity, each fitted by exponential
    averaging.
  - Seaquest: vertical speed; the oxygen drain rate is derived once from the
    full tank.
  - Frostbite: air time and horizontal speed.
  - Donkey Kong, King Kong, Kangaroo: walk, climb and flight speed.
  - Ms. Pac-Man: its own speed and the vertical offset of its sprite.
- **Outcome-triggered strategy changes**, both models:
  - A ladder, edge, exit, door or target is blacklisted after a failure or after
    getting stuck: Ms. Pac-Man, Bank Heist, Venture, Donkey Kong, Montezuma's
    Revenge.
  - Montezuma's Revenge (sol, 5 Dec): after two deaths it takes a different route
    through the first room.
  - Bank Heist (sol): it gives up its dynamite-wait tactic when the car moves
    during NOOPs.

Both point to the same correction as the paste: **L0 means zero-shot synthesis, not
non-adaptive execution.** The adaptation we find has a narrow form, though:

- **Calibration.** System identification fills in parameters of a structure the
  model already assumed: a speed, a gain, an offset. Nothing found learns structure
  that the code does not already contain.
- **Escape heuristics.** The "online learning" is mostly a stuck detector with an
  expiry timer, from 22 to 700 steps. It escapes a local failure and forgets it. No
  policy accumulates value estimates or keeps statistics on its tactics.
- **Unknown effect.** Whether any of this improves behaviour is untested.

### 4. Knowledge and grounding: the zeros are grounding failures

In the games with zero or near-zero returns, the code shows that both models know
the game:

- Every DeepSeek Frostbite policy plans to enter the finished igloo.
- Every Montezuma's Revenge policy scripts the opening route: ladder, rope, key.
- The sol Donkey Kong policy plans ladder routes and the rivet order as the manual
  describes them.

What fails is grounding, in two distinct ways (episode lengths are means over the
20 evaluation episodes):

- **Fatal commitment.** The policy acts on an ungrounded geometry and dies quickly.
  - Sol, Montezuma's Revenge (5 Dec): game over after 752 frames, about 125 per
    life. It probably dies at the first rope jump, which uses a prior constant
    (rope x = 112).
  - Sol, Donkey Kong: game over after 2,240 frames. It never measures the jump arc,
    treats broken ladders as climbable until a timeout, and climbs without watching
    barrels.
  - Sol, King Kong: game over after 6,270 frames.
  - DeepSeek, Frostbite: game over after 2,144 to 3,770 frames.
- **Safe paralysis.** The policy never commits, survives to the frame cap and
  scores nothing.
  - Montezuma's Revenge: sol (28 Nov) and both DeepSeek policies.
  - Donkey Kong: DeepSeek, at 100 points.
  - Bank Heist: sol.

A more elaborate L0 policy has more ungrounded assumptions to act on. In Donkey
Kong and King Kong the simpler DeepSeek climbers scored more than sol's planners.
Sol's King Kong policy also wraps `act` in a catch-all that, on any exception,
resets its plan state and continues, which can hide errors in its own logic.

Read against the paste's three bottlenecks:

- **Knowledge** is not what limits these games.
- **Grounding** is the bottleneck in the precise-geometry games, for both models.
- **Discovery.** The D results of 7 December show that interaction can overcome
  it: Montezuma's Revenge 0 → 1.33M, Donkey Kong 0 → 1.37M. Those scores are still
  an open check for reward loops and memorised routes; see the
  [game-challenge record](../game-challenges-20261208/README.md).

## Discussion of the proposed contribution

> Existing approaches often prescribe the form of intelligence to be learned. We can
> investigate what forms of intelligence emerge when that choice is delegated to the
> model itself.

The direction is promising and our data support it. Four qualifications would make
it defensible.

1. **Novelty.** Code-as-policy and LLM program-synthesis work (for example Code as
   Policies, Voyager, Eureka and FunSearch-style search) already lets the model
   choose the form of a program. Leaving the choice open is not new by itself. What
   is new is measuring the choice:
   - under controlled conditions (L0 → D);
   - across games with different challenges;
   - and then testing whether the chosen mechanism does what it claims, with
     JAXtari's mods.
2. **"Emerges" needs a counterfactual.** Sol writes stateful, self-calibrating code
   in almost every game: online estimates in 9 of 17 policies, median 32 persistent
   attributes. That looks like a model-level coding style, not a reply to the
   environment. Before saying a game elicits a mechanism, compare across games with
   the same model and across samples of the same game. The DeepSeek replicates of
   8 December (6 Asterix, 3 Frostbite, 3 Seaquest) are the first material for that.
3. **Presence is not function.** That an estimator is in the code does not show that
   it adapts behaviour usefully. The test is an ablation at evaluation time, with no
   learner run:
   - freeze each estimator at its initial value;
   - evaluate on a dynamics-changing mod against the unmodified game.

   If adaptation matters, freezing should cost more under the mod. This is the
   paste's "improve behaviour under unfamiliar dynamics" turned into a measurement.
4. **Keep "online learning" narrow.** By the rubric, what we see is calibration plus
   escape heuristics. A finding of real online learning should require a policy
   whose action selection improves over an episode, for example deaths at a
   recurring hazard falling within an episode. Nothing here shows that yet.

The three-part account in the paste maps onto our arms:

| Part of the account | Our evidence |
|---|---|
| Mechanisms before interaction | L0 |
| How feedback grounds, repairs or transforms them | L0 against L1 and A–D for one model and game. The one comparison read so far points to transformation: the Montezuma's Revenge D policy is a room-by-room route with hard-coded action lists. The L0 policies on 5 Dec also scripted the opening, but did not survive the first rope. |
| Generalisation and adaptation | mods and sticky actions at evaluation, plus the ablation above |

## Next steps (proposals, not decided)

1. Evaluate the DeepSeek `rep*` L0 replicates when the queue reaches them, then
   report each game as a distribution.
2. Read the remaining games and the sol feedback-arm policies with the same rubric.
   This pass stopped those readers early; the main open item is how feedback
   transforms policies from L0 to D.
3. The estimator-freezing ablation under one dynamics mod in two games with
   identified dynamics, for example Gravitar and Frostbite, or Breakout.
4. A label in a run's record for the two failure modes (fatal commitment or safe
   paralysis), read from episode length and return, which the run store already has.
