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
Entwicklungsstart [0] mit gleichen Schrittgrenzen und über vollständige Episoden.
Andere Seednummern erzeugen keine neue Spielsituation.
Gescheiterte Experimente ersetzen den bisherigen Gewinner nicht. Details: TOOLS.md.
Entwicklungsergebnisse sind adaptive Daten. Bei deterministischer Ausführung liefern
identische Wiederholungen desselben Kandidaten auf demselben Seed keine zusätzliche
unabhängige Evidenz; nutze sie gezielt zur Reproduktion und Reparaturprüfung.
Fehlende unbenutzte Seeds sind kein eigener Stoppgrund. Begründe einen frühen Stopp
anhand des Restbudgets und erwarteten Nutzens weiterer Experimente knapp in STOP.json
oder deiner Abschlussnachricht. Beziehe dabei auch alternative Mechanismushypothesen,
Änderungen an Gedächtnis oder Modell und bislang wenig untersuchte Situationen ein.
Der Supervisor friert die Policy samt lokalen Modulen ein und evaluiert sie.

Nutze hypotheses.py und HYPOTHESES.md für aktive Hypothesenprüfung: formuliere
konkrete Prognosen mit ausführbarem eigenem Modellcode, suche öffentlich erreichbare
Situationen mit unterscheidenden Vorhersagen und prüfe alternative Fortsetzungen.
Eine schlechte Episode oder Modelluneinigkeit ist erst ein Untersuchungsanlass;
ein Gegenbeispiel braucht einen beobachteten Widerspruch zu einer vorherigen Behauptung.
Suche auch ab späten Checkpoints mit passender Policy-Erinnerung. Berücksichtige
Belohnungsmöglichkeiten, strukturelle Gegenhypothesen und neue Situationen auch dann,
wenn die bisherigen Modelle übereinstimmen. Kein fester Anteil und keine Pflichtzahl.

Bewahre relevante Experimente als kleine ausführbare Fallsammlung mit repair.py.
Prüfe die Reparatur am Auslöser, im bisherigen Korpus, an weiteren Ankünften und in
vollständigen Episoden. Definiere die Auswahl zusätzlicher Fälle vor der Prüfung;
trenne bereits adaptive Fälle von für diese Reparatur noch ungesehenen Fällen.
Nutze für Prognosen und Entscheidungen möglichst dieselben eigenen Funktionen wie
in deiner Policy. Modelle dürfen auch nur die Entwicklung unterstützen: dokumentiere
dann, welche korrigierte Annahme zu welcher Verhaltensänderung führte. Ein vollständiges
Weltmodell ist nicht erforderlich. Bewahre nützliche alternative Driver mit ihrem
Einsatzbereich auch dann, wenn sie als Gesamtpolicy schwächer sind. Die finale Abgabe
bleibt genau eine Policy. Kein lokaler Test erzwingt automatisch einen Kandidatenwechsel.


## Deterministic Pong evaluation

Native seed numbers do not affect Pong gameplay. Sticky actions and startup
NOOPs are disabled. Use the reusable development start seeds=[0]. There are no
seed-based generalization folds or required validation/promotion rounds.
Repeating a deterministic policy is replay, not independent evidence.
The frozen policy receives exactly one final episode, ending at game-over or
200,000 decisions (800,000 native frames maximum), outside the learning budget
and without further learning feedback. Its reserved seed is accounting only.
The result describes the deterministic start, not seed generalization.
