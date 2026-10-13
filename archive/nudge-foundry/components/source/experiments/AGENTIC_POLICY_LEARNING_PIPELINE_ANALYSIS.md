# Why the Agentic Atari Policy Pipeline Saturates

## Comparative diagnosis and a framework redesign

Date: 2026-08-29

## Executive summary

The current pipeline is a powerful **agentic debugging loop**, but it is not yet
a general learning system. The language-model agent observes trajectories,
forms hypotheses, writes increasingly capable policy code, and repairs concrete
failures. This is real automated policy construction. It is also much closer to
an autonomous human engineer than to an algorithm that systematically learns a
state representation, a stochastic dynamics model, reusable skills, and a
policy from accumulated experience.

That distinction explains the results. Asterix was an exceptional match for
the present method: its relevant state compresses into eight lanes, a small set
of approaching object types, player lane, and a late-wave speed regime. Once
the agent discovered that representation, an 18-step dynamic program with an
explicit sticky-action transition achieved a held-out mean of 763,900 and a
median of 770,500. The policy is not merely a pile of rules; it is a compact
model and planner over the right latent state.

Most other games did not yield such a compact state automatically. The pipeline
then defaulted to one of three failure modes:

1. **Survival collapse:** it finds a safe behavior, mistakes survival for
   useful robustness, and stops exposing itself to the states where reward is
   available. Seaquest's one-delivery-then-turtle policy and Pitfall's 2,000
   point infinite pulse-left survivor are the clearest cases.
2. **Patch accretion:** it repairs the next observed failure with a new RGB
   threshold, scene number, timer, or macro. Pitfall grew to 605 lines with
   explicit handling for many scene indices but still averaged only 9,536 on
   four search seeds. The code records experience, but does not generalize the
   experience into a learned dynamics abstraction.
3. **Open-loop route memorization:** it discovers long action schedules that
   work until stochastic timing, a new room, or a moving adversary breaks them.
   H.E.R.O. reached level 5 with highly reproducible reward-synchronized macros;
   Venture cleared three rooms; both then saturated at a novel timing problem.

Prompt changes can improve experiment discipline, force representation audits,
and discourage local threshold tuning. They cannot by themselves supply the
missing learning machinery. The largest gains now require framework support:

- a structured episodic and counterexample store rather than only prose memory;
- reusable multi-frame tracking and belief-state infrastructure;
- explicit probabilistic system identification for sticky actions and moving
  objects;
- option/skill discovery for long-horizon navigation;
- learned or fitted local world models that permit counterfactual planning
  without emulator clone/restore;
- population and branch management that preserves genuinely different policy
  classes;
- automated failure clustering and regression replay;
- uncertainty-aware planning and robust parameter optimization.

The key recommendation is therefore not to abandon code policies. It is to stop
treating source code as both the only learned representation and the only
memory. Code should become the **deployable shell** around learned perception,
belief, dynamics, skills, and planning. The LLM should act mainly as an
architect and hypothesis generator; automated learners and search procedures
should estimate the many uncertain numeric and temporal details.

## 1. Empirical basis

The comparison below uses the final memories and runnable artifacts from the
autonomous sessions. Scores are not directly comparable across games, but the
gap to each game's declared target is informative.

| Environment | Best reported evidence | Policy character | Main limitation |
|---|---:|---|---|
| Asterix | held-out mean 763,900, median 770,500 | RGB objects + eight-lane model + 18-step probabilistic DP | successful compact abstraction |
| Road Runner | mean 40,500 over 15 seeds | exact emulator clone/restore MPC | powerful but non-deployable in the visual-only setting |
| Seaquest | held-out mean 662, median 670; combined mean 893 | tracked RGB FSM; one delivery, then safe highway | reward requires risky multi-agent round trips |
| Beam Rider | held-out mean 7,366, median 5,174 | RGB lane patrol, firing, target alignment, bonus-life pursuit | single-frame danger rules and high variance |
| H.E.R.O. | validation mean/median 14,810 | reward-synchronized per-level macros | level-specific open-loop timing; no general room model |
| River Raid | held-out mean 2,046, median 1,860 | RGB river route DP + firing + local engagement | moving hazards and control timing are not predicted |
| Bank Heist | validation mean 152, median 130 | pixel-space BFS + feedback + fixed mine cadence | pursuit, irreversible turns, mine fuse, and bank freeze require joint planning |
| Venture | validation mean/median 600 | room-mode controller and explicit routes | novel moving-barrier room defeats fixed macros |
| Pitfall | current four-search-seed mean 9,536, median 9,566 | 605-line visual FSM with scene memory | scene-specific patch chain, partial observability, long horizon |

Road Runner is useful as a ceiling experiment, not as evidence that the public
pipeline works. Clone/restore with RNG restoration converts the environment
into an exact short-horizon simulator. It removes the hardest parts of learning:
perception, dynamics estimation, and counterfactual uncertainty. Its 40,500
mean shows that good local action selection can nearly solve the game when an
oracle simulator is available. It also tells us what the visual-only framework
needs to approximate with learned models.

## 2. What Asterix teaches us

Asterix succeeded for structural reasons, not luck.

### 2.1 The useful state was low-dimensional and discoverable

The raw image could be compressed into:

- the player's lane;
- independently segmented objects per lane;
- item versus hazard identity;
- direction and approximate arrival time;
- recent hazard occupancy;
- the late fast-wave regime;
- the previous action needed for the sticky-action model.

This representation is nearly Markov for the decision that matters. Absolute
world position, a map, adversary intent, and long action histories are largely
irrelevant. Dense recurring interactions provide many repetitions from which
the same concepts can be inferred.

### 2.2 A model-based policy emerged

The winning controller evaluates future lane occupancy over 18 steps and
explicitly averages desired and repeated prior actions under the 0.25 sticky
probability. This is qualitatively different from a threshold stack. Numeric
constants remain, but they live inside a coherent predictive model.

### 2.3 Representation repair produced multiplicative gains

The largest jump came from replacing a global median of yellow pixels with the
largest connected yellow component. That single change moved a seed from
21,400 to 415,500. The lesson is important: when the representation is wrong,
policy tuning is almost irrelevant. When it becomes right, a simple planner can
exploit it immediately.

### 2.4 Reward and survival were aligned

Collecting items both scores and earns bonus lives. The planner therefore does
not face an extreme safe-versus-productive conflict. In Seaquest, by contrast,
the safest region cannot produce meaningful reward, and every scalable reward
attempt crosses lethal traffic. A locally safe policy is consequently a local
optimum with almost zero objective value.

### 2.5 The environment repeats a grammar

Later Asterix waves change speed and sprite density but preserve the lane/object
grammar. Pitfall, H.E.R.O., and Venture continually introduce new room mechanics.
Their relevant abstraction is not just geometry; it includes a topological map,
room identity, interaction phase, latent timers, and reusable skills.

## 3. Where the learning pipeline struggled

### 3.1 It learns through source edits, not through a persistent learned state

The core loop was:

```text
run episode -> inspect frames/logs -> explain one failure -> edit policy.py
-> rerun -> preserve or revert
```

This is a legitimate counterexample-guided process, but every lesson must be
translated by the LLM into source code. There is no generic place for a learned
transition distribution, an object track, a room graph, a calibrated detector,
or a reusable option unless the agent invents and implements one during the
session. The default attractor is therefore a new conditional.

The policy line counts expose the tendency. Road Runner's oracle MPC is 101
lines; H.E.R.O.'s macro controller is 119. Weak but heavily repaired policies
reached 537 lines in Bank Heist, 558 in River Raid, and 605 in Pitfall. Size is
not itself bad—Asterix is 430 lines—but the organization differs. Asterix uses
most of its complexity to construct a state and run one planner. Pitfall uses
many scene-index sets, remembered special edges, staging coordinates, and
phase-specific exceptions.

### 3.2 Narrative memory is excellent for explanation but poor for computation

`MEMORY.md` did several things well:

- preserved discoveries and failed experiments;
- distinguished guards from natural outcomes;
- recorded seeds and headline results;
- prevented obvious repetition;
- helped the agent resume after context loss.

But prose is not an experience replay system. It cannot directly answer:

- Which failure frames are perceptually similar?
- Which policy versions fail in the same latent state?
- What is the empirical distribution of displacement after `UPLEFTFIRE` from a
  given visual state?
- Which thresholds are weakly identified?
- Which option succeeded under which phase and confidence?
- Does a proposed perception change alter decisions on 500 prior critical
  frames?

The result is repeated re-reading and re-interpretation. Facts become fixed
constants before their uncertainty is measured.

### 3.3 Exploration became narrow too early

Agents often selected the first policy class that produced a coherent signal:

- safe-highway FSM in Seaquest;
- fixed macros in H.E.R.O.;
- pixel BFS in Bank Heist;
- route geometry plus continuous fire in River Raid;
- periodic left-jump in Pitfall.

Subsequent experiments mostly refined that class. Even though the prompt says
to reconsider the policy class, doing so late is expensive: existing code,
memory, and partial success create strong path dependence. A new class starts
with worse scores and fewer solved regimes, so greedy incumbent comparison
rejects it before it matures.

The explicit capability frontier helped, but it remained a prose convention,
not an automated population with resources and promotion rules.

### 3.4 Failures were diagnosed serially at the frontier

Pitfall is the clearest example. The agent solved a succession of vines, pits,
ladders, crocodiles, fires, and scene-specific phase transitions. Each new
capability exposed the next screen. Because clone/restore was forbidden, every
test of a late obstacle required replaying the entire prefix from reset. This
made the search locally rational but globally inefficient.

The framework had no automatic mechanism to:

- cluster failures across seeds;
- learn a shared obstacle type from multiple scenes;
- train a predictor offline on every prior encounter;
- estimate whether a patch generalizes before paying for a full episode;
- maintain several alternative representations of the same obstacle;
- synthesize a reusable crossing option and verify its pre/postconditions.

Consequently, “scene 35 through 39 use x=135” was easier to encode than “infer
the safe lip, opening phase, reachable launch set, and crossing duration.” The
former solves observed scenes; the latter is the transferable concept.

### 3.5 Local proxy optimization remained attractive

The prompt correctly says that stalled survival is not robustness. Nonetheless,
survival is dense, easy to measure, and often immediately improves the score
distribution. Objective progress is sparse and expensive. The optimizer thus
kept rediscovering conservative policies:

- Seaquest stops after one delivery and survives;
- Pitfall's pulse policy reaches the horizon but scores 2,000;
- Bank Heist survives 5,000 diagnostic steps with score 60;
- River Raid parameter variants live longer but score less;
- H.E.R.O. parks and fires in level 5 until power expires.

This is not merely a wording problem. It is an exploration and credit-assignment
problem. The framework needs explicit coverage and capability objectives in
addition to return, while still preventing those proxies from being reported as
final performance.

### 3.6 The agent lacked automated system identification

Important dynamics were discovered manually from traces:

- lane changes take several held decisions;
- sticky actions cause overshoot and unsafe reversals;
- a jump needs a fire edge, not a continuously held button;
- object speeds change by regime;
- mine fuses mature after a delay;
- Seaquest round trips take about 20 decisions;
- certain pits alternate open and closed phases;
- a vehicle or avatar has inertia that is not visible from one frame.

These are exactly the quantities a generic system-identification module should
fit with uncertainty bounds. Instead, the LLM inferred point estimates and
wrote them into code. Continuous parameters were then tuned by small sweeps.
This works when the response surface is smooth and low-dimensional; it fails
when parameter effects interact or the best action depends on latent phase.

### 3.7 Single-frame perception was overused

Across games, the same category of failure recurred:

- Asterix player color was confused with lamp objects;
- Seaquest diver colors were confused with shark trails;
- Venture wall fragments were confused with the avatar;
- River Raid explosion pixels were confused with the active jet;
- Bank Heist bank flashes caused target loss;
- Pitfall hazards disappeared while closed;
- Beam Rider threats required velocity, not only current y-position.

The agent sometimes added temporal persistence ad hoc. The framework should
make multi-frame tracking the default representation, with confidence and
identity continuity, rather than making every session rediscover it.

### 3.8 Evaluation was rigorous but weakly coupled to learning

The sessions improved substantially at distinguishing search results, safety
guards, target dynamics, and held-out evaluation. That is a real strength.
But the evaluation harness mainly produces terminal scores and a few counters.
It does not automatically turn failures into a training curriculum or compare
internal predictions with observations. Validation catches overfitting after
the fact; it does not tell the learner which latent assumption failed.

### 3.9 The LLM's context and tool use are themselves a bottleneck

The Pitfall session used roughly 1.3 million sampled tokens. Large repeated
diffs and long trace dumps consumed attention. The agent did maintain a good
memory, but much of the working process repeatedly serialized code and logs
through language. This is expensive and lossy. Structured tools should compute
summaries, diffs of behavior, clusters, and model diagnostics before the LLM
sees them.

## 4. Where the policies themselves struggled

### 4.1 Partial observability and latent phase

Many decisive variables are not present in one RGB frame:

- whether the previous requested action was actually repeated by sticky action;
- velocity and momentum;
- whether a sprite is a persistent object or an animation fragment;
- time until a mine, pit, barrier, or weapon changes phase;
- room identity when geometry is visually similar;
- carried objectives, lives, and progression when the HUD flickers;
- whether the policy is before, during, or after a committed maneuver.

A deterministic rule over the current frame treats perceptually aliased states
as identical. Adding timers helps only if the timer is initialized correctly
and remains synchronized after stochastic actions or collisions.

The correct object is a **belief state**: a probability distribution over
latent position, velocity, phase, action execution, object identity, and mode.
A policy can then plan for likely outcomes and reserve margin for uncertainty.

### 4.2 Sticky actions make requested-action code semantically wrong

With sticky probability 0.25, the environment may execute the previous action
instead of the requested action. A code policy commonly updates its internal
state as if its request occurred. This causes drift between policy memory and
the screen. Bank Heist's reversals and Pitfall's narrow launches are especially
sensitive.

Asterix handled this correctly by putting the stochastic transition inside the
planner. That idea should be generalized. For other games, the policy should
maintain a posterior over actual motion/action and update it from optical flow
or observed avatar displacement. Action primitives should be closed-loop
options such as “change to adjacent lane until visually centered,” not “emit UP
for four steps.”

### 4.3 Continuous uncertain parameters create threshold cliffs

The policies contain many quantities like x=119, release x=51, danger radius
13, wait 8 decisions, fire every 5 decisions, or transition at y=128. Their
true useful values vary with:

- sticky-action realization;
- avatar momentum;
- object velocity;
- sprite detection error;
- current game phase;
- geometry and collision boxes;
- correlations between successive actions.

Point thresholds make behavior discontinuous. A one-pixel or one-step change
can switch an entire macro, making ordinary gradient-free tuning noisy and
non-stationary. Worse, thresholds interact: changing staging position changes
the phase at arrival, which changes the best release time.

Mitigations include:

- fit distributions, not point estimates;
- use confidence intervals and chance constraints;
- optimize parameter vectors jointly with Bayesian optimization, CMA-ES, or
  cross-entropy search;
- randomize or ensemble thresholds during search, then select robust regions;
- condition parameters on inferred state and uncertainty;
- replace thresholds with predicted time-to-contact or reachability tests.

### 4.4 Long-horizon sparse objectives defeat greedy repair

Venture, Pitfall, H.E.R.O., and Bank Heist require sequences whose value appears
many decisions later. Intermediate moves may reduce short-term survival or
score. A local code edit has poor credit assignment: if a late outcome changes,
which of dozens of thresholds caused it?

Hierarchical options solve part of this. The learner should represent skills
with initiation conditions, termination conditions, success probability,
duration distribution, and expected outcomes. A topological planner can then
choose among “enter room,” “cross timed pit,” “collect diver,” or “escape bank
dead end” rather than reason over raw actions for thousands of steps.

### 4.5 Reactive collision avoidance is insufficient in dynamic crowds

Seaquest, Beam Rider, River Raid, and Bank Heist are multi-agent prediction
problems. A hazard outside a fixed box can enter during a committed maneuver.
Widening the box eventually suppresses all productive actions. This explains
the observed safety/productivity wall.

The required state includes multi-object tracks and velocity distributions.
The required decision mechanism is predictive: enumerate candidate trajectories
or options, propagate the tracked objects, and estimate collision probability
over the entire maneuver. A learned value function can cover interactions beyond
the explicit horizon.

### 4.6 Exact palette rules are efficient but brittle

Atari's stable colors make exact RGB rules a strong bootstrap. They are also a
trap: sprite animation, overlap, flashing, later levels, and shared colors break
identity. Exact palettes should propose components, not decide semantics alone.
Temporal continuity, shape, motion, context, and uncertainty should contribute.

### 4.7 Scene counters are memory, but not the right abstraction

Pitfall's surface-scene count successfully recovers hazards that are invisible
while closed. This proves long-term memory is essential. Yet a numeric scene ID
does not generalize to route deviations, deaths, alternate paths, or new maps.
A topological map keyed by visual place recognition, with uncertain edges and
local phase models, would retain the benefit without binding behavior to one
trajectory index.

### 4.8 Open-loop macros are concise but fragile

H.E.R.O.'s reproducible macro policy is an impressive discovery artifact. It
also illustrates the boundary. Macros encode one trajectory through known
rooms. They do not expose why a route works, adapt its duration to observed
progress, or transfer to a new obstacle. Every macro should be converted into a
closed-loop option whose progress is defined visually.

## 5. Are these struggles inherent to code policies?

Not to code in general. They are inherent to a narrower class: deterministic,
hand-structured, threshold-heavy programs whose only trainable state is a set of
constants and whose memory is a collection of counters.

Code can express all of the machinery needed here:

- Bayesian filters and particle beliefs;
- recurrent learned encoders;
- object trackers;
- probabilistic dynamics ensembles;
- model-predictive control;
- Monte Carlo tree search over learned models;
- hierarchical options;
- neural value functions and residual policies;
- robust optimization and online adaptation.

The advantage of code policies is inspectability, compositionality, explicit
safety constraints, easy regression testing, and the ability to combine strong
priors with small amounts of data. Their disadvantage is that structural search
is discrete and credit assignment through arbitrary source edits is weak.

The productive target is therefore a **hybrid policy program**:

```text
RGB frames
  -> learned/calibrated object and place beliefs
  -> explicit belief state and topological/task memory
  -> learned probabilistic local dynamics
  -> interpretable options and constraints
  -> planner / value-guided selector
  -> action
```

The final policy can remain readable. What must change is how its latent state,
models, parameters, and options are learned.

## 6. Changes that a prompt can realistically cause

Prompt changes are valuable when they alter the agent's allocation of attention
and experiments. They are not substitutes for algorithms.

### 6.1 Add operational plateau triggers

The current prompt says to reconsider the representation when progress stalls,
but “stalls” is subjective. Make it executable:

- after three failed local variants or less than a meaningful return gain over
  a declared experiment budget, stop tuning that family;
- write a bottleneck statement separating perception, state estimation,
  dynamics, planning, objective, and policy-class hypotheses;
- propose at least three materially different representations or policy classes;
- allocate one cheap discriminating experiment to each before resuming local
  optimization.

This would have curtailed long threshold sequences in Pitfall, River Raid, and
Bank Heist.

### 6.2 Require uncertainty to be explicit

Ask the agent to record for every key inferred quantity:

- observation source;
- estimate or range;
- confidence;
- conditions under which it changes;
- downstream decisions that depend on it;
- a calibration test.

This changes “lane change takes four steps” into a distribution conditioned on
starting state and sticky action. It also exposes when a threshold is based on
one trajectory.

### 6.3 Require closed-loop abstractions

When a macro succeeds, instruct the agent to attempt to express it as:

- initiation condition;
- visual progress variable;
- feedback controller;
- termination/success/failure condition;
- duration and outcome distribution.

Fixed schedules may remain as bootstrap evidence, but new work should target a
closed-loop option.

### 6.4 Separate four archives, not two

The current robust-incumbent/capability-frontier distinction is useful but
insufficient. Ask for:

1. deployable return incumbent;
2. safest incumbent;
3. capability/coverage frontier;
4. structurally diverse experimental candidates.

Without the fourth archive, a new policy class is discarded before it is
competitive.

### 6.5 Make causal experiments the default

For each proposed edit, require a prediction:

- which failure cluster should change;
- what internal observable should move;
- what outcome would falsify the hypothesis;
- whether the edit is local or should generalize.

This discourages edits whose only justification is “try a slightly larger
radius.”

### 6.6 Demand a representation audit before scene-specific exceptions

Scene-specific code should be allowed, especially during exploration, but the
agent should label it as memorization and ask whether a reusable latent concept
could replace it. After two similar exceptions, it should test a shared
abstraction.

### 6.7 A compact prompt addendum

The following addition is likely useful without over-specifying the solution:

> Treat policy development as learning a compact predictive state, not only as
> repairing source code. Maintain explicit uncertainty about perception,
> dynamics, latent phase, and action execution. Prefer closed-loop skills with
> observable progress and termination conditions over fixed action schedules.
> If three local variants fail or gains remain small relative to the target,
> freeze that branch and compare materially different state representations,
> policy classes, or learning mechanisms using cheap discriminating experiments.
> Preserve a return incumbent, a safety incumbent, a capability frontier, and
> structurally diverse exploratory branches. A scene-specific exception is
> acceptable as evidence, but repeated exceptions should trigger an attempt to
> learn the shared predictive concept. Record each important hypothesis with a
> predicted behavioral change and a falsification test.

This addendum should improve discipline. It will not create tracking, learned
dynamics, replay, or option search unless the workspace makes them cheap to use.

## 7. Changes that require framework support

### 7.1 A typed episodic memory store

Every run should write a common schema containing:

- frame references or compressed observations;
- requested action;
- reward and outcome;
- policy version/configuration;
- inferred objects and confidence;
- inferred avatar state and uncertainty;
- mode/place/option state;
- policy decision explanation or selected candidate values;
- detected events: death, reward, stall, transition, missed target;
- parent experiment and seed.

An index should support queries by visual similarity, event, policy version,
room, option, and failure cluster. `MEMORY.md` then stores conclusions and
strategy, while the database stores evidence.

### 7.2 Automatic counterexample mining

After each batch, compute and cluster:

- deaths by preceding visual/motion context;
- stalls by repeated frame or lack of progress;
- missed rewards;
- detector identity switches;
- prediction errors;
- option failures;
- regressions relative to the incumbent.

Present the LLM with a small set of representative counterexamples and cluster
frequencies rather than thousands of raw trace lines.

### 7.3 A standard temporal perception layer

Provide reusable primitives for:

- connected components with temporal association;
- optical flow and avatar displacement;
- track birth/death and identity confidence;
- sprite animation templates;
- background subtraction;
- place recognition;
- HUD smoothing;
- collision-box estimation from observed contacts;
- detector regression replay on stored frames.

The LLM may configure or extend these primitives, but should not rebuild them
from scratch in every game.

### 7.4 Belief state over action execution and dynamics

The framework should model sticky actions directly. Maintain particles or a
small discrete posterior over:

- previous actual action;
- velocity/momentum;
- current option phase;
- latent obstacle phase;
- object velocities and identities.

Update the posterior from observed motion. Policies can then optimize expected
return, collision probability, or a lower confidence bound rather than assuming
the requested action occurred.

### 7.5 Automated system identification

From controlled probes and ordinary trajectories, fit:

- displacement distributions per action and context;
- jump/turn/acceleration response;
- object velocity and spawn models;
- phase periods;
- collision likelihood;
- option duration and success models;
- reward/event predictors.

Use ensembles or Bayesian models so epistemic uncertainty remains visible. The
agent should be able to request “estimate the jump landing distribution here”
rather than manually inspect ten traces.

### 7.6 Learned local world models as a clone/restore substitute

Clone/restore is powerful because it supplies exact counterfactuals. In real
environments, the analogous tool must be learned. A practical hierarchy is:

1. object-centric kinematic model for near-term motion;
2. option-conditioned event model predicting collision, reward, transition,
   and termination;
3. learned latent video/world model only where object models are insufficient;
4. value model for outcomes beyond the reliable prediction horizon.

Use receding-horizon planning with model ensembles. Penalize candidates whose
predictions disagree strongly, and collect targeted real data in those states.

### 7.7 Hierarchical option discovery and a topological map

For navigation/puzzle games, store places and transitions rather than scene
numbers. Each edge is an option with:

- visual initiation region;
- feedback policy;
- termination detector;
- success probability and duration;
- reward and risk distribution;
- known failure modes.

Options can initially be extracted from successful macros, then generalized by
trajectory alignment and feedback learning. A planner can search the place graph
for new rewards and deliberately revisit uncertain edges.

### 7.8 Multi-object trajectory planning

For Seaquest, Beam Rider, River Raid, and Bank Heist, introduce a standard
candidate-trajectory evaluator:

- predict tracked object distributions for 20–60 steps;
- simulate avatar motion under sticky-action uncertainty;
- evaluate collision probability across the whole maneuver;
- include reward opportunity and escape feasibility;
- replan each step;
- bootstrap long-term choice with a learned value function.

This directly targets the safety/productivity wall that fixed danger boxes
cannot solve.

### 7.9 Joint robust parameter search

Once a structure is promising, hand off continuous parameters to an optimizer.
The optimizer should:

- evaluate vectors jointly, not one threshold at a time;
- use common random numbers on search seeds where appropriate;
- optimize a robust objective such as mean minus variance or a lower quantile;
- reserve fresh seeds for later evaluation;
- model failures and feasibility separately;
- return sensitivity and uncertainty, not only the best vector.

This keeps the LLM focused on representation and structure.

### 7.10 A real policy population

Represent every branch with parent, code/config hash, representation family,
capabilities, score distribution, failure clusters, and cost. Allocate budget
using a portfolio criterion that rewards:

- end-to-end return;
- new state/room coverage;
- solved failure clusters;
- structural diversity;
- uncertainty reduction.

This is a natural place for MAP-Elites or quality-diversity search. It prevents
the safe incumbent from monopolizing exploration.

### 7.11 Offline regression and shadow evaluation

Before a live run, every proposed change should be replayed against stored
critical frames and trajectories for:

- perception changes;
- state-estimation consistency;
- chosen-action differences;
- predicted dynamics errors;
- old capability regressions.

Offline replay cannot validate counterfactual control, but it can cheaply catch
many representation regressions. Live end-to-end evaluation remains decisive.

### 7.12 Resource-aware agent tooling

The LLM should receive compact generated reports:

- score and coverage tables;
- representative failure clips;
- behavioral diffs between policies;
- parameter sensitivity plots;
- prediction calibration;
- branch genealogy;
- top unresolved uncertainty by expected value of information.

Avoid streaming giant diffs and traces into language context. This should make
autonomous sessions both cheaper and more strategically coherent.

## 8. A richer memory architecture

One `MEMORY.md` is not enough. The next workspace should expose multiple memory
types with distinct roles.

### 8.1 Working memory

Short current context: active bottleneck, current hypothesis, exact next
experiment, and termination conditions. This remains prose and should stay
small.

### 8.2 Semantic memory

A versioned world model: object types, colors/shapes, track statistics, places,
game modes, action effects, reward rules, and confidence. Every fact links back
to supporting episodes.

### 8.3 Episodic memory

Queryable trajectories, clips, events, failure clusters, and policy versions.
This is the empirical substrate, not a summary.

### 8.4 Procedural memory

Reusable options and controllers with explicit preconditions, progress signals,
termination, observed success rates, and known contexts.

### 8.5 Causal experiment memory

Hypothesis, intervention, predicted change, observed change, seeds, result, and
falsification status. This prevents parameter folklore.

### 8.6 Uncertainty memory

Calibration and posterior information for detectors, action effects, phase,
object motion, and option success. This tells the agent what it does not know.

### 8.7 Frontier/population memory

The return, safety, coverage, and structural-diversity archives. This prevents
one scalar incumbent from erasing valuable branches.

### 8.8 Regression memory

A compact suite of critical observations and expected invariants: player must
not be confused with lamp pixels; a death flash is not an active jet; a closed
pit remains in the map; a HUD flash does not reset inventory.

## 9. A proposed next-generation learning loop

### Phase 0: Contract and priors

Read the game description and interface. Generate a minimal prior over likely
entities, resources, objectives, hazards, and temporal dependencies. Treat this
as hypotheses, not truth.

### Phase 1: Diverse active probing

Run a small portfolio of action primitives and exploratory policies across
seeds. Optimize information and state coverage, not score alone. Fit initial
action response and temporal perception models.

### Phase 2: Representation tournament

Construct several candidate states, for example:

- object tracks only;
- object tracks plus short history;
- recurrent latent state;
- place graph plus local tracks;
- task-specific lane or corridor abstraction.

Evaluate them on prediction tasks: next avatar position, reward event, collision,
mode transition, and option outcome. Choose or ensemble based on predictive
quality, not aesthetic preference.

### Phase 3: Policy-class tournament

Run cheap versions of materially different classes:

- reactive/rule baseline;
- model-predictive controller;
- hierarchical option planner;
- learned value or Q residual;
- recurrent policy;
- program search over a typed controller DSL.

The goal is to identify which class converts the representation into end-to-end
progress. Do this before hundreds of local edits accumulate.

### Phase 4: Counterexample-guided improvement

For the leading portfolio:

1. run batches under target dynamics;
2. cluster deaths, stalls, misses, and prediction errors;
3. select the cluster with highest expected return impact;
4. determine whether its cause is perception, belief, model, option, planner,
   or objective;
5. generate structural and numeric candidates;
6. use offline replay and bounded live experiments;
7. promote on end-to-end evidence while preserving diverse frontiers.

This retains the strongest behavior of the current agentic workflow but makes
its intermediate products reusable and measurable.

### Phase 5: Robust evaluation and distillation

Freeze the candidate, evaluate on fresh seeds, analyze tail risk, then distill
the learned machinery into the smallest interpretable deployable program that
preserves performance. Formalization belongs here, after capability exists.

## 10. Environment-specific implications

### Asterix

Keep the current lane planner as the success template. Future framework work
should be judged partly by whether it can rediscover this abstraction without
hard-coding lanes. A learned object tracker and transition fitter should recover
the same sufficient state.

### Seaquest

The next step is not another safety margin. Build tracked enemy trajectories,
a distribution over round-trip outcomes, and an option-level planner for diver
collection and surfacing. Use a value model to decide when expected delivery
gain justifies risk. Maintain a separate safe fallback, but do not let it define
the exploration objective.

### Beam Rider and River Raid

Both need temporal threat prediction and time-to-contact, not wider single-frame
boxes. Fit enemy velocity and avatar control models, then plan short candidate
trajectories. Bonus-life/rejuvenator and fuel behaviors should be options whose
approach risk is evaluated over the entire maneuver.

### Bank Heist

Replace repeated pixel BFS with a junction graph, police heading beliefs, mine
locations/fuse timers, and non-reversing circuit options. Model bank collection
as a temporally extended action with a dangerous freeze, not an instantaneous
goal. The planner should reason about escape feasibility before entering.

### H.E.R.O. and Venture

Convert successful macros into visual feedback options and build a place graph.
Use successful routes as demonstrations for option learning. Novel rooms should
trigger local model learning or short-sequence planning rather than another
global episode macro.

### Pitfall

The current policy is a rich dataset generator. Distill its 54-scene experience
into obstacle/place types, crossing options, and phase models. Replace scene
indices with visual place recognition and reachable-set reasoning. Fit jump and
vine-catch landing distributions under sticky actions. A graph planner should
choose routes and treasure goals; a local belief-space controller should execute
crossings. Continuing to add scene numbers is unlikely to approach 70,000.

## 11. Prioritized implementation roadmap

### Priority 0: make the existing workflow computationally cumulative

1. Define the typed trajectory/event schema and artifact index.
2. Add automatic death, stall, reward, transition, and detector-error mining.
3. Add reusable multi-frame player/object tracking with confidence.
4. Add policy genealogy and four frontier archives.
5. Add offline behavioral regression over critical observations.
6. Update the prompt with operational plateau and uncertainty rules.

These changes are relatively modest and should immediately reduce repeated
manual rediscovery.

### Priority 1: add temporal learning and closed-loop skills

1. Fit action-response and object-motion distributions.
2. Maintain a belief over actual action, velocity, phase, and object identity.
3. Extract successful macros into feedback options.
4. Build visual place graphs for navigation games.
5. Add short-horizon object-centric trajectory planning.
6. Add joint robust parameter optimization.

This is the minimum plausible step for Seaquest, River Raid, Beam Rider, Bank
Heist, and Pitfall.

### Priority 2: add learned prediction and residual policies

1. Train option-conditioned event/world-model ensembles from stored episodes.
2. Learn value functions for outcomes beyond the model horizon.
3. Allow a learned residual to override or rank code-policy actions.
4. Use active learning to target high-disagreement states.
5. Distill successful hybrids back into interpretable programs where possible.

## 12. How to tell whether the redesign is working

Do not judge only by final score after one session. Track:

- rate of new state/room/level coverage;
- fraction of failures assigned to recurring clusters;
- predictive calibration of avatar and hazard motion;
- option success probability on held-out encounters;
- number of scene-specific exceptions per solved regime;
- return gain per environment interaction and per wall-clock hour;
- transfer of learned primitives across seeds and visually related rooms;
- survival-adjusted reward rate, not survival alone;
- diversity and longevity of policy classes in the archive;
- held-out mean, median, lower quantile, and catastrophic-failure rate.

A particularly important signal is **compression**: as more regimes are solved,
the number of concepts should grow more slowly than the number of encountered
screens. If each new screen requires a new constant and branch, the system is
memorizing rather than learning.

## Conclusion

The experiments provide strong evidence for the original premise: modern
coding agents can autonomously discover meaningful policy structure from game
descriptions and interaction. Asterix is a major positive result, and the other
games contain genuine autonomous discoveries—notably visual trackers, route
planners, phase synchronizers, and capability frontiers.

They also show that the current substrate is biased toward an LLM repeatedly
repairing deterministic source code. That is enough when the environment admits
a compact, easily inferred predictive state. It is not enough for partially
observable, stochastic, multi-agent, long-horizon games with sparse reward.

The next scientific question should therefore be sharper than “can the prompt
make Codex try harder?” It should be:

> Can an agent autonomously construct and revise a compact probabilistic state,
> reusable closed-loop skills, and a learned local model, while using source
> code as an interpretable deployment representation rather than as its only
> memory and learning substrate?

That redesign preserves what worked in Asterix—the agent's semantic priors,
causal debugging, and ability to invent structure—while supplying the temporal,
statistical, and search machinery that the weak environments repeatedly
required.
