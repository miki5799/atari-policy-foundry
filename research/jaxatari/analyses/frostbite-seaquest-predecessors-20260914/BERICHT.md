# Frostbite und Seaquest: v4.2 gegenüber belegten JAX-Vorläufern

Stand: 14. September 2026. Vergleich vorhandener Resultate; keine neuen Spiele, Lernläufe oder Evaluierungen.

**Frostbite v4.2 übertrifft alle hier belegten JAX-Vorläufer; Seaquest v4.2 fällt deutlich hinter seinen ursprünglichen JAX-Lauf zurück.** Die Versionsabdeckung ist lückenhaft. Es handelt sich um verschiedene Lernläufe, nicht um einen fortlaufenden gemeinsamen Lernverlauf.

## Finale Resultate

Jede Kennzahl ist als **Punkte / HNS** angegeben. Nur natürlich beendete Episoden gehen in die Haupttabelle ein.

| Spiel | Lauf | Natürliche / alle Episoden | Mittelwert | Median | IQM |
|---|---|---:|---:|---:|---:|
| Frostbite | [Ursprünglicher JAX-Run](sources/frostbite-original.json) | 20 / 20 | 2.591,00 / 59,16% | 2.800,00 / 64,05% | 2.750,00 / 62,88% |
| Frostbite | [v2](sources/frostbite-v2.json) | 20 / 20 | 3.173,00 / 72,79% | 3.000,00 / 68,74% | 3.023,00 / 69,28% |
| Frostbite | [v3](sources/frostbite-v3.json) | 20 / 20 | 2.884,50 / 66,03% | 2.835,00 / 64,87% | 2.864,00 / 65,55% |
| Frostbite | [v4, post hoc](sources/frostbite-v4.json) | 19 / 20 | 3.703,16 / 85,21% | 3.050,00 / 69,91% | 3.203,16 / 73,50% |
| Frostbite | [v4.2](sources/frostbite-v42.json) | 20 / 20 | 5.406,50 / 125,10% | 5.450,00 / 126,12% | 5.075,00 / 117,34% |
| Seaquest | [Ursprünglicher JAX-Run](sources/seaquest-original.json) | 20 / 20 | 152.897,50 / 364,00% | 161.695,00 / 384,95% | 158.394,00 / 377,09% |
| Seaquest | [v4.2](sources/seaquest-v42.json) | 20 / 20 | 24.886,50 / 59,11% | 19.280,00 / 45,76% | 22.166,00 / 52,63% |

## Veränderung des Mittelwerts gegenüber v4.2

| Vergleich | Veränderung der Punkte | Veränderung HNS |
|---|---:|---:|
| Frostbite: Ursprünglicher JAX-Run → v4.2 | 108,66% | 65,94 Prozentpunkte |
| Frostbite: v2 → v4.2 | 70,39% | 52,31 Prozentpunkte |
| Frostbite: v3 → v4.2 | 87,43% | 59,07 Prozentpunkte |
| Frostbite: v4, post hoc → v4.2 | 46,00% | 39,90 Prozentpunkte |
| Seaquest: Ursprünglicher JAX-Run → v4.2 | -83,72% | -304,89 Prozentpunkte |

## Einordnung und fehlende Abdeckung

Frostbite: Der ursprüngliche Lauf wurde nach einem vollen Datenträger mit der eigenen Historie fortgesetzt. v2 war frisch, hatte aber nur 30 Minuten / 500.000 Frames Budget. v3 wurde auf Nutzerwunsch nach 35m07s beendet. Seine anschließende kumulative Fortsetzung hat kein Finalpanel: der Entwicklungs-Mittelwert 3.645 Punkte / HNS 83,85% (acht natürliche Episoden) ist kein weiteres Finalergebnis. Für v3.0.1, v3.0.2 und v4.1 wurde in den geprüften Frostbite-Aufzeichnungen kein separater abgeschlossener Finalrun gefunden. Der vorhandene Frostbite-v5-Branch enthält kein belegtes Finalresultat und wird nicht als Nullscore dargestellt.

Frostbite v4: Die ursprüngliche STOP-Prüfung scheiterte am nicht veröffentlichten exakten Schema. Erst eine ausdrücklich autorisierte mechanische Zertifikatskorrektur ermöglichte die nachträgliche Evaluierung der unveränderten Policy. 19 Episoden endeten natürlich; eine erreichte den Guard mit 5.670 Punkten / HNS 131,28%. Der historische Mittelwert über alle 20 Records lautet 3.801,5 Punkte / HNS 87,51% und enthält diese Zensierung. Die Haupttabelle verwendet dagegen ausschließlich die 19 natürlichen Episoden. Deren Mittelwert ist eine bedingte Teilstichprobe, kein vollständiger unverzerrter 20-Episoden-Mittelwert. Gegen den historischen gemischten Wert liegt v4.2 deskriptiv um 42,22% bzw. 37,59 HNS-Prozentpunkte höher; gegen die natürliche Teilstichprobe um 46,00% bzw. 39,90 HNS-Prozentpunkte.

Seaquest: Der Vorläufer ist der eigenständige JAX-Launcher vom 7. September, keine nachträglich zugewiesene nummerierte Scaffold-Version. Er verwendete GPT-6 Astra/high, v4.2 GPT-5.6 Sol/xhigh. Für dazwischenliegende nummerierte Seaquest-Scaffolds wurden keine separaten abgeschlossenen Finalruns gefunden. Beide hier verglichenen Finalpanels enthalten 20 natürliche Episoden; der große Rückgang betrifft auch Median und IQM und entsteht daher nicht nur durch einen einzelnen Spitzenscore.

Alle älteren Haupttabellen-Läufe nutzten Sticky-Wahrscheinlichkeit 0,25, v4.2 nutzt 0. Beide v4.2-Läufe verwenden Sol/xhigh, die früheren Frostbite-Läufe Sol/high. Finalseeds sind verschieden; auch Prompt/Manual, Schutzfalten, Laufzeit-/Assetstände und tatsächlich genutzte Lernbudgets sind nicht durchgängig gleich. Ein einzelner Lernlauf pro Bedingung erlaubt keine kausale Rangfolge der Scaffold-Versionen oder Modelle. Die 20 Seeds sind Episodenreplikate, keine unabhängigen Lernreplikate. OCAtari/ALE-Ergebnisse aus anderen Foundry-Implementierungen gehören nicht zu dieser JAX-Scaffold-Reihe.

## Tatsächlich genutztes Lernen

| Spiel / Lauf | Modell | Zeit | Charged native frames |
|---|---|---:|---:|
| Frostbite ursprünglich | Sol/high | 104m15s, einschließlich Unterbrechung | 890.428 |
| Frostbite v2 | Sol/high | 26m16s | 126.313 |
| Frostbite v3 | Sol/high | 35m07s, Nutzerstopp | 444.627 |
| Frostbite v4 | Sol/high | 57m34s | 593.785 |
| Frostbite v4.2 | Sol/xhigh | 71m14s | 702.911 |
| Seaquest ursprünglich | Astra/high | 48m08s | 999.655 |
| Seaquest v4.2 | Sol/xhigh | 30m29s | 974.126 |

## Methode und Quellen

140 gespeicherte Finalrecords aus sieben Panels erneut aggregiert: 139 natürliche Episoden, eine Guard-Zensierung. Bestehende Aggregate wurden, soweit vorhanden, gegen die Einzelrecords geprüft. Kein vollständiger Runtime-Audit wiederholt; die historischen Audits behalten ihren ursprünglichen Umfang. Quellen sind durch Git-Commit, Pfad und SHA-256 in metrics.json und sources.json identifiziert. Die Originalreports unter sources/ enthalten historische Zahlen und Statusformulierungen; die zeitlich spätere Finalisierung von Frostbite v4 ist maßgeblich.

Für den IQM wird die zentrale Hälfte der sortierten empirischen Verteilung gewichtet gemittelt; bei n=19 werden Randbeobachtungen anteilig gewichtet. Fehlende Versionen werden weder interpoliert noch als Nullresultate eingesetzt.

HNS = 100 × (Score − Random) / (Human − Random). Referenzen: Frostbite Random 65,2 (0% HNS), Human 4.334,7 (100% HNS); Seaquest Random 68,4 (0% HNS), Human 42.054,7 (100% HNS). Quelle: [DeepMind DQN Zoo](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py). Das ist eine deskriptive Original-Atari-Referenzskala; gleiche JAX-/ALE-Bedingungen sind nicht nachgewiesen. Prozentuale Scoreänderungen und HNS-Prozentpunkte sind unterschiedliche Größen.
