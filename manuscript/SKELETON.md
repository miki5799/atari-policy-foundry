# When Language Models Build Agents: scientific skeleton

Draft of 8 December 2026. This page is the argument. [EVIDENCE.md](EVIDENCE.md)
holds the evidence behind each claim (C1–C11). All runs are exploratory, with one
learner per cell. Numbers marked *prelim.* come from intervention cells run by a
researcher outside `tools/evaluate.py`; no committed record holds them yet.

## Setting

A language model with fixed weights writes a Python program, `policy.py`, and the
program plays the game without the model. Adaptation can happen on two timescales:

- **Outer loop.** The learner revises the program between tests.
- **Inner loop.** The program updates its own state while it plays.

The conditions used here:

- **L0** writes the program in one reply, with no tools.
- **L1** revises the program after host-run tests.
- **D** also plays the game interactively through a shell, with checkpoints.

The prompt names no method: "How you approach this is up to you." This setting is
not our contribution. Code-as-policy and LLM program synthesis already let the
model choose the program; the related-work section has to show what is new.

## Contribution in two sentences

1. With interactive access to a game, a coding agent wrote standalone controllers
   that cycle through Donkey Kong and Montezuma's Revenge (255,305 and 188,700
   points at 108k frames, where the same model's zero-shot programs score 0), and
   in each reconstructed run the large gains followed evidence the learner gathered
   itself, such as a hidden laser clock or floe speeds beyond level 9, and a
   matching change to the program (C2, C3, C8).
2. Because that evidence ends up in readable code, the game and the program can be
   changed separately, and the first such interventions show that controllers with
   similar scores can encode different rules, and that a correctly identified
   change in dynamics can still lower the score (C6, C7).

## The three pillars, restated to fit the evidence

| As proposed | What the evidence supports now | Status |
|---|---|---|
| Language models construct agents rather than act as agents. | This is the setting, not a claim. | — |
| General-purpose coding agents can produce highly competent controllers. | GPT-6.1-sol in D wrote controllers that repeat full game cycles in Donkey Kong, Montezuma's Revenge, Kangaroo and Frostbite from NOOP-only or nearly deterministic starts. With sticky actions at p = 0.05, the Donkey Kong controller keeps 97 % of its 108k score and the Montezuma controller 6 %. | Observation, one learner per game. No comparison yet on the same simulator and protocol (C8, C9). |
| Environmental experience transforms the computational mechanisms behind competence. | Experience changes how the learner builds a program; it does not transform an existing one. Feedback runs start at 8–99 lines and grow. They write measured static quantities as constants, and they add estimators or new structure where a failure exposes a wrong assumption. Zero-shot programs from the same model contain the same algorithms, but fill in unknowns with guesses or runtime estimates. | Within-run cases verified on candidate files (C2–C4). The contrast between regimes compares separate runs (C5). |
| *(new)* Executable policies allow mechanism-level diagnosis. | Changing one encoded fact of a frozen controller, under the original and a modified game, tests whether that fact causes a behaviour. | Two interventions, *prelim.* (C6, C7); two more pending (C10, C11). |

## Terms

- **Unknown.** A quantity or rule that the policy needs and that the observation
  does not state: a jump arc, laser phase, steering authority, whether a ladder can
  be climbed.
- **Where an unknown is resolved.** In one of four places:
  - a *prior constant*: a value written without evidence from this run;
  - a *measured constant*: a value the learner measured in its transcript before
    writing it into the program;
  - a *runtime estimate*: a value the program updates from observations while it
    plays;
  - a *structural assumption*: a rule built into the program's representation,
    such as "rising oxygen means refilling".
- **Grounded.** An unknown is grounded in a run when the transcript shows the
  learner obtained evidence about it from the game (a probe, a test trajectory or
  a checkpoint) and the program changed accordingly. A working program is not
  thereby grounded.
- **Adaptation** (inner loop), as in the PR #87 rubric. Three kinds:
  - *state estimation*: a transient value from consecutive frames, such as a
    velocity;
  - *system identification*: a persistent parameter fitted from observations;
  - *outcome-triggered switching*: blacklists and retries.

  *Online learning* would mean that action selection improves within an episode
  from outcomes. It has not been observed.
- **Algorithmic knowledge.** The program contains a named algorithm: graph search,
  dynamic programming, forward simulation or a state machine. This is read from
  code, not inferred from score.
- **Emergence.** A mechanism the program contains although the prompt names no
  method. The manual and the observation schema still supply domain knowledge.
- **Competence.** Mean return together with its protocol: frame horizon, start
  distribution, sticky-action probability and simulator.

## Results

### R0 Before experience: zero-shot programs (C1)

- **Question.** What does the model's prior alone turn into code?
- **Observation.** GPT-6.1-sol's L0 programs contain graph search, forward
  simulation, state machines or runtime calibration in most games. Their scores
  range from 0 to the frame cap:
  - 0 on all 20 starts in Donkey Kong, King Kong and Montezuma's Revenge;
  - 4,869,595 in Asterix (cap);
  - 552,723 in Phoenix.
- **Evidence.** 17 GPT-6.1-sol and 47 DeepSeek L0 policies, 24 of them read
  against a rubric (PR #87).
- **Takeaway.** Across games, the presence of a suitable algorithm does not
  predict return. Our hypothesis is about where the unknowns can be observed:
  - L0 works where they can be estimated during ordinary play from the first
    frames (speeds in Asterix and Phoenix);
  - it fails where they can only be observed after a correct sequence of actions
    (ladders, the rope, lasers).
- **Limitation.**
  - One GPT-6.1-sol sample per game.
  - The causes of failure are read from code, not observed.
  - Ms. Pac-Man contradicts "better grounding wins": the schema-consistent
    GPT-6.1-sol planner scored 1,236, the cruder DeepSeek planner 2,004.

### R1 Experience-driven grounding (C2, C3)

- **Question.** What does a learner that can play the game add to its program, and
  in response to what?
- **Observation.** In every reconstructed run, the program came to contain facts
  the manual does not give, taken from probes, checkpoints or test trajectories.
  When a specific failure exposed a wrong assumption, the learner changed the
  program's structure.
  - *Frostbite D* (326,123):
    - It measured floor rows and air time with probes before writing candidate 1.
    - It located the igloo door from a checkpoint (train score 155 → 4,490).
    - It found that inferring the level from score deltas saturates at level 9,
      and added a runtime speed estimate, `airmaxv`, in candidate 15 of 20.
    - It verified experimentally that FIRE reverses a floe.
  - *Montezuma's Revenge D*:
    - Laser plans found by checkpoint search failed on other starts, because
      startup NOOPs shift an unobserved 128-frame laser clock.
    - The learner found that the skull's initial x position encodes the NOOP
      count, and set the phase from it: `self.offset = 4*(90-sk)`.
  - *Donkey Kong D*:
    - Zig-zag climbing failed on the rivet screen.
    - Candidate 19 replaced it with a column-by-column `rivet()` state machine
      (102 → 156 lines; 21k → 166k+).
  - *DeepSeek Asterix L1*: candidate 1 is a continuous greedy controller of
    159 lines. Candidate 12 of 14 is an 8-lane, 60-step dynamic program with a
    runtime speed estimate (frozen policy 4.45M, cap; eight DeepSeek L0 policies
    268–10,485, median 1.8k).
- **Evidence.** Candidate files and transcripts (P0 audit §2–3). The timeline of
  each named change was checked here against the candidate files.
- **Takeaway.** The large gains followed evidence about one specific unknown,
  often together with a change of the program's representation, rather than
  tuning of the first design. In Asterix the same lane structure came from the
  prior in GPT-6.1-sol's L0 program and from feedback in DeepSeek's L1 run.
- **Limitation.**
  - One run per game.
  - The Donkey Kong and Montezuma process accounts are agent summaries of the
    transcripts; their exact constants are not verified.
  - Whether a measured fact is necessary is untested. The Montezuma phase
    ablation is pending (C11).

### R2 Where unknowns are resolved (C4, C5)

- **Question.** Do zero-shot programs and programs built with experience resolve
  unknowns in different places?
- **Observation.**
  - Zero-shot programs estimate static quantities while they play. In
    *Frostbite L0*, air time starts from a prior of 7.0 and is updated by an
    exponential moving average.
  - Programs built with experience write measured static quantities as constants,
    such as the floor rows in Frostbite D. They keep or add runtime estimates for
    quantities that change during play:
    - floe speed by level (Frostbite D);
    - laser phase (Montezuma's Revenge D);
    - lane speed (DeepSeek Asterix L1);
    - steering authority in Enduro B, which the base game's weather cycle halves
      during snow.
  - The six reconstructed feedback runs start at 8–99 lines and grow to
    170–537 lines. The GPT-6.1-sol L0 median is 722 lines.
- **Evidence.** P0 audit §2. Whether a quantity is static or varying is checked
  against the JAXtari source for Enduro's steering (the base game's 2,048-frame
  snow phase halves it); the other classifications are the audit's and still
  need the same check.
- **Takeaway** (interpretation). Experience moves the resolution of time-invariant
  unknowns out of the program and into the learner's experiments. Runtime
  estimation stays where the unknown changes during play.
- **Limitation.**
  - This compares separate runs, and it rests on cases, not counts.
  - No run replaces an estimator with a constant, because the constants are
    measured before candidate 1.
  - The chain "estimate, measure, replace, play better, become less robust" is
    not observed in any run.
  - The cases mix models.

### R3 Identification without benefit: Enduro B under snow (C6, *prelim.*)

- **Question.** Does a runtime estimate that the learner kept help when its
  quantity changes?
- **Observation.**
  - In permanent snow, which halves steering speed in the game's code, the
    estimate follows the change (5.15 → 2.81; about 2.6 expected).
  - The policy then scores 519. With the estimate frozen at its dry-road value,
    it scores 937.
  - Under the original weather:
    - adaptive: 1,096;
    - frozen at the calibrated value: 1,050;
    - frozen at its initial guess of 2.0: 466.
- **Evidence.** One DeepSeek B policy, six cells of 20 shared starts each. The
  calibrated value comes from 5 separate starts.
- **Takeaway.** The estimator pays off as calibration, not adaptation: it corrects
  a poor initial guess. Following the changed dynamics lowers the score.
  - The proposed cause is in the code: the estimate divides the cost of changing
    lanes, `tmove = |Δx| / steer`. A lower estimate therefore makes lane changes
    look expensive, and the car dodges less.
  - The frozen initial guess (2.0) also scores poorly in snow (633).
  - So identifying a dynamic and acting well on it are separate properties of a
    program.
- **Limitation.**
  - One policy, one game modification, one model.
  - The cause of the loss is read from code, not isolated.

### R4 Same score, different rules: Seaquest with unlimited oxygen (C7)

- **Question.** Can two comparably competent controllers encode different rules
  of the task?
- **Observation.**
  - Under unlimited oxygen, two policies diverge:
    - one falls by 99 % (171,800 → 1,782, all 20 episodes reaching the cap);
    - the other rises by 122 % (209,019 → 463,571).
  - The first policy leaves the surface only when its oxygen rises
    (`oxygen > self.last_oxygen`, L30). Pinned oxygen never rises, so the policy
    stays at the surface. The second leaves on depth alone.
  - A one-line change to L30 (*prelim.*) removes the collapse under the
    modification (1,896 → 125,373). Every original-game return stays the same
    (14,340 in both).
- **Evidence.** Historical modification evaluations of 10 Seaquest policies (P0
  §1). A 2×2 intervention on policy `ee5d66ed6b4c`.
- **Takeaway.**
  - The return in the training game does not determine what a program encodes.
  - The predicate stands in for "refilling", and the two agree in the original
    game; it determines behaviour once the game changes.
  - Because the code is readable, the cause could be tested with one edit.
- **Limitation.**
  - The 2×2 ran on `jaxtari-v1`, while the policy learned on `jaxatari` 0.1.0;
    this most likely, though unverified, explains the base score of 14,340
    against 171,800. A run on the matching simulator is pending.
  - The fix was written by the researcher and uses the value the modification
    pins. It shows that the cause can be diagnosed, not a capability of the
    learner. Another learner wrote the same test (`oxygen >= 64`) and lost only
    5.6 % under the modification.

### R5 Competence and its robustness (C8, C9)

- **Question.** How competent are the best controllers, and under which
  protocol?
- **Observation.**
  - Scores at 108k frames, over all 20 starts:

    | Policy | 108k frames | 800k frames |
    |---|---:|---:|
    | Donkey Kong D | 255,305 | 1.37M |
    | Montezuma's Revenge D | 188,700 | 1.33M |
    | Frostbite D | 324,509 | 326k |
    | Kangaroo D | 123,900 | 917k |

  - Donkey Kong D clears 124 rounds until a simulator singularity ends the
    episode. Montezuma's Revenge D clears the pyramid about 55 times. Kangaroo D
    clears all three screens in a loop.
  - With sticky actions, at 108k frames (*prelim.*):
    - Donkey Kong keeps 97 % at p = 0.05 and 29 % at p = 0.25;
    - Montezuma keeps 6 % at p = 0.05 and 2 % at p = 0.25.
- **Takeaway.**
  - Programs written with experience cycle entire games in which zero-shot
    programs score 0.
  - Donkey Kong's competence survives small execution noise; Montezuma's
    depends on exact action timing.
- **Limitation.**
  - Starts are nearly deterministic: Donkey Kong ignores the simulator's random
    key, and Montezuma's Revenge and Kangaroo start only from NOOPs. The 40
    Donkey Kong episodes give 2 distinct returns; the 20 Kangaroo episodes give 1.
  - One learner per game.
  - JAXtari differs from the ALE, for example in Montezuma's reward amounts and
    King Kong's missing rescue bonus, so published ALE scores are indicative only.
    The standard ALE protocol uses sticky actions at p = 0.25, where both
    controllers lose most of their score.

## Claims we do not make

- **Experience transforms an L0 program.** No run starts from one.
- **Runtime adaptation helps under change.** Enduro shows the opposite, and
  Phoenix is pending.
- **The programs learn online.** No policy improves its action selection within
  an episode.
- **Effects of the model or of the condition.** There is one learner per cell.
- **Atari state of the art.**

## Before the results are final

1. Seaquest on its matching simulator (`jaxatari`), all four cells (C7).
2. Phoenix L0 under `fast_player` (C10).
   - In the pilot, the adaptive estimate reaches 8 in 3 of 4 episodes, and the
     prediction error doubles.
   - Return rises under the modification, so the fixed-estimate cell under
     `fast_player` decides. On the original game, fixed and adaptive score alike
     (67,925 and 66,478).
3. Montezuma phase ablation (C11): fixed against calibrated offset, under varied
   starting phase.
4. Evaluate the candidates just before and just after each revision in R1 on the
   same held-out starts. This is cheap, and it turns a coincidence in time into a
   before/after comparison (C3).
5. A committed research record of all intervention cells: policies, diffs, seeds
   and results.
6. Baselines:
   - the reference: agents trained in JAXtari, or published ALE numbers with the
     simulator differences stated;
   - the protocol: 108k frames, sticky actions at p = 0.25.
7. Optional, and bounded to four or five matched L0/D pairs: a table of where each
   unknown is resolved, which turns R2 from cases into counts.
