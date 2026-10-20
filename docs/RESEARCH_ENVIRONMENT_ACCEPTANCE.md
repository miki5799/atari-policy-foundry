# Abnahme einer arbeitsfähigen Forschungsumgebung

Verbindlicher Nutzerauftrag vom 20. Oktober 2026. Diese Reihenfolge ersetzt die
frühere Forderung nach lückenloser historischer Portierung vor main-Übernahme.
Eine reine Codeübernahme ohne nutzbaren Forschungsablauf genügt nicht.

## Übernahmeziel

Können wir unsere gegenwärtige Forschung vollständig im neuen Framework
betreiben und dabei auf ihre bisherigen Ergebnisse zugreifen?

| Bereich | Abnahmezustand |
|---|---|
| Bestehende relevante Runs | Zentrale Migration und begrenzte historische Leserprüfung bestanden; Originalmethoden und Fehlstellen bleiben erhalten |
| Neue Runs | `tools/run_scaffold.py paper start` und `core start`; fünf aktuelle Profile, dokumentierte Befehle |
| Vollständiger Ablauf | Drei echte Durchläufe: autonom, S-K4 und R-K4, einschließlich Auswahl und jeweils F2 |
| Speicherung | Alle drei unter gemeinsamer `.runs/`; Katalog, bestätigter eigener Abschluss und geprüfte gzip-Kompression bestanden |
| Praktischer Nachweis | 5.600 echte Frames, sechs Finalepisoden; verbotener interaktiver Zugriff abgewiesen ohne konsumierte Evaluationsversuche; echte Leser bestanden |

**Abnahme für diesen aktuellen Umfang bestanden.** Details und Grenzen:
[versionierte Evidenz](../research/jaxatari/coordination/core-qualification-20261020/README.md).
Die Laufquelle ist c67ed5a9; der installierte Nachfolger ee4e6b10 korrigiert
Lesemetadaten und ergänzt CLI-Aliase. Blind/Scalar haben gezielte Gateprüfungen;
der gemeinsame autonome Ablauf wurde mit Trajectory real ausgeführt. Keine
Aussage über hohe Scores, lange Lastläufe oder historische Vollständigkeit.

## Forschungsumfang als belegter Ausgangspunkt

`docs/PAPER_SCAFFOLDS.md` und die installierte Routingtabelle benennen:
- autonomous-blind, autonomous-scalar, autonomous-trajectory;
- search-independent, search-revision;
- derzeit King Kong / Codex GPT-6.1-Sol xhigh.

Diese Auswahl ist der erste belegte Übernahmeumfang, kein Anspruch, sämtliche
aktuellen Nutzerabsichten abschließend zu kennen. Weitere tatsächlich benötigte
Verfahren müssen aus laufenden Forschungsaufträgen nachgewiesen und ergänzt
werden. Ältere C4/search-information-Verfahren sind separat ausgewiesen und
werden nicht ohne Bedarf zum Übernahmeblocker erklärt.

## Priorisierung

1. Zwingend vor Übernahme: aktuelle Scaffold-/Controllerkombinationen, relevante
   Daten und Leser, Standardstart und vollständiger Abschluss.
2. Danach: historische Varianten für konkret geplante Vergleiche/Ablationen.
3. Zurückstellen oder archivieren: ungenutzte Foundries/Backendvarianten, alte
   Kontextmechanismen und Rekonstruktion alter Ausführungsumgebungen ohne Bedarf.

Run-Migration bedeutet Datenzugriff mit unveränderter Methode/Herkunft, keine
Neuausführung historischer Runs unter moderner Semantik. Fehlende Artefakte werden
als fehlend ausgewiesen. Wiederaufnahme nur für konkret betroffene unterbrochene
Runs, nicht für abgeschlossene historische Runs.

Foundation-Budget-/Speicherkontrolle wird übernommen, soweit aktuelle Verfahren
sie benötigen. Zuverlässiger eigener Prozessabschluss ist erforderlich; jede
alte Telemetriekomposition und CLI-Sonderregel muss ihren heutigen Nutzen
begründen. Änderungen wissenschaftlicher Bedingungen werden ausdrücklich
benannt, nicht als quellenidentische Reproduktion ausgegeben.

## Übernahme nach main

Erst wenn die fünf Abnahmebereiche gemeinsam erfüllt sind. Historische
Vollständigkeit ist dafür nicht erforderlich. Bestehende Daten, Sourcepins und
Ergebnisse bleiben unverändert. Produktive Starts müssen die neue dokumentierte
Umgebung tatsächlich verwenden; ein nebenher unbenutzter Paketimport genügt nicht.

Session-Arbeitsplan: /tmp/jaxatari-konsolidierung/ARBEITSPLAN.md.
