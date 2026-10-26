# ALE reinforcement-learning high-score map

Compiled on **26 October 2026** by a **GPT-6-Luna research agent**, with parent review. The map covers all twenty games in our retained gameplay inventory. Scores are the highest published policy results located **among the surveyed sources**, not a certified exhaustive or current world leaderboard. Methods use different training amounts and evaluation contracts.

Human high scores below are **historical reported world records** from the inspected 2023 LBC table, except Donkey Kong's separately labelled community score. They are distinct from the professional-tester human references used for human-normalized score (HNS). Original record settings are not supplied in the historical table, so record comparisons are descriptive. These are Atari 2600/ALE titles; arcade-machine records are not substituted.

## Twenty-game map

Each linked score names its method or record source. Full candidate values, source table locations and available protocol details are in [scores.json](scores.json). ‘Outside suite’ means outside the standard 26-game Atari100K suite; it is not a zero score.

| Game | ALE policy score · method | Standard Atari100K score · method | Human high score reported in source | HNS human reference | HNS random reference |
|---|---:|---:|---:|---:|---:|
| Asterix | [999,999 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | [61,810 — EfficientZero V2](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf) | [1,000,000](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 8,503.3 | 210 |
| Bank Heist | [87,792.55 — MEME](https://arxiv.org/abs/2305.05239v1) | [1,316.7 — EfficientZero V2](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf) | [82,058](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 753.1 | 14.2 |
| Beam Rider | [457,321 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | Outside suite | [999,999](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 16,926.5 | 363.9 |
| Donkey Kong | Not verified | Outside suite | [302,500](https://www.jvgs.net/2600/top50.htm) (community) | No Atari57 reference | No Atari57 reference |
| Frostbite | [631,378.53 — MuZero](https://arxiv.org/abs/1911.08265) | [3,711.4 — PaMoRL](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf) | [454,830](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 4,334.7 | 65.2 |
| Gravitar | [20,875 — MEME](https://arxiv.org/abs/2305.05239v1) | Outside suite | [162,850](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 3,351.4 | 173 |
| H.E.R.O. | [199,880.6 — MEME](https://arxiv.org/abs/2305.05239v1) | [12,076.2 — PaMoRL](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf) | [1,000,000](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 30,826.4 | 1,027 |
| Kangaroo | [24,034.16 — Agent57](https://proceedings.mlr.press/v119/badia20a/badia20a-supp.pdf) | [6,614.7 — BBF](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf) | [1,424,600](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 3,035 | 52 |
| King Kong | Not verified | Outside suite | Not verified | No Atari57 reference | No Atari57 reference |
| Montezuma's Revenge | [1,731,645 — Go-Explore domain-knowledge robustified policy](https://adrien.ecoffet.com/files/go-explore-nature.pdf) | Outside suite | [1,000,000](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 4,753.3 | 0 |
| Ms. Pac-Man | [243,401.1 — MuZero](https://arxiv.org/abs/1911.08265) | [2,673 — STORM](https://papers.nips.cc/paper_files/paper/2023/file/5647763d4245b23e6a1cb0a8947b38c9-Paper-Conference.pdf) | [1,219,200](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 6,951.6 | 307.3 |
| Pitfall! | [102,571 — Go-Explore domain-knowledge robustified policy](https://adrien.ecoffet.com/files/go-explore-nature.pdf) | Outside suite | [114,000](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 6,463.7 | -229.4 |
| Pong | [21 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | [20.8 — EfficientZero V2](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf) | [21](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 14.6 | -20.7 |
| Private Eye | [100,798.9 — MEME](https://arxiv.org/abs/2305.05239v1) | [7,781 — STORM](https://papers.nips.cc/paper_files/paper/2023/file/5647763d4245b23e6a1cb0a8947b38c9-Paper-Conference.pdf) | [101,800](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 69,571.3 | 24.9 |
| River Raid | [323,417.18 — MuZero](https://arxiv.org/abs/1911.08265) | Outside suite | [1,000,000](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 17,118 | 1,338.5 |
| Road Runner | [999,999 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | [33,426.8 — BBF](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf) | [2,038,100](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 7,845 | 11.5 |
| Seaquest | [1,000,000 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | [1,974 — EfficientZero V2](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf) | [999,999](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 42,054.7 | 68.4 |
| Solaris | [44,199.93 — Agent57](https://proceedings.mlr.press/v119/badia20a/badia20a-supp.pdf) | Outside suite | [111,420](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 12,326.7 | 1,236.3 |
| Space Invaders | [159,999.6 — LBC-BM](https://arxiv.org/abs/2305.05239v1) | Outside suite | [621,535](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 1,668.7 | 148 |
| Venture | [2,859.83 — MEME](https://arxiv.org/abs/2305.05239v1) | Outside suite | [38,900](https://arxiv.org/abs/2305.05239v1) (historical HWR) | 1,187.5 | 0 |

## Budgets, evaluation and interpretation

**Atari100K counts training interactions:** 100,000 environment steps with repeat four correspond to 400,000 native game frames. This is separate from the number of frames allowed in an evaluation episode. The standard column excludes extra offline datasets and externally pretrained models. It uses original EfficientZero V2, STORM and PaMoRL tables plus the comparison baselines identified in the JSON; BBF values are reproduced in PaMoRL Appendix I, Table 9. EfficientZero V2's original Pong result is 20.8; the 2026 comparison reports it as 21, so the original value is retained.

The broad ALE column selects the highest eligible numeric policy result in the surveyed candidate tables. It includes learned-model planning (MuZero), and Go-Explore's evaluated robustified policies. Go-Explore restores simulator states during exploration/training; its evaluated neural policies do not restore states. Its exploration-archive scores are excluded. The game-specific domain-knowledge variant is labelled explicitly in the JSON.

| Method/regime | Training amount recorded in surveyed source | Evaluation frame cap | Selection/statistic qualification |
|---|---|---|---|
| Agent57 | Large-scale training; exact per-game budget not established here | 108,000 native frames / 30 simulated minutes | Maximum over training of a six-seed averaged 50-episode window; no sticky actions; repeat 4; initial NOOPs up to 30 |
| MuZero | 20B-frame large-data regime | 108,000 native frames | Original supplement Table S1; no sticky actions; 30 random initial NOOPs |
| LBC-BM | 1B-frame scale | Not established in inspected score table | LBC v1 Tables 7–8; missing evaluation/selection details remain unknown |
| MEME | 1B-frame scale in LBC's comparison | Not established for these entries | LBC v1 Table 8 reproduces these scores; the earlier 200M MEME series is a separate regime |
| Go-Explore, domain knowledge | Restore-assisted exploration followed by policy robustification | 400,000 native frames | Selected robustified policies, stochastic evaluation; sticky probability 0.25; separate from archive/search maxima |
| Standard Atari100K | 100K interactions / 400K native training frames | Method-specific; unknown where not verified | STORM: final checkpoints, five seeds, 20 evaluation episodes per checkpoint. Other methods' statistics remain source-specific |

A higher number across these regimes does not establish a controlled method advantage. The broad score column mixes source-specific checkpoint and averaging conventions; it is not a table of single-episode maxima or a common evaluation-frame experiment. Pitfall's displayed score and accumulated reward also require care because the displayed score starts at 2,000; human records and ALE returns are retained as their sources report them.

## Additional-data results reported with 100K online interactions

These are kept outside the standard Atari100K column because the methods use offline data, pretraining or hybrid training. Scores below are entries in the surveyed ACL 2026 comparison, not evidence of a 100K total-data budget or a harmonized evaluation protocol.

| Game | Additional-data score · method |
|---|---:|
| Asterix | [29,062 — MuZero Unplugged](https://aclanthology.org/2026.acl-long.528.pdf) |
| Bank Heist | [1,582 — RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf) |
| Frostbite | [4,264 — RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf) |
| H.E.R.O. | [17,645 — EDT](https://aclanthology.org/2026.acl-long.528.pdf) |
| Kangaroo | [8,970 — EDT](https://aclanthology.org/2026.acl-long.528.pdf) |
| Ms. Pac-Man | [5,024 — RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf) |
| Pong | [21 — RLPD-GX / EZ-V2](https://aclanthology.org/2026.acl-long.528.pdf) |
| Private Eye | [4,236 — RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf) |
| Road Runner | [46,240 — JOWA](https://aclanthology.org/2026.acl-long.528.pdf) |
| Seaquest | [7,245 — RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf) |

## Human references, gaps and sources

HNS uses `100 × (score − random) / (human reference − random)`. The human and random reference columns use the pinned [DeepMind DQN-Zoo reference set](https://github.com/google-deepmind/dqn_zoo/blob/359945dcb6f6a04f16e380b210c4f22b57681905/dqn_zoo/atari_data.py), with [retained provenance](../atari-paper-scores-20260928/references/SOURCES_REFERENCES.md). Human records never replace that denominator. Arithmetic normalization does not make different horizons, settings or simulator versions equivalent.

No qualifying aggregate ALE policy score was verified for **Donkey Kong or King Kong** in this bounded survey. They also have no standard Atari100K entry or Atari57 HNS pair. King Kong's human high score remains unverified. This does not assert that no result exists. Donkey Kong's 302,500 is a documented Atari 2600 community score, not an official world record. The record archive additionally lists Pitfall 114,000 and Private Eye 252,400 (Game 5); these setting-specific records remain separate in the JSON.

The survey includes Agent57, MuZero, Muesli, MEME, Beyond the Rainbow, LBC-BM, Go-Explore, EfficientZero, EfficientZero V2, BBF, STORM and PaMoRL, with a bounded 2026 check through RLPD-GX's comparison. It is not an exhaustive review of all papers through the compilation date. Sources that reproduce another method's result are identified in the row-level evidence; original method sources are used where verified.

- [LBC arXiv v1](https://arxiv.org/abs/2305.05239v1), Tables 5–8: candidate scores and historical reported human records.
- [Agent57 supplement](https://proceedings.mlr.press/v119/badia20a/badia20a-supp.pdf): full-game results and evaluation contract.
- [MuZero](https://arxiv.org/abs/1911.08265), supplement Table S1: original large-data scores.
- [Go-Explore author-hosted Nature paper](https://adrien.ecoffet.com/files/go-explore-nature.pdf): robustified-policy and exploration results.
- [EfficientZero V2](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf), Table 1: original Atari100K results.
- [STORM](https://papers.nips.cc/paper_files/paper/2023/file/5647763d4245b23e6a1cb0a8947b38c9-Paper-Conference.pdf), Table 2: original Atari100K results and evaluation statistics.
- [PaMoRL](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf), Table 2 and Appendix I/Table 9: own results and baseline comparison.
- [RLPD-GX](https://aclanthology.org/2026.acl-long.528.pdf), Table 1: online/offline/hybrid comparison, separated by data access here.
- [Atari Compendium record archive](https://www.ataricompendium.com/game_library/high_scores/high_scores_vcs.html) and [JVGS community scores](https://www.jvgs.net/2600/top50.htm): additional setting-specific human scores.

Rebuild this report with `python3 build_report.py`. No games, training runs or evaluations were executed for this literature map.
