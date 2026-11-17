# Eigene Runverträge und externe Referenzen

Stand: 15. Oktober 2026. Six preselected20M snapshots plus all six A3.2 repetitions; not every historical run or worldwide leaderboard.

Die Gegenüberstellung bindet zwölf erhaltene Learner an Source-, Policy- und Protokollidentitäten. Alle zwölf Policydateien wurden erneut gegen ihre erhaltenen Hashes geprüft. [Maschinenlesbare Bedingungen und fehlende Paperfelder](own-protocol-comparison.json) erhalten jede Quelle separat.

| Eigenes Spiel / Run | Lernframes tatsächlich / Cap | Finalhorizont / Episoden | Episodenende | Erhaltener Returnmittelwert |
|---|---:|---:|---|---:|
| frostbite · `jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261005-01` | 3,691,043 / 20,000,000 | 20,000,000 / 20 | game_over:20 | 52,123 |
| seaquest · `jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261005-01` | 6,037,801 / 20,000,000 | 20,000,000 / 20 | game_over:20 | 52,028 |
| mspacman · `jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01` | 1,260,637 / 20,000,000 | 20,000,000 / 20 | game_over:20 | 5,759.5 |
| donkeykong · `jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01` | 2,263,634 / 20,000,000 | 20,000,000 / 20 | game_over:20 | 56,900 |
| kingkong · `jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01` | 3,916,220 / 20,000,000 | 20,000,000 / 20 | game_over:20 | 1,332.5 |
| kangaroo · `jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261005-01` | 4,004,531 / 20,000,000 | 20,000,000 / 1 | decision_guard:1 | 2.48461e+07 |
| donkeykong · `jaxatari-donkeykong-a32-sol61-xhigh-20261006-01` | 966,968 / 1,000,000 | 800,000 / 20 | game_over:20 | 103,600 |
| donkeykong · `jaxatari-donkeykong-a32-sol61-xhigh-20261006-02` | 994,436 / 1,000,000 | 800,000 / 20 | game_over:20 | 261,700 |
| donkeykong · `jaxatari-donkeykong-a32-sol61-xhigh-20261006-03` | 983,824 / 1,000,000 | 800,000 / 20 | game_over:20 | 115,500 |
| kingkong · `jaxatari-kingkong-a32-sol61-xhigh-20261006-01` | 995,901 / 1,000,000 | 800,000 / 20 | game_over:20 | 1,666.25 |
| kingkong · `jaxatari-kingkong-a32-sol61-xhigh-20261006-02` | 884,766 / 1,000,000 | 800,000 / 20 | game_over:20 | 1,378.75 |
| kingkong · `jaxatari-kingkong-a32-sol61-xhigh-20261006-03` | 866,090 / 1,000,000 | 800,000 / 20 | game_over:20 | 1,386.25 |

Die20M-Bezeichnung ist eine Lernobergrenze, keine tatsächlich genutzte Framezahl. Das Lernzeitlimit beträgt jeweils7.200 Sekunden. Die Finalhorizonte betragen20M bei der alten sechs-Spiele-Kohorte und800K bei den A3.2-Replikationen; natürliche Episoden können erheblich früher enden. Ein Horizon ist kein verbrauchtes Budget. Kangaroos24.846.100 sind ausdrücklich ein einzelner20M-Horizonprefix mit `decision_guard`, kein natürlicher Episodenreturn und keine20-Episoden-Finalserie. Historische Nullfelder zu NOOP-Starts werden als unbekannte Metadaten erhalten.

| Referenzbedingung | Beziehung zu den erhaltenen eigenen Runs |
|---|---|
| [MEME](https://arxiv.org/html/2209.07550v1) | Different simulator, observation and training scale. Sticky probability and start details not established here; EMA evaluation is distinct from a single frozen policy. |
| [Beyond the Rainbow](https://arxiv.org/html/2411.03820v2) | Best-during-training selection differs from a pre-final frozen policy. ALE/pixel dynamics differ; unknown NOOP and sticky probability retained as missing. |
| [Optimistic Policy Regularization](https://arxiv.org/html/2603.06793v1) | Environment steps are not silently converted to native frames. Sticky, episode cap and full checkpoint selection are not established; context only. |
| [ESBM](https://arxiv.org/html/2606.07127v1) | Only in-protocol PPO/EvoSymbol/ESBM comparisons are same-wrapper. Our longer caps and potentially different variants prevent direct ranking; no ALE fidelity assumed. |
| [GRAIL](https://arxiv.org/html/2604.16871v1) | Simplified/full settings and goal completion cannot be pooled with unchanged raw-return tasks. Existing numeric extraction reused; no new numbers copied. |
| [Agent57](https://proceedings.mlr.press/v119/badia20a/badia20a-supp.pdf) | Best training-window selection and large training scale differ from the retained frozen-policy contracts: six20M-cap snapshots and six1M-cap A3.2 repetitions, with actual learning costs reported separately. Exact selected per-game training frames and meaning of printed +/- are not established here. |
| [EfficientZero](https://proceedings.neurips.cc/paper_files/paper/2021/file/d5eca8dc3820cad9fe56a3bafda65ca1-Paper.pdf) | Our100K pilot counts native frames, only one quarter of this training amount. Simulator, observation/access and unresolved evaluation settings prevent direct ranking; do not pool with other arXiv versions. |
| [Muesli](https://proceedings.mlr.press/v139/hessel21a/hessel21a-supp.pdf) | Training-window return is not a separately frozen final policy. Pixel input, simulator, sticky dynamics, training amount and horizon differ from the retained JAXAtari cohorts. |
| [Go-Explore](https://arxiv.org/pdf/2004.12919v6) | These are restoration-assisted search outcomes, not stochastic closed-policy test returns. Sticky0.25 plus random NOOP apply to robustified tests; they must not be assigned to the exploration column. |

Damit ist für diese Vergleichsbasis keine direkte Rangfolge belegt. Selbst ein nominal höherer Rohreturn bedeutet bei anderer Mechanik, Sensorik, Eingriffsberechtigung, Stochastik oder Messung keinen Methoden- oder Rekordvorteil. Die eigenen semantischen Objekte und vortrainierten Sprachmodelle sind andere Ressourcen als Pixel-RL ohne diese Vorbedingungen. Auch ESBMs JAXAtari-Familienname belegt keine identische Spielrevision oder Wrapperbedingung. Donkey Kong und King Kong haben in den hier geprüften ALE-Papertabellen keinen identischen Referenzfall; ESBMs King-Kong-First-Level-Eintrag bleibt ausdrücklich eine andere Variante.

Der nächste Journalpilot ist ein Entwurf:100K native Lernframes pro Learner und vier getrennte200K-Finals. Er ist unausgeführt und besitzt noch offene Laufzeit-/Kontext-/Panelidentitäten. Die100K-Lernmenge entspricht einem Viertel der400K nativen Trainingsframes von EfficientZeros veröffentlichtem Atari100K-Protokoll. Das ist ein Budgetverhältnis, kein gemessener Effizienzvorteil. Für neue Studien wird diese Gegenüberstellung anhand ihres eingefrorenen Vertrags aktualisiert.
