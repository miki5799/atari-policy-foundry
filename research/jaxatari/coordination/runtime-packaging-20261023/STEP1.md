# Schritt 1 — aktive Betriebsquellen

Stand: 23. Oktober 2026. Umsetzung auf
`work/runtime-packaging-20261023@1835a66c`, externer Worktree
`/private/tmp/jaxatari-runtime-packaging-20261023`, Basis
`main@3e147460a131a8d3c0129095623032cde62829f2`.

## Gezielte Inventur

Die aktive Routingdatei `.local/jaxatari/run-storage-routing.json` wurde gelesen,
nicht verändert. Sie dispatcht neuere Kernfamilien auf `tools/run_core.py` und
ältere Familien auf gepinnte `prepare.py`-, `search_driver.py`- und
`native_context_lifecycle.py`-Einstiege. Der Starter erzeugt keinen Checkout.
Das derzeitige Queue-Recovery-Receipt bezeichnet `e8b13887` /
`research/jaxatari/studies/seedbreadth-access-v1/amended_queue.py`; das ältere
`queue.py` bleibt als ursprünglicher Queuevertrag relevant.

Die drei installierten Pythondateien sind **keine originär lokalen Quellen**:

| Installierte Datei unter `.local/jaxatari/run-storage-runtime/` | Bytegleiche bisherige versionierte Quelle | SHA-256 |
| --- | --- | --- |
| `run_scaffold.py` | `tools/run_scaffold.py` | `a4bda95714e9c5e446bf815a10410b73e445b9bc444ab67b4da0f182bd7af4e5` |
| `run_storage.py` | `research/jaxatari/scaffolds/common/run_storage.py` | `a3fbb10e3834b16c90797473c7ce0b97d3c210af57368230f085647633a5c7d0` |
| `run_lifecycle.py` | `research/jaxatari/scaffolds/common/run_lifecycle.py` | `cac621afcd6c5fb37dfe91292a1cef61de7bd81059160307f7331b87c72eab8a` |

`src/jaxatari_harness/storage.py` enthält bereits die Speicherimplementierung
einschließlich neuer optionaler Remote-Archivauflösung. Ihr einziger Unterschied
zum alten installierten Speicheradapter ist diese optionale
`allow_remote=False`-Erweiterung. Der Standardpfad behält die bisherigen Regeln.
`src/jaxatari_harness/archival.py` komprimiert dagegen abgeschlossene Kernruns;
das ist eine andere Aufgabe als das bisherige `run_lifecycle.py` und wurde
daher nicht damit überschrieben.

`src/` und `configs/scaffolds/` enthalten bereits die aktuellen Kernprofile,
Lernkontexte, Public Tools und Ressourcen. Historische Herkunftsstrings in den
Kontextmodulen, `capabilities/information.py` und Environment-Provenance sind
Metadaten; sie lesen die bezeichneten Researchdateien nicht zur Laufzeit.
Simulator und Assets sind explizite externe Installationsabhängigkeiten; eine
pauschale Kopie von `.local` oder historischen Forschungsbeständen erfolgt nicht.

## Implementierte Änderungen

1. `src/jaxatari_harness/native_archival.py`: bisherige aktive native
   Archivierungslogik aus `research/.../common/run_lifecycle.py` vollständig
   übernommen. Einziger Unterschied: paketrelativer Import des bestehenden
   gemeinsamen Speichers statt `import run_storage`.
2. `src/jaxatari_harness/study_queue.py`: beide aktiven Queuevarianten in einer
   gepflegten Quelle. Originale Queue bleibt Standard; `--adopt-inherited`
   aktiviert die bestehende übernehmende Überwachung. Exakte Reservationshashes,
   Route/Pins, 4-GiB-Diskfloor, terminaler Beleg an der Laufwurzel und Verbot
   impliziter Wiederholung bleiben erhalten. Keine neue Reservation und keine
   Prozesssteuerung geerbter Learner.
3. `tools/run_study_queue.py`: regulärer CLI-Einstieg für vorbereitete Pläne.
   Die Pläne bleiben private Runzustände; ihre wissenschaftlichen Verträge und
   Ergebnisbelege verbleiben unter `research/`.
4. Vier kleine Übergangsadapter erhalten die alten Import-/CLI-Pfade:
   `research/jaxatari/scaffolds/common/{run_storage,run_lifecycle}.py` und
   `research/jaxatari/studies/seedbreadth-access-v1/{queue,amended_queue}.py`.
   Reguläre Imports erhalten dieselben kanonischen Module; vorhandene installierte
   Pins behalten ihre ursprünglichen Dateien und Bytes.
5. `tools/{archive_run,migrate_run_storage,enrich_run_catalog,
   export_run_artifacts,verify_dashboard_cutover}.py` importieren nun direkt aus
   `src/` und benötigen für diese Betriebsschnittstellen keinen Researchbaum.
6. Der bestehende echte Publisher/Consumer-Regressionstest für die übernehmende
   Queue importiert die kanonische Quelle. Zwei neue Integrationstests prüfen
   die begrenzte Quellenmenge und die Übergangsimporte.

## Gezielte Prüfbelege

Alle Mutationstests arbeiten nur in temporären Fixtures. Keine Modellaufrufe,
Spiel-/Evaluationsframes, echten Reservationen, Änderungen an laufenden Runs,
Routing, installierten Pins oder Registry.

- `test_mspacman_amendment.MsPacman.test_monitor_only_adopts_closed_inherited_process_and_never_launches`
  bestanden: echter Terminalpublisher, richtige Laufwurzel und Ablehnung eines
  falschen privaten Belegs; kein Prozessstart.
- `test_archive_run.LifecycleTests.test_move_modes_symlinks_specials_catalog_idempotence`
  und `test_success_compression_does_not_expand_to_failed_native_child` bestanden:
  bestehende Archivierungsidentität und Kompressionsgrenzen durch neue Imports.
- `test_operational_sources` (2 Tests) bestanden: frische Subprozesse aus nur vier
  Paketmodulen und zwei Tools, ohne `.git`/Researchbaum; beide Queueverträge und
  Wiederholungsverbot; kanonische Übergangsimporte.
- `test_run_storage.StorageFixtures.test_longest_segment_prefix_gzip_hash_tombstone_and_cycle`
  bestanden: Speicherauflösung nach Umstellung des Migrationstools.
- `test_export_result_contract.ResultContractExport.test_explicit_scoring_survives_complete_and_incomplete_panels`
  bestanden: bestehende Exportgrenze bleibt durch Importwechsel erhalten.
- Drei CLI-Hilfen bestanden: neuer Queueeinstieg, alter amended-Queuepfad und
  Archivierungstool. `git diff --check` ohne Befund.
- Native Archivquelle gegen Basis verglichen: bytegleich nach einzigem
  Importaustausch. Keine vollständige Suite ausgeführt. Ein erster Testaufruf
  enthielt einen falschen Klassenbezeichner (`StorageTests` statt
  `StorageFixtures`); der korrigierte gezielte Aufruf bestand.

## Echte verbleibende Paketabhängigkeiten und Entscheidungsvorlage

- `tools/run_scaffold.py::route()` verlangt aktuell
  `sources/<commit>` plus Git-HEAD/sauberen Status. Seine Architektur erzeugt
  keinen Checkout, verwechselt aber noch Installation mit Gitcheckout.
- `preparation.qualified_source()` verlangt denselben festen Pfad und dieselben
  Gitprüfungen. Diese Identitätsgrenze muss ein Paketmanifest unterstützen,
  bevor aus einem Paket reserviert werden darf.
- `storage.install_root()` löst den gemeinsamen Installationsstamm über Git auf.
  Ein Paket außerhalb eines Checkouts braucht einen expliziten, geprüften
  Installationskontext; Registry bleibt ausschließlich die vorhandene Autorität.
- `identity.snapshot()` liest Git nur noch am externen Simulator-Upstream und
  hasht Paketquellen/Profile/Assets. Das ist eine echte externe Abhängigkeit,
  keine Anforderung eines vollständigen Foundry-Checkouts.
- Die Queue erwartet derzeit die bestehenden Quellen unter `sources/<commit>`.
  Neue Paketunterstützung muss denselben geprüften Router verwenden statt eine
  zweite Pfadannahme einzuführen.

Für Schritte 3/4 vorgeschlagen: begrenzter Commitexport mit expliziter Auswahl
von `src/`, benötigten `tools/`, Profilen und Ressourcen; Manifest mit Commit,
Pfaden, Größen und SHA-256. Paketpfad wird explizit vorgegeben beziehungsweise
später im Routing konfiguriert. Installationskontext wird explizit gebunden;
vorhandener Gitcheckoutpfad bleibt kompatibel. Keine Festlegung oder Anlage
eines endgültigen Installationsorts und keine Produktionsumschaltung.

Der Entwicklungsworktree wurde mit `git worktree add --no-checkout` außerhalb
des Projekts angelegt, danach nur relevante Verzeichnisse ausgewählt. Aktuelle
logische Auswahl: `src` 115 Dateien/930438 Bytes; `tools` 36/477191;
`configs` 1978/12415070; `tests` 73/604933. Das ist eine Arbeitsauswahl einschließlich
Tests/älterer Assets, noch **kein** behauptetes schlankes Runtimepaket.
Checkoutbereinigung und Bestands-/Sicherungsanalysen wurden nicht durchgeführt.

Schritt 1 ist zur Root-Abnahme bereit. Historische A2/A3-/v3/v4-Grenzen sind
Gegenstand des erst danach startenden Schritts 2; keine historische Parität wird
hieraus abgeleitet. Einstiegs-/operative Dokumentation wurde nicht geändert.
