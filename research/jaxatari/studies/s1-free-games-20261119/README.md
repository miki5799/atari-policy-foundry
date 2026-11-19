# S1 free-tools learners for Frostbite, Donkey Kong and King Kong

Extends S1 block one to three more games, free-tools arm only (no policy-tests
cells), with one Codex reference learner and one custom learner per game. The
custom Frostbite learner runs in the
[custom S1/S2 study](../custom-s1-s2-20261118/README.md)
(`custom-s1-b1-frostbite-free-20261118-a01`); this queue adds its Codex
reference and both learners for Donkey Kong and King Kong:

| Order | Run ID | Backend | Package |
|---|---|---|---|
| 1 | `s1-b1-frostbite-free-20261119-a01` | Codex 0.160 | `s1-s2-20261116` (`dce3c480`), as the Codex S1/S2 reference |
| 2 | `custom-s1-b1-donkeykong-free-20261119-a01` | custom `codex-0.160` | `custom-s1-s2-20261118-r3` (`c2b31776`) |
| 3 | `s1-b1-donkeykong-free-20261119-a01` | Codex 0.160 | `s1-s2-20261116` |
| 4 | `custom-s1-b1-kingkong-free-20261119-a01` | custom `codex-0.160` | `custom-s1-s2-20261118-r3` |
| 5 | `s1-b1-kingkong-free-20261119-a01` | Codex 0.160 | `s1-s2-20261116` |

Every cell has the S1 free-tools contract of
[`interactive-access-20261116`](../interactive-access-20261116/README.md):
free tools, synchronous tests, trajectory feedback, episode return,
`gpt-6.1-sol` with `xhigh`, 7,200 s and 1,000,000 native learning frames. Per
game, the Codex and custom contracts differ only in the backend fields
(checked with `inspect` before launch). Each frozen policy gets 20 fresh
evaluation starts on a GitHub-hosted `ubuntu-24.04` runner right after its
learner (`eval.json`, package `mod-transfer-remote-20261117`). Neither game has
an earlier S1 run, so each cell is a single exploratory learner.

After these five, the queue runs eight exploratory `classic` learners (free
tools plus checkpoints: clone, restore, release), one custom and one Codex
reference per game: first the four custom learners, then the four Codex
references, each in the order Frostbite, Seaquest, Donkey Kong, King Kong. Run IDs are `custom-classic-<game>-20261119-aNN` and
`classic-<game>-20261119-aNN`, with the same packages as above. Each `classic`
contract equals the game's free-tools contract except for `tools`.

The queue runs with [`tools/study_queue.py`](../../../../tools/study_queue.py)
from this folder's `plan.json`: at most two learners at once, counting other
queues through the shared run slots (`.local/jaxatari/operations.json`:
`max_parallel_runs: 2`), started at least two minutes apart. A usage-limit stop
pauses it until the reset and the cell is retried; other learner ends are
recorded and it moves on. Codex and custom learners share the ChatGPT plan
allowance. Progress and logs live in `.runs/_studies/s1-free-games-20261119/`.
