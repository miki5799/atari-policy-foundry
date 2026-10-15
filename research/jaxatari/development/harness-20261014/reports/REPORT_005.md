# Entwicklungsbericht 005 — 15. Oktober 2026

Der [27-Punkte-Plan](../../../analyses/harness-open-points-20261014/DEVELOPMENT_PLAN.md)
bleibt aktiv. **15 Punkte sind in ihrem erklärten Umfang verifiziert; zwölf
haben offene Arbeit.** Neu abgenommen sind die Interpretationsentscheidung O09
und der bereits vorhandene lokale Kontextnachweis O19. Die frühere Abnahmeliste
hatte diese beiden Ziele unnötig verschärft. Dieser Bericht korrigiert die
Zuordnung zum unveränderten Plan; er erklärt keine Cacheimplementierung und
keinen tatsächlichen Provideraufruf für erledigt.

Es gelten weiterhin **vorerst lokale Tests und höchstens1 Mio. Lernframes pro
Learner-Run**. Seit Bericht004: **0 neue native Spielframes, 0 Modellinferenz,
0 Authimporte und 0 echte Seedreservierungen**. Der100K-Learnerpilot mit getrennten
Finals bleibt ungestartet. Die früheren Kangaroo-/Seaquestkosten werden nicht
nochmals verbucht. Das [Statusregister](../status.json) erhält alle27 ursprünglichen
Ziele, Belege und ausstehenden Entscheidungen.

## O09: explizite Entscheidung ohne Trajektoriencache

Der Plan fordert die Trennung von Trajektorienreproduktion, wirksamer
Startvariation und unabhängigen Learnern. Er verlangt ausdrücklich kein
bestimmtes Cacheverfahren. Der ausgewählte Vertrag
[harness-no-trajectory-cache.1](../diagnostics/no-cache-contract/CONTRACT.md)
beschreibt deshalb den bestehenden Foundationpfad: Jede neu angenommene Episode
wird regulär ausgeführt und nach dem unveränderten Reserve-/Settlementvertrag
abgerechnet. Bekannte erfolgreiche Schritte und konservativ berechnete unklare
Wirkungen behalten ihre jeweils korrekten Dimensionen. Es gibt keine garantierte
Rückerstattung. Committed Request-ID-Replay stellt dieselbe bereits berechnete
Wirkung erneut zu; es erzeugt keine weitere wissenschaftliche Episode.

A/B-Foldnamen machen gleiche Startdynamik nicht zu unabhängiger Validierung.
Wiederholte Finals können Verpackung und Runtime prüfen; bloße Umbenennung
liefert keine weiteren unabhängigen Stichproben oder engeren Standardfehler.
Frische Learner bleiben die Vergleichseinheit; Paarungen und geschützte Starts
brauchen einen eigenen vorher eingefrorenen Vertrag. Compilerreuse gewährt keine
Episode- oder Framegutschrift. Historische Panels und Reservierungen bleiben erhalten.

Betrieb prüfte den genauen Plan, sechs Foundationquellen und sieben bestehende
Referenzen unabhängig. Root bestätigte sämtliche Hashes. Der Review korrigierte
eine zu starke erste Formulierung zu ausschließlich tatsächlich abgerechneten
Frames: Fehlwirkungen behalten ihre konservative Charge. Der ursprüngliche
Vertrag bleibt mit seinem datierten Entstehungsstatus unverändert; die spätere
[Rootabnahme](../diagnostics/no-cache-contract/ROOT_REVIEW.json) dokumentiert den
Abschluss. Vollständige Start-/RNG-/Policyassurance und transaktionale Integration
werden erst nötig, falls später ein Episodecache ausgewählt wird. Die vorhandene
Cacheprimitive bleibt unadoptiert. O07 und O03 bleiben eigene offene Ziele.

## O19: vorhandenen lokalen Kontextnachweis richtig zuordnen

Die Kriterien von O19 sind auf `a0af1c5` erfüllt: erhaltene CLI0.160.0 und
Katalog sind gepinnt, der Startpfad akzeptiert die qualifizierte Kombination,
und tatsächliche lokale Request-/Kontextbelege dokumentieren den vorgesehenen
Umfang. Für Sol6.1/xhigh und Sol5.6/high existiert jeweils ein Initialrequest
und ein Folgeaufruf nach echter lokaler Dokumentlektüre. Der Receiver gab den
Toolaufruf geskriptet vor und stoppte vor Modellinferenz. Der Plan unterscheidet
diesen Beleg ausdrücklich vom produktiven modellgewählten Folgeaufruf in O20.

Forschung und Root prüften unabhängig die vier komprimierten Capturebytes und
ihre dekomprimierten Requesthashes sowie den tatsächlich erhaltenen CLI-Binaryhash.
Katalog, Qualification, RESULT und Summary behalten ihre historische Identität.
Spätere `prepare.py`-/`learner_context.py`-Änderungen gehören zur gesonderten
Pilotbudgetrevision; ihre abweichenden Quellhashes werden getrennt protokolliert.
Sie werden nicht rückwirkend als neue Capturequelle ausgegeben.
Die [Rootprüfung](../diagnostics/context-local/ROOT_REVIEW.json) exportiert nur
Metadaten; rohe Requests und private Sessiondaten werden hier nicht übernommen.

Die allgemeinen Instruktionen, Tools, Home, Skills/Plugins, Delegation und Kapsel-
Lektüre bleiben getrennte Quellen. Zeichenmaße werden nicht Tokens oder Provider-
Usage genannt. Diese enge O19-Abnahme qualifiziert keine beliebigen CLI-/Modell-
Revisionen, Resume oder Pi. **O20 bleibt auf Nutzerwunsch zurückgestellt.**

## O18: begrenzte Telemetrie auf Foundation übernommen

Die ausdrückliche Auswahl `--instrumented` verwendet jetzt
`jaxatari-baseline-A3.2-foundation-telemetry.1`, Runtimequelle `9e4afc0`,
Evidenz `02de758`. Sie übernimmt den akzeptierten Ereignisvertrag gezielt in
Foundation `1d7cc0a`. Alle18 bestehenden und vier neuen Kompositionsfelder sind
in Config, Reservation und Freeze gebunden. Root prüfte den tatsächlichen
`prepare.configuration`-/`contract_metadata`-Output gegen beide Exportwhitelists:
**Alle22 Felder bleiben erhalten**. Der portable Exporter erhält ebenfalls die
drei neuen Capabilityfelder und deren optionale Packagingmetadaten.

Persistente nicht rückerstattende16KiB-Slots, tatsächliche Metadatabytes und
Streamzahl begrenzen die Ausgabe unabhängig. Der gesamte mögliche Settlementtrace
wird vor Receipt-/Foldclaim zugelassen. Native stdout/stderr besitzen eigene
Bytegrenzen und begrenzte Pipeentleerung. Ein tatsächlicher lokaler Pythonproducer
überschritt eine32-Byte-Grenze mit33 Bytes während einer Toyaktion. Die nächste
synchrone Aktion, neue Reservierung und Asyncarbeit stoppten mit der originalen
Ursache: zwölf reservierte, vier beobachtete Toyeinheiten, ein Fold, kein Erfolgsreply.
Dies sind **keine Spielframes**. Der ausgewählte Pfad deaktiviert den parallelen
unbegrenzten historischen Rawwriter.

Elf Prüfungen gehören zum Quellpin `15d524e`; nach dem engen Rawwriter-/öffentlichen
Textdelta bestand genau eine neue gezielte Prüfung auf `9e4afc0`. Root bestätigte
die Wiederverwendung durch ASTvergleich und38 historische Quellhashes; es werden
keine zwölf frischen Wiederholungen auf dem letzten Pin behauptet.
[Ergebnis](../diagnostics/telemetry-foundation/RESULT.md),
[Rootreview](../diagnostics/telemetry-foundation/ROOT_REVIEW.json) und
[unabhängiger Review](../diagnostics/local-acceptance-review/LOCAL_ACCEPTANCE_REVIEWS_20261015.md)
benennen Grenzen: aktuelle Diskadmission reserviert keinen exklusiven Hostplatz;
Slots dürfen vor dem Framebudget binden. CLI-Sessions, Finalantwort- und weitere
private Dateien gehören nicht vollständig zu diesen benannten Quoten.
Historische Candidate-/Episodenmetadaten werden nicht vollständig in v2 übersetzt.
Eine ausgeführte Studie, vollständiger Providertraffic oder Pi-/O17-Komposition
folgen daraus nicht.

## O13: leere eigene Capabilitykapsel technisch qualifiziert

`--own-capabilities` wählt auf `aafd398` ausdrücklich
`a3.2-own-capabilities.1`: sechs bisherige Dateien plus generischen Helper und
leere rungebundene Registry. Es werden keine historischen Controller exportiert.
Endliche Daten, begrenzte Aktivierung, Vor-/Nachbedingungen und Reset sind
beschreibbar. Packing führt Capabilityquellen nicht aus; der Koordinator prüft
Run, Quell-/Datenhashes und kanonische selbstenthaltene Policybytes statisch.
Ausführung bleibt im vorhandenen200KB-/Stdlib-/Seatbeltworker. Eine normale
Standalonepolicy bleibt ohne Registryclaim zulässig.

Echte isolierte Toyworker und der tatsächliche Mailbox-/SQLitebroker zeigen
Aktivierung, Reset, Komposition, verbotene private Lektüre und unveränderte
Budgetrechnung. Root und Forschung bestätigten sieben Quellbytes, elf ursprüngliche
Evidenzdateien, acht leere Kapseldateien und17 unveränderte Foundationkomponenten.
Root erhielt tatsächlich alle21 Kompositionsfelder durch Config- und Freezeexport.
[Rootreview](../diagnostics/own-capabilities/ROOT_REVIEW.json).

**O13 bleibt offen.** Ingenieurgeschriebene Toycontroller belegen keine erlernten
Fähigkeiten, längerfristige Planung oder Nutzen. Zusätzliche Dateien und TOOLStext
sind ein neuer künftiger Kontextfaktor; die gewöhnliche Sechsdateienkapsel ist
eine technische Kontrolle. Ein voller Supervisor-Learner-/Finalzyklus und ein
kontrollierter Vergleich fehlen weiterhin.

## King Kong: öffentlicher Diagnosepfad vor echten Frames geprüft

Quelle `6883c1c`, Evidenz `d57e45f`, führt die sechs festgelegten Phasen mit sieben
echten isolierten Policyworkern durch. Tatsächlicher Export→Environment/lab→
Mailbox→Foundation-Broker/Experiments wird ausgeführt; allein die Runtime ist
explizit synthetisch.72 Toyeinheiten stimmen mit Brokercharge, beobachteten und
abgeschlossenen Einheiten überein; Unsicherheit0, echte Spielframes/Resets0.
Root prüfte19 portable Evidenzdateien, fünf Diagnosequellen und138 Foundation-
Dateien gegen Basis, Diagnosepin und aktuelle Bytes.
[Ergebnis und Fehler](../diagnostics/kingkong-variation/RESULT.md).

Ein zunächst bestandener direkter Toytest hatte einen Integrationsfehler nicht
erfasst: `observation` ist der Input, `next_observation` der Nachzustand.
Forschung fand und korrigierte ihn vor echten Frames und qualifizierte danach den
tatsächlichen Serializer samt Aktionsecho. Der erste Sandboxfehler und der
begrenzte frühere Toybeleg bleiben erhalten. Sie werden nicht nachträglich als
vollständige Transportqualifikation gezählt.

Der Entwurf von höchstens24.576 Frames bleibt **unreserviert und ungestartet**.
Als Nächstes sind tatsächliche King-Kong-Runtime-/Asset-/Loadingidentität,
Policy-/Pythonbindung, äußere Prozesssicherung und autoritative Abrechnung zu
qualifizieren. Erst danach folgen Rootledgerabgleich und frische Reservation.
Die chronologisch erste Policy bleibt unverändert; relevante Bombenvariation
muss im festen Horizont erreicht werden. Fehlende Exposition bleibt uninformativ,
ohne automatische Verlängerung, Ersatzseed oder Retry. Pong bleibt getrennt.

## Kritischer Teamreview und nächste Arbeit

Infrastruktur hat eine verwendbare ausgewählte Telemetriekomposition geliefert.
Besonders hilfreich waren die persistente Admission vor Foldclaims und der reale
Capturefehler bis zur nächsten Aktion. Der Review musste den parallelen alten
Rawwriter entfernen und den Umfang der Privatdateiquoten präzisieren. Bei der
nächsten Lifecycleintegration müssen Dateiquoten über Resume kumulativ erhalten
bleiben; neue Writer dürfen sie nicht durch Trunkieren oder Neustart zurücksetzen.
Der neue getrennte Vertrag verlangt instrumentiertes, kontrolliertes Learning-
Resume und sperrt automatische Finals. Neue native Proben warten auf Quellpin
und konkreten Probeplan; zunächst entstehen lokale Toy-/Fehlernachweise.

Betrieb hat die Capabilityschnittstelle einschließlich kanonischem statischem
Freeze und echten Workergrenzen geliefert. Positiv ist die klare Unterscheidung
von eigenem deklariertem Artefakt und unabhängiger Autorschaft. Der empirische
Nutzen bleibt zu Recht offen. Der unabhängige O09-Review hat außerdem die zu
optimistische erste Kostenformulierung korrigiert. Betrieb arbeitet nun an Pi-v2-
Ereignissen mit tatsächlich zugeordneten SDK-IDs und eigenen persistenten Quoten.
Fehlende oder verspätete IDs dürfen keine erfundenen Requestpaare erzeugen.

Forschung hat die drei engen Abnahmen unabhängig gegen den Plan geprüft und beim
King-Kong-Client den echten öffentlichen Serializer nachgezogen. Der erste
direkte Toytest war dafür zu schwach. Die erhaltene Versuchsgeschichte macht diese
Lücke überprüfbar; künftig soll ein öffentlicher Vertrag zuerst am tatsächlich
exportierten Interface belegt werden. Die Nativevorbereitung muss nun eigene
King-Kong-Closures liefern, statt Seaquestgebundene Hilfen unverändert umzubenennen.

Root korrigiert die zu strengen O09-/O19-Statuskriterien. Der Abschlussmaßstab ist
der vereinbarte Plan mit expliziter Reichweite; weder zusätzliche Pflichten noch
eine großzügigere Nutzenbehauptung dürfen stillschweigend eingeführt werden.
Die15/27 sind ein Arbeitsstand, kein wissenschaftliches Leistungsverhältnis.

## Alle27 Ziele und nächste Entscheidung

| Punkt | Stand im erklärten Umfang | Nächste Entscheidung |
|---|---|---|
| O01 | Offen | Frische unabhängige Learner erst nach Kontext-/Freezeabschluss und später geänderter Nutzerfreigabe. |
| O02 | Offen | Manipulationscheck und unabhängige Journalablation; keine Vermischung mit anderen Komponenten. |
| O03 | Offen | Kontrollierte Lifecyclekomposition und exakten gemeinsamen Studienfreeze schließen. |
| O04 | Verifiziert | Konfigurierten und tatsächlichen Lernaufwand sowie Finalhorizont getrennt erhalten. |
| O05 | Verifiziert | Öffentliche Spielleistung und demonstrierbare Fähigkeit als Erfolg verwenden. |
| O06 | Verifiziert | Gameplay, Reportingfehler, fehlende Fälle und Horizont über Consumer korrekt erhalten. |
| O07 | Offen | King-Kong-Nativeclosure und frische Reservation vor relevanter Variationsmessung. |
| O08 | Offen | Policy gegen vorher eingefrorenes Replay erst unter relevant belegter Variation vergleichen. |
| O09 | Verifiziert | Explizite No-Cache-/Kosten-/Unabhängigkeitsregeln in neue Verträge übernehmen. |
| O10 | Verifiziert im erklärten <=1M-Korpus-/Quotenvertrag | Neue Ressourcen und Payloadgrenzen separat qualifizieren. |
| O11 | Verifiziert für erklärte Revisionen | Source-/Start-/Freezeclosure jeder neuen Komposition erhalten. |
| O12 | Verifiziert | Gemeinsamen Rohreturnhorizont auswählen; historische Scores unverändert zuordnen. |
| O13 | Offen; leere eigene Kapsel qualifiziert | Gelernte Wiederverwendung, Planung, Kosten und möglichen Nutzen kontrolliert vergleichen. |
| O14 | Offen | Neue konkrete Nutzenhypothese begründen; gemischte Seaquestreturns belegen keinen Vorteil. |
| O15 | Offen | Pi-v2-/Lifecycleintegration qualifizieren; Harnessvergleich später mit unabhängigen Learnern. |
| O16 | Verifiziert für ausgewählte Pi-Version | Versions-/Adapterbytes und Abweichungen erhalten. |
| O17 | Offen | Kumulative instrumentierte Learning-Resume-Komposition; unbekannte natürliche Lineage und reale Spielwiederherstellung bleiben eigene Lücken. |
| O18 | Verifiziert; Foundationadoption lokal qualifiziert | Pi-v2 und spätere Studie getrennt auswählen und prüfen. |
| O19 | Verifiziert im historischen lokalen a0af-Umfang | CLI-/Katalog-/Modellgrenzen und spätere Quellrevisionen getrennt halten. |
| O20 | Auf Nutzerwunsch zurückgestellt | Keine tatsächlichen Providerantworten ohne spätere ausdrückliche Freigabe. |
| O21 | Verifiziert | Instruktionen, Tools, Katalog, Home und Kapselidentitäten erhalten. |
| O22 | Verifiziert | Begrenzte aktuelle Primärquellenprüfung und Wiederverwendung beibehalten. |
| O23 | Verifiziert | Drei20M-Ergänzungen mit je20 natürlichen Finals und Provenienz erhalten. |
| O24 | Offen | King-Kong-Nativediagnose vorbereiten; Pong danach mit eigenem Adaptervertrag. |
| O25 | Verifiziert | Vorhandene Wiederholungen vollständig verwenden; zukünftige Stichprobe begründen. |
| O26 | Verifiziert im dokumentierten Neun-Quellen-Umfang | Passende Primärprotokolle vergleichen und Bedingungen explizit nennen. |
| O27 | Offen | Kernauswahl anhand tatsächlicher Spielqualifikation und eingefrorener Forschungsfrage beschließen. |
