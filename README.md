# Atari Policy Foundry

**Learning executable game policies through experiments, models and code.**

An agent observes a game, proposes a policy, probes its mistakes and revises its
Python code. This research explores how far that loop can go with a limited
interaction budget, and where the simulator or evaluation contract changes the
answer.

> **Supervisor preview · 8 October 2026.** Results are exploratory placeholders
> for the final scientific protocols. The figures describe retained runs;
> they do not establish a controlled comparison or ALE benchmark performance.

```mermaid
flowchart LR
    O["Observe objects"] --> M["Form a model"]
    M --> P["Write a policy"]
    P --> E["Experiment"]
    E --> M
    P --> F["Freeze code"]
    F --> V["Evaluate separately"]
```

![Six preliminary game results, with separate score scales and evaluation qualifications](assets/results/cohort.png)

The preview selects the latest completed **v4.1.2-20M / Sol 6.1** run per game,
by date rather than score. Five games have 20 natural endings each. Kangaroo has
one retained horizon-limited episode; Frostbite uses a corrected environment and
replays its original panel. Scores across games use different scales.

| Start here | What it contains |
|---|---|
| [Results](results/README.md) | Episode distributions, six game pages, complete central-run inventory and qualifications |
| [Method](docs/METHOD.md) | The learning loop, observation boundary and scaffold variants |
| [Implementation snapshots](implementations/README.md) | Two small, pinned source selections for code review |
| [History & provenance](archive/README.md) | Preserved branches, original evidence and the scope of this cleanup |

The next scientific milestone is a fixed protocol with independent replicates,
matched conditions and explicit simulator-fidelity checks. This first release
prioritises a clear, inspectable account of the work already done.
