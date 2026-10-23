# Laufzeitpakete: implementierter Vertrag und Abnahme

Stand: 23. Oktober 2026. Umsetzung:
`work/runtime-packaging-20261023@426119a3c6e0452ec83c6c7efa29d7baf2adc25a`;
darunter Schritt-1-Commit `1835a66c`. Sauberer externer Entwicklungsworktree:
`/private/tmp/jaxatari-runtime-packaging-20261023`.

## Ergebnis und konkrete Schnittstellen

`tools/package_runtime.py build --commit SHA --profile ID [--profile ID ...]
--output PFAD` erzeugt ein neues begrenztes Produkt unmittelbar aus Gitobjekten.
Kein Quellcheckout wird erstellt, benötigt oder vervollständigt. Die Referenz
wird zunächst zum exakten Commit aufgelöst. Bereits vorhandene Ziele werden
verweigert; kein Paket wird überschrieben und keine Route automatisch geändert.

Die versionierte Auswahl `configs/runtime-package.json` benennt ausdrücklich:

- `src/jaxatari_harness/` mit Quell-/Ressourcentypen `.py`, `.json`, `.mjs`, `.md`;
- genau sechs Tools: `run_core`, `run_scaffold`, `run_study_queue`, `sqlite_runs`,
  `archive_run`, `export_run_artifacts`;
- den Originalkatalog, die ausdrücklich gewählten Profil-JSONs, ihre vollständigen
  jeweiligen Assetverzeichnisse und echte `parent_profile`-Abhängigkeiten.

Katalog- und Ressourcendateien behalten ihre Commitbytes. Das Paket begrenzt die
sichtbaren Profile über seine Manifestauswahl; dadurch bleiben ursprüngliche
Katalogbytes erhalten. Trusted A3.2-/Foundation-Dateien werden als Ressourcen
mitgenommen, soweit das ausgewählte Profil sie benötigt; sie werden nicht in
die öffentliche Capsule exportiert. Keine Forschungsbestände, Tests,
Researchadapter, Registry, Runzustände oder vollständigen Gitverzeichnisse.

`.jaxatari-package.json` enthält Schema, exakten Quellcommit, angeforderte und
einschließlich Abhängigkeiten enthaltene Profile, explizite Auswahlquelle,
Dateipfade, Größen, SHA-256 und Modi. Exportierte Bytes werden zusätzlich gegen
ihre Gitblobidentität geprüft, um auch `git archive`-Transformationen zu erkennen.
Quelldateien/Manifest erhalten Modus 0444 beziehungsweise 0555 für ausführbare
Dateien; Verzeichnisse 0555. Manifestdaten sind deterministisch und ohne Datum
oder lokalen Zielpfad. Ein neuer Zielpfad erzeugt identische Manifestbytes.

`runtime_package.verify()` prüft Inhalte/Modi und verweigert veränderte,
fehlende, zusätzliche, beschreibbare oder verlinkte Paketpfade. Eine produktive
Paketroute braucht den außerhalb des Pakets festgehaltenen Manifesthash:

```json
{
  "commit": "EXAKTER_40STELLIGER_COMMIT",
  "entrypoint": "tools/run_core.py",
  "package_path": ".local/jaxatari/packages/EXPLIZITES_PAKET",
  "package_manifest_sha256": "EXAKTER_64STELLIGER_HASH",
  "admitted_profiles": ["EXPLIZIT_ZUGELASSENE_PROFIL_ID"]
}
```

Dies ist die implementierte Schnittstelle, **keine vorgenommene Routingänderung**.
`installation.resolve_source()` ist der gemeinsame Resolver für Dispatcher,
Studienqueue und `preparation.qualified_source()`. Bei einer Paketroute bindet
er Commit und Manifesthash und begrenzt den Ort auf die Installation `.local/`.
Ohne Paketfelder prüft er unverändert den bisherigen exakten sauberen
`sources/<commit>`-Gitcheckout. Kein zusätzliches Register oder Verwaltungsmodell.

Paketreservationen halten zusätzlich `source_package.manifest_sha256` fest.
`load_reserved()` verweigert einen veränderten oder weggefallenen Paketbezug.
Vorhandene Gitreservationen behalten ihr ursprüngliches Schema und ihre Pins.
Der Runtimefreeze enthält bei Paketen außerdem Paketmanifest und die vollständige
manifestierte Quellmenge; externe Simulator-/Asset-/Interpreteridentitäten bleiben
Teil des bisherigen Freezeumfangs.

## Explizite Autorität und Learnergrenze

Der Starter setzt `JAXATARI_INSTALLATION_ROOT` intern aus seinem expliziten
Installationskontext; die Queue setzt ihn aus dem ausdrücklich gespeicherten
Installationspfad ihres Plans. Vorhandene Registry und Routingdatei müssen
existieren. Widersprüchliche explizite Pfade/Umgebungen werden abgelehnt;
Pakete dürfen ohne Kontext keine Autorität aus ihrem Ort ableiten. Die aktuelle
Registry wird weder neu aufgebaut noch als leer angenommen.

Frameworkprozesse verwenden dieselbe kompatible vorhandene Pythonumgebung und
erhalten den Kontext für vertrauenswürdige Unterprozesse. Die gewählte Venvpfad-
Semantik bleibt erhalten; Symlinkziel und Interpreterbytes werden weiter separat
gepinnt. Kein neuer Paketmanager, keine neue Pythonumgebung oder Abhängigkeit.

Vor Learnerstarts wird die neue Kontextvariable entfernt, einschließlich der
A3.2- und Foundation-Kontexte sowie der direkten Sandboxvorprüfung. Bestehende
OpenCode-/Pi-/Search-Umgebungen werden bereits aus begrenzten Whitelists gebildet.
Capsule bleibt das Arbeitsverzeichnis und der einzige neue beschreibbare Bereich
im bisherigen Learnersandboxprofil. Paket, private Daten und andere Runs erhalten
keine zusätzlichen Zugriffsrechte. Das Paket wird bei Inspektion/Start nicht
beschrieben; vertrauenswürdige Pythonstarts deaktivieren Bytecodeausgabe.

Die Queue bleibt die vorhandene, studienspezifische finite Seedbreite-/Zugriffsqueue.
Spielbeschränkung des übernehmenden Vertrags, Diskfloor, Reservationshashprüfung,
keine impliziten Retries und Originalschemata bleiben erhalten. Der Resolver
ersetzt nur ihre Quellpfadannahme; eine fehlgeschlagene Quellintegritätsprüfung
wird als gestoppte Vorprüfung gespeichert, bevor ein Prozess gestartet wird.

## Adapterentscheidung nach historischer Prüfung

Nach Root-Auftrag und COMPATIBILITY.md sind die vier Schritt-1-Researchadapter
aus dem aktuellen Entwicklungsstand entfernt. Alle konkret verbliebenen Tests
importieren nun `jaxatari_harness.storage`, `native_archival` beziehungsweise
`study_queue`. Der frühere Übergangsexistenztest ist entfernt; die tatsächlichen
schmalen Betriebsschnittstellen werden direkt geprüft. Der Zwischenstand mit Adaptern bleibt in Git erhalten.

Das Quellenpaket betrifft den gepflegten gemeinsamen Kern und seine gewählten
Profile. Alte Original-A2/A3-/v3/v4-Runtimes bleiben an ihre eigenen sauberen
Gitpins gebunden; ein Environmentoverride portiert sie nicht. Historische
Replay-/Supporthashverträge und der gesonderte Dashboardexporter bleiben intakt.
Keine historische Vollparität oder neue Laufzeitqualifikation wird behauptet.

## Gezielte Prüfungen

14 unterschiedliche gezielte Tests bestanden. Wiederverwendet wurden bestandene
Belege unveränderter Teilpfade; keine unveränderte Vollsuite oder Spielprobe.

- Sechs neue Tests in `test_runtime_package`: Export aus Gitobjekten bei bereits
  entfernten **temporären Fixture-Quelldateien**; deterministische Manifestbytes
  und Überschreibverbot; Hash-/Inhalts-/Modus-/Symlinkabwehr; konfliktfreie
  explizite Autorität und Ablehnung fehlender Registry; Capsule-/Reservations-
  bindung; echte Queuevorprüfung am Paket mit ausschließlich simuliertem
  Ausführungsprozess und Integritätsfehler vor Start; Learner-cwd und Sandboxrechte.
- Ein `test_operational_sources`: Archive-/Queueschnittstellen aus nur sechs
  Paketmodulen und zwei Tools, ohne Researchbaum und ohne Gitinstallation.
- Vorhandene gezielte Tests: `Preparation.test_existing_authority_required_and_failed_ids_never_reallocated`,
  `CodexLaunch.test_command_environment_exit_deadline_and_error_cleanup`,
  `MsPacman.test_monitor_only_adopts_closed_inherited_process_and_never_launches`,
  `LifecycleTests.test_success_compression_does_not_expand_to_failed_native_child`,
  `StorageInputTests.test_catalog_relocation_gzip_and_tombstones`.
- A3.2 `test_context_and_command_match_pinned_adapter` und Foundation
  `test_inspection_private_context_and_persistent_launch_match_exact_source`:
  übrige Umgebung/CLI/Trusted Assets gegen die gepinnten Referenzen geprüft;
  zusätzlich eingespeister interner Installationskontext wird entfernt.
- Abschließend `git diff --check` ohne Befund, Entwicklungsworktree sauber.

Die Fixtures verwenden ausschließlich temporäre Installations-/Registrydateien.
Frühe Testfehler betrafen macOS-`/var`-Aliasnormalisierung der Fixture, einen
fehlenden `STDOUT`-Wert im Fakeprozess und eine fehlende Nachfolgerfamilie in der
Fakestarttabelle; korrigierte gezielte Aufrufe bestanden. Kein echter Learner,
Modell-/Netzwerkaufruf, Spiel-/Evaluationsframe oder globale Reservation.

## Exakter inaktiver Paketbeleg und Messung

Aus sauberem `426119a3c6e0452ec83c6c7efa29d7baf2adc25a` erzeugtes Beispiel:

```text
.local/jaxatari/packages/426119a3c6e0452ec83c6c7efa29d7baf2adc25a-7d4d2582c848/
Manifest-SHA256: cedbf432756eb8f80d7296c3b175bdefe7ca7f88443cd726e592956539198a84
```

Ausgewählt wurden `study-experiment-free-mspacman-fixed0-v2` und
`qualification-search-revision-kingkong-v1`; dessen echter Parent
`current-search-revision-kingkong-v1` ist ebenfalls enthalten. Beispielumfang,
keine vollständige Produktionsprofil- oder Laufzeitabnahme.

| Gegenstand | Dateien | Logische Bytes | Belegte Bytes |
| --- | ---: | ---: | ---: |
| Beispielpaket ohne Manifest | 146 | 1384325 | — |
| Manifest | 1 | 28572 | — |
| Ganzes Beispielpaket | 147 | 1412897 | 1712128 |
| Eigener begrenzter Entwicklungscheckout, materialisierte versionierte Dateien | 2268 | 15718252 | 20905984 |
| Gesamter versionierter Baum desselben Commits, nur Git-Metadatenzählung | 6381 | 396825345 | nicht erzeugt |

Das Beispielpaket enthält rund 0,36 % der logischen Dateibytes des gesamten
Commits; der eigene Entwicklungscheckout rund 3,96 %. Das sind transparente
Auswahlmessungen und keine Bestands-/Sicherungsanalyse anderer Checkouts.

Der Entwicklungsworktree wurde ursprünglich mit `git worktree add --no-checkout`
außerhalb des Projekts angelegt, danach nur `src`, `tools`, `configs`, `tests` und
die konkret bearbeiteten Researchpfade per normalem Git-Sparse-Checkout gewählt.
Ein Worktree bleibt optionale Entwicklungsisolation. Paketbildung und Runstart
rufen keine Worktreeerstellung oder Checkoutverwaltung auf.

Das Beispielmanifest wurde mit erwartetem Commit und Hash geprüft. Zwei reine
Profilinspektionen liefen aus dem Paket mit dem vorhandenen
`.local/jaxatari/venv/bin/python` (Python3.12). Das aktuell nicht geroutete Paket
verweigert wie vorgesehen die Startadmission. Die vorhandenen Registry- und
Routingdateien waren vor/nach der Paketbildung bytegleich (SHA256 unten).
Bestehende Sourcepins, laufende Runs und `.runs` blieben unberührt.

```text
Registry: f1f00d75e7dc59200c503ac41265ea0c7dff0f5aa646fa2150d374165b9013ac
Routing:  baef16495a2effee9a760947e44a9b24dc50a4b9c7b1200922eab61e853a65fe
```

Produktionsaktivierung, Installationsübernahme und Einstiegsdokumentation liegen
bei Root nach Review/Nutzerabstimmung. Externe Simulator-, Python-, CLI- und
Assetabhängigkeiten werden nicht durch das schlanke Frameworkpaket ersetzt.

## Hauptübernahme

Root prüfte Export, Integrität, Quellenauflösung, Reservationsbindung und
Installationskontext. Sechs Pakettests unabhängig bestanden; main-Routenauflistung
nach Integration bestanden. Übernahme: 33b228a7 und 0a5a85b1. Keine produktive
Aktivierung, Frames, Modellaufrufe oder neue Reservationen. Die Beispielprofile
sind ausschließlich technische Prüfmittel. Produktive Auswahl bleibt offen.

Die vorausgehende Quellenintegration verschob native Archivierung und Queue nach
src, fünf Betriebstools auf direkte Imports. Die drei untersuchten installierten
Betriebsdateien waren bereits Kopien versionierter Quellen, kein lokaler Sondercode.
Sieben gezielte Prüfungen bestanden; spätere Paketprüfung siehe oben.
