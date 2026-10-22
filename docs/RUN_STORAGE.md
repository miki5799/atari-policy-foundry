# Gemeinsamer Run-Speicher

Seit dem Cutover vom 19. Oktober 2026 gehört Forschungsevidenz zur gemeinsamen
Git-Installation, nicht zu einem Entwicklungsworktree. Aktuelle Durchführung
und Prüfbelege: [Migration](../research/jaxatari/coordination/run-storage-migration-20261019/RESULT.md)
und [unabhängige Nachprüfung mit Korrekturen](../research/jaxatari/coordination/run-storage-migration-20261019/AUDIT.md).
Das [Inventar](../research/jaxatari/coordination/run-storage-inventory-20261019/INVENTORY.md)
und der damalige Plan bleiben historische Bestandsaufnahmen.

## Queue-Reparatur — 22. Oktober 2026

Der Dispatcher-Pin `e8b13887ad5c7781848751f851fdbaa01a7c006f` korrigiert nur
den Pfad zum Abschlussbeleg (Laufwurzel statt `private/`). Die acht noch nicht
gestarteten Reservierungen behalten ihre Ausführungsquellen 982285a5/b98468cf.
Vier abgeschlossene Learner werden mit geprüften Abschlussbelegen übernommen;
kein Retry und keine neue Finalauswertung. Live:
`.runs/_studies/seedbreadth-access-dispatch-repair-20261022/queue-status.json`.
[Ergebnisse und Einschränkungen](../research/jaxatari/studies/seedbreadth-access-v1/STATUS_20261022.json).

## Korrigiertes drittes Spiel: Ms. Pac-Man — 21. Oktober 2026

Vier neue Ms.-Pac-Man-Profile verwenden Pin
`b98468cfe80aae55d08a5be758a205c757390788`, Familie `seedbreadth-mspacman`:
`study-experiment-{free|rollout}-mspacman-{fixed0|broad8}-v2`.
Sie ersetzen vier vor Start zurückgezogene Donkey-Kong-Learner. Deren IDs/Seeds
bleiben unbenutzt reserviert und werden nicht wiederverwendet. Die acht bereits
reservierten Seaquest-/Frostbite-Verträge behalten ihren exakten ursprünglichen
Pin; laufende Auswertungen werden nur beobachtet. Alle zwölf gewünschten
Policies erhalten 20 frische Finalstarts plus separat Seed 0.
[Korrektur und aktuelle Queue](../research/jaxatari/studies/seedbreadth-access-v1/MSPACMAN_LAUNCH.json).

## Seedbreite × Experimentzugriff — zwölf Starts vom 21. Oktober 2026

Exakter Pin `982285a531413d42244d3e86e0b4866d99390ea0`, Familie
`seedbreadth-access`. Zwölf Profile folgen dem Namen
`study-experiment-{free|rollout}-{seaquest|frostbite|donkeykong}-{fixed0|broad8}-v2`.
Seed 0 beziehungsweise Pool 0–7, keine Pflichtfolds, gleiche Lernbudgets.
Donkey Kong bleibt nativ deterministisch; dessen breiter Pool ist eine Kontrolle
für redundante Starts. Seaquest/Frostbite final je 20 frische Seeds und separat
Seed 0, DK ein Finaldurchlauf. Alte Profile und Reservierungen bleiben erhalten.
[Vertrag](../research/jaxatari/studies/seedbreadth-access-v1/CONTRACT.json) und
[Startbelege](../research/jaxatari/studies/seedbreadth-access-v1/LAUNCH.json).

## King Kong mit festem Entwicklungsseed — neue Starts ab 20. Oktober 2026

Separater Pin: `c3f0cf8db9939ce89f4cdb3f8105d2f8e122a951`, Familie
`kingkong-fixed0`; Profile `kingkong-fixed0-free` und `kingkong-fixed0-rollout`.
Entwicklung nur auf Seed 0, keine Pflichtfolds; native Spielzufälligkeit bleibt
aktiv. Final: 20 frische reservierte Starts und ein separat berichteter Seed-0-
Durchlauf, der nicht in deren Mittelwert eingeht. Alte King-Kong-Profile behalten
ihren mehrseedigen Vertrag und ihre Quellpins. Neue Profilnamen können über
core/paper gewählt werden; getrenntes reserve/execute verwendet die neue Familie.
[Vertrag](../research/jaxatari/studies/fixed-seed0-v1/CONTRACT.json) und
[Startbelege](../research/jaxatari/studies/fixed-seed0-v1/LAUNCH.json).

## Deterministisches Pong — neue Starts ab 20. Oktober 2026

Separater Pin: `e9488a38ae6732ca53e308bdf2bdda6f6eaff5d9`, Familie `pong`.
Vier Nachfolger für v4.2/instruments/discovery/hypotheses: ein Finaldurchlauf,
Entwicklungsstart[0], keine seedbasierten Generalisierungs-/Pflichtfolds.
Alle bisherigen Laufpins, Reservierungen und Ergebnisse bleiben erhalten.
Neue core/paper-Aufrufe der vier alten deterministischen Pong-Profilnamen
wählen ihre Nachfolger. Sticky-/NOOP-Varianten bleiben unverändert.
[Verwendung](PAPER_SCAFFOLDS.md) und
[Abnahme](../research/jaxatari/coordination/pong-deterministic-20261020/ACCEPTANCE.json).

## Deterministisches Donkey Kong — neue Starts ab 20. Oktober 2026

Separater Pin: `77d383dc566dc5c9ecf59d5932f362ed4658517a`, Familie `donkeykong`.
Ein Finaldurchlauf, Entwicklungsstart[0], keine seedbasierten Pflicht-/
Generalisierungsfolds. Alte Studienstarts und die Kangaroo-Route behalten ihre
Pins. Neue Donkey-Kong-Studiennamen-Aufrufe über core/paper werden auf die
Nachfolger geleitet. [Verwendung](PAPER_SCAFFOLDS.md) und
[Abnahme](../research/jaxatari/coordination/donkeykong-deterministic-20261020/ACCEPTANCE.json).

## Deterministisches Kangaroo — neue Starts ab 20. Oktober 2026

Separater installierter Nachfolger: `d88f9f967d83a7ca5a246667ebb35b91075138f1`, Familie `kangaroo`.
Ein Finaldurchlauf und keine seedbasierten Generalisierungsfolds. Die bisherigen
`core`/`paper`-Pins bleiben für bestehende Reservierungen und die Studienqueue
unverändert. Neue Kangaroo-Studienstarts über den gemeinsamen Starter werden
auf die expliziten Nachfolger geleitet; für getrenntes reserve/execute die
Familie `kangaroo` verwenden. Sticky-/NOOP-Varianten bleiben unverändert.
[Verwendung](PAPER_SCAFFOLDS.md#deterministisches-kangaroo-neue-starts) und
[Abnahme](../research/jaxatari/coordination/kangaroo-deterministic-20261020/ACCEPTANCE.json).

## Aktueller gemeinsamer Forschungskern — 20. Oktober 2026

Aktueller installierter Nachfolger für `paper`/`core`:
`397cb59ffe9e809e841400998f7707bdec0efa1b`. Er erhält die fünf bisherigen
Verträge und nimmt sechs explizite A3.2-abgeleitete Profile für den
[Experimentzugriffs-Pilot](../research/jaxatari/studies/experiment-design-v1/STUDY.md)
auf.18 gezielte Prüfungen und unabhängige Quellprüfung sind dokumentiert;
die ersten beiden wissenschaftlichen Pilotlearner laufen. Die folgende
ee4e6b10-Abnahme bleibt der frühere technische Pfadnachweis, keine Behauptung
bereits abgeschlossener Ergebnisse der neuen Kohorte. Die drei technischen
Profil-IDs bleiben ausschließlich technische Prüfprofile.


Der vorherige `paper`/`core`-Pin war `ee4e6b104ac7847b9aa736435be2a7ac457ca6a6` / `tools/run_core.py`.
Die fünf aktuellen Profile und drei technischen Qualifikationsprofile sind
explizit zugelassen; andere Entwicklungsprofile sind nicht automatisch freigegeben.
[Standardbefehle](PAPER_SCAFFOLDS.md) und
[Abnahmebelege](../research/jaxatari/coordination/core-qualification-20261020/README.md).

Für diesen Kern ist Abschlusskompression nach bestätigtem Ende der eigenen
Schreiber aktiv. Die folgenden älteren Pins und Migrationsbelege beschreiben
ihren damaligen Umfang; insbesondere ist die alte paper-Zuordnung 393103ab
ersetzt. Andere historische Routen bleiben unverändert. Diese Aktivierung
behauptet keine automatische Kompression fremder historischer Laufprozesse.

## Ablage und Autorität

```text
<gemeinsamer Git-Installationsstamm>/
  .runs/
    index.json
    <spiel>/<authentische-run-id>/run.json
    _studies/<study-id>/study.json
    _studies/<study-id>/original/
    _diagnostics/<catalog-id>/
    _control/relocations.json
    _control/records/                 # nur Metadaten für Fehlstellen/Tombstones
    _control/migrations/<id>/         # Vollmanifest, Journal und Staging
    _control/compression/<id>.json
  .local/jaxatari/
    run-registry.json                # bestehende Reservierungsautorität
    run-registry.lock
    run-availability.json
    run-storage-routing.json
    run-storage-maintenance.json
    run-storage-runtime/run_storage.py
    sources/<exakter-commit>/        # saubere installierte Quellstände
```

Der Stamm wird über Git `--git-common-dir` bestimmt. Verschiedene Worktrees
liefern denselben Stamm. Sonderinstallationen mit abweichendem Common-Directory
werden ausdrücklich abgewiesen; keine stillschweigende zweite Registry.
`JAXATARI_INSTALL_ROOT` bezeichnet weiterhin Installation und Assets.
`.runs/` ist lokal, privat und von Git ausgeschlossen. Keine Rohdaten pauschal
publizieren. Bestehende Gitexporte, Videos, Berichte und Source-Snapshots bleiben
an ihren ursprünglichen Orten.

Der Index enthält 229 Datensätze: 166 vorhandene wissenschaftliche Datensätze
mit 163 authentischen IDs, 36 Native-Versuche, 13 Studiendiagnosen, zehn nicht
angelegte Planpfade und vier Tombstones. Zusätzlich führt er 179 technische
Pakete und acht Studien. Verschachtelte Bestände sind keine additiven
wissenschaftlichen Versuche. Die 47 ungeöffneten Generierungsslots bleiben
Planbelege im getrennten `planned_generation_slots`-Inventarschnitt; sie erzeugen
keine Runverzeichnisse. Zukünftige Slots gehören über `native_contexts_path`
zur Ownership des jeweiligen Parents. Zwei Seaquest-Vorbereitungen und der frühe Search-R-Fehlversuch
bleiben als `retained-preparations` beziehungsweise `retained-attempts` am Parent.
Der frühe Seaquest-Split behält seine zwei Komponenten `private` und `capsule`.

`run.json`/`study.json` sind neue Übersichten mit Schema und `record`. Sie halten
Originalpfad, aktuellen Pfad, Familie, Originalstatus, Quelle, Parent/Studie und
Belegverweise fest. Bei Namenskonflikten dient `.run-storage/` als Sidecar.
Die tatsächlich ausgewählte Policy wird referenziert, nicht kopiert. Fehlende
Policies, Resultate und Sourcepins bleiben fehlend. `verified_archived` und
`current_writer_state` beschreiben die Speicherabnahme; sie ersetzen den
historischen wissenschaftlichen Status nicht. Ein altes `learning` oder
`evaluating` ist kein Beweis für einen aktiven Learner oder für Resume-Fähigkeit.
Das Dashboard zeigt solche geschlossenen Altbestände als `archived_incomplete`.

Die 202 bestehenden Registryzeilen, der Seedzähler, Reservierungsreceipts und
Verfügbarkeiten bleiben unverändert. Der Katalog reserviert keine Panels.
Vor jeder später beauftragten Ausführung gelten weiterhin Ledger, neuere
Branch-/Originalfoundry-Belege und der jeweilige Runvertrag. Eine fehlende
Registry niemals als leer initialisieren.

## Unterstützte neue Starts

Die aktuellen Paperverfahren teilen inzwischen einen Quellstand und explizite
[Paperprofile](PAPER_SCAFFOLDS.md). `python3 tools/run_scaffold.py paper --profiles`
zeigt sie ohne Ausführung. Die frühere Aufteilung der Wartungsbranches unten
beschreibt die Migrationsherkunft; maßgeblich ist die aktualisierte Routingtabelle.

Vom aktuellen `main` oder einem Koordinationsworktree:

```sh
python3 tools/run_scaffold.py --list
python3 tools/run_scaffold.py standard --help
python3 tools/run_scaffold.py foundation --help
python3 tools/run_scaffold.py information --help
python3 tools/run_scaffold.py search --help
python3 tools/run_scaffold.py search-information --help
python3 tools/run_scaffold.py native-closure --help
```

Eine identische installierte Kopie unter
`<installation>/.local/jaxatari/run-storage-runtime/run_scaffold.py` funktioniert
auch dann, wenn der aktuelle Worktree den Dispatcher noch nicht enthält.

Der Dispatcher liest die lokale Routingdatei, prüft exakten Commit und sauberen
Sourcecheckout und verwendet den installierten Pythonruntime. Die Argumente
hinter der Familie gehen unverändert an deren CLI. `--help` und lesendes
`status` dürfen die Startsperre passieren; Mutationen prüfen sie erneut am
Reservierungslock. Keine Reservation oder Ausführung ist Teil dieser Migration.

Die drei getrennten Nachfolger liegen auf
`work/run-storage-standard-20261019`, `work/run-storage-foundation-20261019`
und `work/run-storage-information-20261019`. Ihre exakten installierten Commits
stehen in `run-storage-routing.json` und im Migrationsbeleg. Standard basiert
auf v4.1.4 `523a1016`, Foundation/Search auf `3df505d5`, Information auf
`441b6743`. Methodik, Evaluator, Sandbox und Policyvertrag werden durch die
Speichermigration nicht vereinheitlicht. Die ursprünglichen Foundries bleiben
getrennt. Diese neuen Wartungsbranches sind lokal committed.

| Familie | Installierter Commit |
| --- | --- |
| Standard v4.1.4 | `62443a57e0db7ae84f8b264f6fe524afe0f4f736` |
| Foundation, autonome Information, S/R-Suche und Paperprofile | `393103abec904160477d7af1774167aa7024caa6` |
| Historischer C4-Regimevergleich (`search-information`) | `9269083b0d16589c8acad8916a3a4882dce93a24` |
| Bestehender Native-Closure-Helfer | `b45e7ffe65f676d323707912541d02d54e2b57ea` |

Neue wissenschaftliche Parent-IDs werden spielübergreifend gegen Registry und
authentische Run-IDs im Katalog geprüft, erneut unter dem Reservierungslock.
Eine Search darf eine bereits zugeordnete Registryzeile nur mit identischem
kanonischem Eigentümer und exakt gehashtem externem Studienreceipt übernehmen.
Direkte Laufzeiteinstiege verlangen den bereits registrierten zentralen Owner.
Historische retained-Datensätze behalten ihre eigenen Record-IDs unverändert.

Bare Run-IDs wählen den kanonischen Primary. Der explizite alte Pfad einer
erhaltenen Vorbereitung bleibt genau auf diese Vorbereitung auflösbar.

Produktive Exporte/Starts sind ausschließlich an
`.runs/<spiel>/<run-id>/` zugelassen. Freie Exportziele bleiben für ausdrücklich
ausführungslose Vorbereitungen möglich. Direkte Supervisoren validieren Config-,
Capsule- und Privatepfade ebenfalls. Historische Sourcepins, datierte
Dispatchskripte und der ältere Runtime-Snapshot auf `main` sind keine aktuellen
Produktionsrouten. Historische Run-Configs bleiben bytegleich; keine absolute
Pfadangabe darin ersetzen. Native-Session-Resume ist bei diesen Nachfolgern
explizit stillgelegt. Eine neue Standard-Continuation braucht ihren eigenen
bestehenden Runvertrag und eine neue gültige Reservation.

## Historische Inhalte lesen und exportieren

`research/jaxatari/scaffolds/common/run_storage.py` bietet `install_root`,
`run_path`, `resolve_path`, `open_logical`, `read_json`, `register_run` und
`rebuild_index`. Der installierte identische Adapter liegt unter `.local`.
Der Relocation-Sidecar verwendet das längste passende Präfix nach
Pfadkomponenten, auch bei verschachtelten Besitzern. Fehlende Planpfade und
Tombstones werden ausdrücklich abgewiesen. Es gibt keine Aliasordner an den
alten Originalorten. Hashprüfungen beziehen sich auf logische Originalbytes;
plain JSON und gzip sind zwei Darstellungen desselben Inhalts.

```python
# storage ist das importierte run_storage-Modul.
path = storage.resolve_path(original_path, repository, expected_sha256)
value = storage.read_json(original_result_path, repository, expected_sha256)
```

Die aktuellen `tools/prepare_results.py`, `tools/export_run_artifacts.py` und
`tools/export_learning_notes.py` verwenden Katalog und logische Reader.
Explizite Kohorten bleiben erforderlich; Learning-Notes verlangt `--run-id`
oder eine vorhandene Collection-Kohorte. Ergebnispräparation verlangt ein
frisches Ausgabeziel. Historische Exporte werden nicht neu erzeugt.
Das lokale Dashboard verwendet stabile Datensatzkennungen und erhält die alten
Pfadkennungs-Aliase für Links, Dismissals und Videos. Zusätzlich zu den 229
Katalogrecords zeigt es zwei ausdrücklich mediengebundene technische
Evaluationspakete; diese zählen nicht als erfolgreiche wissenschaftliche Runs.
Große JSON-/gzip-Dateien werden bei normalen Detailabfragen begrenzt gelesen.

Der aktuelle optionale Videoexporter liegt unter
`tools/run_dashboard/export_videos.py`. Er löst die unveränderten alten
Medienmanifestpfade über eindeutige Katalogbesitzer und den hashgepinnten
installierten Adapter auf; plain/gzip und OCAtari-Supportdateien werden geprüft.
Gelöschte Runs bleiben gesperrt. Ein später ausdrücklich beauftragter
Viewing-Export benötigt weiterhin seinen bestehenden separaten
Reservation-/Ledgervertrag. Im Rahmen dieser Nachprüfung wurde kein Replay
ausgeführt. Das historische Werkzeug auf `feat/run-dashboard-20261001` bleibt
ein unveränderter Quellenbeleg.

Der Index ist rekonstruierbar, ohne ihn zuerst zu löschen:

```sh
python3 tools/migrate_run_storage.py rebuild-index --repository <installation>
python3 tools/migrate_run_storage.py rebuild-index --repository <installation> --output <separates-ziel.json>
```

## Schreibruhe, Abschluss und Kompression

Die Maintenance-Marke sperrt neue Starts und Reservationen gemeinsam mit dem
bestehenden Registrylock. Für künftige Starts bleibt der aktive Native-Kontext
unter neutralem `/private/tmp/native-contexts/<UUID4>` außerhalb informativer
Runpfade. Seine Ownership gehört zum Parent. Ein Kontext wird erst nach
belegtem Ende aller beteiligten Schreiber archiviert. Der Forschungsroot wird
niemals als neuer Learnerlesebereich freigegeben.

Die historische Abschlusskompression verwendet einen eigenen verifizierten
Manifestvertrag: nur ausdrücklich erfolgreiche, akzeptierte und geschlossene
Runs; JSON/JSONL ab 1 MiB in Capsules beziehungsweise History-/Trajectory-/
Trace-/Exportdateien. Kleine Metadaten sowie Config, Plan, Manifest, Reservation,
Status, Freeze, Resultat, Budget, Contract, Receipt, Launch und Prepared bleiben
plain. Fehler, Unterbrechungen, ungeprüfte Native-Kinder und nicht akzeptierte
Ergebnisse werden nicht pauschal komprimiert. SQLite, ZIP und vorhandene gzip
werden nicht umgedeutet.

Ablauf pro Datei: Originalmanifest prüfen, temporäres gzip schreiben und
schließen, vollständig dekomprimieren und Originalhash vergleichen, atomar
publizieren, Transporthash/Modus/Zeit prüfen, Original erneut prüfen und erst
dann entfernen. Das Kompressionsmanifest hält logischen und Transporthash,
Größen und Zustand getrennt. Wiederaufnahme und Rückweg sind getestet.
Die unabhängige Nachprüfung hat die automatische Abschlusskompression in allen
drei Nachfolgern stillgelegt: Prozessgruppenende und bekannte geschlossene
Streams beweisen keine vollständige Schreiberfreiheit, etwa nach Reparenting.
Erfolgreiche Runs bleiben verlustfrei plain; der Status nennt
`deferred_external_writer_attestation_required`. Für Standard-, Foundation- und
Information-Supervisor-Runs ist eine generische extern attestierte
Kompressionsroute noch nicht implementiert. Das ist eine verbleibende
Funktionsgrenze, keine Erlaubnis, Abschlussbelege zu umgehen. Die bereits
abgenommene historische Kompression ist davon getrennt und unverändert.

Der explizite künftige Native-Abschluss ist implementiert: `native-closure`
exportiert mit `--run <runroot>` lesend die hashgebundenen Plan-, Ownership-,
Tree- und Prozessbelege. `tools/archive_run.py inspect` erzeugt daraus ein
Attesttemplate ohne positive Closurebehauptung. Nach einer vollständigen
externen Schreiberprüfung nimmt `tools/archive_run.py finalize` das Attest samt
explizitem SHA256 an. Es prüft aktuelle Kernel-Prozessidentitäten und offene
Schreibdeskriptoren erneut, journalisiert die UUID-Übernahme nach
`<run>/generations/<UUID>` und kann mit `--compress` separat verifizierte,
erfolgreiche Historys komprimieren. Fehlgeschlagene Native-Kinder werden nicht
durch Parent-Erfolg zu Kompressionskandidaten. Ein echtes Native-Receipt mit
`policy_status=not_checked` benötigt zusätzlich die exakt gehashte spätere
Admission und den Search-State seines tatsächlichen Parents, jeweils gebunden
an Slot und Candidate-Codehash. Syntaxgültigkeit allein genügt nicht.
Details und CLI-Hilfe liegen bei
`tools/archive_run.py --help` und am jeweiligen Sourcepin. Ein natürlich
beendeter Rootprozess ersetzt diesen Nachweis nicht.

## Journal und Rückweg

Die durchgeführte historische Transaktion heißt `run-storage-20261019`.
Ihr lokales Vollmanifest und Journal liegen unter
`.runs/_control/migrations/run-storage-20261019/`, einschließlich eines
bytegleichen, hashgebundenen `inventory.json` unabhängig vom Entwicklungsworktree.
Der historische `inventory_path` im ausgeführten Plan bleibt Herkunftsbeleg;
Leser bevorzugen den lokalen Snapshot. Für ältere Pläne ist
`migrate_run_storage.py pin-inventory <plan.json>` verfügbar.
Autoritätssicherungen liegen unter
`.local/jaxatari/run-storage-migration-20261019/authority-before/`.
Reguläre Originalbytes, Dateimodi/-zeiten, Verzeichniseinträge/-modi, Symlinkzielstrings
und Spezialdateitypen sind geprüft. Verzeichniszeiten ändern sich durch das
Aus-/Einhängen und sind kein unveränderliches Identitätsmerkmal.

Bei geschlossenen Schreibern kann das geprüfte Tool die Originalpfade und
nachträglich komprimierte Originaldateien wiederherstellen:

```sh
python3 tools/migrate_run_storage.py verify <plan.json>
python3 tools/migrate_run_storage.py rollback <plan.json> --confirm-closed
```

Rollback verlangt aktive Maintenance und tatsächliche Schreibruhe. Nach neuen
produktiven Runs zunächst sperren und die hinzugekommenen Datensätze gesondert
behandeln. Niemals einen alten Registrysnapshot über neue Reservationen kopieren.
Fremde Ziele oder geänderte Übersichten werden nicht überschrieben. Die großen
Originalcontainer wurden auf demselben Volume journalisiert umbenannt; eine
ungeprüfte vollständige Zweitkopie wäre beim verfügbaren Platz nicht tragbar.
Die Kompressionsersparnis wird als Dateibytes gemessen, nicht als exklusiv
freigegebener APFS-Platz behauptet.

## SQLite-Abschlussarchivierung — 22. Oktober 2026

Der gemeinsame Kern archiviert nach bestätigtem eigenen Abschluss zusätzlich
`private/public-history.sqlite` und `private/budget-ledger.sqlite`. Der äußere
Standardstarter führt denselben Schritt nach `start`/`execute` für bereits
installierte Quellpins aus, ohne deren Methoden oder Reservierungen zu ändern.
Bereits gestartete Queues erhalten diese Änderung nicht rückwirkend.

Die Datei wird gestreamt als gzip geschrieben, vollständig zurückgelesen und per
SHA-256 geprüft. Erst nach dauerhaftem Archiv und separatem Manifest wird das
Original entfernt. Originale terminal-report/result/recipe-Dateien bleiben
unverändert. `sqlite-archive-report.json` und die nebenliegenden
`*.sqlite.gz.manifest.json` dokumentieren die zusätzliche Archivierung.
Auth-/Codex-Datenbanken werden nicht angefasst.

Nacharchivierung (erst Vorschau, dann Anwendung):

```sh
python3 tools/sqlite_runs.py archive
python3 tools/sqlite_runs.py archive --apply --report /tmp/sqlite-archive-report.json
```

Ein Erfolgsstatus allein genügt nicht: erforderlich sind ein passender
Terminalbeleg mit bestätigtem owned close oder ein historischer
Migrationsabschluss mit terminalem Status. Offene Dateizugriffe sowie
SQLite-WAL/SHM/Journal-Dateien führen zum Überspringen. Es findet kein
Checkpoint, VACUUM oder Schemaumbau an Originaldaten statt. Unklare historische
„learning“-Einträge bleiben unberührt. Ein erneuter Aufruf ist idempotent.

Bedarfsgesteuerter Zugriff:

```sh
python3 tools/sqlite_runs.py query .runs/mspacman/seedaccess-mspacman-fixed0-free-20261021-01/private/public-history.sqlite 'SELECT count(*) FROM history'
```

Python: `from jaxatari_harness.sqlite_archive import open_sqlite`, dann
`with open_sqlite(path, repository=repo) as connection: ...`.
Der logische Originalpfad funktioniert auch nach Kompression und über die
bestehenden Relocations. Unkomprimierte Datenbanken werden read-only geöffnet.
Archive werden nur während des Zugriffs unter
`.local/jaxatari/sqlite-read-cache/` entpackt und danach entfernt, auch bei
Abfragefehlern. Eine globale Lease serialisiert archivierte Leser; standardmäßig
höchstens 2 GiB entpackte Daten plus 128 MiB Freiplatzreserve. Verwaiste
Cachekopien nach Prozessabbruch werden beim nächsten Zugriff entfernt.
Neue Archive werden anhand ihres SHA-256-Manifests geprüft; alte Archive ohne
Manifest bleiben mit gzip-CRC-Prüfung lesbar.

Direkte externe `sqlite3.connect`-Aufrufe auf den alten Dateinamen müssen auf
diesen Leser umgestellt werden. Historische Ausführungssnapshots bleiben
unverändert. Das Dashboard entpackt Histories nicht bei jeder Aktualisierung;
seine vorhandene Kennzeichnung „archived“ bleibt bestehen. Vollständige
History-Abfragen erfolgen explizit über den bedarfsgesteuerten Leser.

## Remote-Histories auf Hugging Face — 22. Oktober 2026

Die zentrale Einstellung liegt installationsweit in
.local/jaxatari/hf-archive.json: enabled, repo_id, ceiling_bytes und warning_bytes.
Das private Dataset heißt miki5799/jaxatari-run-histories. Die vorhandene,
authentifizierte hf-CLI übernimmt die Verbindung; keine weitere Pythonumgebung
und kein Hintergrunddienst. Authentifizierung wird nicht in Run-Dateien kopiert.

Derselbe Befehl verarbeitet neue Abschlüsse, bereits komprimierte Bestände und
erneute Übertragungsversuche:

    python3 tools/sqlite_runs.py archive
    python3 tools/sqlite_runs.py archive --apply --report /tmp/history-transfer.json

Das Abschlusskriterium bleibt unverändert. Automatische Standardstarts verwenden
weiterhin diesen Weg nach Prozessrückkehr. Laufende Queues und ihre installierten
Quellpins werden nicht umgeschrieben. Für den eingefrorenen Bestandsauftrag gibt
es zusätzlich --run-list <JSON-Datei mit Run-IDs>.

Nur public-history.sqlite.gz wird remote ausgelagert. Kleine Budget-Datenbanken
bleiben lokal. Der Adapter lädt ausschließlich das Archiv und sein Manifest hoch:
runs/<game>/<run-id>/<logical-sha256>/public-history.sqlite.gz und manifest.json.
Er prüft private Sichtbarkeit und eine konservative Speicherabschätzung über die
privaten Repositories des angemeldeten Accounts (gerundete CLI-Größen mit Reserve).
Warnung ab 80 GB, Anwendungslimit 90 GB; keine automatische Tarifumstellung.

Nach Upload wird die Datei aus dem exakten Remote-Commit vollständig erneut
heruntergeladen und ihr komprimierter SHA-256 geprüft. Anschließend wird der
lokale Marker *.sqlite.gz.manifest.json dauerhaft um compressed_sha256 und remote
(repo_id, path, revision, verified) ergänzt. Erst dann wird das lokale gzip
entfernt. Bei Fehlern bleibt es für einen erneuten Aufruf erhalten. Wissenschaftliche
Resultate und ursprüngliche Terminalbelege werden nicht verändert.

Der Aufruf tools/sqlite_runs.py query sowie sqlite_archive.open_sqlite akzeptiert
weiterhin den logischen SQLite-Pfad. Fehlt die lokale Datei, wird ausschließlich
die im Manifest festgehaltene Version geladen. Download und Entpacken nutzen
denselben begrenzten, exklusiven Lesecache; beide Größen werden zusammen gegen
das Limit und den freien Speicher geprüft. Komprimierter und logischer Hash werden
geprüft. Nach der Abfrage werden Download und Datenbank entfernt. Der permanente
HF-Downloadcache wird nicht für History-Abfragen benutzt.

Archive aus der früheren Migration ohne Einzelmanifest werden beim Upload
gestreamt dekomprimiert, um Größe und logischen Hash zu bestimmen. Ihr gzip wird
unverändert hochgeladen. Unklare Abschlüsse und SQLite-Sidecars bleiben ausgenommen.
Direkte SQLite-/Dateizugriffe externer Skripte benötigen weiterhin den
open_sqlite-Leser; das bloße resolve_path ist kein automatischer Downloader.
