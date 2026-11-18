# 16-game extension evidence notes (2026-10-27)

This is a bounded extension to the existing 20-game map. It preserves the paper reports as published and labels protocol differences; “best verified” means highest eligible score among the primary-source candidates listed in the JSON, not an exhaustive current record claim. The local literature rows are references only, not experiments from this repository.

## Primary ALE policy score sources

The broad per-game comparison comes from LBC, inspected as arXiv v1: [arXiv:2305.05239v1](https://arxiv.org/abs/2305.05239v1), Appendix J. Tables 4 and 8 report Agent57, LBC-BM and MEME. Table 5 compares MuZero and EfficientZero; Table 7 compares GDI-H3 and LBC-BM. Table 6's Go-Explore values are restore-assisted archive/search outcomes and are retained as excluded candidates, not treated as a closed-loop policy score. LBC's per-game comparison tables do not establish a harmonized evaluation horizon, checkpoint rule or seed statistic for each algorithm. The training scale stated in their column labels is retained with that limitation.

MuZero's values were checked against the original [MuZero supplement, Table S1](https://arxiv.org/abs/1911.08265): 20B environment frames, 30 random no-op starts, 30-minute/108,000-frame episode cap, no sticky actions. This is a large-data policy result and should not be read as an Atari100K result.

Go-Explore requires two distinctions. The LBC Table 6 values are archive/search scores and excluded from the ALE policy maximum. The separate robustified Skiing policy result is included as a valid policy candidate: [Nature paper](https://www.nature.com/articles/s41586-020-03157-9), Fig. 2b and Extended Data Fig. 2b. The paper describes the final score as testing the highest-performing network checkpoint over 1,000 additional episodes; the exploration score (-4,242) is not the policy result. The robustified score is -3,660 and remains below MEME's -3,273.43 on Skiing (higher/less negative is better). Training is demonstration/restore-assisted; evaluation is a policy without restores.

## Atari100K

The standard overlap for these additions is exactly Amidar, Boxing, Breakout, Freeway and Gopher. Standard 100K means 100,000 environment interactions (400,000 frames with repeat 4) trained from scratch/within the reported total budget. The compared primary tables are [STORM, NeurIPS 2023 Table 2](https://papers.nips.cc/paper_files/paper/2023/file/5647763d4245b23e6a1cb0a8947b38c9-Paper-Conference.pdf), [PaMoRL, NeurIPS 2024 Table 2 and Appendix I Table 9](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf), [EfficientZero V2, PMLR 2024 Table 1](https://raw.githubusercontent.com/mlresearch/v235/main/assets/wang24at/wang24at.pdf), and [ACL 2026 Table 1](https://aclanthology.org/2026.acl-long.528.pdf). Selected maxima are PaMoRL for Amidar/Boxing, original EfficientZero for Breakout, CURL for Freeway, and STORM for Gopher. EfficientZero V2 remains a separately reported candidate where applicable.

The ACL 2026 paper labels methods with different data regimes in the same table. Its online-only baseline comparisons are kept distinct from offline JOWA/EDT and online-plus-prior-data/hybrid methods. The JSON's optional 100K-online/data-augmented entries are not standard Atari100K total-data maxima. JOWA/EDT values are left in the candidate metadata as offline-only and are not selected as external-data online results.



### Freeway eligibility clarification

STORM Table 2 Freeway 34 includes a pre-collected demonstration trajectory; its separate “Freeway w/o traj” row is 0. Appendix D Table 11 says the 2,048-step trajectory was gathered by a pretrained DQN (8,192 native frames after repeat 4). The paper does not document charging this external data against the 100K interaction budget, so 34 is excluded from the strict total-data maximum and retained as a demonstration-assisted result. PaMoRL's Freeway 33.8 also uses a replay buffer initialized with fulfilled UP actions (Appendix M); the count and budget accounting are unspecified, so it is retained as a seeded-buffer result but excluded from the strict maximum. CURL's primary Table 2 reports 26.7 at 100K interactions, above BBF's 25.5; the selected strict Freeway score is CURL 26.7. EfficientZero 21.8, EfficientZero V2 0 and STORM without the demonstration 0 are retained as standard-budget candidates. Full source evidence is in `FREEWAY_PROTOCOL_NOTE_20261027.md`.

### Breakout EfficientZero table discrepancy

The original EfficientZero supplement Appendix A.5 Table 5 reports Breakout 414.1 as the mean across three training seeds (SD 17.4; 32 evaluation seeds per run); the main paper Table 1 reports 406.5 with a “32 seeds” caption. Both are retained as eligible primary-source entries, and 414.1 is selected as the higher separately reported supplementary mean. EfficientZero V2 Table 1 also reproduces 414.1 in its EfficientZero baseline column.

## Historical human references and pinned HNS

Historical human high scores are from LBC v1 Appendix J.3 Table 8's HWR column for the 14 Atari57 members. The table does not provide record-setting platform/settings; these are historical values reproduced in that paper, not current independently verified records. The HWR column is not used as the human HNS denominator.

HNS human/random references are copied from the local pinned Atari57 reference set in `research/atari-paper-scores-20260928/references/human_random_57.csv`, sourced from DeepMind DQN-Zoo `atari_data.py` commit `359945dcb6f6a04f16e380b210c4f22b57681905`. Fourteen additions have pairs; Haunted House and Flag Capture are not in the pinned Atari57 set.

## Local paper-score references

Each JSON row includes local DQN/PPO/Nature DQN reference scores from `references/reference_scores_57.csv` where available and matching additional entries from `scores_with_hns.json`. Every item carries its local source file, paper/source URL and table location when the source data provide it. These rows can include OCAtari, JAXAtari or simplified variants; they are kept separate from the ALE candidate list. In particular, ESBM values for Haunted House and Flag Capture are JAXAtari paper-author results (Table S9, PDF p. 24), not ALE scores and not our own runs. Other local references include NUDGE and SCoBots rows where indexed. SCoBots and NUDGE protocol variants are not used to replace the selected primary-source survey maxima.

Coordinator review matched all 83 reference values against the retained source files: 36 baseline CSV entries and 47 paper records, with the latter's record IDs included in the JSON. The source label “own experiment” is preserved as a paper-author label and explicitly distinguished from repository gameplay. Nature DQN citations point to the retained Double-DQN Table 3 reprint (PDF p. 10), whose five-minute/no-op protocol accompanies the values. [Review checks](REVIEW_20261027.json) also verify the original twenty records are unchanged, all 32 HNS pairs match the pinned CSV, and selected candidate maxima are consistent.

## Remaining gaps

- No verified ALE policy-score result or pinned HNS reference was found for Haunted House or Flag Capture; only JAXAtari ESBM paper evidence is present locally.
- Current official human-record verification was not exhaustively attempted; report the LBC historical HWR separately.
- The survey is not exhaustive of every 2025–2026 paper or every variant. Rows deliberately retain unknown evaluation details instead of filling them from unrelated methods.
