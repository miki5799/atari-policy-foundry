# Research framework redesign · B0

Basis ist `32f24def`. Diese erste vertikale Scheibe ändert die öffentlichen
Policytests, die Abgabe und die unabhängige Bewertung.

- Synchrone und asynchrone Tests verwenden denselben Jobausführer. Die
  eingereichten Quellbytes bestimmen die SHA-256-Identität und die Policy in
  jeder Episode. Fertige Jobs bleiben in der vorhandenen SQLite-Ablage
  abrufbar. Nur aktive Jobs belegen einen Jobplatz im Speicher.
- Blind erhält eine Bestätigung des verbrauchten Testversuchs. Scalar erhält
  beobachtete Returns samt Umfang und Gültigkeit. Trajectory und Rollout
  verwenden dieselbe Projektion der aufgezeichneten öffentlichen Trajektorie.
  Technische Fehler und Abbruch erhalten Teilbefunde und beobachtete Frames.
  Eine bekannte Unterbrechung gibt den ungenutzten Teil der Chunk-Reservierung
  frei. Bei einem technischen Ausführungsfehler bleibt die konservative
  Buchung bestehen.
- `python finish.py` setzt den Abgabepunkt, schließt die Testzulassung und
  unterbricht laufende Jobs. Der Broker erfasst die aktuelle Quelle privat.
  Der Supervisor veröffentlicht den geprüften Snapshot nach dem Stoppen der
  eigenen Prozesse und dem Schließen der Lernablage. Bei einem Wall-Budgetstopp
  wird die letzte gespeicherte Quelle geprüft. Eine ungültige oder fehlende
  Auswahl endet sichtbar ohne evaluierbare Policy. Ein technischer Learnerfehler
  vor Abgabe lässt den Zwischenstand für die Prüfung erhalten.
- Die unabhängige Evaluation verlangt `horizon_return` mit Framehorizont
  oder `episode_return` mit natürlichem Episodenende. Erst nach Freeze kann
  sie aus einem ausdrücklich gewählten Auftrag starten. Fehlende, unterbrochene
  oder technisch fehlgeschlagene Episoden verhindern einen vollständigen
  Panelmittelwert. Die bestehende Registry und deren Seedallokation bleiben
  maßgeblich.

## Gemessene Vereinfachung

| Funktionsumfang | Vorher | Nachher |
|---|---:|---:|
| Ausführungsschleifen für öffentliche Policytests | 3 | 1 |
| Jobaufbewahrung | 3 Protokollwerte, 2 Ablagepfade | 1 SQLite-Pfad |
| Broker, Jobausführung und beide Projektionsmodule | 1.477 Zeilen | 1.247 Zeilen |
| Dieselben Module plus Abgabe, Lifecycle, Bewertung und Scoring | 2.221 Zeilen | 1.959 Zeilen |
| Öffentlicher Informationsclient, CLI und gemeinsamer Abgabeclient | 364 Zeilen | 193 Zeilen |

Die Zeilenzahlen vergleichen vollständige Module desselben Funktionsumfangs.
Neue Module zählen auf der Nachher-Seite. Test- und Berichtstexte sind
ausgenommen. Die geänderten Produktions- und Konfigurationsdateien unter
`src/` und `configs/` verlieren zusammen 587 Zeilen.

## Synthetische Abnahme

39 gezielte Unittest-Fälle liefen erfolgreich. Sie decken Quellidentität,
Abbruch während eines laufenden Workers, Teiltrajektorien und Abrechnung,
vorherige Start- und Fold-Semantik, Replay und Informationsgrenzen über die
dauerhafte Mailbox, die bestehenden Rollout-, Session- und OpenCode-Zugänge,
Abgabe ohne Foldpflicht, Budgetfallback, eingefrorene Einzel- und Modulquellen,
beide Bewertungsziele und den registrierten Evaluationsablauf in einer
temporären Installation ab. Der instrumentierte Codex-Lifecycle wurde mit
einem synthetischen Prozessbaum geprüft. `git diff --check` und `node --check`
für die geänderten nativen OpenCode-Tools liefen erfolgreich.

Es wurden synthetische Policies und Laufzeitdoubles verwendet. Die
temporäre Testregistry und deren Seedwerte gehörten ausschließlich zum Fixture.

## Verbleibender Zielumfang

Der vorhandene Methodenkatalog, die Rollen- und Horizontregeln und die
Policy-Formatvarianten bilden weiterhin die Lernoberfläche. Die gemeinsame
konfigurierbare Lernziel- und Train/Validation/Test-Oberfläche, fortlaufend
frische Starts, vereinheitlichte Prognose-/Reparaturwerkzeuge sowie Migration
historischer Konfigurationen und Artefakte stehen aus. Das optionale OpenCode-
Journal hat weiterhin einen evidenzgebundenen Einreichungsweg. Die externe
Suche behält ihre Kandidatenauswahl und ihr eigenes Entwicklungsscoring.
Foundation behält die vorhandene qualifizierte Prozessbaum-Abschaltung.
Die Lern-Mailbox verarbeitet synchrone Anfragen seriell. Ein paralleler
Abgaberequest wartet dort bis zum Ende des gerade beantworteten Sync-Aufrufs.
Eine manuelle Evaluationsentscheidung für einen technischen Zwischenstand
braucht weiterhin eine separate Freeze-Entscheidung.
