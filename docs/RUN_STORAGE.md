# Gemeinsamer Run-Speicher

Seit dem Cutover vom 19. Oktober 2026 gehört Forschungsevidenz zur gemeinsamen
Git-Installation, nicht zu einem Entwicklungsworktree. Aktuelle Durchführung
und Prüfbelege: [Migration](../research/jaxatari/coordination/run-storage-migration-20261019/RESULT.md).
Das [Inventar](../research/jaxatari/coordination/run-storage-inventory-20261019/INVENTORY.md)
und der damalige Plan bleiben historische Bestandsaufnahmen.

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
| Standard v4.1.4 | `60eabd239d10c8b106b4c73245e2b78750ed93e2` |
| Foundation und S/R-Suche | `6a1567d32abc6666fe369c08e0d3487a79f87342` |
| Information und Information-R | `97e813e76078de75f088190a978ab0a3c0f3a5b7` |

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
Pfadkennungs-Aliase für Links, Dismissals und Videos. Große JSON-/gzip-Dateien
werden bei normalen Detailabfragen begrenzt gelesen.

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
Die Standard-/Foundation-Nachfolger archivieren automatisch nur bei jeweils
belegtem erfolgreichem Abschluss aller erforderlichen Phasen und geschlossenen
Schreibern. Für Search reicht ein beendeter Rootprozess nicht als Nachweis einer
geschlossenen Prozessgruppe; ein expliziter Abschluss verlangt zusätzliche
Closure-Evidenz.

Der explizite künftige Native-Abschluss ist implementiert: `native-closure`
exportiert mit `--run <runroot>` lesend die hashgebundenen Plan-, Ownership-,
Tree- und Prozessbelege. `tools/archive_run.py inspect` erzeugt daraus ein
Attesttemplate ohne positive Closurebehauptung. Nach einer vollständigen
externen Schreiberprüfung nimmt `tools/archive_run.py finalize` das Attest samt
explizitem SHA256 an. Es prüft aktuelle Kernel-Prozessidentitäten und offene
Schreibdeskriptoren erneut, journalisiert die UUID-Übernahme nach
`<run>/generations/<UUID>` und kann mit `--compress` separat verifizierte,
erfolgreiche Historys komprimieren. Fehlgeschlagene Native-Kinder werden nicht
durch Parent-Erfolg zu Kompressionskandidaten. Details und CLI-Hilfe liegen bei
`tools/archive_run.py --help` und am jeweiligen Sourcepin. Ein natürlich
beendeter Rootprozess ersetzt diesen Nachweis nicht.

## Journal und Rückweg

Die durchgeführte historische Transaktion heißt `run-storage-20261019`.
Ihr lokales Vollmanifest und Journal liegen unter
`.runs/_control/migrations/run-storage-20261019/`, Autoritätssicherungen unter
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
