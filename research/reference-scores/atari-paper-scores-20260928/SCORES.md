# Vollständige extrahierte Zahlen

Alle Werte bleiben nach Quelle, Methode, Setting und Metrik getrennt. HNS ist eine nachträgliche Umrechnung mit dem ausgewählten DeepMind/Agent57-Referenzsatz. Bei modifizierten Umgebungen/JAX/unklarer Reward-Skala nur nominal oder nicht berechnet. n.v. ist kein Nullscore.

## NUDGE

| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |
|---|---|---|---:|---:|---|---|
| asterix | DQN (as printed; cited van Hasselt 2016) | raw_return | 124.5 | -1.03 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |
| asterix | NUDGE (expert supervision) | raw_return | 6,259 ± 1,150 | 72.94 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |
| asterix | Random | raw_return | 235 ± 134 | 0.3 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |
| freeway | DQN (as printed; cited van Hasselt 2016) | raw_return | 25.8 | 87.16 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |
| freeway | NUDGE (expert supervision) | raw_return | 21.4 ± 0.8 | 72.3 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |
| freeway | Random | raw_return | 0 ± 0 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table 1 left, PDF p8](https://arxiv.org/pdf/2306.01439v2) |

## SCoBots

| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |
|---|---|---|---:|---:|---|---|
| asterix | Human (van Hasselt et al. 2016) | raw_return | 8,503 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | PPO-v4 (Schulman et al. 2017) | raw_return | 4,532 | 52.11 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | PPO-v4 (authors) | raw_return | 10,433 ± 2,773 | 123.27 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | PPO-v5 (authors) | raw_return | 2,126.7 ± 148.6 | 23.11 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | Random (van Hasselt et al. 2016) | raw_return | 210 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | SCoBots-v5 (guided) | raw_return | 5,043.3 ± 729.9 | 58.28 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| asterix | SCoBots-v5 NoGuidance | raw_return | 5,080 ± 614.8 | 58.72 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | Human (van Hasselt et al. 2016) | raw_return | 160.7 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | PPO-v4 (Schulman et al. 2017) | raw_return | 40.1 | 12.35 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | PPO-v4 (authors) | raw_return | 51.4 ± 18 | 20.57 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | PPO-v5 (authors) | raw_return | 102.2 ± 39.1 | 57.49 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | Random (van Hasselt et al. 2016) | raw_return | 23.1 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | SCoBots-v5 (guided) | raw_return | 137.4 ± 24.1 | 83.07 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| bowling | SCoBots-v5 NoGuidance | raw_return | 106.6 ± 41.8 | 60.68 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | Human (van Hasselt et al. 2016) | raw_return | 4.3 | 35 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | PPO-v4 (Schulman et al. 2017) | raw_return | 94.6 | 787.5 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | PPO-v4 (authors) | raw_return | 99.5 ± 1.4 | 828.33 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | PPO-v5 (authors) | raw_return | 90.3 ± 3 | 751.67 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | Random (van Hasselt et al. 2016) | raw_return | 0.1 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | SCoBots-v5 (guided) | raw_return | 69 ± 10.9 | 574.17 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| boxing | SCoBots-v5 NoGuidance | raw_return | 97.1 ± 2.2 | 808.33 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | Human (van Hasselt et al. 2016) | raw_return | 29.6 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | PPO-v4 (Schulman et al. 2017) | raw_return | 32.5 | 109.8 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | PPO-v4 (authors) | raw_return | 33.6 ± 0.3 | 113.51 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | PPO-v5 (authors) | raw_return | 33.6 ± 0.2 | 113.51 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | Random (van Hasselt et al. 2016) | raw_return | 0 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | SCoBots-v5 (guided) | raw_return | 32.9 ± 0.7 | 111.15 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| freeway | SCoBots-v5 NoGuidance | raw_return | 32.8 ± 0.1 | 110.81 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | Human (van Hasselt et al. 2016) | raw_return | 3,035 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | PPO-v4 (Schulman et al. 2017) | raw_return | 9,929 | 331.11 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | PPO-v4 (authors) | raw_return | 13,296.7 ± 1,111.1 | 444.01 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | PPO-v5 (authors) | raw_return | 790 ± 280.8 | 24.74 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | Random (van Hasselt et al. 2016) | raw_return | 52 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | SCoBots (guided) | level_completion_percent | 100 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure3 caption, PDF p6](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | SCoBots-v5 (guided) | raw_return | 4,050 ± 217.8 | 134.03 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| kangaroo | SCoBots-v5 NoGuidance | raw_return | 2,776.6 ± 1,332.4 | 91.34 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | Human (van Hasselt et al. 2016) | raw_return | 14.6 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | PPO-v4 (Schulman et al. 2017) | raw_return | 20.7 | 117.28 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | PPO-v4 (authors) | raw_return | 20.9 ± 0.2 | 117.85 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | PPO-v5 (authors) | raw_return | 16.4 ± 1.5 | 105.1 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | Random (van Hasselt et al. 2016) | raw_return | -20.7 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | SCoBots-v5 (guided) | raw_return | 17.5 ± 1.8 | 108.22 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| pong | SCoBots-v5 NoGuidance | raw_return | 17.2 ± 1.9 | 107.37 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | Human (van Hasselt et al. 2016) | raw_return | 20,182 | 47.91 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | PPO-v4 (Schulman et al. 2017) | raw_return | 1,204.5 | 2.71 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | PPO-v4 (authors) | raw_return | 1,262 ± 446.1 | 2.84 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | PPO-v5 (authors) | raw_return | 837.3 ± 46.7 | 1.83 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | Random (van Hasselt et al. 2016) | raw_return | 68.4 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | SCoBots-v5 (guided) | raw_return | 2,411.3 ± 377 | 5.58 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| seaquest | SCoBots-v5 NoGuidance | raw_return | 1,055.3 ± 272.6 | 2.35 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | Human (van Hasselt et al. 2016) | raw_return | -4,336 | 100.01 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | PPO-v4 (Schulman et al. 2017) | raw_return | -13,901 | 25.05 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | PPO-v4 (authors) | raw_return | -22,983 ± 10,333 | -46.12 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | PPO-v5 (authors) | raw_return | -23,004 ± 10,333 | -46.28 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | Random (van Hasselt et al. 2016) | raw_return | -17,098 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | SCoBots-v5 (guided) | raw_return | -6,530 ± 3,326 | 82.81 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| skiing | SCoBots-v5 NoGuidance | raw_return | -23,004 ± 10,333 | -46.28 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | Human (van Hasselt et al. 2016) | raw_return | -8.3 | 100 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | PPO-v4 (Schulman et al. 2017) | raw_return | -14.8 | 58.06 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | PPO-v4 (authors) | raw_return | -1.2 ± 0.3 | 145.81 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | PPO-v5 (authors) | raw_return | -0.9 ± 0.1 | 147.74 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | Random (van Hasselt et al. 2016) | raw_return | -23.8 | 0 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | SCoBots-v5 (guided) | raw_return | 0 ± 0 | 153.55 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |
| tennis | SCoBots-v5 NoGuidance | raw_return | 2.4 ± 3.6 | 169.03 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Appendix A.2, Table 1, PDF p17](https://arxiv.org/pdf/2401.05821v4) |

## BlendRL

| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |
|---|---|---|---:|---:|---|---|
| donkeykong | BlendRL | reported_hns_percent | 48.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | BlendRL | reported_return_scale_unspecified | 263 ± 124 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | BlendRL | raw_return | 3,541 ± 43 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | DQN | reported_hns_percent | 3.5 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | DQN | raw_return | 253.3 ± 45.1 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | Human | raw_return | 7,320 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | INTERPRETER | reported_hns_percent | 25.1 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | INTERPRETER | raw_return | 1,837.7 ± 459.4 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | NLRL | reported_hns_percent | 0.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | NLRL | raw_return | 29 ± 0 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | NUDGE | reported_hns_percent | 1.7 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | NUDGE | raw_return | 122 ± 25 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | PPO | reported_hns_percent | 28.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | PPO | reported_return_scale_unspecified | 0 ± 0 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | PPO | raw_return | 2,080 ± 1,032 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | SCoBots | reported_hns_percent | 5.8 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| donkeykong | SCoBots | raw_return | 426.7 ± 64.3 | n.v. | Human/Random-Referenzpaar fehlt | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | BlendRL | reported_hns_percent | 474.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | BlendRL | reported_return_scale_unspecified | 187 ± 120 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | BlendRL | raw_return | 12,619 ± 132 | 421.29 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | BlendRL logic blending | reported_return_scale_unspecified | 186 ± 12 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table8, PDF p27](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | BlendRL neural blending | reported_return_scale_unspecified | 91.6 ± 43.6 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table8, PDF p27](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | DQN | reported_hns_percent | 98.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | DQN | raw_return | 2,696 | 88.64 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | Human | raw_return | 2,739 | 90.08 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | INTERPRETER | reported_hns_percent | 64.4 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | INTERPRETER | raw_return | 1,800 ± 0 | 58.6 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | NLRL | reported_hns_percent | 111.2 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | NLRL | raw_return | 3,034 ± 11 | 99.97 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | NUDGE | reported_hns_percent | 112.1 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | NUDGE | raw_return | 3,058 ± 25 | 100.77 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | PPO | reported_hns_percent | 26.1 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | PPO | reported_return_scale_unspecified | 0 ± 0 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | PPO | raw_return | 790 ± 280.8 | 24.74 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | Random | raw_return | 100 | 1.61 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | SCoBots | reported_hns_percent | 149.7 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| kangaroo | SCoBots | raw_return | 4,050 ± 217.8 | 134.03 | NUR NOMINAL: modifizierte Umgebung | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | BlendRL | reported_hns_percent | 94.7 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | BlendRL | reported_return_scale_unspecified | 113 ± 106 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | BlendRL | raw_return | 4,204 ± 10 | 9.85 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | BlendRL logic blending | reported_return_scale_unspecified | 39.9 ± 7.12 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table8, PDF p27](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | BlendRL neural blending | reported_return_scale_unspecified | 17.8 ± 0.55 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table8, PDF p27](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | DQN | reported_hns_percent | 61.3 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | DQN | raw_return | 2,794 | 6.49 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | Human | raw_return | 4,425 | 10.38 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | INSIGHT | reported_hns_percent | 58.2 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | INSIGHT | raw_return | 2,665.7 ± 728.2 | 6.19 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | INTERPRETER | reported_hns_percent | 20.8 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | INTERPRETER | raw_return | 1,092.9 ± 154.6 | 2.44 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | NLRL | reported_hns_percent | -3.3 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | NLRL | raw_return | 75 ± 0 | 0.02 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | NUDGE | reported_hns_percent | -3.6 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | NUDGE | raw_return | 64 ± 0 | -0.01 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | PPO | reported_hns_percent | 14.8 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | PPO | reported_return_scale_unspecified | 0 ± 0 | n.v. | Reward-Skala unklar; HNS nicht berechnet | [Table2, PDF p9](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | PPO | raw_return | 837.3 ± 46.7 | 1.83 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | Random | raw_return | 215.5 | 0.35 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | SCoBots | reported_hns_percent | 52.2 | n.v. | Original-HNS im Paper; andere Referenzbasis möglich | [Table1, PDF p7](https://arxiv.org/pdf/2410.11689v2) |
| seaquest | SCoBots | raw_return | 2,411.3 ± 377 | 5.58 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table3, PDF p24](https://arxiv.org/pdf/2410.11689v2) |

## GRAIL

| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |
|---|---|---|---:|---:|---|---|
| kangaroo | BlendRL (hard-coded) | episodic_return | 5,925 | 196.88 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL (hard-coded) | goals_per_episode | 3.48 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL (no CA) | episodic_return | 1,280 ± 372 | 41.17 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL+Claude | goals_per_episode | 0.51 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL+Claude | episodic_return | 910 ± 63 | 28.76 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL+Expert | episodic_return | 3,683 ± 29 | 121.72 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL+GPT-4o | goals_per_episode | 0.63 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | BlendRL+GPT-4o | episodic_return | 1,112 ± 40 | 35.53 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (Claude) | episodic_return | 8,155 | 271.64 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (Claude) | goals_per_episode | 0.79 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (Claude) | goals_per_episode | 2 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (Claude) | episodic_return | 3,625 ± 36 | 119.78 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (GPT-4o) | episodic_return | 4,993 | 165.64 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (GPT-4o) | goals_per_episode | 0.66 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (GPT-4o) | goals_per_episode | 2 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | GRAIL (GPT-4o) | episodic_return | 3,540 ± 131 | 116.93 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | PPO | episodic_return | 2,589 | 85.05 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | PPO | goals_per_episode | 0.65 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | PPO | goals_per_episode | 0.58 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| kangaroo | PPO | episodic_return | 1,045 ± 577 | 33.29 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL (hard-coded) | episodic_return | 4,706 | 11.05 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL (hard-coded) | goals_per_episode | 0 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL (no CA) | episodic_return | 953 ± 14 | 2.11 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL+Claude | goals_per_episode | 13.15 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL+Claude | episodic_return | 559 ± 46 | 1.17 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL+Expert | episodic_return | 983 ± 93 | 2.18 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL+GPT-4o | goals_per_episode | 18.53 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | BlendRL+GPT-4o | episodic_return | 783 ± 63 | 1.7 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (Claude) | episodic_return | 868 | 1.9 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (Claude) | goals_per_episode | 0.87 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (Claude) | goals_per_episode | 23.56 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (Claude) | episodic_return | 981 ± 162 | 2.17 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (GPT-4o) | episodic_return | 334 | 0.63 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (GPT-4o) | goals_per_episode | 1.05 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (GPT-4o) | goals_per_episode | 20.76 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | GRAIL (GPT-4o) | episodic_return | 874 ± 40 | 1.92 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | PPO | episodic_return | 2,216 | 5.12 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | PPO | goals_per_episode | 0 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure11 annotated bars, PDF p16](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | PPO | goals_per_episode | 10.49 | n.v. | Keine Return-Metrik / keine Umrechnung | [Figure8 annotated bars, PDF p14](https://arxiv.org/pdf/2604.16871v1) |
| seaquest | PPO | episodic_return | 453 ± 93 | 0.92 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | BlendRL (no CA) | episodic_return | -5,086 ± 128 | 94.13 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | BlendRL+Claude | episodic_return | -5,388 ± 60 | 91.76 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | BlendRL+GPT-4o | episodic_return | -5,171 ± 124 | 93.46 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | GRAIL (Claude) | episodic_return | -5,021 ± 22 | 94.64 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | GRAIL (GPT-4o) | episodic_return | -5,253 ± 95 | 92.82 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |
| skiing | PPO | episodic_return | -5,492 ± 2,496 | 90.95 | NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar | [Table1, PDF p13](https://arxiv.org/pdf/2604.16871v1) |

## ESBM

| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |
|---|---|---|---:|---:|---|---|
| alien | ESBM | raw_return | 290 | 0.9 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| asterix | ESBM | raw_return | 96,600 ± 11,036 | 1,162.26 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| asteroids | ESBM | raw_return | 4,774 ± 2,946 | 8.69 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| atlantis | ESBM | raw_return | 56,820 ± 19,463 | 271.79 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| bankheist | ESBM | raw_return | 4,185,308 | 566,422.22 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| bankheist_no_portals | ESBM | raw_return | 70,632 ± 5.48 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| berzerk | ESBM | raw_return | 4,400 ± 377 | 170.59 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| blackjack | ESBM | raw_return | 204 ± 4.53 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| breakout | ESBM | raw_return | 206 | 709.38 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| centipede | ESBM | raw_return | 7,401 ± 3,996 | 53.5 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| choppercommand | ESBM | raw_return | 22,540 ± 462 | 330.39 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| enduro | ESBM | raw_return | 105 | 12.2 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| fishingderby | ESBM | raw_return | 103 ± 1 | 367.36 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| flagcapture | ESBM | raw_return | 16.6 ± 1.52 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| freeway | ESBM | raw_return | 80 | 270.27 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| frostbite | ESBM | raw_return | 3,426 ± 972 | 78.72 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| galaxian | ESBM | raw_return | 4,260 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| hangman | ESBM | raw_return | 168 ± 3.36 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| haunted_house | ESBM | raw_return | 113,709 ± 34,403 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| human_cannonball | ESBM | raw_return | 7 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | BlendRL | raw_return | 12,619 ± 132 | 421.29 | NUR NOMINAL: modifizierte Umgebung | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | DQN | raw_return | 2,696 | 88.64 | NUR NOMINAL: modifizierte Umgebung | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | ESBM | raw_return | 104,010 ± 32 | 3,485.02 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | ESBM | recovery_final_ratio | 0.94 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | ESBM | recovery_gain | 0.23 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | ESBM | recovery_initial_ratio | 0.71 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | EvoSymbol | raw_return | 96,800 ± 0 | 3,243.31 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | NUDGE | raw_return | 3,058 ± 25 | 100.77 | NUR NOMINAL: modifizierte Umgebung | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | PPO | raw_return | 3,800 | 125.65 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | PPO | recovery_final_ratio | 0.66 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | PPO | recovery_gain | 0.12 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kangaroo | PPO | recovery_initial_ratio | 0.54 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | BlendRL | raw_return | 858 ± 379.2 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | DQN | raw_return | 1,638.5 ± 273.8 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | ESBM | raw_return | 2,726 ± 977 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | ESBM | recovery_final_ratio | 0.86 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | ESBM | recovery_gain | 0.25 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | ESBM | recovery_initial_ratio | 0.61 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | EvoSymbol | raw_return | 1,426 ± 503 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | NUDGE | raw_return | 866 ± 56 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | PPO | raw_return | 1,250 ± 495 | n.v. | Human/Random-Referenzpaar fehlt | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | PPO | recovery_final_ratio | 0.53 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | PPO | recovery_gain | 0.15 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| kingkong | PPO | recovery_initial_ratio | 0.38 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| klax | ESBM | raw_return | 2,459 ± 2,964 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| lasergates | ESBM | raw_return | 1,830 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| namethisgame | ESBM | raw_return | 5,070 ± 1,096 | 48.25 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| phoenix | ESBM | raw_return | 3,080 | 35.77 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| pong | ESBM | raw_return | 31 | 146.46 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| riverraid | ESBM | raw_return | 9,630 | 52.55 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | BlendRL | raw_return | 4,204 ± 10 | 9.85 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | DQN | raw_return | 2,794 | 6.49 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | ESBM | raw_return | 11,716 ± 3,715 | 27.74 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | ESBM | recovery_final_ratio | 0.9 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | ESBM | recovery_gain | 0.25 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | ESBM | recovery_initial_ratio | 0.65 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | EvoSymbol | raw_return | 8,442 ± 1,509 | 19.94 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | NUDGE | raw_return | 64 ± 0 | -0.01 | Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | PPO | raw_return | 524 ± 8.94 | 1.09 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [Table2, PDF p10](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | PPO | recovery_final_ratio | 0.6 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | PPO | recovery_gain | 0.14 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| seaquest | PPO | recovery_initial_ratio | 0.46 | n.v. | Keine Return-Metrik / keine Umrechnung | [Table5; duplicated TableS14, PDF p12](https://arxiv.org/pdf/2606.07127v1) |
| sir_lancelot | ESBM | raw_return | 5,302 ± 8,560 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| skiing | ESBM | raw_return | 20 | 134.14 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| slotmachine | ESBM | raw_return | 270 ± 450 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| spaceinvaders | ESBM | raw_return | 1,097 ± 670 | 62.41 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| spacewar | ESBM | raw_return | 4 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| surround | ESBM | raw_return | 10 | 121.21 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| tennis | ESBM | raw_return | 0 | 153.55 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| tetris | ESBM | raw_return | 113 ± 23.4 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| timepilot | ESBM | raw_return | 12,460 ± 3,210 | 535.28 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| tron | ESBM | raw_return | 494 ± 269 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| turmoil | ESBM | raw_return | 12,022 ± 643 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| videocheckers | ESBM | raw_return | 6.4 ± 3.44 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| videocube | ESBM | raw_return | 953 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| videopinball | ESBM | raw_return | 1,842 ± 1,307 | -1,021.61 | NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |
| wordzapper | ESBM | raw_return | 105,058 ± 163 | n.v. | Human/Random-Referenzpaar fehlt | [TableS9, PDF p24](https://arxiv.org/pdf/2606.07127v1) |

