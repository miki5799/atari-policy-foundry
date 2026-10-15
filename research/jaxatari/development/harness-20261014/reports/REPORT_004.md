# Entwicklungsbericht 004 — 15. Oktober 2026

Der [27-Punkte-Plan](../../../analyses/harness-open-points-20261014/DEVELOPMENT_PLAN.md)
bleibt aktiv. **13 Punkte sind in ihrem ausdrücklich erklärten Umfang verifiziert;
14 haben offene Arbeit.** Neu abgenommen ist O18, der lokale Ereignis- und
Rekonstruktionsvertrag. Der kontrollierte Wiederanlauf von O17 erreicht einen
eigenen technischen Meilenstein, bleibt als Gesamtziel offen. Das
[Statusregister](../status.json) enthält alle ursprünglichen Ziele, Nachweise und
nächsten Entscheidungen.

Die Nutzerentscheidung bleibt unverändert: vorerst lokale Tests, keine tatsächlichen
Provider-/Modellantworten oder unabhängigen Learner. Die Obergrenze beträgt
1 Mio. Lernframes pro Learner-Run; der vorbereitete 100K-Pilot und seine getrennten
Finals bleiben ungestartet. Dieser Bericht enthält **0 neue native Spielframes,
0 Modellinferenz, 0 Authimporte für Learner und 0 echte Seedreservierungen**.
Lokale geskriptete HTTPantworten sind keine Modellinferenz. Die früheren
Seaquest- und Kangaroo-Kosten werden nicht erneut verbucht.

## O18: lokaler Ereignisvertrag abgenommen

Die Laufquelle `bb9074e` implementiert `foundry-event-v2` auf der getrennten
A3.2-Speicher-/Recoverybasis `4827d46`. Elf gezielte Telemetrieprüfungen und fünf
Recoverygates bestehen. Forschung hat die zwei wesentlichen transienten
Logfehler unabhängig erneut geprüft. Root hat sieben Quellhashes gegen den
gepinnten Commit und die aktuellen Bytes sowie alle gespeicherten Artefakthashes
geprüft und **13 bereinigte Metadatenströme exakt rekonstruiert**.
[Rootabnahme](../diagnostics/telemetry/ROOT_REVIEW.json) und
[unabhängiger Kriterienreview](../diagnostics/telemetry/O18_COMPONENT_REVIEW.md)
ordnen dies den vier ausdrücklichen O18-Abschlusskriterien des Plans zu.

Retries, Kontextprojektion, Tooldispatch/Replycheckpoint, veröffentlichte Antwort
und Koordinatorende sind getrennte Ereignisse. Ein Dispatchcheckpoint wird nicht
als späterer erfolgreicher asynchroner Spielabschluss gezählt. Importierte
CLI-Turns, SDKaufrufe und tatsächlich beobachtete HTTPversuche bleiben verschiedene
Einheiten. Die ausgewählten Pi-Belege enthalten sechs Abschlüsse ohne Request-ID;
sie bleiben unzugeordnet. Pi-Input bezeichnet uncached Input, während die CLI
inklusive Input meldet. Fehlende inklusive Werte, Reasoningtoken, Providerkosten
und Quellzeiten bleiben unbekannt. Es werden keine Paare oder Usagewerte erfunden.

Ein tatsächlicher Vorher-Gegenfall auf `80ed9e2` zeigte einen Fehler: Nach einem
einmaligen `effect_started`-Schreibfehler entstand ein abgeschlossener Fehlerreceipt,
und der folgende Request lief weiter. Die qualifizierte Korrektur behält die
ursprüngliche Ursache und einen terminalen Fehlerzustand. Vor Wirkung entsteht
keine erfolgreiche Antwort; nach bereits beobachteter Wirkung bleibt die Charge
bestehen. Ein Settlementgap mit vier Toy-Einheiten bleibt charged/observed4,
completed0/uncertain4 und verbrauchtem Fold. Expliziter Cleanup darf bekannte
Daten sichern; fehlende Telemetrie wird keine Nullwirkung und kein Frame-Refund.
Bereits laufende Arbeit kann noch enden und wird abgerechnet.

Die übernommenen Dateien sind bereits bereinigte Metadaten. Prompts, Commands,
Argumente, Bodies, Antworten, Header, Auth, private Sessions und Evaluationsdaten
bleiben außerhalb dieses Exports. Die ursprüngliche Manifestdatei und ihre
Hashes sind unverändert erhalten, ebenso der fehlgeschlagene erste Versuch und
der reproduzierte Vorherfehler. Der [Komponentenbericht](../diagnostics/telemetry/RESULT.md)
nennt die Grenzen seiner ursprünglichen Implementierung.

**Produktive Adoption bleibt ein eigener Integrationsschritt.** Die vier lokalen
O18-Abschlusskriterien sind erfüllt; damit wird weder vollständige Providerabdeckung
noch eine auswählbare gemeinsame Studienrevision behauptet. Der
[Adoptionsplan](../diagnostics/telemetry/ADOPTION_PLAN.md) verlangt eine explizite
Foundation-Folgerevision, unabhängige Event-/Datei-/Streamquoten, konservative
Admission vor Wirkungen, Diskheadroom und durchgehende Config-/Reservation-/
Pre-Auth-/Start-/Freezeidentität. Die Pi-Live-v2-Callbacks brauchen eine eigene
Integration. Infrastruktur arbeitet daran; diese offene operative Arbeit ist
im O03-Studiengate sichtbar.

## O17: kontrollierter Produktions-Lernpfad qualifiziert

Auf `db09e70` wurde der tatsächliche gemeinsame `supervisor.selected_learning`-
Pfad mit der nativen CLI0.160 und ausdrücklich eingesetzter ToyRuntime geprüft.
Der Diagnoseworker implementiert CAS, Attach, Start, Brokerpump oder Restore
nicht separat. Dies ist weiterhin kein vollständiger JAX-Supervisorstart und
kein echter Spielcheckpoint.

| Unterbrechungsgrenze | Charged / beobachtet | Completed / öffentlich | Unsicher |
|---|---:|---:|---:|
| Reply-/Native-/Historycheckpoint vor Mailboxantwort |12 /12|12 /12|0|
| Ledger-Settlement vor Wirkungscheckpoint |12 /12|0 /0|12|

Dies sind synthetische Toy-Einheiten, keine neuen Simulatorframes. Beide Fälle
behalten ursprüngliche Session-UUID, Home, native History, Mailbox, Datenbanken,
absolute Deadline und verbrauchten geschützten Fold. Die ausstehende ID erhält
den gespeicherten Reply oder die feste Unterbrechungsantwort; kein Rerun und
keine Rückerstattung. Zwei konkurrierende Takeoverprozesse liefern einen
CASgewinner, einen Verlierer und genau einen wiederaufgenommenen CLI-Start.
Live/unversiegelter Owner, abgelaufene Deadline, Runtime-/Stopreceipt-/Session-
receipt-/Historyabweichungen werden vor neuem Broker-/CLI-Start abgewiesen.
Der ursprüngliche Dokumenttooloutput steht im geskripteten Folgekontext unverändert.

Root verlangte nach dem ersten erfolgreichen Versuch die Bindung der tatsächlichen
Receiptbytes und der nach kontrolliertem Stop versiegelten nativen History.
Außerdem fand Root eine Deadline-Lücke während langsamer SQLite-Wiederherstellung:
`a690521` prüft dieselbe absolute Deadline unmittelbar vor `Popen` erneut.
Infrastruktur fand danach einen Cleanupfehler, wenn der Hauptprozess bereits
beendet war und das Ownerrecordschreiben scheiterte. `920dda5` verwendet auch
dort die zuvor gespeicherten Prozessidentitäten. Vier gezielte Metadatenprüfungen
bestehen, einschließlich unterbliebenem `Popen`, geschlossenem Broker/Loghandles
und Erhalt des ursprünglichen Fehlers bei einem zusätzlichen Cleanupfehler.
Diese beiden additiven Korrekturen haben eigene Nullframe-Nachweise; die native
Probe behält ihre Quelle `db09e70`.

Die [Rootprüfung](../diagnostics/production-resume/ROOT_REVIEW.json) umfasst
56 genaue Quell-/Summary-/Request-/Record-/versiegelte Historyprüfungen.
Der [Ergebnisbericht](../diagnostics/production-resume/PRODUCTION_RESUME_RESULT.md)
erhält alle Versuche: der erste scheiterte an einem falschen Fixture-Quellpfad;
der zweite bestand vor der erweiterten Sessionversiegelung; der dritte qualifiziert
den neuen Umfang. Versuch02 und03 verwendeten jeweils acht geskriptete lokale
HTTPrequests, keine externen Providerrequests. Private Requestbodies, Auth und
native Sessions werden nicht in die Dokumentationsbranch übernommen.

Die Revision ist **learning-only** und sperrt automatische Finals auch bei
frisch gestarteten ausgewählten Runs. Kontrollierter Stop setzt einen weiterhin
selbst besessenen lebenden Koordinatorprozess voraus. Unbekannte Nachkommen,
beliebige bereits tote Koordinatoren, vollständige natürliche Prozessclosure,
reale Spielzustandswiederherstellung, verlustfreies Restbudget sowie Stromausfall/
fehlender Speicher bleiben unqualifiziert. O17 zählt deshalb weiter als offen.

## Gemeinsame Grundlage und nächste lokale Arbeit

Die bereits abgenommene Foundation `1d7cc0a` kombiniert gezielt Speicher `4827d46`
und Rohreturn-/Horizontbewertung `0e7c8b3`; der Rootexporter `f9fd7c8` erhält alle
18 Kompositionsfelder. Alte Kapazitäts-/CLI-/Dashboardbelege behalten ihre
ursprünglichen Pins. Es gibt keine automatische Integration von O17/O18/Pi und
keine Zusammenführung der getrennten Policyfamilien.

Drei Aufgaben laufen parallel. Infrastruktur integriert Telemetrie als eigene
Foundation-Folgerevision mit tatsächlich bindenden Quoten und Quellen. Betrieb
bereitet eine eigene leere Kapsel für vom Learner selbst geschriebene Fähigkeiten
vor: endliche eigene Daten, Aktivierung, Vor-/Nachbedingungen, Reset und bestehende
Policybundle-/Budgetgrenzen. Historische Controller werden nicht exportiert;
technische Nutzbarkeit würde noch keinen Lern- oder Planungsvorteil belegen.
Forschung bereitet einen engen King-Kong-Diagnoseclient vor, zunächst ausschließlich
mit Nullframe-/Toy-/Workerqualifikation.

Der [neue Spielvertragsentwurf](../diagnostics/local-variation-plan/LOCAL_VARIATION_CONTRACT_DRAFT.md)
begründet King Kong mit höchstens24.576 Frames für sechs feste Phasen:
unveränderte chronologisch erste A3.2-Policy, Resetkontrolle, Referenzreplay sowie
identische Aktionen auf neuen Starts mit Reproduktionskontrolle. Relevant sind
Bombenunterschiede im tatsächlich erreichten Spielerbereich; Princess-only- oder
ferne Unterschiede qualifizieren diese Frage nicht. Pong folgt gegebenenfalls
als eigener reaktiver Gegenfall mit höchstens14.976 Frames und öffentlich
erzeugten Paddelstarts. Beide Zahlen sind **Entwürfe**, keine Reservierungen oder
automatische Ausführungsfreigaben. Pong benötigt zuerst eine eigene enge
Export-/Fold-/Aktions-/Sensorrevision. Weitere Kangaroo-Wiederholungen desselben
Schemas und neue Seaquest-Runs sind derzeit nicht begründet.

## Kritischer Teamreview

Betrieb erhält Anerkennung für die Wiederverwendung des echten Koordinatorpfads,
konkurrierende CASgegenfälle und erhaltene Fehlerbelege. Die ersten erfolgreichen
Crashfälle genügten jedoch noch nicht: Session-/Historybindung, Deadline nach
SQLite-Restore und Cleanup bei beendetem Hauptprozess mussten im Review ergänzt
werden. Künftige Lifecyclearbeit sollte diese Übergänge vor der ersten nativen
Qualifikation ausdrücklich als Fehlermatrix aufführen.

Infrastruktur hat die transienten Telemetriefehler tatsächlich reproduziert und
einen weiterlaufenden Fehlerreceiptpfad in einen terminalen Zustand überführt.
Positiv ist die offene Darstellung bereits laufender Arbeit und fehlender
Providerfelder. Der nächste Maßstab ist nun die nutzbare Gesamtkomposition mit
konservativen Ressourcenquoten; eine zusätzliche Bibliothek allein wäre dafür
noch kein ausreichender Nachweis.

Forschung hat die O18-Abnahmekriterien unabhängig gegen Quellen und echte
Gegenfälle geprüft. Der neue Spielentwurf reagiert auf die bisherigen Befunde:
keine erneute Seedzählung ohne wirksame Variation, keine doppelte Zählung derselben
Seaquest-Bedrohung und kein nachträglich ausgesuchter bester Controller.
Kritischer Restpunkt ist der erreichbare Diagnosehorizont: Wenn die relevante
Bomben-/Ballphase ausbleibt, muss das Ergebnis uninformativ bleiben und darf
nicht im selben Vertrag durch zusätzliche Frames gerettet werden.

Root hält Kriterienabschluss, operative Adoption und wissenschaftlichen Nutzen
auseinander. Auch die Zahl13/27 ist ein Arbeitsstand und kein Forschungsergebnis.
Die fehlenden empirischen und produktiven Nachweise bleiben ausdrücklich offen.

## Alle 27 Ziele und nächste Entscheidung

| Punkt | Stand im erklärten Umfang | Nächster Nachweis |
|---|---|---|
| O01 | Offen, frische unabhängige Wiederholungen geplant | Erst nach tatsächlichem Kontext-/Runtimegate und geänderter Nutzerfreigabe ausführen. |
| O02 | Offen, isolierte Journalablation vorbereitet | Manipulationscheck und unabhängige Learnervergleiche. |
| O03 | Offen, Foundation lokal qualifiziert | Telemetrieadoption, ausgewählte Lifecyclegrenzen und exakten gepaarten Studienfreeze schließen. |
| O04 | Verifiziert | Lernkosten und Finalhorizont bei jeder neuen Revision getrennt erhalten. |
| O05 | Verifiziert | Öffentliche Spielwirkung statt Dokumentmenge bewerten. |
| O06 | Verifiziert | Gameplay-/Reporting-/Fehler-/Horizontsemantik in neuen Consumern erhalten. |
| O07 | Offen, endliche Kangaroo-/Seaquestbefunde | Relevante King-Kong-Variation unter festem eigenen Vertrag qualifizieren. |
| O08 | Offen, echte isolierte Toy-Worker geprüft | Nativen Policy-/Replayvergleich erst nach relevantem Variationsgate begründen. |
| O09 | Offen, Cacheprimitive vorhanden | Vollständiger konkreter Start-/RNG-/Policybeweis und transaktionale Integration. |
| O10 | Verifiziert bis1M im erklärten Korpus-/Quotenvertrag | Neue unabhängige Ressourcen und neue Payloadgrenzen explizit qualifizieren. |
| O11 | Verifiziert für gewählte Revisionen | Start-/Freezeclosure jeder Folgerevision erhalten. |
| O12 | Verifiziert, neuer gemeinsamer Rohreturnhorizont | Neue Studien verwenden den expliziten Vertrag; historische Scores behalten ihre Identität. |
| O13 | Offen, gepackte Toy-Fähigkeiten geprüft | Leere eigene Kapsel technisch qualifizieren, später Wiederverwendung/Planung tatsächlich nachweisen. |
| O14 | Offen, Haibewegungsreaktion verändert | Neue konkrete Nutzenhypothese begründen; gemischte Returns bleiben kein Vorteil. |
| O15 | Offen, Pi1.0.2 lokal konform | Live-v2-/Lifecycle-/Fehlerintegration und später unabhängiger Vergleich. |
| O16 | Verifiziert für ausgewählte Pi-Version | Bei Versionswechsel adapterrelevante Quellen neu prüfen. |
| O17 | Offen, kontrollierter Lernresume qualifiziert | Natürliche/unerfasste Prozessgrenzen und reale Spiel-/Storagewiederherstellung bleiben getrennte Ziele. |
| O18 | Verifiziert: lokaler Ereignis-/Rekonstruktionsvertrag | Produktive Foundation-/Pi-Adoption unter eigenem Quoten-/Quellenvertrag. |
| O19 | Offen, lokale CLI-/Transportqualifikation vorhanden | Verwendbaren Gesamtumfang samt verbleibenden realen Providergrenzen abschließend einordnen. |
| O20 | Auf Nutzerwunsch zurückgestellt | Kein tatsächlicher Providerfolgekontext ohne spätere ausdrückliche Freigabe. |
| O21 | Verifiziert | Anweisungs-, Tool-, Katalog-, Home- und Capsuleidentitäten getrennt erhalten. |
| O22 | Verifiziert | Begrenzte aktuelle Primärquellenprüfung weiterführen; kein Coordinatorworkflow in Learnercapsules. |
| O23 | Verifiziert | Alle drei erhaltenen20M-Zusätze mit je20 natürlichen Finals und Provenienz erhalten. |
| O24 | Offen, kleine zusätzliche Spielverträge entworfen | Erst King-Kong-Runner, Pong danach mit eigener Diagnoseanbindung qualifizieren. |
| O25 | Verifiziert | Alle vorhandenen Wiederholungen nutzen, zukünftige Stichproben begründen. |
| O26 | Verifiziert im dokumentierten Neun-Quellen-Umfang | Neue Studienbedingungen gegen passende Primärprotokolle abgleichen, keine direkte Rangbehauptung. |
| O27 | Offen, fragebezogene Spielmatrix präzisiert | Kernauswahl aus tatsächlich qualifizierter Mechanik und eingefrorener Studienfrage beschließen. |
