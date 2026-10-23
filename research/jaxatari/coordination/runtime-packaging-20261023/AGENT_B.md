# Agent B — historische Verträglichkeit

Stand: 23. Oktober 2026. Schritt 2 nach Root-Abnahme von Schritt 1.

- Auftrag: gezielte lesende Analyse relevanter A2/A3- und v3/v4-Familien;
  frühes JAXAtari/OCAtari nur als Archivgrenze. Vier Researchadapter auf
  konkrete heutige Verbraucher prüfen.
- Analysebasis: Schritt-1-Code `1835a66c`, ausgewählte Originalcommits,
  gepflegte `src/`-/`configs/`-Quellen und aktuelle Routing-/Launchbelege.
  Keine Checkout- oder Bestandsanalyse; Hauptcheckout auf `main` belassen.
- Ergebnis: [COMPATIBILITY.md](COMPATIBILITY.md). Kein produktiver Aufrufer
  der vier neuen Researchadapter belegt; nur Testimporte verbleiben. Alte
  installierte Pins verwenden ihre eigenen Originaldateien.
- Paketgrenze: neue Kernprofile benötigen Profilassets unter `configs/`,
  expliziten Installationskontext und externe Simulator-/Interpreteridentität.
  Alte Originale sind wegen konkreter Git-/Pfadannahmen keine direkt
  austauschbaren gitfreien Pakete. Daraus folgt keine pauschale Pflicht zu
  ihrer Rekonstruktion.
- Gemeinsame Pythonumgebung: sechs ausgewählte Requirements-Dateien sind
  bytegleich; keine Laufzeitqualifikation abgeleitet. Framework und jede
  Learner-Capsule bleiben getrennt; A3.2 hat eine echte eigene CLI-/Kataloggrenze.
- Prüfart: ausschließlich Datei-/Gitquellenanalyse; keine Imports historischer
  Runtimes, Tests, Runs, Downloads, Modellaufrufe oder Spielframes.
- Unverändert: Registry, Routing, Pins, laufende Runs, externe Quellen,
  Einstiegshinweise und fremde Evidenzdateien. Keine Subagenten gestartet.
- Status: Analyse abgeschlossen, Root und Implementierungsagent über konkrete
  Adapter- und Ressourcenbefunde informiert; schriftliche Übergabe bereit.
