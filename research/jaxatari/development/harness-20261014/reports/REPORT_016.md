# Entwicklungsbericht 016 — Erster tatsächlicher Pilot abgeschlossen

Bericht vom 16. Oktober 2026. **25 von 27 ursprünglichen Zielen bleiben im erklärten Umfang erfüllt; O01 und O02 sind in tatsächlicher Bearbeitung.** Der erste unabhängige Learner hat den vollständigen produktiven Weg von der frischen Kapsel über Lernen und den freiwilligen Abschluss bis zu vier lokalen Finals durchlaufen. Der zweite, vorab festgelegte Kontrollslot ist gestartet. Die sechs Slots, Modellwahl, Budgets und Reihenfolge sind unverändert.

## Ergebnis und Kosten des ersten Slots

B1.journal_instruction (`kingkong-journal-v3-b1-journal-20261016-01`) nutzte **99.169 von höchstens 100.000 Lernframes**, einschließlich jeweils einer Validierungsfalte aus A und B. Root beobachtete das tatsächliche Ende der Supervisor-Execsession 77109 mit Exitcode 0. Der native Learner wurde im vereinbarten gehaltenen `finish`-Aufruf durch den verifizierten Stop des bekannten eigenen Prozessbaums beendet; dessen Exitcode -9 ist in diesem konkreten Protokoll der erwartete Abschluss. Die Capturethreads sind beendet, die Ausgaben vollständig in ihrem erklärten Captureumfang entleert.

| Privater Finalstart | Return | Tatsächliche native Frames | Ende |
| --- | ---: | ---: | --- |
| 100001806 | 875 | 20.673 | natürlich |
| 100001807 | 1.175 | 20.673 | natürlich |
| 100001808 | 1.325 | 18.642 | natürlich |
| 100001809 | 975 | 17.855 | natürlich |

Alle vier typisierten Ergebnisse erfüllen den eingefrorenen gemeinsamen Scoringvertrag. Der vollständige Panelmittelwert beträgt **1.087,5**; es fehlen keine Episoden. Die Finals nutzten **77.843 Frames**, Lernen und Finals zusammen **177.012 Frames**. Die Obergrenze von viermal 200.000 Finalframes wird nicht als tatsächlicher Aufwand verbucht. Teilweise letzte Aktionswiederholungen bleiben in den tatsächlichen Framezahlen erhalten.

Operations rekonstruierte unabhängig 3.585 abgeschlossene und gecheckpointete Ledgerreservierungen, 24.815 öffentliche Historyzeilen und 3.681 abgeschlossene Receipts. Charged, execution-observed, completed und public-history ergeben jeweils 99.169; alle vier Unsicherheits-/Gapdimensionen sind null. Es gibt keine offenen Jobs, Sessions oder Receipts. Gehaltener und geschlossener Accountingstand stimmen überein. Aktuelle, gehaltene und eingefrorene Policy stimmen mit Hash `b2c37b3c…` überein; Freeze `a129833d…` und Runtimeidentität `461abde0…` wurden zurückgehasht. Root prüfte zusätzlich die tatsächlichen Ergebnis-/Abschlussdaten sowie alle 67 Dateien des aufbewahrten Reviewmanifests.

**Providerrequests und Tokens bleiben unbekannt.** Der unterbrochene Modellturn besitzt keinen abgeschlossenen Usageeintrag; CLI-Eventanzahlen werden nicht in HTTPrequests umgedeutet. Der genehmigte Pilot hat keinen festen Request-/Tokendeckel. Die vollständig geklärten nativen Framekosten und die begrenzte Beobachtung der Modellnutzung werden getrennt ausgewiesen.

## Was dieser Durchlauf belegt

Anders als die früheren Pure-, Toy- und Loopbackprüfungen belegt dieser Slot erstmals den tatsächlich erreichten vollständigen Supervisor-/Lern-/Freeze-/Finalpfad auf dem ausgewählten unveränderten Stand `898ed74`. Er ersetzt keine umfassende Fehlerfreiheit oder Übertragbarkeit auf andere Runtimes. Die alten engeren Prüfungen und ihre Fehler bleiben mit ihrem ursprünglichen Umfang erhalten.

Ein unveränderter endlicher Ladecheck lief nach Slot1 genau einmal und dient zugleich als Vorgate für Slot2. Er bindet weiterhin 18.251 ausgewählte Pfade und die erklärte Quellen-/Abhängigkeitsclosure. Es werden keine zwei Aufrufe und keine kontinuierliche Dateisystem- oder universelle OS-Ladegarantie behauptet. Beim Check waren 17.653.760.000 Bytes frei, oberhalb des konservativen Einzelrunbedarfs von 7.138.967.637 Bytes. Vor jedem weiteren Slot bleibt eine aktuelle Platzprüfung erforderlich; es wurde nichts zur Platzgewinnung gelöscht.

Nach der Terminalannahme wurde ausschließlich die bestehende Registryzeile von Slot1 um den tatsächlichen Abschluss ergänzt. Diesmal ist der vollständige Vorherbuffer aufbewahrt. Root verglich alle anderen 154 Records und die übrigen Registrymetadaten unmittelbar mit diesem Buffer: unverändert, einschließlich Seedcursor 100001818. Keine neue Allokation und kein Refund. Die bereits vorher vereinbarte Verwendung der gleichen vier Starts durch den zugeordneten Kontrollarm bleibt Teil des Paarvertrags.

## Journalprüfung und Aussagegrenzen

Research hat eine quellengebundene Arbeitsvorlage für die tatsächliche Nutzung erstellt (`d26f677`). Sie unterscheidet Journalpräsenz, Frage/Vorhersage vor einer Messung, tatsächliche Messung, späteren Befund/Entscheidung und belegte Wiederverwendung. Dateilänge, Enddatei und Selbstauskunft ersetzen keinen zeitlichen Nachweis. Kontrolllearner mit eigenen Notizen bleiben Kontrollen; nicht befolgte Instruktionen bleiben in ihrem zugewiesenen Arm.

Nach dem verifizierten tatsächlichen Stop wurde eine hashgebundene schreibgeschützte Kopie von 48 kleinen eigenen Kapseldateien erstellt. 24 große oder operative Einträge sind über ihre Originalhashes gebunden, ohne große Mailbox-/Historybestände nochmals zu duplizieren. Das ist eine nachprüfbare Belegsicherung, keine Unveränderbarkeitsgarantie gegenüber privilegierten Hoständerungen. Erst nach Rootannahme erhielt Research Zugriff zur inhaltlichen Codierung. Authdateien und native Session-/Codexhomeinhalte gehören nicht zu dieser Sicherung.

Ein einzelner Learner beantwortet die Forschungsfrage noch nicht. Vier Finals sind innerhalb dieses Learners verschachtelt und keine vier unabhängigen Wiederholungen. Ein Methodenmittelwert oder eine kausale Journalaussage wird aus Slot1 nicht berechnet. Erst die drei vorab zugeordneten Paare erlauben die geplante begrenzte Unsicherheitsdarstellung. Auch Nullnutzen, Nachteile, technische Fehler und unbekannte Nutzung bleiben in der gemeinsamen Auswertung sichtbar.

## Teambeurteilung und weiterer Ablauf

Operations hat die entscheidende Lücke zwischen einem lesbaren Status und dem belegten Abschluss geschlossen: SQL, History, eigene Prozessidentitäten, Drain und Policyhash sind unabhängig verbunden. Besonders hilfreich ist die ausdrückliche unbekannte Modellnutzung statt einer erfundenen Null. Infrastruktur hat denselben unveränderten Ladepass transparent für die zwei benachbarten Rollen verwendet und damit unnötige Wiederholungen vermieden. Research trennt Intervention, tatsächliche Nutzung und Ergebnis; die Vorlage wurde so präzisiert, dass auch bekannte technische Fehlschläge nach einer gesicherten Terminalkopie codierbar bleiben.

Die frühere zu breite Readinessannahme bleibt die wesentliche konstruktive Kritik: grüne isolierte Prüfungen hatten den echten Abschlussweg nicht bewiesen. Der jetzt tatsächlich erreichte Pfad behebt genau diese Beleglücke. Für die weiteren Slots werden die bestehenden passenden Kontrollen wiederverwendet; zusätzliche allgemeine Qualifikationen werden ohne konkreten neuen Fehler nicht eingeschoben.

Die direkte Nutzerantwort „Diese sechs Pilot-Learner freigeben“ deckt ausschließlich die konkret beschriebenen sechs produktiven Kontexte am geprüften ChatGPT-Codex-Endpunkt. Slot2 B1.control startete um 18:07:17 UTC in Execsession 59156, Supervisor 76676/native Learner 76700, mit Sicherheitsdeadline 20:07:17 UTC. Er erhält nur seine eigene bereinigte Kapsel und später seine eigenen neuen Inhalte; keine Scores, Policies oder Notizen von Slot1. Die folgenden festen Slots sind B2.control, B2.journal_instruction, B3.journal_instruction, B3.control. Ein Learner gleichzeitig, GPT-6.1-Sol/xhigh, jeweils höchstens 100.000 Lernframes/7.200 Sekunden, anschließend höchstens 4 × 200.000 lokale Finalframes. Keine automatischen Wiederholungen, Ersatzruns, Resume oder Verlängerungen. Die spätere Millionengrenze pro Learner erweitert diesen Piloten nicht.

Root führt nach jedem tatsächlichen Prozessende die terminale Reconciliation durch und dokumentiert Verbrauch und Grenzen in lokal Main. Erst nach allen sechs Slots folgen vollständige Paarauswertung und erneute Prüfung der ursprünglichen O01/O02-Kriterien. Der Dokumentationsbranch darf privat veröffentlicht werden; Main, Runtime und Dashboard werden nicht remote veröffentlicht oder deployt.

Belegzentrum: `diagnostics/journal-pilot-v3/SLOT01_ROOT_TERMINAL_ACCEPTANCE.json` (`4a254a57…`), tatsächliche Prozessreceipt `SLOT01_ACTUAL_PROCESS_EXIT.json` (`4322d5be…`), unabhängiger Review `SLOT01_INDEPENDENT_TERMINAL_REVIEW.json` (`66cb0812…`) und gemeinsamer Gatebefund `SLOT01_AFTER_SLOT02_BEFORE_GATE.json` (`8e2a3eb1…`). Der ursprüngliche Entwicklungsplan und historische Berichte bleiben unverändert.
