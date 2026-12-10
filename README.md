<div align="center">

# Atari Policy Foundry

**Coding agents write executable game policies. We study what helps them.**

[Thesis project page](https://miki5799.github.io/atari-policy-foundry/) · [Run dataset](https://huggingface.co/datasets/miki5799/jaxatari-run-histories)

<img src="docs/assets/gameplay.gif" width="100%" alt="Learned policies playing five Atari games">

</div>

A coding agent gets a game, a budget and a set of tools. It experiments, forms
explanations of how the game works and writes a policy as plain Python code. The
code is then frozen and plays on its own, without a language model.

Atari Policy Foundry is the framework for running these experiments on
[JAXAtari](https://github.com/k4ntz/JAXAtari). It asks how tools, information,
feedback and budget shape what the agent discovers, and how the resulting policy
performs under independent evaluation.

## How it works

![One contract defines the experiment. During learning, a coding agent works through a broker that permits operations and charges every game frame. Its policy is frozen and then scored in separate episodes.](docs/assets/method.svg)

- **One contract per run** fixes the experimental conditions: what the agent is
  told, what it may do and what it may spend.
- **Learning** happens in an isolated workspace. Every interaction with the game
  goes through a broker, which charges it against the budget.
- **Evaluation** is a separate step: the frozen policy plays fresh starts in a
  sandboxed process.

## Installation

You need Git, [uv](https://docs.astral.sh/uv/) and Python 3.12. Policies run in an
operating-system sandbox, available on macOS and x86-64 Linux. Learning runs have
so far been used on macOS only.

```sh
git clone https://github.com/miki5799/atari-policy-foundry.git
cd atari-policy-foundry
uv sync --locked
scripts/setup.sh seaquest
```

`setup.sh` installs the game sprites (it asks whether you own the original ROMs),
installs the pinned Codex CLI for learners, creates the run registry and checks
the result. See
[setup](docs/SETUP.md) for details and troubleshooting.

## Run an experiment

Experiments are small JSON files in [`configs/runs/`](configs/runs). Look at the
resolved conditions first; this starts nothing:

```sh
.venv/bin/python tools/run.py inspect configs/runs/seaquest-free.json
```

Each installation keeps its own [registry](docs/RUN_STORAGE.md#registry-and-directory)
of run IDs and seeds. The learner calls a paid model and uses the Codex login in
`~/.codex` (or `CODEX_HOME`). By default it may take two hours and one million
game frames:

```sh
.venv/bin/python tools/run.py start configs/runs/seaquest-free.json --evaluation-runner local
```

A completed run is followed by an evaluation on 20 fresh starts. Without
`--evaluation-runner local` it plays on a
[GitHub-hosted runner](docs/SETUP.md#remote-evaluation-github-actions).

## Documentation

| Reader's question | Guide |
|---|---|
| What can a learner do, and how is its policy scored? | [Framework guide](docs/framework/README.md) |
| How do I configure a machine or run an evaluation remotely? | [Setup](docs/SETUP.md) |
| Which code and seeds did a run use, and where are its files? | [Run storage](docs/RUN_STORAGE.md) |
| Where are the study contracts, analyses and exploratory results? | [Research records](research/README.md) and [October results](results/README.md) |
| Where do I make and test a change? | [Contributing](CONTRIBUTING.md) |

## Citation

If you use this repository, please cite it (see also [CITATION.cff](CITATION.cff)):

```bibtex
@software{hailu2026atari,
  author  = {Hailu, Mikael},
  title   = {Atari Policy Foundry},
  version = {0.1.0},
  year    = {2026},
  url     = {https://github.com/miki5799/atari-policy-foundry}
}
```

## License

The original code and documentation are released under the [MIT License](LICENSE).
Third-party material keeps its own terms, and the license does not cover the
depicted games; see [NOTICE](NOTICE.md).
