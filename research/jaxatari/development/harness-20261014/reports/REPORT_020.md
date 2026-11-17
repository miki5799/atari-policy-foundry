# Entwicklungsbericht 020 — Letzter Original-Learner gestartet

16. Oktober 2026. **Fünf der sechs ursprünglichen Slots sind beendet und geprüft: vier erfolgreich, einer technisch gescheitert. Der sechste läuft.** O01/O02 bleiben offen. Die übrigen 25 Abnahmen gelten in ihrem bisherigen begrenzten Umfang.

## Ergebnisse und verbrauchte Frames

| Originalslot | Lernframes | Separate Finalframes | Finalpanelmittel | Status |
| --- | ---: | ---: | ---: | --- |
| B1 Journal | 99.169 | 77.843 | 1.087,5 | abgeschlossen |
| B1 Kontrolle | 98.144 | 53.628 | 675 | abgeschlossen |
| B2 Kontrolle | 99.756 | 44.991 | 1.143,75 | abgeschlossen |
| B2 Journal | 49.222 | 0 | fehlt | Telemetriefehler vor Finals |
| B3 Journal | 98.900 | 59.604 | 1.056,25 | abgeschlossen |
| Fünf beendete Slots | **445.191** | **236.066** | — | **681.257 Frames insgesamt** |

Die vier natürlichen B3-Journalfinals ergaben 675 / 800 / 425 / 2.325 bei 16.500 / 13.236 / 11.050 / 18.818 Frames. Sie sind vier Episoden innerhalb eines Learners. B3 wird erst mit seinem ursprünglichen Kontrollpartner ein Paar. Nur B1 ist bislang vollständig; seine Differenz 412,5 bleibt ein beschreibender Einzelbefund. Der technische Ausfall von B2 Journal und dessen vier fehlende Finals bleiben Teil der Studie. Null tatsächliche Finalframes sind kein Nullscore. Der eingefrorene vollständige Drei-Paar-Vergleich sowie seine SD/SE bleiben auch bei erfolgreichem letzten Slot unberechenbar.

Laufende Kosten von Slot 6 sind noch nicht in den abgeschlossenen Summen enthalten. Providerrequests und Tokens bleiben unbekannt; fehlende Usage eines gehalten abgebrochenen Turns ist keine Nullnutzung. Je Learner gelten unverändert 100.000 Lernframes einschließlich Entwicklungsvalidierung und 7.200 Sekunden Sicherheitszeit, plus vier getrennte Finals mit höchstens 200.000 Frames je Episode. Keine Ausweitung auf die spätere Millionengrenze.

## Fünfter Abschluss und gespeicherte Jobresultate

Root beobachtete den tatsächlichen Exit 0 des Supervisors über Exec 82581, Chunk 43738a. Der bekannte eigene Learnerbaum wurde nach gehaltenem Finish verifiziert gestoppt, nativer Exit -9; Capture vollständig beendet, keine Closefehler. SQL, alle 24.749 Historyzeilen und globale Abrechnung stimmen auf 98.900 Lernframes überein: 3.296 settled/gecheckpointete Reservierungen, 3.358 abgeschlossene Receipts, alle vier Unsicherheits-/Gapzähler null, je eine A- und B-Falte verbraucht. Der lokale Runtimezähler umfasst nur den Koordinator; getrennte Evaluationsworker werden über globales Ledger und History abgerechnet.

Neun abgeschlossene Async-Jobrecords mit 15 vollständigen Seedresultaten bleiben im Checkpoint erhalten. Operations prüfte jedes Resultat gegen den zugehörigen vollständigen Historyzweig, Tiefe und Frames. Der bestehende Completionvertrag verlangt keine ausstehenden/aktiven Tasks; Brokerclose beendet und wartet Worker sowie Pool. Er verlangt keine leere Sammlung archivierter Ergebnisrecords. Der bisherige Leser hatte diese stärkere Leerheitsannahme und verweigerte zunächst den Checkpoint. Sein Fehler und seine Teilkopie blieben erhalten; anschließend wurde ausschließlich diese Leserannahme an den tatsächlichen Quellenvertrag angepasst. Kein Runtimefix, Lernrun, Resume oder Ergebnisretry.

Root prüfte alle 67 Manifestdateien und 99 Originalhashreferenzen sowie SQLsummen und die vier Episoden. Die aktuelle und eingefrorene Policy stimmen überein; Runtime und Policy blieben während der Finals unverändert. 47 kleine eigene Kapseldateien liegen schreibgeschützt kopiert vor, 25 große oder operative Einträge bleiben hashgebunden. Keine Auth-, Codexhome- oder nativen Sessiondateien wurden gelesen. Die einmalige Registryannotation behält Full-Before/Intent/Receipt; alle anderen 154 Records und Namespace/Cursor sind unverändert. Diese Prüfung enthält keinen universellen Host-/Orphannachweis.

Genau ein unveränderter Loadingpass dient als Postgate von Slot 5 und Pregate von Slot 6: Exit 0, Quellen sauber und unverändert, 17.735.680.000 B frei gegenüber 7.138.967.637 B konservativem Einzelbedarf. Der exklusive Rootclaim prüfte anschließend die noch ungestartete Originalkapsel und die committed Main-/Ledger-/Vorgängerbelege erneut. Start-/Fristzeitexpansion in TOOLS bleibt die bereits erklärte eigene Metadatensubstitution.

## Teambeurteilung und Auswertungsvorbereitung

Operations verdient Anerkennung dafür, die gespeicherten Ergebnisrecords einzeln nachzurechnen und einen Fehler des Lesers nicht dem Learner anzulasten. Die konstruktive Folgerung ist, aktive Tasks und dauerhaft aufbewahrte Resultate schon in künftigen Metadatenlesern ausdrücklich zu trennen. Infrastruktur hat den einmaligen gemeinsamen Gatebefund und die unveränderte Mutatorlogik bewahrt. Research hält fehlenden Finalscore, tatsächliche Journalnutzung und nicht belegte Journalkausalität auseinander. Die vier geschlossenen Slots sind bereits gleichartig codiert; der fünfte folgt nach derselben Abnahme, ohne zusätzliche Erfolgs-, Read- oder Nutzungsfilter.

Die bestehende gemeinsame Auswertung ist vorbereitet. Der Reducer erhält alle sechs Wrapper, unveränderte erfolgreiche Resultobjekte und für Slot 4 `final: null` samt originalem Fehler und tatsächlichen Kosten. Kosten werden vom Reducer durchgereicht; Root rechnet ihre Summen aus den Abnahmen. Die schon adoptierte `analysis-inputs01/ALLOCATION.json` bleibt unverändert. Eine Handreichung hatte zunächst eine neue Kopie beschrieben; dies wurde korrigiert, bevor eine weitere Allocation entstand. Neue Zwischenprotokolle oder wiederholte Tests sind kein Ersatz für die noch ausstehenden tatsächlichen Daten.

Die künftige Telemetrieoption ist nur quellgebunden geprüft: ein vorhandenes 4-GiB-Profil verlangt nach unveränderter Diskformel rund 13,98 GB frische Admission. Es kann den Spielraum erhöhen, garantiert aber keinen Fit beliebig vieler Nullframe-Anfragen oder Replays. Aktuelle Quellen, Profile und Kapseln wurden dafür nicht geändert. Es ist keine zusätzliche Kohorte, Reservation oder Exportfreigabe entstanden.

## Letzter Lauf und ehrlicher Abschlussmaßstab

Slot 6 B3.control begann um 20:00:57 UTC, Supervisor 99055/native 99082, Root-Exec 36276. Sicherheitsfrist: 22:00:57 UTC am 16. Oktober, entsprechend **00:00:57 Berlin am 17. Oktober**. Der unabhängige Metadatencut bestätigt seine vorgesehenen Bindungen. Dieser letzte Original-Learner erhält keine früheren Policies, Notizen, Resultate oder Koordinationsdaten. Ein Learner gleichzeitig; Root und Entwickler bleiben zusammen mit ihm innerhalb der vier aktiven Intelligenzen.

Nach dessen tatsächlichem Abschluss werden sämtliche ursprünglichen Zuweisungen, Kosten, Fehler, fehlenden Daten und Prozessbelege gemeinsam ausgewertet. O01 und O02 werden getrennt nach ihren ursprünglichen Kriterien beurteilt. Eine vollständige Fehlerberichterstattung allein beantwortet keine fehlende primäre Leistungsfrage. Ein positiver Journaleffekt ist ebenso wenig Voraussetzung wie ein vollständiges Faktorial oder lückenlose Zwischenpatches. Verfügbare Teilpaare werden nicht zur vollständigen Primary umbenannt. Die aktuelle Freigabe deckt genau diese sechs Original-Learner; danach kein Ersatz, Neustart, Resume oder verlängertes Budget. Der vollständige Entwicklungsauftrag bleibt aktiv, solange ursprüngliche Ziele unbelegt sind.

Main und Runtime bleiben lokal; nur der ausdrücklich freigegebene Dokumentationsbranch wird nach privater Zielprüfung veröffentlicht. Historische Berichte behalten ihre damaligen Schnitte.

Belege unter `diagnostics/journal-pilot-v3/`: `SLOT05_ROOT_TERMINAL_ACCEPTANCE.json` (`babb458d…`), tatsächlicher Exit (`a3ee740c…`), unabhängiges Review (`8b12bc52…`), Registryreceipt (`daabd8d7…`), gemeinsamer Gatebefund (`2a63ce4a…`), `SLOT06_EXECUTION_AUTHORITY.json` (`e3481f90…`), tatsächlicher Start und unabhängiger Startcut (`6d965a90…`).
