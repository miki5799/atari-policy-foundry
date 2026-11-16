# Atari Policy Foundry

**Learning executable game policies through experiments, models and code.**

A coding agent develops an executable Python policy by probing an Atari game,
forming explanations and revising its code. We study how the tools, feedback and
interaction budget shape that process and how the resulting policy performs under
separate evaluation. JAXAtari and historical ALE/OCAtari results retain their own
simulator and observation contracts.

Start with [current project state](PROJECT_STATE.md) and
[working together](CONTRIBUTING.md). The [framework guide](docs/framework/README.md)
describes the redesign in this source tree. Install with `uv sync --locked` and
a one-time sprite installation ([setup](docs/SETUP.md)). The normal launcher uses
committed local `main`; see [run storage](docs/RUN_STORAGE.md) for source selection.

> **Retained overview snapshot · 13 October 2026.** Results are exploratory placeholders
> for the final scientific protocols. The figures describe retained runs;
> they do not establish a controlled comparison or ALE benchmark performance.

The selected results retain their **8 October snapshot**. Historical ALE/OCAtari
case studies and the later JAXAtari experiments have different contracts.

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
| [Implementation snapshots](implementations/README.md) | Two small, pinned source selections for code review |
| [Manuscript drafts](paper/README.md) | Proposed method and retrospective case studies, with their original limits |
| [History & provenance](archive/README.md) | Dated October export manifests and what was removed from the branch set on 15 November |

This repository concerns **coding-agent discovery of executable Atari policies**.
NUDGE's neuro-symbolic repair experiments and `symbolic-ce-repair` remain
independent projects. Selected Foundry-related author material once imported from NUDGE remains
available at [published main `32f24def`](https://github.com/miki5799/atari-policy-foundry/tree/32f24def43c638ed712a70247b07219a3529e55c/archive/nudge-foundry).

The preview reports variation across episodes of each frozen policy. Its episode
counts do not measure independent learner replication. The
[recorded run artifacts](results/runs/README.md) carry the original source and
evaluation details.
