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

## Result (8 December 2026)

Mean (median) bounded return over 20 starts, 800K cap. "October" is the
original score under the October contract.

| Policy | October | `jaxatari` + NOOPs | `jaxtari-v1` + NOOPs |
|---|---:|---:|---:|
| Ms. Pac-Man broad8-rollout | 24,340 | 24,758 (26,025) | 16,130 (16,035) |
| Ms. Pac-Man fixed0-rollout | 16,596 | 14,866 (16,070) | 9,814 (9,605) |
| Ms. Pac-Man broad8-free | 9,637 | 10,701 (9,290) | 5,829 (5,050) |
| Ms. Pac-Man fixed0-free | 9,964 | 12,375 (11,935) | 9,520 (9,150) |
| Seaquest broad8-rollout | 294,126 | – | 3,843 (2,050) |
| Frostbite broad8-rollout | 550,059 | – | 192,120 (4,270) |
| King Kong rollout | 2,721 | – | 2,082 (2,238) |
| Donkey Kong rollout | 981,900 | – | 49,450 (300) |

- NOOP starts alone leave Ms. Pac-Man scores within noise of October; the
  simulator change costs three of the four policies 35–46% (fixed0-free 23%).
- Seaquest: all 20 episodes reach the 800K cap with 180–27,990 points. The
  policy survives but stops scoring, as fixed0-rollout did on `jaxtari-v1`.
- Frostbite and Donkey Kong are bimodal: 7/20 Frostbite starts reach
  430–656K, the other 13 die within about 6K frames; one Donkey Kong start
  reproduces 981,900, the other 19 end at 300–500 within 2,822 frames.

October rollout scores therefore do not transfer to the current contract, and
they are not a baseline for today's learners. A rollout learner trained under
the current contract would decide whether the paradigm itself is ahead.
