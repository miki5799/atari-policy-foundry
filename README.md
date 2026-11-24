<div align="center">

# Atari Policy Foundry

**Coding agents write executable game policies. We study what helps them.**

<table>
<tr>
<td align="center"><img src="assets/replays/seaquest.gif" width="150" alt="A learned policy playing Seaquest"><br><b>Seaquest</b><br>88,720</td>
<td align="center"><img src="assets/replays/kangaroo.gif" width="150" alt="A learned policy playing Kangaroo"><br><b>Kangaroo</b><br>91,900</td>
<td align="center"><img src="assets/replays/frostbite.gif" width="150" alt="A learned policy playing Frostbite"><br><b>Frostbite</b><br>88,640</td>
<td align="center"><img src="assets/replays/donkeykong.gif" width="150" alt="A learned policy playing Donkey Kong"><br><b>Donkey Kong</b><br>66,200</td>
<td align="center"><img src="assets/replays/mspacman.gif" width="150" alt="A learned policy playing Ms. Pac-Man"><br><b>Ms. Pac-Man</b><br>13,560</td>
</tr>
</table>

<sub>Excerpts at 2× speed from frozen policies written by a coding agent, with the score of the whole
episode.<br>Single illustrative episodes from exploratory runs
(<a href="assets/replays/README.md">sources</a>).</sub>

</div>

A coding agent gets a game, a budget and a set of tools. It experiments, forms
explanations of how the game works and writes a policy as plain Python code. The
code is then frozen and plays on its own, without a language model.

Atari Policy Foundry is the framework for running these experiments on
[JAXAtari](https://github.com/k4ntz/JAXAtari). It asks how tools, information,
feedback and budget shape what the agent discovers, and how the resulting policy
performs under independent evaluation.

## How it works

![One contract defines the experiment. During learning, a coding agent works through a broker that permits operations and charges every game frame. Its policy is frozen and then scored in separate episodes.](assets/method.svg)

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
installs the pinned Codex CLI for learners and checks the result. See
[setup](docs/SETUP.md) for details and troubleshooting.

## Run an experiment

Experiments are small JSON files in [`configs/runs/`](configs/runs). Look at the
resolved conditions first; this starts nothing:

```sh
.venv/bin/python tools/run.py inspect configs/runs/seaquest-free.json
```

Runs start on an installation with a run registry, which holds run IDs and seeds
([run storage](docs/RUN_STORAGE.md#registry-and-directory)). It is local and not
part of a clone, and there is no command yet to create one; without it, starting
is refused. The learner calls a paid model and uses the Codex login in
`~/.codex` (or `CODEX_HOME`). By default it may take two hours and one million
game frames:

```sh
.venv/bin/python tools/run.py start configs/runs/seaquest-free.json --evaluation-runner local
```

A completed run is followed by an evaluation on 20 fresh starts. Without
`--evaluation-runner local` it plays on a
[GitHub-hosted runner](docs/SETUP.md#remote-evaluation-github-actions).

## Documentation

| | |
|---|---|
| [Framework guide](docs/framework/README.md) (German) | Research conditions, tools, evaluation and code map |
| [Run storage](docs/RUN_STORAGE.md) | Where runs live and how they end |
| [Results](results/README.md) | Exploratory results and their qualifications, snapshot of October 2026 |
| [Project state](PROJECT_STATE.md) | What is open and in progress |
| [Contributing](CONTRIBUTING.md) | Development workflow |

All results so far are exploratory. They are neither a controlled comparison nor
Atari benchmark scores.

## Citation

If you use this repository, please cite it (see also [CITATION.cff](CITATION.cff)):

```bibtex
@software{hailu2026atari,
  author = {Hailu, Mikael},
  title  = {Atari Policy Foundry},
  year   = {2026},
  url    = {https://github.com/miki5799/atari-policy-foundry}
}
```

## License

The original code and documentation are released under the [MIT License](LICENSE).
Third-party material keeps its own terms, and the license does not cover the
depicted games; see [NOTICE](NOTICE.md).
