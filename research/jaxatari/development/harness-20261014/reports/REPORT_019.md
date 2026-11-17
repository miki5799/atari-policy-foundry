# Entwicklungsbericht 019 — Technischer Ausfall bleibt Teil der Studie

16. Oktober 2026. **Vier der sechs ursprünglichen Slots sind beendet: drei erfolgreich, einer technisch gescheitert. Der fünfte läuft.** Der Ausfall ist vollständig abgerechnet und bleibt im Journalarm. Er liefert keinen Finalscore. O01/O02 bleiben offen; die anderen 25 Abnahmen behalten ihren ausdrücklich begrenzten Geltungsbereich.

## Ergebnisse und tatsächliche Kosten

| Originalslot | Lernframes | Separate Finalframes | Finalpanelmittel | Status |
| --- | ---: | ---: | ---: | --- |
| B1 Journal | 99.169 | 77.843 | 1.087,5 | abgeschlossen |
| B1 Kontrolle | 98.144 | 53.628 | 675 | abgeschlossen |
| B2 Kontrolle | 99.756 | 44.991 | 1.143,75 | abgeschlossen |
| B2 Journal | 49.222 | 0 | fehlt | Telemetriefehler vor Finals |
| Vier beendete Slots | **346.291** | **176.462** | — | **522.753 Frames insgesamt** |

Die null Finalframes des vierten Slots bedeuten, dass keine Finalauswertung gestartet wurde. Sie sind kein Nullreturn. Seine vier geplanten Werte fehlen. B1 bleibt das einzige vollständige Paar; die Differenz Journal minus Kontrolle von 412,5 ist dessen beschreibender Einzelbefund. Weil B2 unvollständig bleibt, sind der eingefrorene primäre Drei-Paar-Vergleich, seine Streuung und sein Standardfehler auch nach erfolgreichen letzten beiden Slots nicht verfügbar. Verfügbare Paare dürfen nur getrennt und mit ihrem tatsächlichen Nenner beschrieben werden. Fehlende Werte sind kein Null- oder Negativbefund zum Journaleffekt.

Die Kosten des laufenden fünften Slots sind in der Tabelle noch nicht enthalten. Providerrequests und Tokens bleiben unbekannt, weil kein abgeschlossener Usage-Datensatz vorliegt. CLI-Ereigniszahlen ersetzen keine HTTP-Zählung. Die Grenzen bleiben je 100.000 Lernframes einschließlich Entwicklungsvalidierungen und 7.200 Sekunden Sicherheitszeit, plus vier getrennte lokale Finals zu höchstens 200.000 Frames. Die später genannte Millionengrenze erweitert diesen Pilot nicht.

## Fehlerursache und Belegprüfung

Slot 4 verbrauchte 65.534 von 65.536 nicht erstattbaren Telemetrieplätzen. Die nächste Werkzeugdispatch reserviert fünf Plätze vor dem Lesen und Ausführen der Anfrage; es blieben zwei. Bei 16 KiB Höchstgröße je reserviertem Platz überschritten sowohl Platzanzahl als auch daraus abgeleitete Byteadmission die Grenze. Die tatsächliche Ereignisdatei war nur 90.040.019 Bytes groß. Es handelt sich um konservative Admission, nicht um eine volle Platte oder physisch übergelaufene 1 GiB-Logdatei.

Root beobachtete den tatsächlichen Supervisor-Exit 1 über denselben Execprozess 74140, Chunk e3da83. Ein zwischenzeitlich nicht mehr verfügbares Beobachtungscell wurde durch Abfrage desselben Prozesshandles geklärt; der Learner wurde nicht neu gestartet. Der Status belegt den verifizierten Stop des bekannten eigenen Baums aus drei PID/UID/Kernelstart-Identitäten und vollständig beendete Capturethreads. Kein Ownershipverlust, kein Closefehler; die ursprünglichen TelemetryQuotaError/TelemetryFailure und der Reportingfehler bleiben erhalten. Das ist keine Garantie über unbekannte fremde Orphans.

Operations rechnete 10.886 abgewickelte und gecheckpointete Ledgerreservierungen, 10.928 abgeschlossene Receipts und alle 12.319 Historyzeilen nach: jeweils 49.222 Frames, alle vier Unsicherheits-/Gapzähler null. Keine beanspruchte Validierungsfalte, kein offener Receipt oder Job, kein gestarteter Final oder erfolgreicher Freeze. Der Failurecheckpoint enthält reguläre gespeicherte öffentliche Spielzustände. Primitive Zähler und leere Job-/Checkpointfelder wurden ohne Deserialisierung von Runtime-/JAX-Objekten geprüft; gespeicherte Sessionzustände werden weder gelöscht noch als aktive Prozesse oder Resume-Eignung interpretiert.

Root prüfte alle 28 Manifestdateien und 43 Originalhashreferenzen sowie die SQLsummen erneut. 17 kleine eigene Dateien liegen schreibgeschützt kopiert vor; große/operative Originals sind hashgebunden. Ein erster lokaler Metadatenleser verweigerte mehrdeutige gleichnamige Counter; dieser reine Leserfehler und dessen Zwischenkopien blieben separat erhalten. Die engere, nichtdeserialisierende Prüfung wurde danach erfolgreich beendet. Das ist kein neuer Learnerlauf und keine Reparatur seines Ergebnisses. Die einmalige Failed-Registryannotation bewahrte den vollständigen Vorherbuffer; Root verglich alle 154 anderen Einträge, Namespace und Cursor auf Gleichheit. Keine neue Allokation, Rückerstattung oder Wiederholung.

## Prozessbefunde und Teambeurteilung

Die kumulative Codierung der ersten drei geschlossenen Slots ist nach denselben Definitionen abgenommen. B2 Kontrolle zeigt konkrete Frage-/Mess-/Entscheidungsfolgen und eigene retrospektive Analyseartefakte. Zwei bereits laufende Versuche wurden ausdrücklich nicht nachträglich durch später geschriebene Vorhersagen zu prospektiven Tests erklärt. Ein kleiner Policy- oder Notizumfang ändert keine Zuweisung. Slot 4 wird trotz fehlendem Erfolgsfreeze nach demselben Worksheet codiert; Originalzuweisung und sämtliche Fehler bleiben im Nenner.

Operations hat den technischen Ausfall besonders sorgfältig von erfolgreichem Abschluss getrennt und die Checkpoint-Lesegrenze offengelegt. Infrastruktur hat die Quote an exakten Quellen und Metadaten erklärt und die eingefrorene Laufzeit gewahrt. Research hat korrekt zwischen vollständiger Ausfallberichterstattung und der weiterhin fehlenden Antwort auf die primäre Leistungsfrage unterschieden. Diese Arbeiten verdienen ausdrückliche Anerkennung. Die konstruktive Vorgabe an die Koordination lautet: Vorbereitung, Fehlererhaltung und eng bestandene Teilprüfungen dürfen nie als Erreichen eines weiterhin unbelegten Forschungsziels ausgegeben werden.

Die engen O10-/O18-/O20-Abnahmen werden durch diesen Ausfall nicht widerlegt: History/SQLite hatte einen endlichen Kapazitätsnachweis, Telemetrie einen ausdrücklich fatalen Quotenvertrag, O20 tatsächlichen Dokumentzugriff der qualifizierten 6.1-Kombination. Keiner versprach vollständigen 100K-Learnerdurchsatz. Eine solche verkürzte Kapazitätsbehauptung wäre nach diesem Befund unzulässig. Eine spätere Abhilfe müsste mindestens Platz- und Byteprofil gemeinsam neu einfrieren oder eine eigenständig geprüfte Admissionrevision erhalten; sie verändert diese Serie nicht.

## Fortsetzung und ursprünglicher Abschlussmaßstab

Originalslot 5 B3.journal_instruction startete um 19:38:23 UTC, Supervisor 92879/native 92989, Root-Exec 82581. Seine Sicherheitsfrist endet 21:38:23 UTC beziehungsweise 23:38:23 Berlin. Genau ein unveränderter Loadingpass dient als Postgate von 4 und Pregate von 5: Exit 0, 18,0 GB frei gegenüber 7,14 GB konservativem Einzelbedarf. Danach folgt nur Originalslot 6 B3.control, nach tatsächlichem Exit, geklärtem Abschluss und Abrechnung seines Vorgängers. Frische Kontexte erhalten keine früheren Ergebnisse, Policies oder Koordinationsdaten.

Nach allen sechs ursprünglichen Slots werden der vorhandene eingefrorene Reducer und die unveränderte Prozesscodierung gemeinsam ausgewertet. O01 wird gesondert auf vollständige Replikation, Kostenerhaltung, gemeinsame Fehleranalyse und ehrliche Unsicherheitsdarstellung geprüft. O02 verlangt weiter die Antwort auf die erklärte Komponentenfrage einschließlich Unsicherheit; fehlende primäre Daten dürfen dafür nicht durch einen Fehlerbericht ersetzt werden. Positiver Effekt, vollständiges Faktorial, lückenlose Zwischenpatches oder ein zusätzlicher Journalread sind keine neuen Abschlussbedingungen. Kein automatischer Ersatzlauf, keine Verlängerung und keine Umdeutung eines verfügbaren Zwei-Paar-Mittels zur Primary. Der Entwicklungsauftrag bleibt aktiv, solange ursprüngliche Ziele unbelegt sind.

Main und Laufzeit bleiben lokal; ausschließlich der freigegebene Dokumentationsbranch wird nach privater Zielprüfung veröffentlicht. Historische Berichte behalten ihre damaligen Schnitte.

Belege: `SLOT04_ROOT_TERMINAL_ACCEPTANCE.json` (`c62cba56…`), tatsächlicher Exit (`48a6c24e…`), unabhängiges Failure-Review (`5a19d4ab…`), Fehlerursache (`efc7b39d…`), Registryreceipt (`09ad8f61…`), gemeinsamer Gatebefund (`11b0c1ca…`), Slot5-Autorität (`ead5d073…`) und `SLOT05_ACTUAL_START.json`, jeweils unter `diagnostics/journal-pilot-v3/`.
