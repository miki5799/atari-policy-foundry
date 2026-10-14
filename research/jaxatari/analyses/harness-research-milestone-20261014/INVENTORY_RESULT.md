# Bestandsanalyse auf Learner-Ebene

Stand: 14. Oktober 2026. Alle sechs A3.2-Learner und drei 20M-Ergänzungen sind enthalten.
Keine neuen Modellaufrufe, Frames oder Reservierungen. Historische Runtimeverifikation wird nicht wiederholt.

| Run | Finalmean | Lernframes / Cap | Lernwandzeit min | Finalframes | Input / cached / Output |
|---|---:|---:|---:|---:|---:|
| jaxatari-donkeykong-a32-sol61-xhigh-20261006-01 | 103,600.00 | 966,968 / 1,000,000 | 45.37 | 801,620 | 12,351,841 / 12,092,032 / 66,253 |
| jaxatari-donkeykong-a32-sol61-xhigh-20261006-02 | 261,700.00 | 994,436 / 1,000,000 | 53.90 | 1,990,020 | 13,967,161 / 13,553,920 / 72,634 |
| jaxatari-donkeykong-a32-sol61-xhigh-20261006-03 | 115,500.00 | 983,824 / 1,000,000 | 34.89 | 802,100 | 11,899,525 / 11,504,128 / 51,093 |
| jaxatari-kingkong-a32-sol61-xhigh-20261006-01 | 1,666.25 | 995,901 / 1,000,000 | 47.82 | 328,532 | 8,184,970 / 7,982,464 / 67,425 |
| jaxatari-kingkong-a32-sol61-xhigh-20261006-02 | 1,378.75 | 884,766 / 1,000,000 | 18.47 | 381,607 | 4,151,700 / 4,028,160 / 26,224 |
| jaxatari-kingkong-a32-sol61-xhigh-20261006-03 | 1,386.25 | 866,090 / 1,000,000 | 35.38 | 388,648 | 7,566,422 / 7,315,584 / 52,067 |
| jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01 | 5,759.50 | 1,260,637 / 20,000,000 | 119.12 | 59,505 | 12,232,766 / 11,744,640 / 153,982 |
| jaxatari-donkeykong-v412-20m-gpt61-sol-xhigh-20261007-01 | 56,900.00 | 2,263,634 / 20,000,000 | 120.23 | 412,580 | 21,697,882 / 21,263,872 / 169,979 |
| jaxatari-kingkong-v412-20m-gpt61-sol-xhigh-20261007-01 | 1,332.50 | 3,916,220 / 20,000,000 | 52.00 | 394,531 | 9,463,884 / 9,257,088 / 71,362 |

| Kohorte | Learner n | Mittel der Learnermeans | SD zwischen Learnern | CV | Illustrativer t95-Bereich |
|---|---:|---:|---:|---:|---|
| A3.2 · donkeykong | 3 | 160,266.67 | 88,045.12 | 54.9% | -58,449.54 / 378,982.87 |
| A3.2 · kingkong | 3 | 1,477.08 | 163.87 | 11.1% | 1,070.02 / 1,884.15 |
| v4.1.2-20M · donkeykong | 1 | 56,900.00 | nicht schätzbar | — | nicht schätzbar |
| v4.1.2-20M · kingkong | 1 | 1,332.50 | nicht schätzbar | — | nicht schätzbar |
| v4.1.2-20M · mspacman | 1 | 5,759.50 | nicht schätzbar | — | nicht schätzbar |

Die t-Bereiche setzen unabhängige annähernd normalverteilte Learnermeans voraus. n=3 belegt diese Annahmen nicht; die Bereiche sind eine illustrative Sensitivitätsangabe, keine bestätigte Abdeckung. Negative Untergrenzen werden nicht versteckt.

Donkey Kong hat innerhalb jedes Learners 20 identische Outcomezusammenfassungen; King Kong hat unterschiedliche Zusammenfassungen. Daraus folgt weder Trajektorienidentität noch ein kontrollierter Seedwirkungsnachweis. Die statistische Einheit bleibt der unabhängige Learner.

A3.2 und 20M sind kein kontrollierter Vergleich: Informationswege, maximale Lernframes, Finalhorizonte und Panelbedingungen unterscheiden sich. Auch bei gemeinsamem Zeitcap wurden deutlich unterschiedliche tatsächliche Framezahlen genutzt.

Usagefelder stammen aus nativen abgeschlossenen CLI-Turns. Cached Input ist kein zusätzlicher Input; Reasoning Output wird nicht erneut zum Output addiert. Eine monetäre Kostenschätzung oder vollständige Providerrequest-Telemetrie wird daraus nicht abgeleitet.

Maschinenlesbare Einzelverträge, Unsicherheit, Leave-one-out-Sensitivität und Provenienz: `inventory_analysis.json`. Reproduzierbar offline mit `python3 analyze_inventory.py`; lokale Usageaufnahme optional über `--capture-raw-root REPOSITORY`.
