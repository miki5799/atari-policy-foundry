# Method

**The learned artifact is executable policy code.** A language-model agent uses
an interaction budget to inspect trajectories, construct explanations and revise
a Python policy. We study the discovery process and the resulting behaviour.

<p align="center">
  <img src="../assets/previews/frostbite.gif" width="130" alt="Illustrative Frostbite game animation" />
  <img src="../assets/previews/seaquest.gif" width="130" alt="Illustrative Seaquest game animation" />
  <img src="../assets/previews/mspacman.gif" width="130" alt="Illustrative Ms. Pac-Man game animation" />
</p>

*Game illustrations from [JAXAtari](../assets/previews/README.md), not learned
policy replays.*

[Historical explanatory figures](../archive/nudge-foundry/figures/README.md)
show object observations, a stored world model and program behavior from the
earlier ALE/OCAtari work, with their original contracts and reading limits.

| Learning | Final evaluation |
|---|---|
| Public object observations, experimental tools and reusable development seeds | Frozen selected policy on its recorded final panel |
| Agent can edit its policy and permitted tools | Policy receives the specified observation/action interface |
| Failed experiments remain part of the run | Natural endings, horizon limits, errors and cancellations stay distinct |

An independently started learner receives a fresh, sanitised capsule. A
continuation inherits artifacts from its parent and answers a different question.
Shared main is coordinator material; it must never be passed into
an independent learner as prior knowledge.

## Two review snapshots

| Variant | Idea | Recorded learning caps |
|---|---|---|
| System identification v4.1.2-20M | Optional predictive models, public tests and policy revision | 2 hours / 20 million charged native frames |
| Baseline A3.2 | A simpler experimental starting point with its own context contract | 2 hours / 1 million charged native frames |

Both copies retain their original relative source paths inside
[implementations](../implementations/README.md). Their budgets and startup
contracts differ. Their historical outcomes provide context, not a causal
estimate of scaffold effectiveness. A frame cap is an upper bound, not the
amount every learner actually used.

## What the figures measure

Each dot is a recorded episode return. The selected preview uses a separate
score scale for each game and reports episode counts alongside the median.
Twenty seeds describe variation for one frozen policy; they are not twenty
independent learning replicates. Deterministic trajectories can repeat across
seeds, especially Kangaroo under the recorded no-sticky/no-startup-NOOP contract.

JAXAtari is a reimplementation of Atari mechanics. Its object sensors and game
dynamics can differ from ALE. Simulator corrections can change scores without
changing policy code. The corrected Frostbite result and Montezuma transfer
diagnostics illustrate why simulator identity belongs beside the result.

## Towards the paper

The final protocol should fix the cohort and selection rule before evaluation,
match observations, budgets and runtime conditions, include independent learner
replicates, and report all failures and horizon-limited outcomes. Cross-environment
claims require their own fidelity evidence. These steps remain future work.
