# King Kong: aktuelle lokale Eingaben vor dem nativen Versuch

Aktueller Stand16.10.2026: Der einmalige native Versuch ist erfolgreich
abgeschlossen; genau24576 Frames wurden ausgeführt und abgerechnet. Die
folgenden Dateien erhalten die einzelnen Vorbereitungs-/Reservierungsstände. Die sechs Phasen untersuchen Referenzreproduktion und wirksame
öffentliche Startvariation bei festem Aktionsreplay; sie führen die adaptive
Policy nicht auf A/B aus und schließen O08 daher allein nicht ab.

Die konkrete Quelle ist Client5eef312/Rootdriver8758595, vollständiger
Freeze03Draft12d4f5b. Alle138 Foundationdateien bleiben unverändert. Die
Originalpolicy ist chronologisch Rep1 und wird weder ausgewählt noch verbessert.
Maximal6×1024 Entscheidungen×4 Wiederholung ergeben24576 native Frames.
R/A/B100001798..100001800 und Guards100001801/100001802 sind
verbindlich allokiert; R/A/B sind jetzt consumed-terminal, die Guards bleiben
reserved-unused. REGISTRY_RESERVATION.json bindet den früheren Allokationsstand. Keine Finals,
Modelle, Authimporte, automatischen Ersatzfälle oder Laufverlängerungen.

Die Rootqualifikation auf7446cfd startete tatsächlich zwei normale isolierte
Worker ohne Simulatorimport: Originalpolicy auf leerer Beobachtung sowie vier
verweigerte Datei-/Netzwerk-/Prozesszugriffe. Der Receipt a30d880 ist erhalten.
Die gefälschte verkleinerte Manifestsammlung wurde dagegen vor Import und
Workerstart abgelehnt. Das beweist ausgewählte statische Identität und normale
Policyisolation, keine dynamisch vollständige Host- oder Orphanclosure.

`PREEXECUTION_SOURCES.json` bindet die übernommenen Git-/lokalen Bytes.
`ROOT_PREEXECUTION_REVIEW.json` hält den heutigen lesenden Abgleich fest.
Der eingefrorene Reservationrecord ist vorläufige Vertragsdatei; allein sein
Feld `state=reserved-unused` allokiert nichts. Erst die vorhandene SharedRegistry
unter exklusivem Lock und danach ein committed kanonischer Ledgereintrag
ermöglichen die getrennte Rootautorität. Das ursprüngliche Vorbereitungsdatum
bleibt erhalten; eine spätere Allokation erhält einen eigenen Zeitpunkt.

Portable vollständige Freeze- und Freshnessnachweise liegen unter
`research/jaxatari/analyses/kingkong-raw-alias-freeze-20261015/` beziehungsweise
`research/jaxatari/analyses/kingkong-freshness-audit-20261015/`. Die ursprünglichen
Snapshots vom15.10. behalten ihren Zeitpunkt. Die tatsächlichen laufenden
Quell-/Runtimebytes werden vor und nach einer Ausführung erneut geprüft.

PREPARATION.json und PREEXECUTION_SOURCES.json erhalten ihren historischen
Stand vor der Allokation. Der tatsächliche Registryzeitpunkt ist16.10.2026
11:05:35UTC; das vorbereitete Vertragsdatum vom15.10. wird nicht umgeschrieben.

## Terminaler tatsächlicher Stand16.10.2026

Der einmalige Versuch ist erfolgreich abgeschlossen: genau24576 native Frames,
0 Unsicherheit, bestätigtes Ende der bekannten Prozessgruppe und identische
Quell-/Loadingnachprüfung. R liefert dreimaldenselben öffentlichen Trace/475,
A zweimaldenselben Trace/0, B einmal50 bei je1024 Entscheidungen. Relevante
Bombvariation ist auf A/B unter identischem Aktionsreplay erreicht. Die früheren
Vorbereitungs- und Reservierungsrecords bleiben datierte Snapshots.
