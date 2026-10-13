# Frostbite v4.2 — abgeschlossen und auditiert

Run `jaxatari-frostbite-v42-sol-xhigh-20260911-01`, unabhängiger Sol/xhigh-Lerner.
Abschluss: **11. September 2026, 16:49:03.103884 UTC (18:49:03 MESZ)**.

## Finale Ergebnisse

Alle 20 reservierten Seeds **1400000–1400019** als individuelle Ergebnisse geprüft:
**20 natürliche Spielenden, keine finalen Zensierungen, keine finalen Fehler.**
80.160 zusätzliche native Frames für die finale Evaluation. Natürliche Returns
unabhängig aus allen Einzelresultaten nachgerechnet, einschließlich Median und
IQM als Mittel der mittleren zehn sortierten Returns:

| Kennzahl | Punkte | HNS |
|---|---:|---:|
| Mittelwert | 5.406,50 | 125,10 % |
| Median | 5.450,00 | 126,12 % |
| IQM | 5.075,00 | 117,34 % |
| Minimum | 2.880,00 | 65,93 % |
| Maximum | 9.000,00 | 209,27 % |

HNS = 100 × (Score − 65,2)/(4.334,7 − 65,2), nach
[Google DeepMind DQN Zoo](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py).
Das ist eine deskriptive Original-Atari-Referenzskala für JAX-Ergebnisse;
Umgebung und Evaluationsbedingungen sind nicht gleichgesetzt.
Einzelresultate und originale Evaluator-Logs: `evaluation/`; unverändertes
Supervisor-Ergebnis: `result.json`; HNS-Daten: `hns.json`.

## Lernen und geschützte Tests

Lernen von 15:36:29.365136 bis 16:47:43.840704 UTC:
**4.274,475568 Sekunden (71m14,48s)**, **702.911** verrechnete und abgeschlossene
native Frames aus 1.000.000; Zeitlimit 7.200s. Freiwilliger Stopp, Exitcode 0.
Je einer von zwei Modellvalidierungs- und Promotion-Folds verbraucht.
Die finale Policy wurde mit demselben SHA-256 in beiden geschützten Folds geprüft:

| Geschützter Test | Natürlich | Ø Punkte | HNS |
|---|---:|---:|---:|
| model-validation-1 | 4 | 6.362,50 | 147,50 % |
| promotion-1 | 4 | 6.862,50 | 159,21 % |

Zusammen acht natürliche geschützte Episoden: Ø 6.612,50 Punkte / 153,35 % HNS.
Der Lerner berichtet für die v11-Entwicklung Ø 7.527,50 / 174,78 % HNS
über acht Explorationseeds. Dieser frühere Batch hat einen anderen Datei-Hash
als die exakt eingefrorene Policy; er wird deshalb nicht als eigener
Explorationstest des finalen Hashes ausgegeben. Wiederholte Explorationsseeds
sind keine unabhängigen Replikate, und getestete Varianten sind nicht automatisch
die finale Auswahl. Finale und Entwicklung benutzen unterschiedliche Panels.

27 abgeschlossene Entwicklungsbatches enthalten 138 Episoden: **134 natürlich,
vier Decision-Guard-Zensierungen**. Drei zensierte Warteepisoden gehören zur
später verworfenen Hold-Variante. `development-batches.json` enthält natürliche
Mittelwerte und die zensierten Originalrecords getrennt; Rohmittelwerte sind
explizit als Mittel aller erfassten Returns benannt.
Drei `FileNotFoundError`-Mailbox-Anfragen während des Lernens bleiben erhalten;
sie waren keine finalen Evaluationsfehler. Keine Reparatur oder Wiederholung
bei der Archivierung.

## Policy und verbleibende Grenzen

Finale Policy: `bear-timed-entry-v11`, **14.989 Bytes**, SHA-256
`e3fec68875395e693d3f1053fcae83b3927ffb30ad14152b6504485e0049a23a`.
Der eingefrorene Lernerbericht beschreibt vorausberechnete Landepositionen,
pro Sprung festgehaltene Ziele, Iglu-Eintritt und eine zeitlich abgestimmte
Bärenpassage. Die verbliebene Schwäche betrifft spärliche Eisschollen und
nicht erreichbare diagonale Landepunkte. Allgemeine Reparaturversuche minderten
die Robustheit; Wartevarianten führten teilweise zu zensierten Episoden.
Diese Mechanismen wurden bei der Archivierung ausschließlich anhand der
vorhandenen Lernnotizen eingeordnet, ohne neue Spielausführung.

## Freeze, STOP und tatsächliche Nutzung

Policy in Kapsel und Freeze, Freeze-Hash, Runtime-Manifest und alle drei im
Freeze gehashten Forschungsartefakte stimmen überein. **4.244 ausgewählte
Runtime-Dateien**, **55 Paketversionen**, Python-Version/Binary-Hash und
Upstream-Commit geprüft, keine Abweichung. MEMORY.md ist zusätzlich als
Freeze-Kopie erhalten, jedoch nicht Teil der drei vorab gehashten
Forschungsartefakte. Der Audit deckt die ausgewählten Dateien ab, nicht ein
vollständiges Betriebssystem-Abbild.

STOP war erforderlich und wurde vom Supervisor **akzeptiert**.
Das originale STOP.json und beide True-Flags bleiben unverändert erhalten.
Keine nachträgliche Zertifikatskorrektur oder erneute Zertifizierung.

Tatsächlicher CLI-Record: **23,671,718 Input-Tokens**, davon
**23,020,288 gecacht** und 651,430 ungecacht;
**121,070 Output-Tokens**, darin 55,245 Reasoning-Tokens.
Cache- und Reasoning-Werte sind Teilmengen. `usage.json` und
`learner-events.jsonl.gz` bewahren den tatsächlichen `turn.completed`-Record.

## Geltungsbereich und Archiv

Produktionsquelle `84ac7a953d3b3ef10aeefa94771fb9125ab8892e`, Startbelege
auf `frostbite-v4.2@f563645`. Keine Sticky Actions oder NOOP-Starts,
Aktionswiederholung vier, originale v4-Seed-Zuordnung. Ein unabhängiger
JAX-spezifischer Discovery-Lauf; keine Aussage über Replikationsstreuung,
ALE-Gleichwertigkeit oder kausale Überlegenheit.

Alle Archivprüfungen verwendeten bestehende Dateien. Keine neuen Spiele,
Extra-Evaluationen, Modellaufrufe oder Hinweise an den Lerner. Große
komprimierte Rohhistorien bleiben lokal erhalten, mit Hashes unter
`raw-artifacts.json`; kompakte Belege werden auf `frostbite-v4.2` committet.
Seaquest ist bereits unter `seaquest-v4.2@b665953` archiviert. Nach Aktualisierung
der kanonischen Koordination wird der gemeinsame Beobachtungs-Heartbeat pausiert.
