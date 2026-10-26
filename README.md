# Atari Policy Foundry

**Learning executable game policies through experiments, models and code.**

Start in the repository's main directory on `main`. Read
[PROJECT_STATE.md](PROJECT_STATE.md) for current decisions and
[AGENT_START.md](AGENT_START.md) for the task-specific route. The common local
starter lists the exact installed implementations without starting a run:

```sh
python3 tools/run_scaffold.py --list
python3 tools/run_scaffold.py run inspect configs/runs/seaquest-rollout.json
```

The [run-storage guide](docs/RUN_STORAGE.md) covers all supported families and
the shared `.runs/` evidence store. The current common research implementation
lives on main; the starter dispatches to exact clean installed pins. Start with
[the small run configuration and separate evaluation protocols](docs/RUN_CONFIGURATION.md).
Their execution routes await installation and qualification; inspection works locally.
The [paper profiles](docs/PAPER_SCAFFOLDS.md) are additional research procedures.
Historical foundries remain separate.

An agent observes a game, proposes a policy, probes its mistakes and revises its
Python code. This research explores how far that loop can go with a limited
interaction budget, and where the simulator or evaluation contract changes the
answer.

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
| [Method](docs/METHOD.md) | The learning loop, observation boundary and scaffold variants |
| [Implementation snapshots](implementations/README.md) | Two small, pinned source selections for code review |
| [Research lineage](docs/RESEARCH_LINEAGE.md) | Foundry scope, historical method studies and selected material formerly stored in NUDGE |
| [Manuscript drafts](paper/README.md) | Proposed method and retrospective case studies, with their original limits |
| [History & provenance](archive/README.md) | Preserved branches, original evidence and the scope of this cleanup |
| [Working together](CONTRIBUTING.md) | Shared branch roles, local execution and publishing research artifacts |

This repository concerns **coding-agent discovery of executable Atari policies**.
NUDGE's neuro-symbolic repair experiments and `symbolic-ce-repair` remain
independent projects. The [selected historical imports](archive/nudge-foundry/README.md)
preserve Foundry-related author material with exact source manifests.

`main` is the same coordination and overview branch locally and on GitHub.
[PROJECT_STATE.md](PROJECT_STATE.md) records current routing and decisions;
[BRANCHES.md](BRANCHES.md) maps the implementation and historical branches.
Experiments run on the designated local research machine. Other environments
can review code, propose changes and inspect the [retained run artifacts](results/runs/README.md).

These result previews retain their dated selection criteria. Current studies,
scientific limits and decisions are recorded in [PROJECT_STATE.md](PROJECT_STATE.md).
