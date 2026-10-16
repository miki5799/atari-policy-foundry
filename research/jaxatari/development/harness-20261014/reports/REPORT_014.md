# Entwicklungsbericht 014 — Echter Dokumentfolgekontext und vorbereiteter Pilot

Stand: 16. Oktober 2026. **25 von 27 ursprünglichen Zielen sind im erklärten
Umfang erfüllt. O01 und O02 bleiben offen.** O20 ist für die tatsächlich im
Piloten vorgesehene Kombination GPT-6.1-Sol/xhigh nachgewiesen. GPT-5.6-Sol/high
bleibt nach seinem gesondert erhaltenen Diagnoseversuch unqualifiziert und wird
im Piloten nicht eingesetzt. Es wurden noch keine unabhängigen Learner gestartet.

Die frühere Beschränkung auf lokale Tests hat der Nutzer aufgehoben. Nach einer
erneuten automatischen Ablehnung vor Prozessstart wurde der konkrete O20-Export
zusätzlich ausdrücklich und eng freigegeben: vier bereinigte Kapseldokumente,
Diagnosefrage und geprüfte allgemeine CLI-Modellanweisungen/Tooldefinitionen an
`https://chatgpt.com/backend-api/codex/responses`. Diese Freigabe erweitert sich
nicht auf weitere Inhalte oder Learner-Runs. Alte Freigaben und Ablehnungen
bleiben unverändert erhalten.

## Die frühere Readiness-Aussage war zu weit gefasst

Es fehlte noch notwendige lokale Vorbereitung für die echten Learnerläufe.
Der akzeptierte O03-Planungsvertrag war kein vollständiger Studienstart: Der
allgemeine Launcher wählte weder automatisch das Studienmodell noch die
Journalinstruktion oder die gepaarten Finalpanels. Außerdem verweigerte die
ausgewählte Runtime nach natürlichem CLI-Ende den Policyfreeze, weil sie einen
verifiziert lebenden, kontrolliert gestoppten Prozessbaum verlangt. Eine reine
Framegrenze löste dieses Abschlussproblem nicht. Die ältere O20-Vorbereitung
belegte zudem einen anderen Sessionumfang als die spätere Foundation.

Die neue gemeinsame Completionrevision und der dünne v3-Studienbuilder schließen
diese konkreten Vorbereitungslücken. Beide Arme erhalten denselben freiwilligen
Abschlusspfad; ihre einzige öffentliche Intervention bleibt die Journalinstruktion
in RUN.md. Die früheren Nachweise behalten ihren engeren historischen Umfang.

## Abschlussfunktion: reale Grenze geprüft, ohne Spiel- oder Finalbehauptung

Die erste Completionquelle `51f5ad9` bestand einmal fünf Pure-/Fake-Prüfgruppen.
Operations fand anschließend selbst einen Fehler an der echten Systemgrenze:
Das Finishereignis verwendete das Detailfeld `protocol`, das der unveränderte
typisierte Telemetriewriter ablehnte. Quelle `8b68a83` ersetzt ausschließlich
dieses Runtimefeld durch das bereits erlaubte `reason`. Eine separate reale
Writer-/AST-Gruppe reproduziert die alte Ablehnung und bestätigt die korrigierte
Emission. Die fünf älteren Gruppen wurden nicht erneut ausgeführt.

Der separate Treiber `73b9715`, Evidenz `898ed74`, wurde einmal mit zwei echten
nativen CLI-Sessions gegen feste lokale Loopbackantworten ausgeführt:

- Im Held-Finishfall verwendete ein tatsächlicher öffentlicher Pythonaufruf
  Broker, Durable-Ledger, History und Telemetrie mit ausdrücklich eingesetzten
  Toy-Runtime-/PolicyProcess-Abhängigkeiten. 20 Toyeinheiten sind vollständig
  charged, observed, completed und public; fünf Reservierungen sind abgeschlossen,
  Pending und Unsicherheit sind null. `lab.finish()` blieb ohne Erfolgsantwort
  blockiert. Der bestehende KnownLiveOwnedStop bestätigte drei bekannte
  Prozessidentitäten und keinen bekannten Überlebenden. CLI-Exit −9 ist der
  beabsichtigte Stop. Sechs originale Supervisor-AST-Anweisungen prüften und
  kopierten danach dieselbe aktuelle Policy.
- Im natürlichen CLI-Exitfall gab es keine Toolwirkung. Exit 0 wurde wegen
  `root-already-exited` erwartungsgemäß nicht zum Freeze zugelassen; es entstand
  kein Freezeordner.

Beide Fälle bestanden in einer 6,163-Sekunden-Invocation. Zwei lokale
Loopbackrequests, ein tatsächlicher Toolbefehl und 20 Toyeinheiten sind keine
echten Modellanfragen oder Spielframes. Kein Authimport fand statt. Dieser
begrenzte Komponentennachweis umfasst weder vollständiges Supervisor.main noch
echte KingKong-Runtime/Worker, Finalevaluation oder unabhängige Lernleistung.
Quellen und Rohrekonstruktion stehen auf `898ed74` unter
`research/jaxatari/analyses/journal-completion-native-20261016/`.

## O20: tatsächliche Inferenz und vier vollständige Dokumente im Folgeaufruf

Die Vorbereitung behält vier Mockgruppen auf `3d80f19`/`eff8d2c` und drei später
gezielte Korrekturgruppen auf `27a9d6d`/`a03f3cf` getrennt. Root und Research
fanden konkrete Frist-, Handler- und Requestschreibpfade. Infrastruktur band
darauf jede Socketleseoperation an die verbleibende ursprüngliche Frist, trennte
Socketshutdown vom konkurrierenden Readerclose und verlangte bestätigten
Handlerabschluss vor Auswertung oder zweitem Modell. Ursprüngliche Schreibfehler
bleiben primär; bestätigte Forwardclaims werden nicht erstattet. Die alten vier
Gruppen wurden nicht wiederholt. Diese Mockbelege ersetzen keine Inferenz.

Die tatsächliche Serie lief genau einmal auf Quelle `a03f3cf`, Payloadmanifest
`ea04e668…` und ausdrücklicher Exportfreigabe `b4ba8f74…`. Beide Fälle bleiben
einschließlich ihrer ursprünglichen negativen Collectorflags erhalten:

| Modell | Providerrequests | CLI-Exit | Tatsächlicher Befund |
| --- | ---: | ---: | --- |
| 6.1 / xhigh | 2 | 0 | Literal-cat ausgeführt; vier Dokumente vollständig im tatsächlich inferierten Folgeaufruf; korrekte Abschlussantwort |
| 5.6 / high | 1 | 1 | sed vorgeschlagen; vom festgelegten Literal-cat-Guard vor Toolauslieferung und Wirkung verweigert; kein Folgeaufruf |

Der native 6.1-Commandoutput und der tatsächliche Inputtext im zweiten Request
sind bytegleich. Die vier Dokumente enthalten zusammen 19.313 UTF-8-Bytes bzw.
19.307 Zeichen; ihre vollständigen Einzelhashes stimmen an den Zeichenpositionen
0, 143, 2688 und 6079 überein. Die inferierte Antwort nennt korrekt 100.000
Lernframes, 7.200 Sekunden Sicherheitsgrenze, vier Finalepisoden mit jeweils
200.000 Frames und den Historyzugriff ohne Simulationsframekosten.

Die ursprüngliche Meldung `full_read=false/success=false` ist für 6.1 ein
Messfehler: Der Detektor erwartete eine JSON-Hülle mit exit_code/output, während
die CLI Klartext in input_text lieferte. Eine separate Rekonstruktion korrigiert
die Aussage, ohne den historischen Summary umzuschreiben oder erneut anzufragen.
Bei 5.6 belegt das gespeicherte SSE eine terminale Providerantwort samt Usage;
die ursprüngliche Prefix-/Usage-null-Meldung vermischte Guardverweigerung und
Providerabschluss. Ein eigener Socket-EOF-Beleg wurde dort nicht protokolliert.
Die beabsichtigte sed-Lektüre hätte die aktuellen Dokumentzeilen abgedeckt,
war aber außerhalb der vorab erlaubten Toolform. Der Guard wurde nicht gelockert.

| Beobachtete Usage | Input-Tokens | darin Cache | Output-Tokens | Reasoning-Output |
| --- | ---: | ---: | ---: | ---: |
| 6.1 Provider-Summe | 20.172 | 7.808 | 198 | 0 |
| 6.1 CLI-Gesamtwert | 20.172 | 7.808 | 198 | 0 |
| 5.6 Provider | 6.699 | 0 | 156 | 0 |
| 5.6 CLI | unbekannt | unbekannt | unbekannt | unbekannt |
| Provider insgesamt | 26.871 | 7.808 | 354 | 0 |

Es gab drei tatsächliche HTTP-Attempts, zwei native CLI-Sessions und zwei private
Authimporte; keine Wiederholung, kein Timeout und keine Spielframes, Learner,
Finalepisoden oder Reservierungen. Beide NativeCaptures und alle registrierten
Handler sind abgeschlossen. Die Cleanupzeiten betragen etwa 0,049/0,044 Sekunden.
Normales CLI-Ende qualifiziert dadurch keinen unbekannten Prozessbaum.

Initial- und Folgeaufruf von 6.1 haben identische General- und Toolhashes;
Skillskatalog und Delegation bleiben abwesend. Die CLI 0.160.0, ihr Katalog und
32 ausgewählte Quellhashes stimmen mit der Freigabe überein. Die Messung meldet
37.858 bzw. 57.322 Zeichen für Inhalt und Tools, keine lokalen Tokenzahlen.
Providerusage bleibt separat; zusätzliche nicht einsehbare Provideranweisungen
sind eine erklärte Grenze. Diagnoseprompt und gepufferter Gateway qualifizieren
keine Spielleistung oder Streamingperformance.

Infrastruktur hat die Rekonstruktion separat als `60306f5` committed. Root prüfte
die sieben kuratierten Manifestdateien gegen Git und 72 gebundene Inputhashes.
Private Requests, SSE, native Sessiondaten, Authwerte, Header und Kontokennungen
bleiben lokal privat; die Credentialvergleiche melden ausschließlich Prüfergebnisse.
[Rootabnahme](../diagnostics/o20-foundation-native/ROOT_ACCEPTANCE.json) und
[kuratierter Befund](../diagnostics/o20-foundation-native/RESULT.md) binden die
genaue Aussage. Das ursprüngliche O20-Kriterium verlangt Kombinationen einzeln,
soweit sie eingesetzt werden sollen. Daher gilt die Abnahme ausschließlich für
6.1/xhigh im vorgesehenen Piloten; 5.6 bleibt ausdrücklich unqualifiziert.

## Sechs echte Kapseln vorbereitet, weiterhin ohne Reservierung oder Start

Die Studienquelle `33f87a1` hatte einmal drei Puregruppen bestanden, Evidenz
`699fe9d`: sechs Exporte mit 26 gemeinsamen Feldern, synthetische Metadaten-/
Ablehnungsfälle und ein Reducer mit sechs festen Learnern/drei Paaren. Fehlende
Fälle oder ungültige Prefixe ergeben keine vollständige Studienprimary. Die
synthetischen Differenzen −10/+20/+50 und ihre Streuung sind Rechenfälle,
keine Lernergebnisse. Die 52 ausgewählten Coredateien sind zum Anker `8b68a83`
bytegleich; ein gesamtes OS-/Loadingimage wird nicht behauptet.

Operations bereitete danach einen konkreten passiven SPEC und die vorhandenen
direkten Supervisoraufrufe vor. Research fand im engen Review keinen Blocker.
Root adoptierte sechs feste IDs, drei disjunkte Viererpanels und den einmalig
gezogenen Ablauf Journal/Control, Control/Journal, Journal/Control. Der frühe
SPEC enthält keine künftigen Config-, Registry-, Main- oder Authorityhashes.
Die Laufzeitidentität ist mit dem tatsächlichen 6.1-Diagnosefall abgeglichen.

Auf diesem SPEC wurde der vorhandene Builder anschließend genau einmal auf
sauberem `33f87a1` mit Runtime `898ed74` ausgeführt: Exit 0 nach 1,023 Sekunden,
sechs lokale Kapseln, 36 öffentliche Dateien. Config und Reservation stimmen je
Run bytegleich überein; einzig RUN.md enthält im Journalarm den exakten Suffix.
Alle privaten Runverzeichnisse sind noch abwesend. Root prüfte 59 erzeugte
Dateihashes. [Vorbereitungsreview](../diagnostics/journal-pilot-v3/PREPARATION_REVIEW.json)
bindet diesen Stand ausdrücklich als unadmitted, nicht gestartet.

| Feste Grenze | Umfang |
| --- | --- |
| Unabhängige Learner | 6, drei je Arm, drei Paare; strikt seriell |
| Lernframes | höchstens 100.000 je Run, 600.000 zusammen |
| Operative Lernzeitgrenze | 7.200 Sekunden je Run; freiwilliger früherer Finish erlaubt |
| Separate Finals | 4 × 200.000 Frames je Run, höchstens 4,8 Mio. zusammen |
| Private Starts | 12 insgesamt; vier je Paar gemeinsam, zwischen Paaren disjunkt |
| Spätere Nutzerobergrenze | 1 Mio. Lernframes je Learner-Run; keine automatische Verlängerung |

Die Registry ist weiterhin bei 149 Records/next_seed 100001806; vorgeschlagene
Starts 806–817 sind nicht reserviert. Aktuelle Frische, tatsächliche EX/CAS-
Aufnahme, kanonische Mainreservierung, Laufzeit-/Evaluatorfreeze, konkrete
Exportprüfung und Rootauthority bleiben vor dem Start erforderlich. Etwa 18 GiB
freier Platz erlauben keine Zusage für sechs maximale Retentionen von zusammen
etwa 40 GiB: Vor jedem seriellen Run gilt eine neue Diskadmission. Bestehende
Dateien werden nicht still gelöscht. Fehler und nicht gestartete Slots bleiben
im festen Sechsernenner erhalten; Finalepisoden sind keine Learnerreplikate.

## Kritische Teambeurteilung und nächste Schritte

Operations hat den echten Telemetriewriterfehler vor dem Einsatz selbst gefunden,
schmal korrigiert und den gehaltenen Finish sowie den weiterhin verweigerten
Natural-Exitfall tatsächlich belegt. Die direkte Wiederverwendung von
Supervisor.main und die azyklische Reservierungsfolge vermeiden unnötige neue
Betriebskomponenten. Infrastruktur hat die konkreten Frist-/Handlerpfade behoben
und in der tatsächlichen Serie Collectorfehler von Modell- und Guardverhalten
getrennt. Research hat den Schreibfehler unabhängig benannt, den v3-Builder und
die Paaranalyse vorbereitet und die Abnahme am ursprünglichen Kriterium geprüft.

Die konstruktive Kritik betrifft die Grenze der bisherigen Fakes: Sie deckten
weder den echten Writervertrag noch die tatsächliche Toolserialisierung ab.
Künftige gezielte Änderungen sollten genau diese reale Grenze einbeziehen.
Transportabschluss, Toolzulassung, Toolwirkung und Dokumentnachweis brauchen
getrennte Ergebnisfelder. Root trägt die Verantwortung für die zu breite
Readinessaussage und hält die Korrektur sichtbar. Zusätzliche Prüfgruppenzahlen
ersetzen keinen ursprünglichen Zielnachweis.

Als Nächstes werden die konkret vorbereiteten Kapseln und der Datenversandumfang
geprüft, die sechs Slots kanonisch aufgenommen und anschließend unter separater
Ausführungsautorität seriell gestartet. O01 benötigt alle zugewiesenen Outcomes
einschließlich Fehlern und Kosten sowie Unsicherheit auf Learner-/Paarebene.
O02 benötigt die tatsächliche Journalintervention und Nutzung in diesen Läufen;
Nullnutzen, Nachteile und Nichtnutzung bleiben zulässige Befunde. Bis dahin
bleiben beide Ziele offen und der vollständige Entwicklungsauftrag aktiv.
