# Feste historische Publictrace-Erwartungen

Nur vorbereitende Alttrace-Ableitungen; keine privaten Methodencalls oder neue Nutzenmessung.

Inputindex und Afterindex sind nullbasiert; Transition d führt zu Afterindex d+1. JSONL-Zeile d+2 ist einsbasiert (Zeile1: Initialzustand).

| Fall | Input / Zeile | Trigger6/O2<10 | Patrol | Fenster | Ergebnis / Transition | Refill-Samples | minGap | fehlender Player |
|---|---:|---|---|---:|---|---:|---:|---:|
| case-0-original | 436 / 438 | 1/0 | False | 84 | public-refill-success / 519 | 61 | N/A | 0 |
| case-0-original | 953 / 955 | 0/1 | False | 256 | window-expired / 1208 | 29 | N/A | 0 |
| case-0-original | 1418 / 1420 | 0/1 | False | 196 | public-life-loss / 1613 | 42 | N/A | 0 |
| case-0-original | 1842 / 1844 | 1/0 | False | 91 | public-refill-success / 1932 | 75 | N/A | 0 |
| case-0-original | 2543 / 2545 | 1/0 | True | 79 | public-refill-success / 2621 | 63 | N/A | 0 |
| case-0-original | 2988 / 2990 | 1/0 | True | 72 | public-refill-success / 3059 | 65 | 24 | 0 |
| case-0-original | 3374 / 3376 | 1/0 | True | 84 | public-refill-success / 3457 | 68 | 31 | 0 |
| case-0-original | 3841 / 3843 | 1/0 | True | 97 | public-refill-success / 3937 | 63 | 16 | 0 |
| case-3-original | 465 / 467 | 0/1 | False | 87 | public-life-loss / 551 | 1 | N/A | 0 |
| case-3-original | 681 / 683 | 1/0 | False | 105 | public-refill-success / 785 | 82 | N/A | 0 |
| case-3-original | 1144 / 1146 | 1/0 | False | 114 | public-refill-success / 1257 | 63 | N/A | 0 |
| case-3-original | 1612 / 1614 | 1/0 | True | 87 | public-refill-success / 1698 | 65 | 83 | 0 |
| case-3-original | 2132 / 2134 | 1/1 | True | 65 | public-refill-success / 2196 | 61 | 56 | 0 |
| case-3-original | 2471 / 2473 | 1/0 | True | 86 | public-refill-success / 2556 | 70 | 73 | 0 |
| case-3-original | 2990 / 2992 | 0/1 | True | 174 | public-life-loss / 3163 | 30 | 44 | 0 |
| case-3-original | 3277 / 3279 | 1/0 | True | 108 | public-refill-success / 3384 | 82 | 32 | 0 |
| case-3-original | 3895 / 3897 | 1/0 | False | 67 | public-refill-success / 3961 | 61 | 77 | 0 |
