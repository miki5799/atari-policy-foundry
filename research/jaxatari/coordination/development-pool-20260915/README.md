# Gemeinsames Entwicklungsprotokoll — 15. September 2026

Gilt für neue Exporte der aktuellen JAXAtari-v4.1-Familie (v4.1-ocatari,
v4.1.2 und v4.1.3). Frühere Verifikationen und gestartete Runs behalten ihren
ursprünglichen Geltungsbereich. Die Versionsnummern bleiben bestehen; Git und
die eingefrorenen Laufkonfigurationen identifizieren die Protokolländerung.

- Ein wiederverwendbarer Pool 0–23 für Reset, Experimente und Kandidatenauswahl.
  EXPERIMENT.json ist die Quelle; prepare.py setzt die Seeds in TOOLS.md ein.
- Explizite Seeds für CLI/Python-Evaluationen, höchstens acht pro Auftrag.
  Derselbe Validator schützt Reset und Evaluation; keine Fold-Klassen,
  Verbrauchszähler, Claims, Sonder-Preflights oder zusätzliche Ergebnisdatei.
- compare_evaluations wertet vorhandene Ergebnisse paarweise nach Seed aus.
  Gleiche Seeds und Schrittgrenzen sind erforderlich. Gewinne, Verluste,
  Gleichstände und unvollständige Paare bleiben sichtbar. Der Mittelwert nutzt
  nur vollständige Paare; es gibt keine automatische Übernahmeentscheidung.
- Fehlgeschlagene Experimente ersetzen den bisherigen Gewinner nicht.
  Deterministische Wiederholungen dienen Reproduktion/Reparaturprüfung und
  liefern keine neue unabhängige Evidenz. Breite erfordert weitere Situationen.
- Früher Stopp berücksichtigt Restbudget, Mechanismushypothesen, Gedächtnis,
  Weltmodell und wenig untersuchte Situationen. Keine neue Pflichtcheckliste.
- Das verborgene finale Panel bleibt außerhalb des Entwicklungspools und wird
  erst nach Freeze ohne Rückkopplung an den Lerner ausgewertet.

I-02 und I-05 waren bereits auf den bisherigen Explorationsseeds wiederholt
nutzbar. Geändert werden der Übergang zur Gesamtpolicy-Auswahl und der aktive
Zugriff auf 24 statt acht Seeds. Ein Vergleich mit alten Runs untersucht damit
das gesamte geänderte Entwicklungsprotokoll, keinen isolierten Fold-Effekt.
Aussagen über die Methode benötigen mehrere unabhängige Lernläufe.

Die gemeinsame Änderung wird als Git-Patch in den Varianten wiederverwendet;
kein zusätzlicher Vererbungs-, Konfigurations- oder Kompatibilitätsmechanismus.
Gestartete Frostbite-Runs und Seaquest v4.1 werden nicht nachträglich geändert.
Die noch ungestarteten Seaquest-v4.1.2/v4.1.3-Vorbereitungen werden gemeinsam
aktualisiert, mit neuen Capsule-Hashes und unveränderten reservierten Finalpanels.

Verification: full v4.1.3 suite 36/36 including real isolated workers; targeted integration checks and actual public sandbox exports on each propagated variant. Shared core hashes match; supervisor differs only in version labels. Production Python net -83 lines. No new Atari frames, learners or panel use. Detailed commands/results: verification.json and the compact test logs. The current-worktree raw export proof was moved within .local after completion; embedded sandbox paths describe the original check location.
