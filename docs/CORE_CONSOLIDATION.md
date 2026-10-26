# Konsolidierung: aktueller Stand

Stand: 26. Oktober 2026. Einstieg für weitere Arbeit; keine historische Aufgabenliste.

## Umgesetzt

- Gemeinsamer Kern unter `src/jaxatari_harness/`: Vorbereitung, Broker/Werkzeuge,
  Budgetierung, Lernen, Policy-Auswahl, Finalevaluation und Abschluss.
- Zentrale `.runs/`-Ablage; Worktrees sind keine Runbesitzer. Geschlossene Histories
  werden geprüft komprimiert und auf Hugging Face ausgelagert, bei Bedarf gelesen.
- Betriebscode unter src/tools, keine gepflegten Parallelquellen unter .local.
- Begrenzte unveränderliche Quellenpakete aus Git-Commits, Identität aus Commit
  und Dateimanifest; expliziter Installationskontext. Gemeinsame kompatible
  Pythonumgebung und jeweils eigene Learner-Capsule bleiben getrennt.
- Paketcode auf main: 33b228a7/0a5a85b1; Einstiegsbereinigung: 2ab37c16.
  Kein produktives Paket aktiviert; bestehende Routen und Pins unverändert.
- [Vereinfachte Konfiguration](RUN_CONFIGURATION.md): vier wissenschaftliche
  Runabschnitte, unabhängige Evaluationen und erzeugter Ausführungsnachweis.
  Studien referenzieren Evidenz ohne technische Runmitgliedschaft.
  Implementiert und synthetisch geprüft; noch keine produktive Umschaltung.

## Offen und bewusst zurückgestellt

1. Die auf Nutzerwunsch umgesetzte Vereinfachung gemeinsam prüfen;
   [Bestandsabgleich und Grenzen](../research/jaxatari/coordination/run-configuration-20261026/RESULT.md).
   Historische Verträge sind erhalten; ihre Archivierung ist nicht beschlossen.
2. Danach produktive Quellen-/Paketauswahl, Qualifikation und Umschaltung festlegen.
3. Weitere A2/A3- und v3/v4-Kombinationen nach konkretem Forschungsbedarf prüfen.
   Katalogeintrag bedeutet keine reale Ausführungsqualifikation.
4. [Dashboard-Aufgaben](DASHBOARD_PLAN.md) separat bearbeiten.

Ältere JAXAtari-/Backendsonderfälle und OCAtari bleiben Archivthemen. Resume ist
interne Fehlerbehandlung für konkret unterbrochene Runs, keine Forschungsbedingung.
Historische Runs brauchen lesbare Ergebnisse/Herkunft, keine Neuimplementierung
ihrer ursprünglichen Ausführungsumgebung. Checkoutbereinigung ist abgeschlossen
beziehungsweise außerhalb dieses Arbeitsplans.

## Nachgewiesener Umfang

Die Übernahme vom 20. Oktober verlangte zentral lesbare Altresultate, dokumentierte
Starts, vollständigen Ablauf, Speicherung/Abschluss und echte kleine Pfadtests.
Drei technische Runs (autonom Trajectory, S-K4, R-K4) bestanden: 5.600 Frames,
sechs Finalepisoden, negativer Werkzeugzugriff ohne verbrauchten Versuch.
Blind/Scalar besitzen ergänzende Gateprüfungen. Das ist weder ein Leistungsnachweis
noch die Qualifikation aller Profile. Laufquelle c67ed5a9, Nachfolger ee4e6b10.
[Originale Abnahmebelege](../research/jaxatari/coordination/core-qualification-20261020/README.md).
Spätere Forschungsverfahren besitzen eigene Verträge; die fünf damaligen Profile
sind kein kanonischer oder vollständiger Forschungsumfang.

## Weiterführende Unterlagen

- [Projektstand](../PROJECT_STATE.md): Forschung und aktuelle Ergebnisse.
- [Verfahren und Befehle](PAPER_SCAFFOLDS.md), [Betrieb und Speicher](RUN_STORAGE.md).
- [Paketvertrag und Abnahme](../research/jaxatari/coordination/runtime-packaging-20261023/RESULT.md).
- [Historische Verträglichkeitsgrenzen](../research/jaxatari/coordination/runtime-packaging-20261023/COMPATIBILITY.md).
- [Scaffold-Inventar](../research/jaxatari/coordination/scaffold-porting-matrix-20261019/MATRIX.md):
  historische Methoden/Quellen, kein aktueller Fortschrittsplan.
- [Speicherübernahme und Archivierungsnachweise](../research/jaxatari/coordination/STORAGE_EVIDENCE.md).

Frühere Zwischenpläne und Agentenprotokolle wurden nach Abschluss entfernt;
Commit 2ab37c16 und die vorangehende Git-Historie erhalten ihre versionierten Fassungen.
