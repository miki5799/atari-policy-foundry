# Forschungsentscheidungen und Evidenzbedarf

Stand: 17. Oktober 2026. Koordinatorentscheidung zur Vorbereitung, kein eingefrorener Ausführungsvertrag. Der vollständige Auftrag steht in [CHARTER.md](CHARTER.md).

## Aktuelle Rootentscheidung: zielgenauere erste Exploration

[SBR_EXPLORATORY_PROPOSAL.md](SBR_EXPLORATORY_PROPOSAL.md) ist eine ausdrücklich neue Alternative: **vier randomisierte S/B/R-Blöcke**, weiterhin zwölf Suchläufe und 48 Versuchsplätze, höchstens 20,4M native Frames. **R−B ist primär explorativ**, R−S prüft das Paket und B−S blinde serielle Codekontinuität. Vier statt sechs Beobachtungen je Kontrast verringern Präzision; keine Power-/Bestätigungsbehauptung. Die [Claimmap](CLAIM_EXPERIMENT_MAP.md) begründet diese Priorisierung. Alter S/R-Entwurf bleibt historisch unverändert; weder Alternative noch Einzeldiagnose sind durch diese Dokumentensicherung zur Ausführung freigegeben. Negative Befunde begrenzen Verfahren, nicht das fortbestehende Forschungsziel.

## Beitrag und priorisierte Fragen

Die historischen Scores motivieren die Frage, welche Bedingungen agentengestützte Policyentwicklung tragen. Ein neues kontrolliertes Rundenregime ist ein Instrument zur Untersuchung, kein stillschweigender Ersatz für die Erklärung des autonomen Harness. Die mögliche Publikation muss eigene experimentelle Evidenz gewinnen; technische Abnahmen und Literaturvergleich erfüllen diese Anforderung nicht.

1. **Zusatznutzen der rückgekoppelten Entwicklung:** R erzeugt auf Grundlage eigener Kandidaten und Entwicklungsreturns weitere Kandidaten; S erzeugt dieselbe Anzahl unabhängig. Gleiche Startinformation, Kandidatenplätze, Evaluationsobergrenzen und abschließender Selektor. R−S identifiziert das Paket aus Rückkopplung und serieller Kontinuität. Hypothese: relevanter positiver Effekt auf unabhängige Finalleistung. Präzise kleine oder negative Effekte sprechen gegen diese Hypothese; breite Intervalle entscheiden sie nicht.
2. **Spezifischer Informationsbeitrag:** R−B, wobei B denselben eigenen Codeverlauf, aber keine Gameplayrückmeldung erhält. Dieser Kontrast ist erforderlich, bevor der Paketbefund als isolierte Feedbackwirkung bezeichnet wird. T−R prüft anschließend den Zusatz von Trajektorien gegenüber skalarem Feedback. Fehlerkanäle und Zugriff werden explizit gleichgehalten oder als Behandlung benannt.
3. **Bezug zum autonomen Harness:** Ein vorab geplanter Vergleich zwischen kontrollierter adaptiver Suche und frei gewählter Experimentierpraxis bei vergleichbaren Ressourcen und gemeinsamen Finals. Der historische Erfolg wird erst dann durch die neue Untersuchung erklärt, wenn die relevanten Effekte auch in diesem Regime überprüft sind. Freie Autonomie gegen unabhängige Suche allein trennt autonome Planung nicht von fester adaptiver Suche.
4. **Gedächtnis und Gültigkeitsgrenzen:** Journalinstruktion, persistente Kontextprojektion oder Zugriff auf frühere Erkenntnisse sind verschiedene Interventionen. Eine davon wird anhand des vorausgehenden Befunds gezielt gewählt. Mechanisch verschiedene Spiele, Budgetstufen und gegebenenfalls unbekannte Aufgabenvarianten prüfen vorab erklärte Grenzen; kein wahlloses Faktorialdesign.

Eine vorab bestimmte erste S-Policy dient als Z-Referenz für Einmalgenerierung. Sie ist kein weiterer unabhängiger Learner und identifiziert keinen Anteil des Modellvorwissens. Ein späterer Modellvergleich ist eine zusätzliche Generalisierungsfrage, keine Voraussetzung für jeden lokalen Komponentenbefund.

## Was wir übernehmen

Der ursprüngliche Journalpilot bleibt abgeschlossen: sechs Zuweisungen, fünf Finalpanels, ein technischer Ausfall; Paardifferenzen +412,5 / fehlend / −275. Das Zweipaarmittel +68,75 bleibt selektive Beschreibung. Er informiert Machbarkeit, Fehlerrichtlinie und die Unterscheidung von Instruktion und tatsächlicher Gedächtnisnutzung. Er bestätigt keine neue Hypothese unabhängig.

Historische starke Policies und ältere Replikationen dürfen Motivation, Mechanikdiagnosen und Budgetplanung liefern. Bevor sie quantitativ in das Paper eingehen, ist eine begrenzte Evidenztabelle pro Kohorte nötig: Quelle, Informationszugang, Modell, Lernbudget, Auswahl, Finalregime, Unabhängigkeit, Fehler und erlaubter Claim. Unterschiedliche JAX-/ALE-, Sensor- oder Horizontregime werden nicht als eine Rangliste aggregiert.

Die vorhandene Runtime, Policyisolation, Framebuchhaltung und Archivierung werden wiederverwendet. Neue Arbeit ist ausschließlich durch benötigte Informationsgrenzen, gemeinsame Auswahl, vollständige Versuchsplätze und beobachtbare Ressourcen begründet. Kein allgemeines Robustheitsprojekt.

## Entscheidungen zum vorliegenden Entwurf

- Aktuell vorgeschlagen sind vier Kandidatenplätze und **vier S/B/R-Blöcke** mit gemeinsamem A/V/F innerhalb jedes Blocks. Ungültige und abgebrochene Versuche verbrauchen Plätze; keine zusätzlichen Repair-/Retrychancen. Dies ist keine ausreichend gepowerte Bestätigungsstudie; der ältere Sechs-Paar-S/R-Entwurf bleibt historisch.
- 100K Vorfinalframes je Suchlauf entsprechen 4 × 2 A-Starts × 5K plus 4 × 3 V-Starts × 5K. 5K wird als Bestandteil einer frühen Suchmethode vorgeschlagen. Der abgeschlossene Archivreview belegt Signalexistenz, keine optimale Kandidatenrangfolge oder Selektoreignung für frische Kandidaten.
- Der neue S/B/R-Vorschlag kostet höchstens 1,2M Vorfinal- plus 19,2M Finalframes = 20,4M. Optionales Z umfasst nun vier S-Erstkandidaten: höchstens 32 zusätzliche Episoden / 6,4M Frames, insgesamt 26,8M. Keine automatische Übernahme der alten 9,6M-Z-/30M-Grenze. Maxima sind keine erwarteten Kosten oder Freigabe.
- Die zunächst vorgeschlagene Schwelle von 250 Punkten und die Forderung nach sechs positiven Paaren werden **nicht als Entscheidungsregel angenommen**. Es fehlt eine sachliche Begründung der Relevanzgrenze. Eine nachfolgende Bestätigungsplanung berücksichtigt Effektgröße, Streuung, Ausfälle und Informationswert, ohne bis zur Signifikanz weiterzulaufen.
- Gleiche Generierungsplätze bedeuten nicht gleiche verbrauchte Inferenz. Ein Tokenvergleich benötigt durchsetzbare Gesamtgrenzen einschließlich fehlgeschlagener Requests und Retries. Ohne diese Messung beschränkt sich der Claim ausdrücklich auf gleiche deklarierte Gelegenheiten und Gameplayobergrenzen; das wird vor Start entschieden.
- Für die lokale Protokollvorbereitung werden frische Generierungskontexte mit explizit exportierter eigener Vorgeschichte bevorzugt. Dies erleichtert die Informationsintervention, ist aber keine Reproduktion fortlaufender autonomer Chats. Diese Wahl darf die erforderliche Harnessbrücke nicht entfallen lassen.

## Stufen und Abschlussnachweise

| Stufe | Ergebnis, das vor Weitergang vorliegen muss | Aktueller Stand |
| --- | --- | --- |
| Positionierung | Engste Primärarbeiten, präziser Unterschied, keine unbelegte Neuheitsbehauptung | Begrenzter Review vorhanden; vor Einreichung aktualisieren |
| Explorationsvertrag | Eindeutige Arme/Information, Ressourcen, Fehler, Auswahl, Finalestimand und Auswertung | Kompakter Vorschlag angenommen; Ressourcenentscheidung und technischer Ausführungsvertrag offen |
| Lokale Umsetzung | Minimale delegierte Implementierung, synthetische Informations-/Selektions-/Accountingchecks | Separater Stand 247edca8: Promptgrenzen/Slotabschluss und Brokeraufruf-/Phasenlogik anhand Quellen und gezielter Toys begrenzt angenommen. Keine echten Broker-/Spieljobs, Quotaqualifikation oder vollständige Controller-/Informationsisolationsabnahme; Grundbrief/Pre-game-Zulassung in Arbeit |
| Ausführungsentscheidung | Prüffähiges Paket mit exakten Quellen, Caps, erwarteten und maximalen Kosten, Stopregeln | Noch keine neue produktive Freigabe; alte sechs Slots verbraucht |
| Explorative Evaluation | Alle zugewiesenen unabhängigen Suchläufe, Fehler, Kosten, Unsicherheit | Keine neuen Daten |
| Bestätigung und Harnessbrücke | Vorab gewählte Aussage, ausreichender Umfang, frische Panels, passende Generalisierung | Planung auf Basis der Exploration, kein automatischer positiver Effekt erforderlich |
| Paper und Artefakte | Vollständiger Text, reproduzierbare Auswertung, Zahlen-/Claimaudit und Limitationen | MANUSCRIPT_DRAFT bei 90b7d140 als Protocol / Results Pending strukturell angenommen; Hauptstudie/Bestätigung/Brücke offen |

Jede neue Serie benötigt einen konkreten eingefrorenen Vertrag und die passende Ausführungsfreigabe. Routinearbeit an lokalen reversiblen Protokollprüfungen ist vom Koordinationsauftrag gedeckt. Weder positive Scores noch fehlende Signifikanz bestimmen allein den Abschluss. Das Ziel bleibt die einreichungsfähige Arbeit mit einer relevant und überzeugend beantworteten Frage.

## Kritische Abnahme der Reviews

Der Literaturreview trägt besonders durch die Nähe zur existierenden Atari-Codeoptimierung und den Einwand zum veränderten Autonomieregime bei. Er ist ein begrenzter Vergleich, keine systematische Neuheitssuche.

Der Runtimereview benennt konkrete erreichbare Informationskanäle und wiederverwendbare Bausteine. Sein letzter Freigabeabschnitt beschreibt die Grenzen des damaligen reinen Leseauftrags; daraus entsteht keine zusätzliche menschliche Genehmigungspflicht für gewöhnliche lokale synthetische Tests.

Der Studienentwurf trennt Paket- und Feedbackeffekt sowie Suchläufe und Finalepisoden gut. Die zunächst widersprüchliche Zählung erfolgreicher Antworten, der unklare Retrycap und unbegründete Entscheidungsgrenzen werden vor Annahme korrigiert. Ausführliche Planung ist nur dann nützlich, wenn sie diese konkreten Entscheidungen klärt.

## Fortschreibung des Arbeitsabschnitts 002

[REPORT_002.md](REPORT_002.md), [kompakter Vertragsvorschlag](EXPLORATORY_CONTRACT_DRAFT.md), [A/V-Route](EVALUATION_ROUTE.md) und [Core-Review](CORE_REVIEW.md) sichern den aktuellen begrenzten Stand. Implementierungsbranch `work/paper-feedback-core-20261016` steht bei `ec7d60c39921dafb2509dfd768c0dc90881990e7`; die reine Kern-/Adapterabnahme ist kein vollständiger Studiencontroller und keine produktive Startfreigabe.

K-/Zeit-/Gameplayobergrenzen sind eine mögliche erste Ressourcenfrage; gleiche Kandidatenplätze sind keine Tokenfairness. Harte Gesamt-Token-/Providerrequest-/Geldcaps bleiben unbelegt. Zwei abgeschlossene synthetische Toolchecks mit vier CLI-Starts und sechs Loopback-POSTs erzeugten null echte Modellaufrufe, Frames oder Panels. Aktive Codehost-Ablehnung wurde beobachtet, die positive Dateikontrolle scheiterte jedoch; Ursache offen, kein vollständiger Fail-closed-Nachweis. Die [Export-](TOOL_BOUNDARY_EXPORT.md) und [Funktionsbelege](CODE_HOST_FUNCTIONAL.md) behalten ihren engen Umfang. B und die empirische Brücke zum autonomen Harness bleiben Teile des offenen Gesamtziels.

## Diagnosestand und Ausführungsgrenze

Aktueller separater Implementierungspin: `247edca8015abd19a024200b0f4b82d4c88edad6`; begrenzte Quellen-/Toyabnahme von Runner und Evaluator, kein realer Broker-/Accountingnachweis. Einzeldiagnosepaket: `66ff7548d72b1408f5ef4d2c82ae207685cff9fb`, Vertrag `research/jaxatari/studies/feedback-pilot-v1/DIAGNOSIS_CONTRACT.md`; [gesicherter Plan](GENERATION_DIAGNOSIS_PLAN.json), Feld `plan_sha256=2d27b4c1c04ef92ba97b8993fc598924a52f785870369a259b4c50bb272f0fe9` (kanonischer Inhalt, nicht Dateihash). Nutzervorgabe vom 17. Oktober: die einzelne Nicht-Gameplay-Diagnose ist freigegeben; ähnlich kleine begrenzte Nicht-Gameplay-Diagnosen sind künftig Rootentscheid ohne erneute Rückfrage. Keine unbegrenzte Ausführung oder Studien-/Gameplayserie. Root hat die Originalbelege gelesen und `bounded_diagnosis_completed` angenommen: genau ein nativer Generierungslauf, natürlicher Exit 0, ein abgeschlossener Turn und vollständiger Drain; null Gameplayframes/-panels. Der [Beleganhang](diagnostics/native-generation-20261017/MANIFEST.json) aus `832ec5ed4d76f1e13b729fbed7f8a8ec0b8b3b73` enthält exakt neun nicht geheime Dateien plus Manifest. [REPORT_003.md](REPORT_003.md) trennt diesen engen Generierungs-/Artefaktnachweis vom noch offenen wissenschaftlichen Vergleich. Vollständige Providerrequests, versteckte Retries, Gesamtusage und Geldkosten bleiben unbekannt; ein nativer Lauf ist keine belegte einzelne HTTP-Anfrage. Die unten dokumentierte begrenzte Runner-/Evaluatorabnahme ersetzt keine echte Broker-/Spiel- oder Quotaqualifikation. K-/Zeit-/Framevergleich bleibt vorgeschlagen, Tokenfairness unbelegt. Diese Dokumentensicherung startet keine CLI-/Provider-/Spielaufrufe; Frames, Panels und Reservierungen bleiben unverändert. Die historische Nullzählung der synthetischen Checks ist von einem nachgewiesenen nativen Generierungslauf und unbekannten HTTP-/Providerrequestzahlen getrennt.

## Begrenzte Implementierungsabnahme — 17. Oktober 2026

Root las `generation_runner` bei `a1c6df14f9f58af3c869bc1c877e68c306bb3c8c` und dessen vier neue Tests plus einen gezielten Rendererfall: Slot 1 ist über S/B/R promptbytegleich, Armmetadaten gelangen nicht in den Modellinput; Promptgrenzen und Slotabschluss sind begrenzt angenommen. Bei `247edca8015abd19a024200b0f4b82d4c88edad6` las Root `study_evaluator`, relevante Nativequellen und acht gezielte Toytests plus zwei betroffene R-Reihenfolgetests. Angenommen ist die Brokeraufruf-/Phasenlogik für einen privaten dauerhaften 100K-Broker, vier Slots, höchstens vier A-/vier V-Panelaufrufe, V erst nach Freeze und Sperre vorzeitigen Freeze/Select. Abgerechnete Fehler dürfen weiterführen; ungeklärtes Accounting oder ungeklärte Broker-/Joblebensdauer suspendiert. Der native `poll_once`-Methodenkörper wurde mit Fakejobs geprüft, ohne echte Broker-/Spieljobs oder Quotaqualifikation. Dies belegt weder reale Charges noch vollständige Informationsisolation/Controllerintegration. Grundbrief und Pre-game-Zulassung sind gerade in Arbeit, nicht abgenommen. Code bleibt separat. Gesamtstand unverändert: ein echter nativer Diagnoselauf, null Gameplayframes/-panels, vollständige Providerrequests unbekannt. Dieser Dokumentationsauftrag führt keine Tests oder Ausführungen aus.
