<div align="center">

# Atari Policy Foundry

**Coding agents write executable game policies. We study what helps them.**

<img src="docs/assets/gameplay.gif" width="100%" alt="Learned policies playing five Atari games">

</div>

A coding agent gets a game, a budget and a set of tools. It experiments, forms
explanations of how the game works and writes a policy as plain Python code. The
code is then frozen and plays on its own, without a language model.

Atari Policy Foundry is the framework for running these experiments on
[JAXAtari](https://github.com/k4ntz/JAXAtari). It asks how tools, information,
feedback and budget shape what the agent discovers, and how the resulting policy
performs under independent evaluation.

## What the first runs show

These are exploratory runs from November 2026: mostly one learner per condition,
with `gpt-6.1-sol` unless stated, two hours and one million game frames (about 4.6 hours of
play at 60 frames per second). Every number is the mean return of one frozen
policy on 20 fresh starts (19 for one Seaquest policy) that it never saw while learning. The figures are drawn
by [`tools/readme_figures.py`](tools/readme_figures.py), which lists every run
shown.

### Plain code plays these games well

![Fresh-start means of 39 frozen policies in five games, on a log scale. Seaquest policies range from 40k to 283k, Frostbite from 158k to 338k, Ms. Pac-Man from 1.5k to 11k, King Kong from 1.1k to 1.5k and Donkey Kong from 10k to 90k. Reference ticks for random play, human testers and DQN come from the original Atari emulator.](docs/assets/landing.svg)

Seaquest policies reach 40,000 to 283,000 points and Frostbite policies 158,000 to
338,000. The human references are 42,055 and 4,335. Most Ms. Pac-Man policies land
between 5,500 and 11,200, around the human 6,952. Evaluation follows the usual Atari protocol (up to 30
no-op starts, a 30-minute cap of 108,000 frames), but the games run in
[JAXAtari](https://github.com/k4ntz/JAXAtari), not in the Arcade Learning
Environment the references come from. The learner also reads objects instead of
pixels and brings what its model already knows about these games. The references
give a scale, not a ranking. Some Frostbite episodes reach the time cap, so those
means are lower bounds.

### A policy is an explanation you can read

A frozen policy is a short Python file. Its rules state what the learner believes
about the game. Here is an excerpt from the strongest Seaquest policy
(`custom-s1-b1-seaquest-tests-20261118-a01`, mean 283,446):

```python
if carried >= 6 or (0 < carried and oxygen < 9):
    self.surfacing = True
if y <= 46 and oxygen >= 64:
    self.surfacing = False
if y <= 46 and (oxygen < 64 or self.surfacing):
    return 1
...
if self.surfacing:
    patrol = next((e for e in enemies if e['c']=='SurfaceSubmarine'),None)
    if patrol:
        # Refilling and unloading take up to ninety decisions.
        # Land behind a patrol or far enough ahead to finish first.
        landing_time = (y-46)/4
        sx = patrol['x'] + patrol['vx']*landing_time
        tx = 134 if sx < 110 else 21
```

The policy surfaces with six divers, or with any diver once oxygen runs low. It
waits at the surface until the tank is full and times its landing around the
surface patrol. Below this excerpt, it estimates enemy speeds while it plays and
searches eight steps ahead for a path between enemy lanes. There are no learned
weights: the rules are mechanics that the learner tested and wrote down.

### Learners differ as much as most conditions do

![Score ratios for matched pairs of learners that differ in one condition, on a log scale. A shaded band marks the 3.6-fold gap between two Seaquest learners under one contract. Scalar feedback is lower in all four pairs, between 0.22 and 0.78. The cheaper gpt-6-luna model scores about 1/500 of gpt-6.1-sol. Interactive sessions, checkpoints and a shell show no consistent direction.](docs/assets/changes.svg)

Each mark compares two learners whose contracts differ in exactly one condition.
Two Seaquest learners under the same contract differed by up to 3.6 times
(shaded), so a
single pair can show a large gap by chance alone. Measured against that spread:

- **The model matters most.** The cheaper `gpt-6-luna` reached about 1/500 of
  `gpt-6.1-sol`. `gpt-6.2-sol` scored lower than `gpt-6.1-sol` in both pairs, but
  inside the band.
- **Feedback is the clearest signal among the conditions.** Learners that saw
  only a test's total score, instead of its trajectories, did worse in all four
  pairs (0.22 to 0.78 times the score). Two of the four pairs are inside the band.
- **Interactive sessions, checkpoints and a shell** show no consistent direction
  so far.

This is why the learner, not the episode, is the unit of replication. The
[interactive access study](research/jaxatari/studies/interactive-access-20261116/README.md)
runs four independent learners per arm and game, and these single pairs only
suggest where to look.

### Changing the game shows what a policy assumed

![Score ratios of frozen policies on modified games versus the original game. Ms. Pac-Man policies keep 42 to 108 percent when the game starts in its second or third maze and score 1.2 to 5.3 times more when ghosts move at random. Frostbite policies lose little when the bear appears from level 1. When the ice rows are lined up off-centre, three of four drop to about a tenth and one scores 1.2 times more.](docs/assets/modified-games.svg)

A frozen policy can also play variants of its game that the learner never saw,
through [JAXAtari's game modifications](https://github.com/k4ntz/JAXAtari). The
Ms. Pac-Man policies all build their maze map from the walls they observe. When the game starts in its second or third maze, they keep 42 % to
108 % of their score. When ghosts move at random instead of chasing or scattering,
all eight score more, up to 5.3 times. Frostbite policies plan jumps from the
predicted motion of the ice floes. A bear from level 1 on costs them little within
the time cap. When the ice rows are lined up off-centre, three of four fall to
about a tenth of their score, and one scores 1.2 times more.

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

| | |
|---|---|
| [Framework guide](docs/framework/README.md) (German) | Research conditions, tools, evaluation and code map |
| [Run storage](docs/RUN_STORAGE.md) | Where runs live and how they end |
| [October results](results/README.md) | Earlier exploratory results and their qualifications |
| [Project state](PROJECT_STATE.md) | What is open and in progress |
| [Contributing](CONTRIBUTING.md) | Development workflow |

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
