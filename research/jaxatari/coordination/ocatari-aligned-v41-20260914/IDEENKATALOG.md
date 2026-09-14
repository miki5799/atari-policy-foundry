# Ideenkatalog: übertragbare Counterexample-Guided Repair

Angelegt am 14. September 2026 auf Wunsch des Nutzers. Koordinatorwissen;
kein automatischer Export an unabhängige Lerner. Der Umsetzungsstatus steht je
Eintrag; der Katalog autorisiert weder zusätzliche Runs noch Panelverbrauch.
Die inzwischen implementierte Übernahme öffentlicher Ereignisfenster wird getrennt in
[OCATARI_UEBERNAHMEN.md](OCATARI_UEBERNAHMEN.md) geführt. Privilegierte Diagnose
und Diagnosezugriffs-Ablationen sind nicht Gegenstand dieses Katalogs.

## Abgleich mit dem implementierten Stand

Geprüft gegen JAXAtari v4.1 `32e89a9` am 14. September 2026. Dieser Stand
wird vom separat gestarteten Frostbite-Lauf verwendet; die nachfolgende
Einordnung ist kein Bericht über das Verhalten seines Lerners.
**Keine der Forschungsideen ist bereits vollständig implementiert und empirisch
geprüft.** I-07 ist auf Werkzeugseite weitgehend umgesetzt; I-02/I-05 haben
konkrete ausführbare Bausteine. Eine Promptaufforderung ist kein implementierter
Auswahl-, Regressions- oder Portfolio-Algorithmus.

| Idee | Bereits vorhanden | Tatsächlich noch offen |
|---|---|---|
| I-01 Fallauswahl | Ereignisindex, Messfunktionen, lokale Vergleiche | Hypothesen/Fälle bewerten, Auswahlregel und budgetgleicher Vergleich gegen einfache Auswahl. |
| I-02 Fallarchiv/Regression | History, Restore, lokale Verträge, JSON-Berichte, Policykopien, natürliche Ankünfte als Schleifenmuster | Fall mit Setup, ausführbarem Test und Versionen dauerhaft verknüpfen; Wiederholung über Fallmenge; Rückschritte und Zielkonflikte auswerten. |
| I-03 Exploration | `find_state` und frei programmierbarer Driver; Prompt nennt verpasste Chancen | Repräsentation der Abdeckung, konkurrierende Strategien, gezielte Suche und Wertung neuer Situationen. |
| I-04 Fähigkeitsportfolio | Modulare Policies, lokale Vergleiche und Anschlussprüfung | Fähigkeiten getrennt vom besten Gesamtreturn bewahren, auswählen und sicher kombinieren. |
| I-05 Entscheidungsrelevante Modelle | `test_predictions` sowie Aktions-/Policyvergleiche | Vorhersagen alternativenübergreifend mit Ergebnissen verbinden; Rangfolge/Entscheidungsfehler, Unsicherheit und Übertragung messen. |
| I-06 Kausaler CE-Beitrag | Getrennte Entwicklungs-/Finalpanels und budgetierte unabhängige Lernläufe sind möglich | Intervention und Kontrollbedingung vorab festlegen; mehrere unabhängige Lernreplikate und gemeinsame Auswertung. Ein v4.1-v4.2-Scorevergleich isoliert den CE-Effekt nicht. |
| I-07 Kontextkosten | Kompakte Berichte, begrenzte Index-/Historyseiten und separat lesbare Belege | Durchgängige Auslassungsanzeige auch in der CLI; tatsächliche Ausgabe-/Tokenkosten und Fehlbedienungen messen; kontrollierte Ablation. Kein globales Ausgabelimit. |
| I-08 Transfer/Restore | Exaktes Restore bewusst als Simulationsabstraktion bereitgestellt | Andere Domänen empirisch prüfen ist offen; der No-Restore-Arm bleibt ausdrücklich außerhalb des aktuellen Untersuchungsraums. |
| I-09 Einstiegsumfang | Detaillierte Pflichtlektüre bleibt; Instrumentreferenz auf Abruf | Kurzer Einstieg gegen bisherigen Einstieg ablatieren; keine weitere substanzielle Kürzung beschlossen. |

Ein gespeicherter Bericht enthält Ergebnisse, nicht automatisch Driver-,
Prädikat- und Policyquellen samt ausführbarem Setup. Checkpoints leben nur im
Broker; exportierte Beobachtungen allein rekonstruieren keinen Simulatorzustand.
I-02 muss daher auch unter der bewussten Restore-Annahme zwischen Wiederholung
im laufenden Broker und dauerhaft reproduzierbarem Setup unterscheiden.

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

Status: teilweise vorbereitet; run_contract/compare_policies sind ausführbar,
aber eine Fallmenge mit automatischer Regression fehlt. Historienspeicher und
Notizen ersetzen sie nicht.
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

Status: teilweise vorbereitet; `test_predictions`, `compare_actions` und
`compare_policies` sind vorhanden. Die Verbindung zum Entscheidungsranking fehlt.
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

Status: Ausgabehierarchie und Bytegrenzen der Instrumente in JAXAtari v4.1
umgesetzt. CLI-Auslassungsanzahl, Messung von Kontextkosten und kontrollierte
Ablation bleiben offen; direkte Python-Ausgaben umgehen die Helper.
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

Die beschlossenen Werkzeugübernahmen sind erledigt. Vor einem Ausbau sollten
wir für I-06 festlegen, welchen Unterschied die nächste Untersuchung isolieren
soll; das erfordert noch keinen neuen Runner und autorisiert keinen Lauf.
Als kleinste technische Ergänzungen bieten sich anschließend I-02 und I-05 an:
ein Fall als ausführbares Setup plus Test und eine dünne Auswertung von
Alternativenprognosen gegen die vorhandenen Vergleichsergebnisse. Vorhandene
Restore-/Vertrags-/Speicherfunktionen wiederverwenden, keine zweite Ausführungs-
oder Speicherinfrastruktur aufbauen. I-01 kann danach Fälle nach ihrem Nutzen
für diese Prüfungen auswählen; I-03/I-04 sind eigenständige spätere Erweiterungen.
I-07 messend begleiten, I-09 als separate Ablation behandeln. I-08 insbesondere
nicht als Voraussetzung der aktuellen Forschung reaktivieren.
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
