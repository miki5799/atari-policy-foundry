# When Language Models Build Agents: scientific skeleton

Draft, 9 December 2026. This is the argument in one to two pages.
[EVIDENCE.md](EVIDENCE.md) holds the runs, hashes, numbers, limitations and open
work behind each claim (C1–C11). [figures/FIGURES.md](figures/FIGURES.md) holds
Figures 1–8 with their captions.

All runs are exploratory. Most cells have one learner. Six GPT-6.1-sol cells now
have independent learners on the same recipe (Replications record): Montezuma's
Revenge D and B (three each), Frostbite D (three), Donkey Kong D (two), and Asterix
and Phoenix L0 (four each, two of them evaluated). Intervention results come from
committed records of researcher harnesses on diagnostic starts, one policy per
intervention: P1 (C6, C7, C9, C10) and the Montezuma phase ablation (C11).

## Setting

A language model with fixed weights writes `policy.py`; the program then plays the
game without the model. The learner can revise the program between tests, and the
program can update its own state during play (Figure 1).

| Condition | How the program is made |
|---|---|
| **L0** | written in one reply, without tools |
| **L1** | revised after host-run tests |
| **D** | as L1, and the learner also plays the game through a shell, with checkpoints |
| **A–C** | the other cells of a 2×2 with D (shell or native tools × game or not): native tools (A), a shell (B), native tools and the game (C) |

The prompt names no method: "How you approach this is up to you."

The setting comes from prior work (code as policies, LLM program synthesis), so
the contribution has to lie in the findings.

## Contribution

1. Coding agents with a shell and feedback from tests or play wrote standalone
   controllers that score far above the same model's zero-shot programs. In
   Donkey Kong, Montezuma's Revenge and Frostbite, where the zero-shot programs
   score 0, 0 and 7,721, all fourteen GPT-6.1-sol B and D learners score
   29,400–455,214 at 108k frames. One learner each in Donkey Kong, Montezuma's
   Revenge and Kangaroo wrote a program that cycles through the entire game; the
   replicate learners in the first two did not. The program changes that came
   before the qualitative jumps encode facts the learner established itself, for
   example:
   - the igloo door's position in Frostbite (three constants; training score
     160 → 5,560 on the same start);
   - a hidden laser clock in Montezuma's Revenge, read from the skull's start
     position. All six learners wrote such a line, with their own constants,
     including the three that only had host-run tests. With the offset fixed
     instead, the original program dies at the first laser gate on 5 of its 20
     held-out starts.

   (C2, C3, C8, C11)
2. Because those facts sit in readable code, the game and the program can be
   changed separately. The first such interventions show two things:
   - controllers with similar scores can encode different rules;
   - a correctly identified change in dynamics can lower the score or raise it.
     Where the estimate divides a cost (Enduro B under snow), tracking the
     change lowered the score; where it is the step of the planner's motion
     model (Phoenix L0 with a faster player), tracking it raised the score. Both
     on 20 paired starts.

   (C6, C7, C10)

## Pillars

| Pillar | Verdict |
|---|---|
| Language models construct agents rather than act. | The setting, not a claim. |
| Coding agents produce competent controllers. | An observation for four of the eight GPT-6.1-sol D policies, from nearly deterministic starts. Replicates of three of them score 44k–455k at 108k frames; of the originals, Donkey Kong's and Montezuma's Revenge's cycle and their replicates do not. One matched published baseline so far, at a 20k-frame cap (C8, C9). |
| Experience transforms the mechanisms of competence. | Restate as: experience changes how a program is built, not an existing program (C2–C5). |
| *Added:* executable policies allow diagnosis at the level of mechanisms. | Four interventions, each on one policy (C6, C7, C10, C11). |

## Terms

- **Unknown.** A quantity or rule that the policy needs and the observation does
  not state, such as a jump arc, the laser phase, steering authority, or whether
  a ladder can be climbed.
- **Resolved as.** An unknown is resolved in one of four ways:
  - *prior constant*: written without evidence from the run;
  - *measured constant*: measured by the learner, then written in;
  - *runtime estimate*: updated by the program during play;
  - *structural assumption*: built into the representation, for example "rising
    oxygen means refilling".
- **Grounded.** The transcript shows that the learner got evidence about the
  unknown from the game, through a probe, a test trajectory or a checkpoint, and
  that the program changed accordingly. Working code alone is not grounded.
- **Adaptation** (during play), by the levels of the rubric in the L0 analysis:
  - memory;
  - state estimation, such as a velocity;
  - system identification, a persistent parameter fitted over time;
  - outcome-triggered change, which the rubric calls online learning, such as
    blacklisting a route after a failure.

  The outcome-triggered changes found are escape heuristics that expire. No
  policy read keeps value estimates or statistics on its tactics.
- **Algorithmic knowledge.** A named algorithm read from the code (graph search,
  dynamic programming, forward simulation, a state machine), not inferred from
  the score.
- **Emergence.** Only a mechanism the program contains although the prompt names
  none. The manual and the observation schema still supply domain knowledge.
- **Competence.** Mean return together with its protocol: frame horizon, start
  distribution, sticky-action probability and simulator.
- "Intelligence" is not used.

## Results

The results go in this order:

1. what the prior gives (R0);
2. what experience adds (R1, R2);
3. what interventions reveal (R3, R4);
4. how competent the result is (R5).

This puts competence last, unlike the provisional outline: the competence numbers
mean little without R0–R4.

### R0 Zero-shot programs: algorithms without grounding

- **Question.** What does the prior alone turn into code?
- **Observation.** GPT-6.1-sol's L0 programs contain graph search, forward
  simulation, state machines or runtime calibration in most games. Their scores:
  - 0 on all starts in Donkey Kong, King Kong and Montezuma's Revenge;
  - the cap in Asterix (4.87M).
- **Evidence.** C1: 17 GPT-6.1-sol and 47 DeepSeek L0 policies; 24 read against a
  rubric (Figure 2). Three replicate L0 programs each in Asterix and Phoenix,
  read as code, also estimate the player's motion during play; the two evaluated
  score 516,640 (Asterix) and 239,706 (Phoenix) at 108k frames (Replications
  record).
- **Takeaway.** Having a suitable algorithm does not predict return. Hypothesis:
  - L0 succeeds where the unknowns can be estimated from the first frames of
    ordinary play, such as the speeds in Asterix and Phoenix;
  - it fails where they can be observed only after a correct sequence of actions:
    ladders, the rope, lasers.
- **Limitation.**
  - The causes of failure are read from the code.
  - Ms. Pac-Man runs the other way: GPT-6.1-sol 1,236, DeepSeek 2,004.

### R1 Experience-driven grounding

- **Question.** What does a learner that can test or play the game add to its
  program, and in response to what?
- **Observation.**
  - *Frostbite D*:
    - Before its first candidate, it measured floor rows and air time by probing.
    - It then isolated the igloo door's position from a checkpoint and changed
      three constants (candidates 2 → 4, 76 lines each): on the same training
      start, 160 → 5,560, both episodes ending in game over.
    - It found that inferring the level from score deltas saturates at level 9,
      and added a runtime speed estimate, `airmaxv` (candidate 15 of 20).
  - *Montezuma's Revenge D*:
    - Its laser plans failed on other starts, because startup NOOPs shift a
      hidden 128-frame laser clock.
    - The final program reads the phase from the skull's start position (L17–18,
      first in candidate 7 of 18).
    - All five replicate learners on the D and B recipes also read the phase
      from the skull's start position, with their own constants. The three B
      learners never played the game; their tests alone exposed the clock.
    - Fixed at 20 instead of measured (intervention), the offset fits only
      start-up delays of 14–30 frames. The program then dies at the first laser
      gate on 14 of the 31 delays the evaluation draws from, and on 5 of its 20
      held-out starts: 188,700 → 139,985 at 108k frames. Where it crosses, it
      scores as before.
  - *Donkey Kong D*:
    - It replaced zig-zag climbing on the rivet screen with a column-by-column
      `rivet()` state machine (candidate 19 of 28).
    - From candidate 22 on, test episodes run to the test limit. The best earlier
      candidate reached game over after 2,280 decisions.
  - *DeepSeek Asterix L1*:
    - It went from a continuous greedy controller (candidate 1) to an 8-lane,
      60-step dynamic program with a runtime speed estimate (candidate 12 of 14).
    - The final program scores 4.45M (the cap), against a median of 1.8k for
      DeepSeek L0 (n = 8).
    - GPT-6.1-sol's L0 program already had this lane structure, from its prior.
- **Evidence.** C2, C3: candidate files and the test records in the transcripts
  (Figures 3, 4). C11: the phase ablation (Figure 5). The replicates' lines: the
  Replications record.
- **Takeaway.** Large gains came with facts about specific unknowns, often
  together with a change of representation rather than tuning of the first
  design. The one fact tested by ablation, the laser phase, is needed wherever
  the start differs from the value fixed in its place.
- **Limitation.**
  - Montezuma's test history is an agent's summary of the transcript; its
    candidate order comes from the files.
  - Test lengths differ around the Frostbite estimator and the Donkey Kong state
    machine, so only the door fix is a like-for-like gain.
  - Necessity is tested for one fact, the laser phase (C11), in one of the six
    programs that read it.

### R2 Where unknowns are resolved

- **Question.** Do zero-shot programs and programs built with experience resolve
  unknowns in different places?
- **Observation.**
  - Frostbite L0 estimates air time during play, from a prior of 7.0. Frostbite D
    measured it before writing code.
  - Programs built with experience keep or add runtime estimates where the
    quantity varies during play:
    - floe speed by level;
    - laser phase;
    - lane speed;
    - Enduro B's steering, which the base game halves during its snow phase.
  - The six reconstructed feedback runs grow from 8–99 to 170–537 lines. None
    prunes an L0-like program.
- **Evidence.** C4, C5 (Figure 4).
- **Takeaway** (interpretation). With experience, the learner resolves
  time-invariant unknowns by experiment instead of leaving them to the program.
  Runtime estimation stays where the unknown varies.
- **Limitation.**
  - Separate runs; cases, not counts; mixed models.
  - No run replaces an estimator with a constant, because the constants come
    before candidate 1.
  - Whether a quantity is static or varying was checked against the source only
    for Enduro.

### R3 Same identification, opposite effects: Enduro B and Phoenix L0

- **Question.** Does a runtime estimate help when its quantity actually changes?
- **Observation** (interventions, one policy each).
  - *Enduro B* (DeepSeek, 20 paired starts, 800k frames) estimates its steering
    and divides a lane-change cost by it. Under permanent snow, steering is
    halved in the game code:
    - the estimate follows the change: 5.15 → 2.81, about 2.6 expected;
    - the policy then scores 519; frozen at its dry-road value, it scores 937,
      better on 17 of 20 starts;
    - on the original game, adaptive and frozen at the calibrated value score
      alike, 1,096 and 1,050. Frozen at its initial guess of 2.0, it scores 466,
      and the adaptive version is better on all 20 starts.

    The interaction (R₂ − R₄) − (R₁ − R₃) against the calibrated value is −464,
    negative on 14 of 20 starts (exact sign-flip test, p = 0.012).
  - *Phoenix L0* (GPT-6.1-sol, 20 paired starts, 24k frames) estimates the
    player's speed and uses it as the step of its planner's motion model. With
    the player's speed doubled:
    - the estimate ends at the new speed, 8.0, on 14 of 20 starts; the one-step
      prediction error is 0.71 px, against 1.79 px frozen at 4.0;
    - adaptive scores 75,577 and frozen 55,475; adaptive is better on 18 of 20
      starts and reaches the frame cap on 15 against 7;
    - on the original game both score alike, 66,333 and 66,504.

    The interaction is +20,274, positive on 19 of 20 starts (p < 0.001).
- **Evidence.** C6: one DeepSeek policy, six cells of 20 shared starts, 800k
  frames. C10: one GPT-6.1-sol policy, four cells of 20 shared starts, 24k frames
  (Figure 6).
- **Takeaway.** Identifying a change and acting well on it are separate
  properties.
  - In Enduro the estimator pays off by calibrating a poor initial guess, not
    by adapting. In Phoenix it pays off by adapting.
  - In Enduro the estimate divides the lane-change cost
    (`tmove = |Δx| / steer`), so a lower estimate makes dodging look expensive.
    In Phoenix it sets which positions the plan can reach at each step.
  - Interpretation: whether identification helps depends on how the estimate
    enters the decision.
- **Limitation.**
  - One modification per game; two programs from different models and
    conditions, so the contrast is between programs, not a controlled test of
    how the estimate enters.
  - The loss mechanism in Enduro is read from the code, not isolated.
  - Phoenix ran to 24k frames, not the 108k of the held-out evaluation.

### R4 Same competence, different rules: Seaquest

- **Question.** Can comparably competent controllers encode different rules of
  the task?
- **Observation.** With oxygen pinned by the unlimited-oxygen modification:
  - One policy falls from 171,800 to 1,782 on its held-out starts. It leaves the
    surface only when oxygen rises (`oxygen > self.last_oxygen`, L30).
  - Another tests depth alone and rises from 209,019 to 463,571.
  - On the simulator the policy learned on (`jaxatari` 0.1.0), a one-line change
    to L30 removes the collapse: 1,787 → 266,892 with oxygen pinned, 50 % above
    its original-game score on the same diagnostic starts, 177,642. Every
    original-game return stays identical. The share of decisions spent returning to the surface falls from
    98.5 % to 2.9 %.
  - On `jaxtari-v1` the same patch gives 1,896 → 125,373.
- **Evidence.** C7: modification evaluations of 10 policies; a 2×2 intervention
  on one, on both simulators (Figure 7).
- **Takeaway.**
  - Return in the training game does not determine what a program encodes.
  - A proxy that matches the intended rule in the original game decides behaviour
    once the game changes.
  - In readable code, a single edit can test the proxy.
- **Limitation.**
  - On `jaxtari-v1` the policy scores only 14,340 in the original game, so the
    matched `jaxatari` run is the primary result.
  - The fix is the researcher's. It shows that the cause can be diagnosed, not a
    capability of the learner.

### R5 Competence and robustness

- **Question.** How competent are the best controllers, and under which protocol?
- **Observation.**
  - At 108k frames:

    | Policy | Score | Replicates, same recipe |
    |---|---:|---|
    | Donkey Kong D | 255,305 | 291,705 |
    | Montezuma's Revenge D | 188,700 | 64,460; 44,450 |
    | Frostbite D | 324,509 | 241,573; 455,214 |
    | Kangaroo D | 123,900 | none |

  - Within 800k frames, the first learners' programs cycle: Donkey Kong D clears
    124 rounds, Montezuma's Revenge D
    clears the pyramid about 55 times, and Kangaroo D loops through its three
    screens.
  - The replicates do not cycle. Donkey Kong D's ends every episode in game over
    at about 208k frames (523,655). Of Montezuma's Revenge D's, one ends every
    episode in game over within 24k frames; the other stalls in the second level
    on 12 starts, scoring nothing more, and ends in game over on 8.
  - The three that cycle score as fast after 108k frames as before (ratio of rates
    0.94–1.01), so their score grows with the frame cap. Frostbite D instead
    ends in game over, 17 of its 20 episodes before 108k frames.
  - With sticky actions at p = 0.25, on 20 new starts, eight policies keep
    2–92 % of their held-out 108k score. The three that cycle keep the least:
    Donkey Kong 29 %, Kangaroo 17 %, Montezuma's Revenge 2 %. At p = 0.05,
    Donkey Kong keeps 97 % and Montezuma's Revenge 6 %.
  - At a 20k-frame cap matched to ESBM, a published JAXAtari baseline, the
    featured policies score higher in Frostbite, Seaquest and Breakout, about
    the same in King Kong, and lower in Asterix.
- **Evidence.** C8, C9 (Figure 8).
- **Takeaway.**
  - Every B and D learner in these games scores far above zero shot, but the
    spread between learners of one recipe is wide (Montezuma's Revenge D:
    44,450–188,700 at 108k frames). Cycling through an entire game is what one
    learner in each of three games achieved; in the two games replicated, the
    other learners did not.
  - Robustness to execution noise varies widely. Donkey Kong's competence
    survives small noise; Montezuma's depends on exact timing. Interpretation:
    the programs that cycle depend most on timing.
- **Limitation.**
  - Two or three learners per replicated cell; Kangaroo D has one.
  - Nearly deterministic starts: 40 Donkey Kong episodes give 2 distinct returns,
    and Kangaroo's 20 give 1.
  - JAXtari departs from the ALE, for example in Montezuma's rewards, so
    published ALE scores are only indicative.
  - At the ALE standard of p = 0.25, four of the eight policies lose more than
    half of their score.
  - The baseline comparison covers one published method, whose versions of
    Kangaroo and King Kong are not the full game.

## Claims we do not make

- That experience transforms an L0 program. No run starts from one.
- That runtime adaptation helps under change in general. It lowered Enduro B's
  score in snow and raised Phoenix L0's with a faster player (C6, C10): two
  programs, from which no general rule follows.
- That the programs learn from reward during play.
- Effects of the model or the condition. Most cells have one learner, the
  replicated ones two to four, and D bundles shell, play, checkpoints and
  budget. In Montezuma's Revenge, D's three learners score above B's three, a
  difference at n = 3 that this does not test.
- That a recipe reliably yields a program that cycles. One learner in each of
  three games did; replicates in two of them did not.
- Atari state of the art.
