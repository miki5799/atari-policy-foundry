# Ideenkatalog: übertragbare Counterexample-Guided Repair

Angelegt am 14. September 2026 auf Wunsch des Nutzers. Koordinatorwissen;
kein automatischer Export an unabhängige Lerner. Der Umsetzungsstatus steht je
Eintrag; der Katalog autorisiert weder zusätzliche Runs noch Panelverbrauch.
Die inzwischen implementierte Übernahme öffentlicher Ereignisfenster wird getrennt in
[OCATARI_UEBERNAHMEN.md](OCATARI_UEBERNAHMEN.md) geführt. Privilegierte Diagnose
und Diagnosezugriffs-Ablationen sind nicht Gegenstand dieses Katalogs.

## I-01 — Gegenbeispiele nach Erkenntnis- und Reparaturnutzen auswählen

Status: offene Forschungsintervention; auf ausdrücklichen Wunsch aufgenommen.
Aus vielen Kandidaten Fälle wählen, die konkurrierende Hypothesen trennen,
relevante Entscheidungen betreffen, neue Fehlerklassen abdecken oder günstige
Bestätigungstests ermöglichen. Nicht einfach häufigsten Tod/größten Rewardverlust
als wissenschaftlich wichtigsten Fall voraussetzen. Informationsgewinn ist
zunächst geschätzt, nicht bekannt. Erfolgs- und Nicht-Ereignisfenster einbeziehen.
Vergleich: gezielte Auswahl gegen zufällige/zeitlich verteilte oder einfache
Fehlerauswahl bei gleichem Messzugriff und Gesamtbudget; anschließend unabhängige
Reparatur- und Transferergebnisse prüfen. Suchkosten und Auswahlbias ausweisen.

## I-02 — Ausführbare Gegenbeispiel-Sammlung und Regression

Status: Idee; Historienspeicher und Notizen ersetzen sie nicht.
Jeder Fall speichert öffentliche Vorgeschichte, Setup-Rezept, Policy-/Modellversion,
Vorhersage oder erwartete Eigenschaft, Geltungsbereich, Testhorizont und Belege.
Repairs werden auf alten Fällen und neuen Ankünften getestet, mit
pass/fail/unknown und expliziten Zielkonflikten. Ein alte Eigenschaft verletzender
Returngewinn ist nicht automatisch ein unzulässiger Kandidat. Bei fehlendem
Restore erneutes Erreichen statt behaupteter Zustandsgleichheit; Budgetverbrauch
einschließlich Setup ausweisen. Prüfen: weniger wiederkehrende Fehler und bessere
Übertragung bei vergleichbaren Gesamtkosten, nicht bloß mehr grüne lokale Tests.

## I-03 — Unbesuchte Situationen und Belohnungsmöglichkeiten erschließen

Status: Idee.
Konkurrierende Strategiehypothesen, positive Vergleichsverläufe und eine
lernerdefinierte Repräsentation der erreichten Situationen nutzen. Neuheit allein
ist kein Fortschritt; stochastische Beobachtungsdetails dürfen nicht beliebig viele
scheinbar neue Zustände erzeugen. Ungetestete Möglichkeiten sind Hypothesen,
keine belegten Gegenbeispiele. Prüfen: zusätzliche relevante Situationen,
vollständiger Aufgabenerfolg und Return; kein Atari-Level-/Raumverzeichnis vorgeben.

## I-04 — Unterschiedliche Fähigkeiten bewahren und kombinieren

Status: Idee.
Ein versioniertes Portfolio hält unterschiedliche beobachtete Fähigkeiten neben
dem Return-Incumbent. Auswahlkriterien entstehen aus Aufgabenvertrag oder
öffentlichen Belegen, nicht aus alten Spielkenntnissen. Kombinationen müssen
Übergänge, kompatibles Gedächtnis und ganze Aufgaben bestehen. Ein erfolgreiches
Teilsegment ohne wiederholbare Ankunft oder Anschlussverhalten ist keine robuste
Fähigkeit. Prüfen: Rückschritte, neu erreichte Teilziele und vollständige Erfolge.

## I-05 — Weltmodelle auf richtige Handlungsentscheidungen prüfen

Status: Idee; vorhandenes `test_predictions` ist ein Baustein.
Vorab Prognosen für konkurrierende Aktionen/Policies abgeben. Prüfen, ob das
Modell relevante Unterschiede, Risiken und langfristige Folgen richtig ordnet,
einschließlich Unsicherheit und Gedächtnisbedarf. Keine perfekte Umgebungskopie
verlangen. Bei begrenzten Vergleichsrollouts Rangfolge ebenfalls mit Unsicherheit
berichten; beste getestete Alternative ist nicht bewiesen optimal. Prüfen:
Entscheidungsranking und nachfolgende Policyverbesserung auf unbenutzten Fällen,
zusätzlich zu gewöhnlichen Prognosefehlern.

## I-06 — Den kausalen Beitrag gezielter Gegenbeispiele isolieren

Status: Studienidee; keine festgelegte Runzahl, kein Startauftrag.
Gleiche Ausgangsbedingungen, Beobachtung, Modell, Werkzeuge und Gesamtbudgets;
gezielte Fallauswahl/Reparaturfeedback als klar deklarierte Intervention.
Zuerst gemeinsame Fälle für Reparaturfähigkeit, später getrennte End-to-End-Runs
für Finden plus Reparieren. Die Kontrollbedingung darf selbst CE-artig denken;
der randomisierte Effekt ist das angebotene Verfahren. Unabhängige Lernläufe
sind Replikate, nicht einzelne finale Episoden derselben gelernten Policy.
Messgrößen: vollständiger Aufgabenerfolg/Return, Regression, Transfer, unbekannte
Ausgänge, Such-/Interaktionskosten und Modell-/Kontextkosten. Atari-Scores immer
auch in HNS; für andere Aufgaben passende Erfolgskriterien statt Atari-HNS.

## I-07 — Kleine Kontextausgaben bei vollständig zugänglichen Belegen

Status: Ausgabehierarchie und Bytegrenzen in v4.1-ocatari.1 umgesetzt;
Messung von Kontextkosten und kontrollierte Ablation bleiben offen.
Kurzer Bericht, paginierter Ereignisindex, Fenster auf Abruf, dann Rohbelege.
Überlappungen und Wiederholungen reduzieren; abgeschnittene Ansichten kenntlich
machen. Kontextgröße und gespeicherte Daten getrennt messen. Ausgabe-/Abrufbudget
zwischen Bedingungen konstant halten; sonst kann ein Vorteil durch bessere
Kontextverwaltung statt durch CE-Auswahl entstehen. Keine wirkliche
Tokenersparnis oder Leistung behaupten, bevor sie gemessen wurde.

## I-08 — Transfer mit und ohne exaktes Restore

Status: außerhalb des aktuellen Untersuchungsraums; kein beschlossener Versuchsarm.
Der Nutzer stellt klar, dass Restore bewusst die Simulation von Weltmodellen
abstrahiert und erleichtert. Sein Verzicht ist keine Voraussetzung oder Aufgabe
der aktuellen Methodik. Der folgende Ansatz bleibt eine spätere Erweiterung.
Kernmethode nach Entwicklung einfrieren, auf andere Aufgabenfamilien übertragen;
Adapteränderungen von Algorithmusänderungen unterscheiden. Restore als optionale
Fähigkeit deklarieren. Ohne Restore über Setup-Rezepte, natürliche Ankünfte und
Offline-Tests arbeiten; keine identischen Gegenfakten versprechen. Kosten des
erneuten Erreichens einschließen. Resultate getrennt für neue Instanzen,
neue Aufgaben und neue Domänen ausweisen. So wird sichtbar, wie stark der Effekt
an günstigen Atari-Simulatorfähigkeiten hängt.

## Arbeitsreihenfolge als Empfehlung

Die Ereignisfenster mit nachvollziehbarer, begrenzter Ausgabe sind umgesetzt.
Als nächste offene Ansätze bieten I-02 und I-05 eine messbare Reparaturgrundlage. I-01/I-03/I-04
erweitern Auswahl und Exploration; I-06 und I-08 prüfen Ursachen und Reichweite.
Das ist eine Empfehlung, keine verbindliche Experimentplanung. Unterschiedliche
Verbesserungen nicht gleichzeitig als eine unzerlegbare Intervention einführen.


## I-09 — Umfang der Einstiegsdokumentation ablatieren

Status: spätere Ablation, keine substanzielle Kürzung für die aktuelle JAXAtari v4.1.
Der Nutzer berichtet gute Erfahrungen mit der ausführlichen Pflichtlektüre.
Vergleiche bei identischen Tools, Informationen und Budgets den bisherigen Einstieg
mit einem kurzen Einstieg plus Referenz auf Abruf. Messe tatsächliche Kontextkosten,
Fehlbedienungen, Experimentnutzung und Gameplay-Ergebnisse einschließlich HNS.
Historische Hinweise auf entfernte Optionen dürfen bereits jetzt entfallen;
notwendige Aktualisierungen der API und des Forschungsprotokolls sind keine Ablation.
