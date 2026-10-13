# Atari-Scores: NUDGE, SCoBots, BlendRL, GRAIL und ESBM

Stand: 28. September 2026. Die fünf Papers wurden durch Subagenten anhand der Original-PDFs einschließlich Anhängen ausgewertet. Die Zusammenführung erhält die berichteten Werte und ihre Herkunft. Ein Zahlenunterschied wird nicht automatisch als Verbesserung oder Widerspruch interpretiert.

**Ergebnis: 252 exakt berichtete Zahlen zu 47 Spiel-/Varianten-IDs.** Darunter sind Rohreturns, berichtete HNS, Ablationen, beschriftete Diagrammwerte, Zielerreichungszahlen und Recovery-Verhältnisse. Die Sammlung enthält keine aus unbeschrifteten Kurven geschätzten Zahlen. Wiederholte ESBM-Tabellen sind mit Verweisen statt als zusätzliche unabhängige Messungen erfasst.

## Dateien

- [Alle Paper-Werte mit HNS und Fundstellen](SCORES.md), maschinenlesbar: [CSV](scores_with_hns.csv) / [JSON](scores_with_hns.json).
- [DQN, PPO, Human und Random für alle 47 IDs](REFERENZEN.md), mit Quellen und fehlenden Werten: [CSV](environment_references.csv) / [JSON](environment_references.json).
- [Alle abweichenden Werte, nach Spiel und Methodenfamilie gruppiert](differing_scores.csv): 31 Gruppen. Varianten und Protokolle bleiben ausdrücklich getrennt.
- [NUDGE-/SCoBots-Extraktionsbericht](nudge_scobots_notes.md), [BlendRL-/GRAIL-/ESBM-Extraktionsbericht](blend_grail_esbm_notes.md), [externe Referenzquellen](references/SOURCES_REFERENCES.md).
- Die Excel-Arbeitsmappe liegt im Projekt unter `outputs/atari-paper-scores-20260928/Atari_Paper_Scores.xlsx`; HNS wird dort durch Formeln berechnet. CSV/JSON enthalten dieselben berechneten Ergebnisse.

## Abdeckung der fünf Papers

| Paper | Verwendete Version | Exakte Zahlen | Atari-Abdeckung und Erweiterungen |
|---|---|---:|---|
| [NUDGE](https://arxiv.org/pdf/2306.01439v2) | v2, 2023 | 6 | Ursprünglich nur Asterix und Freeway. GetOut, 3Fishes und Loot sind keine Atari-Spiele. |
| [SCoBots](https://arxiv.org/pdf/2401.05821v4) | v4, 2024 | 64 | Neun Spiele, inklusive getrennten PPO-v4-/v5-Spalten und Human-/Random-Werten. |
| [BlendRL](https://arxiv.org/pdf/2410.11689v2) | v2, 2025 | 59 | Kangaroo, Seaquest, DonkeyKong; Rohscores, HNS, Robustheit und Blending-Ablation. |
| [GRAIL](https://arxiv.org/pdf/2604.16871v1) | v1, 2026 | 46 | Kangaroo, Seaquest, Skiing; vereinfachte Stage1 getrennt von voller Stage2. Exakte Diagrammbeschriftungen enthalten. |
| [ESBM](https://arxiv.org/pdf/2606.07127v1) | v1, 2026 | 77 | Drei Hauptspiele plus 41 zusätzliche Spiel-/Variantenzeilen; insgesamt 44. Recovery-Verhältnisse separat. |

SCoBots-/BlendRL-Abbildungen enthalten zusätzliche nicht exakt beschriftete Ablationen und Lernkurven. Diese sind in den Extraktionsberichten inventarisiert; eine vollständige Digitalisierung ihrer Kurvenpunkte ist nicht Teil dieser exakten Zahlensammlung. QA- und Weltmodell-Genauigkeiten sind keine Atari-Scores und wurden nicht als Returns aufgenommen.

## Was wurde später neu evaluiert oder übernommen?

- **NUDGE:** Das Original berichtet Asterix und Freeway. BlendRL ergänzt Kangaroo, Seaquest und DonkeyKong. ESBM übernimmt die ersten beiden BlendRL-Werte unverändert; sein KingKong-Wert stammt aus einem lokalen JAXAtari-Adapter.
- **SCoBots:** Seaquest und Kangaroo gehören schon zum Original. BlendRL übernimmt etwa Kangaroo `4050 ± 217,8` und Seaquest `2411,3 ± 377,0` zahlenidentisch; DonkeyKong `426,7 ± 64,3` erweitert die ursprüngliche Spielliste. Das BlendRL-Paper beschreibt erweiterte Evaluationen allgemein; die vollständige individuelle Herkunft jedes übernommenen Baseline-Laufs bleibt teilweise unklar.
- **BlendRL:** ESBM übernimmt Kangaroo `12619 ± 132` und Seaquest `4204 ± 10`. Sein KingKong-Adapter `858 ± 379,2` ist keine neue Messung von DonkeyKong `3541 ± 43`.
- **GRAIL:** Stage1 verwendet vereinfachte Umgebungen; Stage2 ist eine weitere Versuchsbedingung mit aktivierten Gegnern. Die unter BlendRL aufgeführten Vergleichswerte dürfen nicht mit der ursprünglichen BlendRL-Haupttabelle zu einem einzelnen Referenzscore zusammengelegt werden.

## Besonders relevante Abweichungen

| Spiel / Eintrag | Berichtete Werte | Einordnung |
|---|---|---|
| Asterix, DQN | NUDGE: **124,5**; ursprüngliches Nature-DQN: **6011,67**; DQN-Vergleich aus Wang2016: **4359** | 124,5 wurde in der Originaltabelle visuell bestätigt. Auffällig und möglicherweise ein Quellenfehler; nicht still korrigiert. Die zwei externen DQN-Serien haben eigene Protokolle. |
| Kangaroo, PPO | SCoBots-v5: **790 ± 280,8**; SCoBots-v4: **13296,7 ± 1111,1**; PPO2017: **9928,7** | Größere Protokoll-/Versionsabhängigkeit. SCoBots rundet den zitierten PPO2017-Wert auf9929. |
| Kangaroo, BlendRL | Original: **12619 ± 132**; GRAIL Stage1 Expert: **3683 ± 29**; GRAIL Stage2: **5925** | Unterschiedliche Settings. Stage1 schreibt die Zahlen dem Original zu, diese exakten Zahlen stehen jedoch nicht in dessen numerischen Haupt-/Ablationstabellen. Herkunftskontext bleibt offen. |
| Seaquest, BlendRL | Original: **4204 ± 10**; GRAIL Stage1 Expert: **983 ± 93**; GRAIL Stage2: **4706** | Kein einheitlicher Benchmarkscore. ESBM zitiert dagegen4204 erneut. |
| Seaquest, PPO | BlendRL: **837,3 ± 46,7**; GRAIL Stage1: **453 ± 93**; Stage2: **2216**; ESBM: **524 ± 8,94** | Verschiedene Umgebungs-/Trainings-/Auswertungskontrakte. |
| DonkeyKong / KingKong | NUDGE **122 ± 25** / **866 ± 56**; BlendRL **3541 ± 43** / **858 ± 379,2** | Zwei verschiedene Spiele und Simulatorbedingungen, keine widersprüchlichen Scores desselben Spiels. |

Die CSV mit Abweichungen bewahrt auch weitere Werte derselben Methodenfamilie, etwa SCoBots mit/ohne Guidance und GRAIL mit unterschiedlichen LLMs. Sie behauptet keine Gleichheit dieser Varianten und berechnet keine Signifikanz aus heterogenen Tabellen.

## HNS und Referenzen

Für die gemeinsame nachträgliche Normalisierung gilt:

\[
\mathrm{HNS}_{\%}=100\frac{S-R}{H-R}.
\]

Random entspricht0%, die gewählte menschliche Referenz100%. Negative Werte und Werte über100% bleiben erhalten. Berichtete Streuungen werden, wo sinnvoll, mit `100 / |H-R|` in HNS-Prozentpunkte umgerechnet; Unsicherheit der Referenzwerte wird mangels passender Daten nicht propagiert.

Die ausgewählten Human-/Random-Werte stammen aus dem versionierten [DeepMind-dqn_zoo-Datensatz](https://github.com/google-deepmind/dqn_zoo/blob/359945dcb6f6a04f16e380b210c4f22b57681905/dqn_zoo/atari_data.py), gegengeprüft mit [Agent57](https://arxiv.org/pdf/2003.13350). DQN ist die ausdrücklich **DQN** genannte Vergleichsspalte in [Wang2016, Tabelle2](https://arxiv.org/pdf/1511.06581v3), nicht Dueling-DQN. PPO stammt aus [Schulman2017, Tabelle6](https://arxiv.org/pdf/1707.06347v2). Die ursprünglichen Nature-DQN-Werte inklusive ihrer abweichenden Human-/Random-Referenzen sind als zusätzliche Serie erhalten.

Für die47 Spiel-/Varianten-IDs wurden **29 DQN-, 25 PPO- und 28 Human-Werte** zugeordnet, einschließlich ausdrücklich markierter Paper-Fallbacks für DonkeyKong/KingKong. Für **27 IDs** liegt ein Human-/Random-Paar des gewählten Atari57-Satzes vor. Andere Felder bleiben fehlend. Das bedeutet nicht, dass weltweit keine weiteren Werte existieren, sondern dass in den recherchierten Primärreferenzen kein entsprechender Wert belegt wurde.

**151 Zeilen erhalten eine rechnerische Normalisierung. Diese sind nicht alle methodisch valide ALE-HNS-Vergleiche.** `hns_status` markiert JAXAtari, modifizierte Umgebungen und unklare Reward-Protokolle ausdrücklich als **NUR NOMINAL**. Für Recovery-Ratios, Zielerreichungszahlen oder unklare BlendRL-Ablationsskalen wird kein HNS erzeugt.

| Beispiel | HNS im Paper | Gemeinsame nachträgliche Rechnung | Grund |
|---|---:|---:|---|
| BlendRL, Kangaroo12619 | 474,4% | 421,29% (nominal) | Paper Human2739/Random100; gemeinsame Referenz3035/52. |
| BlendRL, Seaquest4204 | 94,7% | 9,85% | Paper Human4425/Random215,5; gemeinsame Referenz42054,7/68,4. |
| DonkeyKong | Berichtete HNS in Originaldaten erhalten | Nicht berechnet | Human7320 vorhanden, Random in BlendRL nicht angegeben. Eine Null wird nicht erfunden. |
| ESBM, Pong31 / Skiing20 / Freeway80 | Kein ALE-HNS berichtet | Nur formal, kein validierter ALE-Vergleich | Andere JAXAtari-Scoreskalen und20k-Frame-Cap. |

BlendRLs gedruckte Kangaroo-/Seaquest-HNS sind mit den dortigen Referenzen arithmetisch konsistent. Die Abweichung entsteht durch die Referenzwahl. Ebenfalls relevant: Human FishingDerby ist im gewählten57-Satz **−38,7**, in der älteren Nature-Tabelle **+5,5**; NameThisGame **8049** gegenüber **4076,2**. Diese Referenzserien werden nicht vermischt.

## Prüfung und Grenzen

Die relevanten Tabellenköpfe und Werte wurden visuell geprüft; Quellenversionen, Seiten und URLs stehen an den Datensätzen. Reproduzierbare Extraktions-/Zusammenführungsskripte und Quelldatei-Hashes sind beigelegt. Der Workbook-Build prüft sämtliche numerischen Formelergebnisse gegen eine unabhängige Python-Rechnung. Es wurden keine Atari-Runs ausgeführt oder bestehende Experimente verändert.

Eine belastbare gemeinsame Rangliste erfordert gleiche Simulatoren, Rewards, Frame-/Episodencaps, Starts, Sticky Actions und Evaluationsstatistiken. Die Sammlung dokumentiert Unterschiede, statt diese Gleichheit vorauszusetzen.
