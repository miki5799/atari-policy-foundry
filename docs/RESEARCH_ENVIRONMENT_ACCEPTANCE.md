# Abnahme einer arbeitsfähigen Forschungsumgebung

Verbindlicher Nutzerauftrag vom 20. Oktober 2026. Diese Reihenfolge ersetzt die
frühere Forderung nach lückenloser historischer Portierung vor main-Übernahme.
Eine reine Codeübernahme ohne nutzbaren Forschungsablauf genügt nicht.

## Übernahmeziel

Können wir unsere gegenwärtige Forschung vollständig im neuen Framework
betreiben und dabei auf ihre bisherigen Ergebnisse zugreifen?

| Bereich | Erforderlicher Zustand | Aktuelle Evidenz / offene Arbeit |
|---|---|---|
| Bestehende relevante Runs | Zentral auffindbar; Policy, Ergebnisse, Konfiguration, Herkunft und funktionierende Leser | Bestehende .runs-Migration; begrenzte reale Leserprüfung abgeschlossener und fehlender Ergebnisse sowie Tombstone bestanden. Neuer Kern-Metadatenadapter synthetisch geprüft; finale Readback-Abnahme neuer echter Runs offen |
| Neue Runs | Aktuell benötigte Verfahren über dokumentierten Standardbefehl | Bestehender Einstieg tools/run_scaffold.py paper; gemeinsamer neuer Kern noch nicht produktiv angeschlossen |
| Vollständiger Ablauf | Vorbereitung, Lernen, Budgets, Auswahl, Finalevaluation, Abschluss zusammen | Aktuelle autonome Informationsbedingungen und S/R-K4-Suche synthetisch bis Abschluss verbunden; echte Pfadnachweise offen |
| Speicherung | Keine neuen Daten in Worktrees; Übersicht und Abschlusskompression funktionieren | Zentrale Registry einschließlich sieben Suchstarts verbunden; Abschlusskompression nach eigenem close implementiert, gezielte Prüfungen. Produktive Umschaltung und echter Abschlussnachweis offen |
| Praktischer Nachweis | Kleine echte Durchläufe aller benötigten Pfadklassen plus relevanter Fehlerfall | Noch keine entsprechende Gesamtabnahme des neuen Kerns belegt |

Alle Zeilen sind noch offen, bis konkrete aktuelle Evidenz ihren vollständigen
Umfang bestätigt. Profilanzahl und isolierte Quellenparität ersetzen sie nicht.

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
