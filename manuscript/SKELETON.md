# When Language Models Build Agents: scientific skeleton

Draft, 8 December 2026. This is the argument in one to two pages.
[EVIDENCE.md](EVIDENCE.md) holds the runs, hashes, numbers, limitations and open
work behind each claim (C1–C11). [figures/FIGURES.md](figures/FIGURES.md) holds
Figures 1–7 with their captions.

All runs are exploratory, with one learner per cell. Intervention results come from
the committed P1 record: a researcher harness on diagnostic starts, one policy per
intervention. *pilot* marks the four-start Phoenix cells.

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

1. Coding agents that could probe the game wrote standalone controllers that cycle
   through entire games. The program changes that came before their qualitative
   jumps encode facts the learner established itself, for example:
   - the igloo door's position in Frostbite (three constants; training score
     160 → 5,560 on the same start);
   - a hidden laser clock in Montezuma's Revenge, read from the skull's start
     position.

   (C2, C3, C8)
2. Because those facts sit in readable code, the game and the program can be
   changed separately. The first such interventions show two things:
   - controllers with similar scores can encode different rules;
   - a correctly identified change in dynamics can still lower the score; in a
     pilot on another program, where the estimate drives the planner's motion
     model, tracking the change cut the one-step prediction error from 1.82 to
     0.70 px.

   (C6, C7, C10)

## Pillars

| Pillar | Verdict |
|---|---|
| Language models construct agents rather than act. | The setting, not a claim. |
| Coding agents produce competent controllers. | An observation for four of the eight GPT-6.1-sol D policies, from nearly deterministic starts, with no matched baselines yet (C8, C9). |
| Experience transforms the mechanisms of competence. | Restate as: experience changes how a program is built, not an existing program (C2–C5). |
| *Added:* executable policies allow diagnosis at the level of mechanisms. | Three interventions, each on one policy; one is a *pilot* (C6, C7, C10). |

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
  rubric (Figure 7).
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
  (Figures 2, 3).
- **Takeaway.** Large gains came with facts about specific unknowns, often
  together with a change of representation rather than tuning of the first
  design.
- **Limitation.**
  - Montezuma's test history is an agent's summary of the transcript; its
    candidate order comes from the files.
  - Test lengths differ around the Frostbite estimator and the Donkey Kong state
    machine, so only the door fix is a like-for-like gain.
  - Whether each fact is necessary is untested (C11).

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
- **Evidence.** C4, C5 (Figure 3).
- **Takeaway** (interpretation). With experience, the learner resolves
  time-invariant unknowns by experiment instead of leaving them to the program.
  Runtime estimation stays where the unknown varies.
- **Limitation.**
  - Separate runs; cases, not counts; mixed models.
  - No run replaces an estimator with a constant, because the constants come
    before candidate 1.
  - Whether a quantity is static or varying was checked against the source only
    for Enduro.

### R3 Identification without benefit: Enduro B in snow

- **Question.** Does a runtime estimate help when its quantity actually changes?
- **Observation** (intervention, one policy).
  - Under permanent snow, steering is halved in the game code. The estimate
    follows the change: 5.15 → 2.81, about 2.6 expected.
  - The policy then scores 519. Frozen at its dry-road value, it scores 937,
    better on 17 of 20 starts.
  - On the original game:
    - adaptive and frozen at the calibrated value score alike, 1,096 and 1,050;
    - frozen at its initial guess of 2.0, it scores 466; the adaptive version is
      better on all 20 starts.
  - *Contrast, pilot.* Phoenix L0 (GPT-6.1-sol) estimates the player's speed and
    uses it as the step of its planner's motion model. With the player's speed
    doubled, the estimate ends at the new speed, 8.0, on 3 of 4 starts, and the
    one-step prediction error is 0.70 px against 1.82 px frozen. The return
    interaction is positive on all four starts, but rests on two game overs of
    the frozen version.
- **Evidence.** C6: one DeepSeek policy, six cells of 20 shared starts. C10: four
  starts per cell, 24k frames (Figure 4).
- **Takeaway.** In Enduro the estimator pays off by calibrating a poor initial
  guess, not by adapting.
  - Identifying a change and acting well on it are separate properties.
  - Here the estimate divides the lane-change cost
    (`tmove = |Δx| / steer`), so a lower estimate makes dodging look expensive.
  - Interpretation: whether identification helps depends on how the estimate
    enters the decision.
- **Limitation.**
  - One modification per game; two programs from different models and
    conditions.
  - The loss mechanism is read from the code, not isolated.
  - The Phoenix return difference rests on two game overs of the frozen
    version; n = 20 is open.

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
  on one, on both simulators (Figure 5).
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

    | Policy | Score |
    |---|---:|
    | Donkey Kong D | 255,305 |
    | Montezuma's Revenge D | 188,700 |
    | Frostbite D | 324,509 |
    | Kangaroo D | 123,900 |

  - Within 800k frames, Donkey Kong D clears 124 rounds and Montezuma's Revenge D
    clears the pyramid about 55 times.
  - With sticky actions, on 20 new starts, against the held-out 108k score:
    - Donkey Kong keeps 97 % at p = 0.05 and 29 % at p = 0.25;
    - Montezuma keeps 6 % and 2 %.
- **Evidence.** C8, C9 (Figure 6).
- **Takeaway.**
  - These programs cycle through entire games.
  - Donkey Kong's competence survives small execution noise; Montezuma's depends
    on exact timing.
- **Limitation.**
  - Nearly deterministic starts: 40 Donkey Kong episodes give 2 distinct returns,
    and Kangaroo's 20 give 1.
  - JAXtari departs from the ALE, for example in Montezuma's rewards, so
    published ALE scores are only indicative.
  - At the ALE standard of p = 0.25, both controllers lose most of their score.

## Claims we do not make

- That experience transforms an L0 program. No run starts from one.
- That runtime adaptation helps under change in general. It lowered Enduro B's
  score in snow. In Phoenix L0 with a faster player it improved prediction; its
  return evidence is two game overs in a four-start pilot (C10).
- That the programs learn from reward during play.
- Effects of the model or the condition. There is one learner per cell, and D
  bundles shell, play, checkpoints and budget.
- Atari state of the art.
