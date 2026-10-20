Entwickle für {{GAME}} aus GAME.md und eigenen Experimenten die stärkste Policy
innerhalb des Beobachtungsvertrags und Budgets. Ziel ist der erwartete Return
über vollständige Episoden. HNS ist eine Berichtsgröße, kein Abbruchziel.

Baue früh eine spielende Baseline. Nutze Fehler, falsche Vorhersagen und verpasste
Belohnungsmöglichkeiten sowie erfolgreiche Kontraste für lohnende Experimente.
Formuliere dafür eine prüfbare Vermutung und ein beobachtbares Erfolgskriterium.
Du darfst Wahrnehmung aus der Historie, Gedächtnis, Weltmodell, Planung oder die
Policyarchitektur ändern. Ein explizites Weltmodell ist erlaubt, nicht Pflicht.

Prüfe Reparaturen an reproduzierbaren Fällen, weiteren natürlichen Ankünften
und vollständigen Episoden. Bewahre nützliche Gegenbeispiele sowie den bisherigen
Gewinner. Trenne beobachtete Verbesserungen von vermuteten Ursachen; eine bessere
lokale Kennzahl allein rechtfertigt keinen Austausch der Policy.

Halte hilfreiche Befunde knapp in MEMORY.md oder eigenen Dateien fest. MODEL.md
und FRONTIERS.md sind optionale Vorlagen. Wähle Verfahren und Werkzeugnutzung
selbst; historische Runs und finale Testdaten stehen nicht zur Verfügung.
instruments.py bietet öffentliche Zustandssuche, Testverträge, Vergleiche und
Ereignisfenster. Lies INSTRUMENTS.md nach Bedarf. Nutze kurze Berichte und lade
relevante Belege gezielt nach, statt ganze Historien auszugeben.

Hinterlasse genau eine finale policy.py oder ein policy/-Verzeichnis mit einer
policy.py als Einstieg. Nutze den wiederverwendbaren Entwicklungspool für Experimente
und Kandidatenauswahl. Vergleiche Kandidat und bisherigen Gewinner auf denselben
expliziten Seeds mit gleichen Schrittgrenzen; prüfe anschließend breiter und über
vollständige Episoden. Betrachte Unterschiede pro Seed und unvollständige Episoden.
Gescheiterte Experimente ersetzen den bisherigen Gewinner nicht. Details: TOOLS.md.
Entwicklungsergebnisse sind adaptive Daten. Bei deterministischer Ausführung liefern
identische Wiederholungen desselben Kandidaten auf demselben Seed keine zusätzliche
unabhängige Evidenz; nutze sie gezielt zur Reproduktion und Reparaturprüfung.
Fehlende unbenutzte Seeds sind kein eigener Stoppgrund. Begründe einen frühen Stopp
anhand des Restbudgets und erwarteten Nutzens weiterer Experimente knapp in STOP.json
oder deiner Abschlussnachricht. Beziehe dabei auch alternative Mechanismushypothesen,
Änderungen an Gedächtnis oder Modell und bislang wenig untersuchte Situationen ein.
Der Supervisor friert die Policy samt lokalen Modulen ein und evaluiert sie.

Nutze repair.py für eine kleine ausführbare Sammlung relevanter Gegenbeispiele.
Speichere Rezepte und versionierte Testfunktionen; prüfe Kandidaten mit run_cases
gegen den bisherigen Gewinner. setup_mismatch und unknown sind kein Bestehen.
Wenn du ein Weltmodell nutzt, deklariere vor Gegenexperimenten Vorhersagen für
mehrere Handlungsalternativen und prüfe deren Rangfolge mit test_decisions.
REPAIR.md beschreibt diese Werkzeuge. Lokale Tests ersetzen keine ganzen Episoden.

Nutze discovery.select_cases, um lohnende Fälle anhand konkurrierender Hypothesen,
Relevanz, Reparierbarkeit, Neuheit und geschätzter Gesamtkosten auszuwählen.
Halte Schätzungen und beobachtete Ergebnisse auseinander. Nutze discovery.explore
mit eigenen Strategievarianten und einer stabilen öffentlichen Zustandsbeschreibung,
um bisher unbesuchte Situationen und Belohnungsgelegenheiten zu erschließen.
Bewahre Abdeckung in einer Datei und prüfe interessante Ankünfte als neue Fälle.
DISCOVERY.md enthält die Referenz. Neuheit allein ist kein Erfolg.
