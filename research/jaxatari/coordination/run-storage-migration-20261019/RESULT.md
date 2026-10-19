# Run-Speichermigration vom 19. Oktober 2026

Historischer Bericht der ersten Abnahme und des Cutovers. Die spätere
[unabhängige Nachprüfung](AUDIT.md) korrigiert übersehene Konsumenten- und
Laufzeitlücken, aktualisiert die Sourcepins und schränkt die automatische
Kompressionsfreigabe ein. Die ursprünglichen Daten-/Hashbelege in
[RESULT.json](RESULT.json) bleiben unverändert; den aktuellen Betrieb beschreibt
der [Betriebsvertrag](../../../../docs/RUN_STORAGE.md).

Die gemeinsam autorisierte Umstellung ersetzt die verteilten Originalstores durch den installationsweiten privaten `.runs/`-Root. Implementierung und Evidenz bleiben getrennt: Standard, Foundation/Search und Information haben eigene lokale Nachfolgerbranches. Historische Quellen, Originalfoundries und 886 Gitexportorte bleiben erhalten. Es gab **keine neue Reservation, keinen Modellaufruf und keinen Spielframe**.

## Übernommener Bestand

- 166 vorhandene wissenschaftliche Datensätze mit 163 authentischen IDs, einschließlich der drei erhaltenen Vorbereitungs-/Fehlversuche.
- 36 tatsächliche Native-Versuche, 13 Studiendiagnosen, 179 technische Pakete und acht Studien; verschachtelte Kategorien sind nicht additiv.
- 229 Katalogzeilen und insgesamt 416 erzeugte Übersichten. Zehn nie angelegte Runpfade und vier zuvor gelöschte Seaquest-Tombstones bleiben fehlend; 47 ungeöffnete Native-Slots bleiben getrennte Planmetadaten ohne Runverzeichnisse.
- 403 eindeutig zugeordnete Übernahmebesitzer: 63.020 reguläre Dateien, 12.196 Verzeichnisse, 319 Symlinks und ein FIFO; ursprünglich 26.080.280.655 gespeicherte Dateibytes.

Die vollständige Übernahme erfolgte auf demselben Volume durch journalisierte Renames mit getrenntem Staging- und Installationsgraphen. Kindbesitzer wurden zuerst ausgegliedert, Parentziele vor retained-/generation-Kindern installiert. Originalconfigs, Pläne, Receipts, Reservierungen, Freeze-/Sessionbelege und absolute Pfadangaben darin wurden nicht editiert. Originalhashes, Dateimodi/-zeiten, Verzeichniseinträge/-modi, Symlinkzielstrings und Spezialtypen bestehen die abschließende Vollprüfung aller 403 Besitzer. Verzeichniszeiten ändern sich beim Einhängen und gehören nicht zum unveränderlichen Identitätsvertrag.

## Umsetzung der acht Planpakete

| Paket | Ergebnis und Nachweis |
| --- | --- |
| 1 – Bestand und Autorität | Finaler Deltaabgleich, Originalvollmanifest, gesicherte Autoritätsdateien und erneuerte Prozess-/Schreibprüfung. Echter Registrylock und Maintenance bis zur letzten Freigabe gehalten. |
| 2 – Resolver und Leser | Gemeinsamer Git-Installationsroot, längstes Pfadkomponentenpräfix, Hashprüfung, plain/gzip-Leser, versionierte Übersichten und vollständig rekonstruierbarer Index. Fehlendes bleibt fehlend. |
| 3 – Neue Writer und Konsumenten | Drei getrennte exakte Sourcepins, neutraler Native-Lebenszyklus, zentrale Zielprüfung, installierter Dispatcher; Dashboard und drei Exportwerkzeuge angepasst. Historische Startprogramme aus produktivem Routing genommen. |
| 4 – Transaktion | Keine aktiven Forschungsschreiber festgestellt; reservierungsweite Wartungssperre, Besitzergraph, Vor-/Nachprüfung und Wiederaufnahmejournal umgesetzt. |
| 5 – Originalübernahme | Sämtliche 403 Besitzer und 416 Katalogübersichten übernommen; Splitrun, retained-Vorbereitungen, Admissionfehler, Studienreste und 36 Native-Kontexte geprüft. Keine Wiederherstellung gelöschter Runs. |
| 6 – Abnahme | Vollmanifest, Quellen-/Policy-/Support-/Resultatreader, Missing-Fälle, gemeinsame Roots, 886 Exporte, Indexrekonstruktion und echtes lokales HTTP-Dashboard bestanden. |
| 7 – Gesammelter Cutover | Routing aktiv, Maintenance beendet, Startadmission unter echtem Registrylock lesend bestätigt. Keine wissenschaftliche Ausführung als Test. |
| 8 – Kompression | Eigene journalisierte Transaktion mit vollständigem Dekompressions-/Hashvergleich;388 Dateien aus 45 streng qualifizierten geschlossenen Ownern. |

## Integrität und Abnahme

Registry (202 Zeilen, nächster Seed 100002016) und Verfügbarkeit sind bytegleich mit den Ausgangssicherungen. Sämtliche vorbestehenden Ledgerwerte bleiben semantisch unverändert; lediglich ein neuer Migrationsverweis kommt hinzu. Alte absolute Pfade werden extern aufgelöst, an alten Originalorten wurden keine Aliasstores erzeugt.

138 ausgewählte Policies und 29 aktuelle Supportreferenzen sind hashgeprüft. Die gegenüber dem Inventar zusätzliche Supportreferenz `jump_arc.py` von OCAtari 02 ist durch dessen ursprüngliches Final-Freeze-Manifest gebunden; ausschließlich neue Katalogmetadaten wurden ergänzt. Die ursprünglichen Inventar- und Besitzermanifeste bleiben unverändert. Fehlende 28 Finalpolicies und 33 physische Finalresultate (30 primäre Runs) bleiben ausdrücklich fehlend; unbekannte Sourcepins bleiben unbekannt.

Das laufende Dashboard unter `http://127.0.0.1:8765` entdeckt alle 229 Zeilen. Die tatsächliche HTTP-Abnahme umfasst 26 GETs, fünf Runfamilien, exakte Policy-/Support-/Resultatbytes einschließlich OCAtari-Hilfsdatei und alte/stabile Links. Ein vorhandenes Video liefert über beide Schlüssel denselben korrekten 206-Range. Alle 341 ursprünglichen Medien-/Präferenzdateien sind unverändert; kein Rerender, keine Dismissal-Löschung. Geschlossene alte `learning`/`evaluating`-Einträge erscheinen als `archived_incomplete`, mit erhaltenem Originalstatus.

Offlineprüfungen: elf Speicherfixtures, neun Native-Lebenszyklusfixtures, 14 Standard-, 19 Foundation- und 20 Information-Nachfolgerprüfungen; Dashboard 46 Python-Tests und 19 Workspaceprüfungen sowie JS-/Spiel-/Classicprüfungen; Exporter-/Resultatvertragsfixtures. Familienabhängig nicht anwendbare Fälle sind mit sechs/drei/zwei Skips ausdrücklich ausgewiesen; W prüft die gemeinsame ID-Logik mit vier bestandenen und drei nicht anwendbaren Runtimefällen. Die sechs produktiven Dispatchrouten bestehen echte `--help`-Aufrufe ohne Simulator-/Modellimporte. Diese Nachweise ersetzen keinen neuen wissenschaftlichen Runvertrag.

## Verlustfreie Kompression

388 Dateien: **5,948,893,227 Originalbytes → 88,656,823 gzip-Transportbytes**, also **5,860,236,404 weniger gespeicherte Dateibytes** (etwa 5,86 GB; keine Behauptung exklusiv freigegebenen APFS-Platzes). Jede Datei wurde vor Originalentfernung vollständig zurückgelesen und mit Originalhash/-größe verglichen; Modi und Datei-mtime bleiben erhalten. Alle 692 vorbestehenden gzip-Dateien wurden zusätzlich vollständig dekodiert: 39.771.785.064 logische Bytes, keine Fehler; die Originaltransporte wurden nicht neu kodiert.

Der versionierte Selektionsvertrag umfasst JSON/JSONL ab 1 MiB in Capsules beziehungsweise History-/Trajectory-/Trace-/Exportdateien; kleine Metadaten, Configs, Pläne, Status, Freeze, Resultat, Reservation, Receipts und andere Vertragsdateien bleiben plain. SQLite, ZIP und fehlgeschlagene Native-Kinder bleiben erhalten. Das ursprüngliche 131-Owner-Attest bleibt historische Evidenz. Eine strengere unabhängige Status-/Resultatprüfung qualifiziert 124; bei den sieben übrigen Records wurde nichts komprimiert. Sämtliche 45 tatsächlich komprimierten Owner bestehen die strengere Prüfung.

## Installierte Quellen und Betrieb

| Quelle | Exakter Commit | Basis |
| --- | --- | --- |
| standard | `60eabd239d10c8b106b4c73245e2b78750ed93e2` | `523a1016dcf3d2c14b3f406e4f2e2c7af36c9069` |
| foundation | `6a1567d32abc6666fe369c08e0d3487a79f87342` | `3df505d55ba827fb0ff406ce35d6badd3af533e5` |
| information | `97e813e76078de75f088190a978ab0a3c0f3a5b7` | `441b67431bd9b4a7e9b0e1ca7599f4551e5bdac7` |

Dashboard: benachbartes Repository `dashboard-atari-learner`, lokaler Commit `b412cbfa1bee2fdcd47917fda3f69693ddf8c6f5`. Neue Hauptwerkzeuge: `tools/run_scaffold.py`, `tools/migrate_run_storage.py`, `tools/archive_run.py`; Betriebsanleitung unter `docs/RUN_STORAGE.md`.

Native-Session-Resume und eigenständige Diagnoseausführung sind in den freigegebenen Nachfolgern ausdrücklich stillgelegt. Künftige neutrale UUID-Kontexte erhalten vor Start Parent-Ownership. Nach Schreiberende liefert `native-closure` hashgebundene Belege; `archive_run.py` verlangt zusätzlich ein externes Abschlussattest und erneuert Kernel-/offene-Schreibdatei-Prüfungen. Ein natürlich beendeter Rootprozess allein genügt nicht. Damit ist ein konkreter sicherer Abschlussweg vorhanden, ohne fehlende historische Closurebelege zu erfinden.

Bare IDs wählen in allen Exportkonsumenten den eindeutigen primären Run; erhaltene Vorbereitungen und Fehlversuche bleiben über ihre eigene `record_id` gezielt exportierbar, mit getrennten Ausgabepfaden. Der echte Katalog liefert 172 wissenschaftliche ID-Gruppen und 163 vorhandene Primärpfade. Neue wissenschaftliche IDs werden vor Neuanlage gegen Registry und Katalog über alle Spiele geprüft; ein eigener bereits reservierter Search-Receipt braucht die exakt gebundene Reservation.

Die installierten Nachfolger ändern keine Spiel-/Evaluator-/Sandbox-/Policyverträge. Frühere wissenschaftliche STOPs bleiben wirksam. Die technische Startfreigabe ist keine Genehmigung eines Experiments. Es wurde nichts gepusht.

## Lokale Belege und Rückweg

Vollmanifest, Journal, Relocations, Kompressionsmanifest und Abschlussatteste liegen geschützt unter `.runs/_control/`; Autoritätssicherungen und ausführliche Abnahmeberichte unter `.local/jaxatari/run-storage-migration-20261019/`. `RESULT.json` bindet die relevanten Dateien mit SHA256. Private Rohinhalte werden nicht pauschal in Git aufgenommen.

Der Rückweg ist implementiert und mit Unterbrechungsfixtures geprüft: bei Maintenance und geschlossenen Schreibern `migrate_run_storage.py rollback <plan> --confirm-closed`; Originale werden hashgeprüft rekonstruiert und Rename-/Metadatenzustände journalisiert zurückgenommen. Nach späteren neuen Runs zunächst deren Delta erfassen; niemals alte Registrysnapshots über neue Reservationen kopieren. Die vorgefundene fremde PROJECT_STATE-Umordnung und andere fremde Arbeitsstände bleiben erhalten.
