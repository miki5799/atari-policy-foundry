# Seaquest v4.2 — abgeschlossen und auditiert

Run `jaxatari-seaquest-v42-sol-xhigh-20260911-01`, unabhängig, Sol/xhigh.
Abschluss: 11. September 2026, 16:08:25.935815 UTC (18:08:25 MESZ).

## Finale Ergebnisse

Alle 20 reservierten Seeds **1410000–1410019** wurden genau einmal als Einzelresultat erfasst.
**20 natürliche Spielenden, keine zensierten Episoden, keine finalen Fehler.**
Unabhängig aus den Einzelresultaten nachgerechnet:

| Kennzahl | Punkte | HNS |
|---|---:|---:|
| Mittelwert | 24.886,5 | 59,11 % |
| Median | 19.280 | 45,76 % |
| IQM, mittlere zehn der 20 sortierten Returns | 22.166 | 52,63 % |
| Minimum | 5.210 | 12,25 % |
| Maximum | 56.810 | 135,14 % |

HNS = 100 × (Score − 68,4)/(42.054,7 − 68,4), nach
[Google DeepMind DQN Zoo](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py).
Dies ist eine deskriptive Original-Atari-Referenzskala; JAX und die historischen
Referenzbedingungen sind nicht gleichgesetzt. Maschinenlesbar: `hns.json`.

Die finale Evaluation verbrauchte 701.409 separate native Frames. Einzelresultate und
Evaluator-Logs stehen unter `evaluation/`; `result.json` bleibt unverändert erhalten.

## Lernen und Auswahl

Lernen: 15:36:29.224756–16:06:58.010688 UTC, **1.828,785932 Sekunden (30m28,79s)**.
974.126 verrechnete und abgeschlossene native Lernframes aus 1.000.000; Zeitlimit 7.200s.
Lerner-Exitcode 0. Je einer von zwei Modellvalidierungs- und Promotion-Folds verbraucht.
14 Entwicklungsbatches mit 35 Episoden: 34 natürlich, eine durch Decision-Guard zensiert;
keine protokollierten Training-Request-Fehler. Wiederholte Entwicklungsseeds sind keine
unabhängigen Replikate.

Die finale Policy v7, SHA-256
`ceaa5c797ba00e1ced3ca3796f27c7734c010702d89e58662007caefb3e69b39`,
wurde unverändert in beiden geschützten Folds getestet. Modellvalidierung: vier natürliche
Episoden, Mittelwert 21.655. Promotion: drei natürliche Returns 9.340 / 7.310 / 5.410,
**natürlicher Mittelwert 7.353,33**; ein zusätzlicher Return 23.170 wurde bei 7.000
Entscheidungen noch lebend abgeschnitten. Der historische Rohmittelwert 11.307,5 enthält
diesen zensierten Return und ist kein Mittel vollständiger Episoden. `development-batches.json`
trennt die natürlichen Returns von den zensierten Originaldatensätzen.

Nach dem eingefrorenen Lernerbericht kombiniert die Policy Kollisionsprognosen, Taucherrettung,
Erkennung automatischer Auftank-/Auszahlungsphasen und sauerstoffabhängige Verzögerung einer
Rettung nahe einer Extraleben-Punkteschwelle. Der Lerner berichtet unterschiedliche
Extraleben-Effekte von Kampf- und Rettungspunkten. Diese Mechanismen wurden bei der
Archivierung nicht mit neuen Spielframes überprüft. Niedrige Promotion-Returns bleiben
als Hinweis auf frühe Kollisionsfehler erhalten. Öffentliche Lernnotizen: `frozen/`.

## Identität, STOP und tatsächliche Nutzung

Der Audit bestätigt die eingefrorene Policy gegen die Kapsel, Freeze- und Runtime-Manifest,
alle 4.247 ausgewählten Runtime-Dateien, 55 Paketversionen, Python-Version und Binary-Hash
sowie den Upstream-Commit. Kein Mismatch. Die im Freeze gehashten Forschungsartefakte
stimmen überein. MEMORY.md und LEARNING_REPORT.md sind ebenfalls erhaltene Freeze-Kopien;
sie gehörten nicht zu dessen drei vorab gehashten Forschungsartefakten.

STOP war durch den Supervisor nicht erforderlich, weil weniger als 10 % des Framebudgets
verblieben. `stop_certificate_valid=false` ist hier keine Ablehnung. Das ursprüngliche
STOP.json und das ursprüngliche Supervisor-Ergebnis bleiben unverändert; keine Reparatur.

Tatsächlicher CLI-Record: **10.754.273 Input-Tokens**, davon **10.541.568 gecacht** und
212.705 ungecacht; **63.401 Output-Tokens**, darin 20.733 Reasoning-Tokens.
Cache- und Reasoning-Anteile sind Teilmengen, keine zusätzlichen Tokens. Quelle:
`learner-events.jsonl.gz`, `turn.completed`; kompakte Aufstellung `usage.json`.

## Geltungsbereich und Archiv

Original-v4.2-Kontrolle: keine Sticky Actions, keine NOOP-Starts, vier native Frames pro
Aktionswiederholung, v4-Seed-Zuordnung. Produktionsquelle `8f71c967389f1b72fdfbeb42d4c9a419faedd17f`;
Startbelege auf `seaquest-v4.2@4442e02`. Eine unabhängige Entdeckung, keine Aussage über
Replikationsstreuung oder kausale Überlegenheit zu anderen Policies. JAX-spezifische öffentliche
Objektbeobachtung; keine ALE-Gleichwertigkeit. Der Runtime-Audit umfasst die ausgewählten
Dateien, nicht das gesamte Betriebssystem.

Alle Auswertungen der Archivierung verwenden ausschließlich vorhandene Dateien. Keine neuen
Spiele, Evaluationen, Modellaufrufe oder Lernerhinweise. Große komprimierte Rohhistorien
bleiben lokal erhalten und über `raw-artifacts.json` referenziert. Kompakte Belege, Policy,
Lernnotizen, Fehler-/STOP-Status, Einzelresultate und Nutzungsdaten werden auf `seaquest-v4.2`
committet. Frostbite ist separat weiterhin aktiv; der gemeinsame Heartbeat bleibt aktiv.
