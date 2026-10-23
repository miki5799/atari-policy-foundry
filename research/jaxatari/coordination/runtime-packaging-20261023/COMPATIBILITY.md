# Historische Verträglichkeit der begrenzten Quellenpakete

23. Oktober 2026. Lesende Entscheidungsvorlage zu Schritt 2; keine Umsetzung,
Produktionsumschaltung oder historische Ausführungsqualifikation.
Neuer Quellenstand: Schritt 1 `1835a66c`. Spätere Änderungen aus Schritt 3/4
sind nicht Gegenstand dieses Befunds.

## Entscheidung

Das neue Paket kann die gepflegte Kernimplementierung und ihre ausdrücklich
ausgewählten Profilassets verwenden. Die historischen A2/A3-/v3/v4-Namen
bezeichnen darin deklarierte Methodenverträge; sie bedeuten keinen Aufruf des
ursprünglichen Research-Exporters. Dessen konkrete Git-, Dateibaum- und
Interpreterannahmen bleiben eine getrennte Grenze.

**Keiner der vier neuen Researchadapter hat im geprüften Stand einen belegten
produktiven Verbraucher.** Sie gehören nicht ins neue Runtimepaket. Noch
darauf gerichtete Tests lassen sich auf die kanonischen Module umstellen;
anschließend können die Adapter aus der gepflegten Quelle entfallen. Alte Pins
und ihre Originaldateien bleiben davon unabhängig. Dieser Bericht ändert sie
nicht und fordert keine Wiederherstellung aller historischen Laufumgebungen.

## Quellen und Prüfgrenze

Geprüft wurden die Übergabe Commit `1835a66c` (Quellenintegration), das aktive
`.local/jaxatari/run-storage-routing.json`, gezielte Stellen der folgenden
Originalquellen und die entsprechenden heutigen Kernquellen:

| Familie | Festgelegte Quelle und Rolle |
| --- | --- |
| A2 | `ae47b81d815d35fda7899e4dd7ea9b35e62e1ce1`; Originalexporter/-runtime/-supervisor |
| A3 | `0984344320d9ba98e50a3689e336b71072adbc31`; gleiche Infrastrukturgrenzen, eigener Aktionsvertrag |
| A3.1 / A3.2 | Profilquellen `45a5d44027ecaac03b5efebb2e175abeae26891c` / `5bf7f669a7a6cdc128c3db3031f3c51c844e436e`; A3.2-Kontext zusätzlich konkret gelesen |
| v3 | `3d6c1ba04110cd77515e76f681e1dbb3984e7fac`; Originalexporter/-runtime/-supervisor |
| v3.0.1 / v3.0.2 | Heutige Profile binden `c3175adb24a8c14735f7804d7ffbfb933db88634` / `dfdeb0549d52ab0c4e62b5e54df56cd3ffc32851`; keine separate Vollprüfung ihrer Originale |
| v4 | `98577979e7df84e2a47184a0d013ef7a005cec17`; Originalexporter/-runtime/-supervisor |
| v4.1 bis v4.2 | Heutige Frostbite-Profile und explizite Dateisätze; ergänzend Originalauswahl v4.1.2-20M `67180a1e0e6458e02dcf59c3c2efeefb858d91ca` und installierter Standardnachfolger `62443a57e0db7ae84f8b264f6fe524afe0f4f736` |
| Foundation | Aktuell gerouteter Nachfolger `393103abec904160477d7af1774167aa7024caa6`, gezielte Git-/Dateipfade |
| Frühes JAXAtari / OCAtari | Nur Archivgrenze: v2 `fd157da1fd88b0b2d412b1f1da1df73304790334`; OCAtari-v0 `0a4aed68059fedcc90365bb1bc6bac364bdca5a5` |

Die Auswahl beantwortet Paket- und Adapterentscheidungen, keine vollständige
semantische Parität aller Spiele, Branches oder historischen CLIs. Vorhandene
Qualifikation wird nur als datierter Beleg verwendet. Kein Import historischer
Runtimes und keine Ausführung von Tests, Evaluatoren, Learnern oder Replays;
keine Prüfung/Änderung echter Registryinhalte und keine Downloads.

## Die vier Übergangsadapter

Alle Pfade dieser Tabelle liegen unter `research/jaxatari/`; maßgeblich ist der
Code in `1835a66c`, nicht die davor noch vollständige Implementierung auf main.
Die Adapter setzen über `__file__.parents[4]` den `src`-Pfad und reichen per
`__getattr__`/`sys.modules` an die kanonische Implementierung weiter.

| Adapter / Funktion | Konkrete heutige Verbraucher | Entscheidung und Grenze |
| --- | --- | --- |
| `scaffolds/common/run_storage.py` → `jaxatari_harness.storage` | `scaffolds/common/test_run_id_admission.py`, `test_native_compression_success.py`, `tools/test_archive_run.py`, `tools/run_dashboard/test_video_export.py`; zusätzlich der neue `test_operational_sources.OperationalSources.test_transition_imports_share_the_canonical_modules` | Tests auf reguläres Modul umstellen; Adapter anschließend archivieren/entfernen, im neuen Paket auslassen. Kein produktiver Import im geprüften neuen Stand. |
| `scaffolds/common/run_lifecycle.py` → `jaxatari_harness.native_archival` | `test_native_compression_success.py`, `tools/test_archive_run.py`, der genannte Übergangstest | Gleiche Entscheidung. Die Tests brauchen die Archivierungsfunktionen, keine historische Importadresse. |
| `studies/seedbreadth-access-v1/queue.py::main` → `study_queue.main(adopt_inherited=False)` | Kein aktueller Import/CLI-Aufruf des neuen Adapters belegt | Archivieren/entfernen; nicht paketieren. `LAUNCH.json` bezeichnet die Originaldatei in `.local/jaxatari/sources/982285a5…/`, keinen Adapter aus dem neuen Stand. |
| `studies/seedbreadth-access-v1/amended_queue.py::main` → `study_queue.main(adopt_inherited=True)` | Nur der neue Übergangstest | Test auf die reguläre Quelle/CLI ausrichten; Adapter archivieren/entfernen, nicht paketieren. `MSPACMAN_LAUNCH.json`, `STATUS_20261022.json` und `STORAGE_RECOVERY_20261022.json` verweisen auf eigene eingefrorene Quellen `b98468cf…` / `e8b13887…`. |

`test_operational_sources` prüft die Existenz dieser Übergänge eigens; dieser
selbst erzeugte Test ist kein unabhängiger Betriebsbedarf. Der echte
Publisher-/Queue-Regressionstest `test_mspacman_amendment` importiert nach
Schritt 1 bereits `jaxatari_harness.study_queue`.

Die aktuellen Werkzeuge `archive_run`, `migrate_run_storage`,
`enrich_run_catalog`, `export_run_artifacts`, `verify_dashboard_cutover`
importieren in `1835a66c` reguläre Module. Dagegen laden
`tools/run_scaffold.py::main`, `tools/run_dashboard/export_videos.py::storage_runtime`
und `tools/verify_run_storage_cutover.py` den hashgepinnten Adapter unter
`.local/jaxatari/run-storage-runtime/run_storage.py`. Das ist eine eigene
installierte Originaldatei, kein Zugriff auf den Researchadapter. Ein späterer
Wechsel dieser Installationsschnittstelle braucht seine eigene Identitätsprüfung.

Verbrauchersuche: direkte Pythonimporte und Dateireferenzen im versionierten
Schritt-1-Stand sowie die genannten tatsächlichen Queue-Launchbelege. Kein
Anspruch, unversionierte unbekannte Benutzerkommandos aufzuzählen. Unveränderte
alte Pins und dokumentierte Herkunftsstrings begründen keinen Adapter im neuen
Paket.

## Konkrete Laufzeitgrenzen und Vorschläge

| Befund / genaue Quelle | Betroffene Familie und heutiger Bedarf | Vorschlag / Prüfgrenze |
| --- | --- | --- |
| Original `research/jaxatari/scaffolds/common/runtime.py`, Modulebene: `git rev-parse --git-common-dir` läuft **vor** der Auswertung von `JAXATARI_INSTALL_ROOT`; `ROOT=__file__.parents[4]`. | A2, A3, v3, v4 konkret gelesen; auch Standard-/Foundationnachfolger besitzen diese Annahme. Ein bloßer Environmentoverride macht diese Module nicht gitfrei. | Originalpins behalten. Neues Paket verwendet `src/.../environments/runtime.py` und expliziten Installationskontext. Eine künftig ausdrücklich gewünschte Paketierung eines alten Pins bräuchte einen separaten qualifizierten Nachfolger, keinen stillen Dateikopiervorgang. |
| Original `prepare.py::export`: liest `games/<game>/EXPERIMENT.json` bzw. v412s globale `EXPERIMENT.json`, `template/*`, `GAME.md`, `SCHEMA.md`; ermittelt gemeinsamen Pythonpfad über Git. `prepare.py::start` bei A2/A3/A32 und Nachfolgern prüft HEAD/Status und erstellt gegebenenfalls `sources/<commit>` als Worktree. | Echte Dateizugriffe und Startverhalten der Originale; im neuen Kern kein Bedarf an deren Exportern. | Die ausgewählten heutigen Profile über `capsules.export` betreiben; alte CLIs archiviert bzw. auf ihren bisherigen Pins belassen. Nicht pauschal alle Researchbestände ins Paket kopieren. Keine alten Starts ausgeführt. |
| Original `common/supervisor.py::runtime_identity` hasht Upstream-Gitdateien, `policy_process.py`, `policy_worker.py`, explizite Commonmodule, `prepare.py`, `MANUAL_PROVENANCE.json`, Templates, Spiele und `LOCAL/data/sprites`. Bei A2/A3 prüft `main` außerdem Foundry-HEAD gegen den reservierten Pin. | A2/A3/v3/v4; reale historische Identitätsgrenze, keine bloße Provenance. Weglassen ändert den Umfang der Identität, teilweise werden fehlende Dateien durch `is_file()` schlicht nicht gehasht. | Keine historische Parität aus einem verkleinerten Originalbaum behaupten. Neues Paket erhält eigenes vollständiges Dateimanifest; historisches Ergebnis-/Freezemanifest unverändert lesen. Keine Neuvalidierung alter Runs. |
| Heutige `src/jaxatari_harness/recipes.py::catalog/resolve`, `capsules.py::export`: lesen `configs/scaffolds/catalog.json`, gewähltes Profil, `assets/<id>/PROVENANCE.json`, jedes deklarierte öffentliche Asset und `SCHEMA.md`. Der Export prüft Hashes und erzeugt eine vorher abwesende Capsule. | A2/A3/A31/A32, v3/v301/v302, v4/v41/v412/v413/v414/v42 und aktuelle Nachfolger; tatsächliche Paketressourcen. | Behalten und explizit paketieren; `catalog.json` ist schon beim Import von recipes erforderlich. Öffentliche Dateisätze unterscheiden sich: A2/A3 kompakt, v3 zusätzlich MEMORY, klassisch v4 zusätzlich MODEL/FRONTIERS/STOP, v412 Instrumente/Repair, v413/v414 eigene Discovery-/Hypothesesdateien. Keine Einheitscapsule ableiten. |
| Heutige `backends/codex_context.py::_assets/validate_contract/prepare` liest A32s `trusted/learner-model-catalog.json` und `trusted/learner_context.py`, prüft Hashes und `codex-cli 0.160.0`; erstellt privaten `codex-home`. | A3.2 ist eine echte zusätzliche Ressourcen-/CLIgrenze. Der alte Katalog fehlt absichtlich im reading-only-Snapshot unter `implementations/baseline-a32`. | Kontextassets nur für enthaltene Profile paketieren; exakte Kontextadmission behalten. Gemeinsame Pythonumgebung ersetzt weder diese CLI noch den privaten Kontext. `source_path` ist dabei Vergleichsmetadatum; geöffnet wird `asset`. |
| Historische `common/runtime.py` überschreiben `platformdirs.user_data_dir('jaxatari')` auf `LOCAL/data`; heutige `environments/runtime.py` erhält die installierte platformdirs-Auflösung. `identity.py::snapshot` liest tatsächliche `sprites` **und** `states`, Upstream-`ls-files`/HEAD und Paketmetadaten. | Alle betrachteten JAX-Familien teilen einen externen Simulator-/Assetbedarf; Original und heutiger Kern haben unterschiedliche Assetauflösung. Neues Quellenpaket allein ist keine vollständige Installation. | Upstream und Assets als explizite externe Installationsabhängigkeiten behandeln. Paketmanifest ergänzt, ersetzt aber nicht die Simulatoridentität. Nicht unbesehen `.local/data` ins Paket übernehmen. Keine Aussage über aktuelle Vollständigkeit der Assets. |
| Original `supervisor.main` verlangt ausgewählten Pfad `LOCAL/venv/bin/python`; `learner_runtime.python_identity/cli_options/prepare` im heutigen Kern verlangt Python3.12, hasht Zielbytes und erlaubt Capsule plus Standardbibliothek bei gesperrten site-packages. `preparation.reserve/load_reserved` hält ausgewählten Pythonpfad und aufgelöstes Ziel getrennt fest. | A2/A3/v3/v4 und heutige Codexprofile. Framework und öffentliche Pythonwerkzeuge dürfen denselben Interpreterursprung verwenden, erhalten aber unterschiedliche Dateirechte und Arbeitsbereiche. | Gemeinsame kompatible Pythonumgebung beibehalten; ausgewählten Venvpfad nicht vor dem Start zur Basis-Pythondatei auflösen. Keine Paket-/Registry-/Privatpfade für Learner freigeben; jeder Learner schreibt ausschließlich in seine Capsule. |
| Requirements unter `research/jaxatari/requirements-cpu.lock.txt` bei A2, A3, v3, v4, A32 und v412-20M sind bytegleich: SHA256 `1e3a32cfb55a258d05671509d3487b972c56f5662062cd942d200d529807c971`; Python3.12.13/macOS-arm64, JAX/JAXlib0.11.1, NumPy2.5.3. | Konkrete Stütze für gemeinsame Umgebung dieser Auswahl; kein Beleg, dass jede historische oder OCAtari-Abhängigkeit heute kompatibel ist. | Kein separater Venv pro Quellenpin allein wegen des Namens nötig. Die tatsächliche Laufzeitidentität weiter erfassen; keine Installation oder Laufzeitprüfung durchgeführt. |
| `src/jaxatari_harness/capabilities/information.py` enthält `SOURCES`/`SOURCE_CLOSURE`; `CORE_PROVENANCE.json`, Environment-Provenance und Profile enthalten historische Pfade/Commits. | Herkunftsnachweis. Diese Strings öffnen die bezeichneten Researchdateien nicht. `information._technical_profile` liest dagegen wirklich das konfigurierte technische Profil unter configs. | Herkunft erhalten; keine historische Researchdatei allein wegen eines Strings paketieren. Exakte Profildatei weiterhin bereitstellen. |
| Schritt-1-`study_queue.py::main` setzt für die präparierte `load_reserved`-Prüfung `source=root/.local/jaxatari/sources/<commit>`; danach startet es den gemeinsamen Router. | Aktuelle studienspezifische Queue, echter verbleibender Checkoutpfad; unabhängig von den alten Queueadressen. | Quellenauflösung über denselben manifestprüfenden Router wie den Starter umstellen (Schritt3/4). Keine zweite Paketpfadregel einführen. Bestehende Queue mit ihrem eingefrorenen Pin fortlaufen lassen; keine Neuaufnahme/Wiederholung aus diesem Bericht. |

## Frühere Quellen und Beobachter: konkrete Archivgrenze

`jaxatari-scaffold-v2@fd157da1` verwendet bereits die beschriebenen Git-/Research-
und gemeinsamen Pythonannahmen in `prepare.export`, `common/runtime` und
`supervisor.runtime_identity`. Das genügt als Grenze dieser älteren Auswahl;
weitere frühe JAX-Versionen wurden nicht rekonstruiert.

OCAtari-v0 ist eine andere Implementierung: `arcade/games.py::load_game` liest
`envs/<game>/game.json` relativ zu `arcade`; `arcade/measure.py::evaluate` liest
`OBJECTIVES.json`; `arcade/object_env.py` importiert OCAtari-RAMdetektoren und
`infrastructure/backend.py::AtariBackend.__init__` registriert ALE/Gymnasium.
Seine `requirements.txt` nennt unversioniert `ale-py`, `gymnasium[atari]`, NumPy
und OCAtari. Daraus folgt keine Kompatibilität mit dem JAX-Pythonlock. Diese
Quellen/ROMs/Detektoren werden nicht als neue gemeinsame Kernabhängigkeit
übernommen. Die beiden ursprünglichen Foundries bleiben getrennte Archive.

Es gibt einen konkreten heutigen historischen Leser:
`tools/run_dashboard/export_videos.py::validate` prüft retained Freeze-/Runtime-
Dateihashes, aufgezeichneten Interpreter und originale Supportdateien;
`source_snapshot` exportiert nötigen alten Evaluatorcode aus Git, wenn nur eine
kompakte saubere Quellenidentität vorliegt. `validate_ocatari` und
`worker_ocatari` benötigen gespeicherte `arcade`-Capsule, Spielkonfiguration,
Supportmodule, Runtime-/ROMhashes und originalen Python. Diese Beobachtergrenze
bleibt konkret erhalten; ein neues Learnerpaket ersetzt sie nicht. Ihre
historischen Absolutpfade dürfen nicht in alten Manifesten umgeschrieben werden.
Der Exporter nutzt den installierten Speicherresolver für relocatete/gzip-Dateien,
keinen der vier neuen Researchadapter. Dashboardänderungen und Replayausführung
sind nicht Teil dieser Analyse.

Die Lesepakete `implementations/baseline-a32` und
`implementations/jaxatari-v412-20m` erklären ausdrücklich ihre fehlenden Manuals,
Simulatoren, Assets, Umgebungen und privaten Reservationsdaten. Ebenso sind
die ausgewählten externen Simulatorquellen unter
`archive/source-workspaces/jaxatari-fidelity` Review-/Recoverybelege. Beides
bleibt Archivmaterial; es ist kein vollständiges Runtimepaket und keine neue
Discoveryeingabe.

## Übergabe an Root

1. Vier Adapter nicht in die neue Paketauswahl aufnehmen; konkrete verbliebene
   Testimporte und gegebenenfalls die Adapter später gemeinsam bereinigen.
2. Profilassets und A32-Kontextdateien als echte Dateien auswählen; reine
   Herkunftsstrings begründen keine Researchkopie.
3. Bestehende geroutete historische Pins, alte Resultatmanifeste und konkrete
   Replayabhängigkeiten unverändert lassen. Neue Paketfähigkeit nur für die
   tatsächlich geprüften Quellen/Schnittstellen behaupten.
4. Expliziten Installationskontext, Interpreteridentität und Capsuleisolation
   als getrennte Grenzen erhalten. Die endgültige Produktionsauswahl und
   Einstiegshinweise entscheidet Root mit dem Nutzer.
