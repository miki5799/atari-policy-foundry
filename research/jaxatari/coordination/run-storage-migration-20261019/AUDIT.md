# Unabhängige Nachprüfung der Run-Speichermigration

Stand: 19. Oktober 2026, nach dem ersten Cutover. Drei getrennte technische
Reviews prüften Datenbestand, Laufzeit und Konsumenten gegen den
[Migrationsplan](../run-storage-inventory-20261019/MIGRATION_PLAN.md), die
Originalbelege und den tatsächlich installierten Code. Es wurden keine
Experimente, Modellaufrufe, Reservationen, Evaluierungen oder Viewing-Replays gestartet.

**Die Datenmigration ist vollständig. Die erste pauschale Aussage „vollständig
umgesetzt und freigegeben“ war für sämtliche künftigen Betriebsfunktionen zu
weitgehend.** Die Nachprüfung fand neun konkrete Fehler beziehungsweise
Altlasten. Acht sind funktional behoben. Der sicherheitsrelevante neunte Fall
ist durch Stilllegung unzureichend abgesicherter automatischer Kompression
behoben; eine generische manuelle Kompressionsroute für gewöhnliche
Standard-/Foundation-/Information-Runs bleibt offen. Erfolgreiche Runs bleiben
hier zunächst unkomprimiert erhalten. Diese Grenze wird weder als Datenverlust
noch als fertige Automatik ausgegeben.

## Bestätigter Bestand

- Alle 403 Übernahmebesitzer sind am vorgesehenen Ziel; sämtliche alten Owner-
  und Stagingorte sind abwesend. Alle 75.536 Originalmanifesteinträge stimmen
  aktuell in Typ, Modus, Dateigröße/-mtime beziehungsweise Symlinkziel. Der FIFO
  ist erhalten. Keine zusätzlichen unzugeordneten Daten oder Verzeichnisse.
- 416 erzeugte Übersichten stimmen mit ihren Hashes. Eine rein lesende
  Indexrekonstruktion liefert exakt 229 Records, 179 technische Pakete und acht
  Studien. Alle 403 konkreten Relocations erreichen ihre inventarisierten Ziele.
- Alle 886 Gitexportorte bestehen weiter. Die sieben ursprünglichen Scanwurzeln
  wurden ohne Lesefehler abgeglichen; 27 zusätzliche Configwurzeln sind
  unveränderte Gitkopien mit 393 bytegleich getrackten Dateien, keine neuen Runs.
- 5.387 kleine ganze Datei- und zehn eingebettete Codereferenzen stimmen mit
  Originalhashes überein. 388 neue gzip-Dateien sind ihren Originalmanifesten
  zugeordnet. Große unveränderte Rohdateien wurden nicht erneut voll gehasht;
  hier wurden die vorhandenen Vollhashbelege mit aktuellen Statdaten abgeglichen.
- Zehn nie angelegte wissenschaftliche Pfade, vier Tombstones, 47 ungeöffnete
  Native-Slots, fehlende Resultate und unbekannte Quellen bleiben korrekt fehlend.
  Registry und Availability sind bytegleich; bestehende Consumptioneinträge
  bleiben semantisch unverändert.

Das ist eine technische Daten-/Implementierungsprüfung, keine erneute
wissenschaftliche Entdeckung und kein universeller Reproduzierbarkeits- oder
Resume-Nachweis. [Maschinenlesbare Befunde und Hashbindungen](AUDIT.json).

## Gefundene Fehler und direkte Korrekturen

| Befund | Korrektur und konkreter Nachweis |
| --- | --- |
| OCAtari-Export ließ verschachtelte Finalpolicy, Support und Resultat aus. | `export_run_artifacts.py` liest die echte kataloggebundene Auswahl, prüft ursprüngliches Final-Freeze-Manifest und jede Quelldatei einschließlich `jump_arc.py`. Familienresultate behalten ihre eigene Bedeutung. Offlinefixture mit gzip-Resultat und negativen Hashfällen sowie lesende Vorbereitung aller drei vorhandenen OCAtari-Records bestanden; keine Exporte neu erzeugt. |
| Dashboard griff nach Lesen einer gzip-Zusammenfassung auf die nicht vorhandene plain-Datei per `stat()` zu. | Statdaten stammen jetzt von der tatsächlichen physischen Datei. Gezielte Entwicklungs-/Finalresultatfixture bestanden. |
| Zwei erhaltene technische Evaluationsvideos waren über alte Auswahlkeys unerreichbar; die UI wählte einen fremden Default. | Exakt mediengebundene Evaluationspakete werden aus `technical_packages` ergänzt, alte Keys bleiben erhalten. Diese zwei Einträge gelten nicht als erfolgreiche wissenschaftliche Runs. Das Dashboard zeigt 229 Records plus zwei Medienpakete. |
| Optionaler Videoexporter verwendete für sämtliche 80 Manifesteinträge die alten verschwundenen Roots. | Aktueller Nachfolger unter `tools/run_dashboard/export_videos.py` nutzt eindeutige Katalogowner, hashgepinnten Resolver und plain/gzip. 78 vorhandene Roots werden lesend korrekt aufgelöst; zwei gelöschte Seaquest-Runs werden weiterhin abgewiesen. Supporthash-Änderungen werden abgewiesen. Alte Medien-/Runtimebelege und das historische Werkzeug bleiben unverändert; kein Replay. |
| Historischer JAXAtari-Ergebnisexport entdeckte nun auch OCAtari, verstand dessen Layout aber nicht. | Der historische Supervisor-/JAXAtari-Scope wird explizit erhalten; OCAtari nutzt den allgemeinen, oben korrigierten Artefaktexport. Die feste Vergleichskohorte bleibt unverändert. |
| Native-Kompression verlangte `policy_status=valid` im unveränderlichen Receipt, obwohl der echte Writer `not_checked` schreibt. | Echte natürlich abgeschlossene Captures werden über exakt gehashte Parentadmission und Search-State an tatsächlichen Parent, Studie, Slot und Kandidat gebunden; `received_source.py` muss zum Codehash passen. Syntax allein reicht nicht. Fehlgeschlagene, suspendierte, fremde und veränderte Belege werden vor dem Verschieben abgewiesen. Vier gezielte Fixtures und neun Lebenszyklus-/Recoveryfixtures bestanden. Originalreceipts bleiben unverändert. |
| Automatische Supervisor-Kompression bewies keine vollständige Schreiberfreiheit. | Ein offener temporärer Append-Deskriptor reproduzierte den Datenverlustmechanismus ohne Learnerstart: Nach Entfernen des Namens konnte weiter in das unbenannte Original geschrieben werden. Alle drei Nachfolger lehnen automatische Kompression ab und setzen `deferred_external_writer_attestation_required`. Bekannte Prozessbaum-/FD-Prüfungen ersetzen kein externes Whole-writer-Attest. |
| Wiederaufnahme-/Katalogpflege hing vom Inventarpfad eines temporären Entwicklungsworktrees ab. | Exakte Originalinventarbytes liegen nun mit Modus0600 neben dem Transaktionsplan als `inventory.json`; neue Pläne behalten sie automatisch. Leser bevorzugen den hashgebundenen Snapshot. Zwei gezielte Fixtures bestätigen Worktreeretirement und Hashdrift-Ablehnung. Ausgeführter Plan, Owner und Index bleiben bytegleich. |
| Verwaister Git-Worktreeeintrag beanspruchte zusätzlich `main`. | Ausschließlich den von Git als verwaist gemeldeten Eintrag `/private/tmp/atari-sol-pair-coordination` nach vollständiger Sicherung seiner Verwaltungsdateien inklusive Index entfernt. Der echte Main-Worktree und seine fremde uncommittete Umordnung bleiben erhalten. Kein existierender Checkout entfernt. |

## Umsetzung der Planpakete nach Nachprüfung

Pakete 1, 4 und 5 sind durch unveränderte Ausgangsautoritäten, vollständige
Übernahme und Owner-/Deltaabgleich bestätigt. Pakete 2, 3 und 6 benötigen die
oben korrigierten Leser-/Exporter-/Closurefälle; deren gezielte Nachweise sind
jetzt vorhanden. Paket 7 verwendet die nachstehenden sauberen Nachfolger und
wurde unter dem bestehenden Registrylock in einem kurzen Wartungsfenster
aktualisiert. Maintenance ist anschließend wieder beendet.

Paket 8 ist für die bereits separat abgenommenen historischen 388 Dateien aus
45 Ownern unverändert abgeschlossen. **Die automatische Kompression künftiger
gewöhnlicher Supervisorruns ist nicht vollständig implementiert und bleibt
stillgelegt.** Der explizite extern attestierte Native-Abschluss funktioniert
mit den korrigierten Parentbelegen. Ein generischer entsprechender Abschluss
für gewöhnliche Supervisorruns fehlt weiterhin; bis dahin ist plain-Aufbewahrung
die sichere betriebliche Alternative. Dafür sind keine Experimente erforderlich.

## Aktiver Betrieb und verbleibende Grenzen

| Familie | Korrigierter sauberer lokaler Sourcepin |
| --- | --- |
| Standard | `62443a57e0db7ae84f8b264f6fe524afe0f4f736` |
| Foundation / Search / Native-Closure | `b45e7ffe65f676d323707912541d02d54e2b57ea` |
| Information / Information-Search | `9269083b0d16589c8acad8916a3a4882dce93a24` |

Routing und installierter gemeinsamer Lifecycle wurden aktualisiert; vier
unterschiedliche tatsächliche Source-/CLI-Hilferouten bestanden ohne
Ausführung. Die beiden Searchrouten verweisen auf die entsprechenden gleichen
Pins. Frühere Sourcepins und methodische Trennung bleiben erhalten.
Das korrigierte Dashboard läuft unter `http://127.0.0.1:8765`; Details zu Commit,
HTTP-Abnahme und den unveränderten 341 Medien-/Präferenzdateien stehen in
[AUDIT.json](AUDIT.json). Es wurde nichts gepusht.

Historische Quellen, alte datierte Dispatchprogramme und interne importierbare
Evaluatorfunktionen sind weiterhin keine unterstützten Produktionsrouten.
`frostbite_recovery.py` ist ein bereits historisch unaufgelöster externer
Sourceverweis mit unbekanntem Sourcecommit, kein belegter Migrationsverlust.
Fehlende Resultate/Sourcepins, stillgelegtes Native-Resume und wissenschaftliche
STOPs bleiben bestehen. Der neue Sourcecutover autorisiert kein Experiment.

Private Detailbelege liegen unter
`.local/jaxatari/run-storage-migration-20261019/independent-audit/`, darunter
`storage-review.json`, `runtime-review.json`, `consumer-review.json`,
`corrective-runtime-cutover.json` und `inventory-snapshot-check.json`.
Die ursprüngliche `RESULT.json` und sämtliche ausgeführten Original-/
Kompressionsmanifeste behalten ihre historischen Bytes und Scopes.
