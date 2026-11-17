# Externe Atari-Referenzen (recherchiert 2026-09-28)

Die CSV/JSON-Dateien enthalten berichtete Rohscores, keine eigenen Agentenevaluationen. Namen sind auf kleingeschriebene alphanumerische Spiel-IDs normalisiert (z.B. `mspacman`, `fishingderby`). Fehlende PPO-/Nature-DQN-Werte bleiben `null`/leere CSV-Zelle. DQN ist die explizit **DQN** benannte Vergleichsspalte, weder Double DQN noch Dueling DQN.

## Ausgewählte Übersicht

`reference_scores_57.{json,csv}` verbindet:

- DQN57 aus Wang et al., *Dueling Network Architectures for Deep Reinforcement Learning*, arXiv:1511.06581v3, **Tabelle 2, PDF-Seite 12**, No-op-starts. [Primärquelle](https://arxiv.org/pdf/1511.06581v3). Es handelt sich um den dort berichteten DQN-Vergleichslauf und nicht um die 49 ursprünglichen Nature-2015-Tabellenwerte. Exakte Tabelle in `dqn_dueling_57_noop.*`.
- PPO49 aus Schulman et al., *Proximal Policy Optimization Algorithms*, arXiv:1707.06347v2, **Tabelle 6, PDF-Seite 12**. [Primärquelle](https://arxiv.org/pdf/1707.06347v2). 40 Mio. Spielframes / 10 Mio. Timesteps; finale Leistung = letzte 100 Trainingsepisoden, über drei Versuche gemittelt (Abschnitt 6.4 und Anhang B). Dies ist **keine separat berichtete eingefrorene Policy-Testevaluation**. Das Paper spezifiziert nicht alle Details der Atari-Wrapper an dieser Stelle. Exakte Spalte in `ppo_original_49.*`.
- Human/Random57 aus DeepMind `dqn_zoo/atari_data.py`, festgehalten bei Datei-Commit **359945dcb6f6a04f16e380b210c4f22b57681905**. [Versionierte Primärquelle](https://github.com/google-deepmind/dqn_zoo/blob/359945dcb6f6a04f16e380b210c4f22b57681905/dqn_zoo/atari_data.py). Mindestens drei Episoden, 1 bis 30 initiale No-op-Aktionen, maximal 108.000 Frames / 30 Minuten; professioneller menschlicher Spieletester. Alle 57 Wertepaare stimmen exakt mit Dueling Tabelle 2 überein; maschinell geprüft. Die Werte entsprechen auch Agent57, **Tabelle 8, PDF-Seite 27** [Primärquelle](https://arxiv.org/pdf/2003.13350), gezielt verifiziert für die strittigen Fishing-Derby-/Name-This-Game-Werte.

HNS-Prozent = `100 * (score - random) / (human - random)`; keine Beschneidung negativer Werte oder Werte über 100 %. `dqn_hns_pct` benutzt die zum DQN57-Quelltableau passenden Wertepaare. `ppo_hns_posthoc_pct` ist eine **nachträgliche rechnerische Normierung** gegen diese Referenz, keine Behauptung identischer Evaluationsprotokolle. Dasselbe gilt bei Übertragung auf andere Paper: HNS macht inkompatible Laufzeitgrenzen, Simulatoren, Rewards oder Beobachtungen nicht automatisch vergleichbar. Für JAX-Versionen mit abweichender Reward-Skala darf die arithmetische Zahl nicht als valider Atari-HNS ausgegeben werden.

## Abweichende ältere DQN- und Humanwerte

`dqn_nature_49_noop5min.*` enthält die Original-DQN49-Ergebnisse nach Mnih et al. (2015), reproduziert von van Hasselt et al., *Deep Reinforcement Learning with Double Q-learning*, arXiv:1509.06461v3, **Tabelle 3, PDF-Seite 10**. [Primärquelle](https://arxiv.org/pdf/1509.06461v3). Explizit **5 Minuten Emulatorzeit**, initial bis zu 30 No-ops. Hier sind Random/Human aus derselben Tabelle separat gespeichert; `hns_same_source_pct` benutzt diese historischen Referenzen. `hns_dqn_zoo_pct` zeigt nur zum Vergleich die Umrechnung mit dem anderen Referenzsatz. Human-starts-Tabellen wurden nicht als Ersatz verwendet.

Beispiele der unterschiedlichen Referenzen:

| Spiel | Nature2015 DQN | DQN in Dueling2016 | Nature5min Human | DeepMind/Dueling Human |
|---|---:|---:|---:|---:|
| Ms. Pac-Man | 2311.0 | 3085.6 | 15693.4 | 6951.6 |
| Seaquest | 5286.0 | 5860.6 | 20181.8 | 42054.7 |
| Kangaroo | 6740.0 | 7259.0 | 3035.0 | 3035.0 |
| Fishing Derby | -0.8 | -4.9 | 5.5 | -38.7 |
| Name This Game | 7256.67 | 8207.8 | 4076.2 | 8049.0 |

**Fishing Derby -38.7 und Name This Game 8049.0 sind keine jüngsten Korrekturen:** Die Datei enthielt diese Werte bereits beim initialen DeepMind-Commit `402ba5c8a973149036eb7f94cf2038ae0d7ef2c7` von 2020; die Änderung 2022 fügte lediglich eine Leerzeile hinzu. Auch Dueling2016 Tabelle 2 und Agent57 Tabelle 8 zeigen dieselben Werte. Suchmaschinen-Caches und andere Arbeiten zeigen teilweise ältere Zahlen. Deshalb heißt der ausgewählte Satz ausdrücklich „DeepMind/Dueling57“ und nicht universell gültige menschliche Leistung.

## Zusätzlicher Quellencheck: Rainbow

[Rainbow, arXiv:1710.02298, Tabelle 6 PDF-Seite 12](https://arxiv.org/pdf/1710.02298) reproduziert viele DQN57-Werte. Dort fehlen allerdings einzelne Reihen (u.a. River Raid / Up and Down / James Bond); zudem weichen Assault (4280.0 statt 4280.4) und Yars' Revenge (18089.9 statt 18098.9) vom ursprünglichen Dueling-Tableau ab. Für die vollständige Übersicht wurde deshalb durchgehend **die DQN-Spalte aus Dueling Tabelle 2** benutzt, ohne Zusammenmischen. Diese Unterschiede sind nicht stillschweigend korrigiert worden.

## Grenzen und Nachvollziehbarkeit

Donkey Kong, King Kong und zahlreiche zusätzliche ESBM-JAX-Spiele gehören nicht zu diesen 57 Benchmarks. Es wurden dafür keine menschlichen Rekorde als Testerscores und keine Nullwerte als fehlende Random-Baselines erfunden. Paper-spezifische DQN/PPO/Human-Werte kann die Hauptauswertung separat mit deren Provenienz ergänzen. Modifizierte Umgebungen wie `bankheist_no_portals` dürfen die Standardwerte nicht ohne Kennzeichnung erben.

Die Primär-PDFs, versionierten Rohdaten, extrahierten Texte und gezielt gerenderten Tabellenseiten liegen unter `raw/`; SHA256 in `source_sha256.json`. `extract_references.py` erzeugt die abgeleiteten Tabellen deterministisch. Prüfungen: 57 Human/Random-Paare, 57 DQN-Reihen, 49 Nature-DQN-Reihen, 49 PPO-Reihen; Dueling-Referenzpaare stimmen für alle 57 Spiele mit dem versionierten DeepMind-Code überein. Spalten und Tabellenköpfe wurden an den drei relevanten PDF-Seiten visuell kontrolliert. Keine Scores wurden aus Kurven geschätzt.
