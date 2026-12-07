# October rollout policies under today's evaluation contract (reserved 7 December 2026)

Question: are today's lower policy-test scores a property of the learning
paradigm, or of the changed environment? October learners used `jaxatari` with no
startup NOOPs; today's learners and evaluations use `jaxtari-v1` with 0–30 NOOPs.
In Seaquest the December rollout replication on `jaxatari` matched October
(about 303K over six learners vs. 294K), while the October fixed0-rollout policy
fell from 521K to 14,654 on `jaxtari-v1`.

Each frozen October policy is evaluated unchanged, 800K-frame cap, 20 starts,
reserved at `fa3ad53a`. Nothing here is a learner run.

| Evaluation | Config | Seeds |
|---|---|---|
| Ms. Pac-Man `seedaccess` fixed0/broad8 × free/rollout | `mspacman-jaxtari-v1-noops.json` | shared panel `100009416..100009435` |
| same four policies | `mspacman-jaxatari-noops.json` (separates NOOPs from simulator) | same panel |
| Seaquest `seedaccess-…-broad8-rollout` | `current-fresh.json` | `100009436..100009455` |
| Frostbite `seedaccess-…-broad8-rollout` | `current-fresh.json` | `100009456..100009475` |
| King Kong `expdesign-…-rollout` | `current-fresh.json` | `100009476..100009495` |
| Donkey Kong `expdesign-…-rollout` | `current-fresh.json` | `100009496..100009515` |

Run directories are `.runs/<game>/<parent>-eval-jaxtari-v1-noops` and
`…-eval-jaxatari-noops`. Seaquest fixed0-rollout already has
`seedaccess-seaquest-fixed0-rollout-20261021-01-eval-jaxtari-v1` (14,653.5).

Reading: if the policies keep their October scores, the gap to today's learners
is real and a rollout replication under the current contract is the next step;
if they drop as Seaquest fixed0 did, October and current scores are not
comparable. Ms. Pac-Man November evaluations used a 108K-frame cap, which no
October Ms. Pac-Man or King Kong episode reached, so the cap does not explain
those gaps.
