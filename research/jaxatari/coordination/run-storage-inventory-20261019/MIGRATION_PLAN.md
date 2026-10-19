# Konkreter Migrations- und Umstellungsplan

Stand: 19. Oktober 2026. **Planung, keine Durchführungsfreigabe.** Der gegenwärtige Auftrag ändert nur Dokumentation. Die vollständigen Quellen-/Zielzeilen stehen in [INVENTORY.json](INVENTORY.json), die lesbare Bestandsaufnahme in [INVENTORY.md](INVENTORY.md). Ausgangspunkt ist [HANDOVER.md](../run-storage-redesign-20261019/HANDOVER.md).

## Ergebnis und Grenzen

Ein gemeinsamer installationsweiter Forschungsstamm `.runs/<spiel>/<run-id>/` löst zentrale, worktreegebundene und studiengebundene Originalablagen ab. Studien verweisen auf diese Runs. Worktrees enthalten bearbeiteten Code und bleiben temporäre Entwicklungswerkzeuge. `.local/jaxatari` behält Installation/Assets, Sourcepins, Reservierungsautorität, Locks und Betriebszustände. Gitexporte und historische Quellen bleiben erhalten.

Zu übernehmen sind 163 primäre vorhandene Runorte und drei zugehörige erhaltene Vorbereitungs-/Fehlversuche; zusätzlich 36 tatsächliche Native-Generierungsversuche, 13 Studiendiagnosen, 179 weitere technische Aufbewahrungseinheiten sowie die Restbelege der acht Studien. Zehn nicht angelegte wissenschaftliche Planpfade und 47 nie gestartete Generierungsslots werden nur katalogisiert. Vier zuvor gelöschte Runorte bleiben Tombstones. Diese Mengen sind fachlich verschieden und bei verschachtelten Paketen nicht additiv.

Keine neuen Lernläufe, Evaluierungen, Fortsetzungen oder Panels durch die Migration. Keine allgemeine Deduplizierung und keine Zusammenführung der ursprünglichen Foundries. Kein Umbau aller historischen Branches und kein Anspruch auf universelles historisches Resume. Eine einheitliche `src/harness`-Codebasis ist ein gesondertes Vorhaben; dieser Datenumzug hängt davon nicht ab. Eine spätere Remoteansicht benötigt eine explizite Auswahl freigegebener Daten; der neue Root ist keine Veröffentlichung.

## Zielstruktur und feste Zuordnungen

```text
<gemeinsamer Installationsstamm>/.runs/
  <spiel>/<authentische-run-id>/
    run.json                       # neue Übersicht mit Verweisen/Hashes
    capsule/, private/, ...        # ursprüngliche Familienstruktur
    retained-preparations/...      # nur die zwei Seaquest-Sonderfälle
    retained-attempts/...          # früherer Search-R-Admissionfehler
    generations/<neutrale-uuid>/   # abgeschlossene zugehörige Native-Kontexte
  _studies/<study-id>/
    study.json                     # neue Referenzen auf Run-/Diagnosekennungen
    original/...                   # restliche unveränderte Pläne/Belege
  _diagnostics/<catalog-id>/...     # technische Belege/betriebliche Gates
```

`_studies` und `_diagnostics`, `run.json` und `study.json` sind hier konkret vorgeschlagene reservierte Namespaces/Dateinamen. Beschlossen ist der gemeinsame game-first Runroot; diese Ergänzungen lösen die im Handover offene Studien-/Diagnostikablage. Sechs fachlich zu Kingkong gehörige Komponentendiagnosen liegen nach den konkreten JSON-Zielen unter `kingkong/<study-id>--<komponente>`, betriebliche Pre-/Postgates und sonstige technische Pakete unter `_diagnostics`. Ihre Art bleibt im Katalog sichtbar. Erzeugte Katalogkennungen ersetzen keine historischen Run-IDs.

Für Standardruns wird der vollständige ursprüngliche Container erhalten, ohne kosmetische Umformung der Familienstruktur. Kontrollierte Suchen behalten unter anderem `search-state.json`, `evaluation/`, `final/`, Pläne und Receipts. OCAtari behält die verschachtelte `capsule/envs/...`-Struktur. Für den frühen Seaquest-Run werden die getrennten Originalkomponenten ausdrücklich auf `<run>/private` und `<run>/capsule` zugeordnet.

| Fall | Konkrete Behandlung |
| --- | --- |
| Seaquest v4.1.2 / v4.1.3 mit `-superseded-folds` | Primärort nach `.runs/seaquest/<authentische-id>/`, aufbewahrte Vorbereitung darunter `retained-preparations/<ursprünglicher-verzeichnisname>/`. Beide Originalpfade/Hashes erhalten. |
| Search-R mit zwei Ausführungsorten | Vollständiger Run nach `.runs/kingkong/paper-search-baseline-v1-r-20261018/`, suspendierter alter Ort `f340f53ac1f14aa0b022c7a85b2d98a8` darunter `retained-attempts/`. Keine zusätzliche wissenschaftliche Run-ID. |
| Neun reservierte SBR-Runs / alter Search-S-Plan | Nur Plan-/Reservierungszeilen bewahren; `target` ist vorgeschlagen, `path_exists=false` bleibt maßgeblich. Keine leeren Originalrunbäume erzeugen und keine erneute Reservation ausführen. |
| 36 Native-Kontexte | Vorhandene Originale aus `/private/tmp/native-contexts/<UUID>` dem tatsächlichen Parent zuordnen und nach dessen Abschluss als Kinder archivieren. 21 gehören zu Suchen, 15 zu Diagnostik; alle Parents sind aufgelöst. |
| Native-Exporte/archivierte Search-State-Kopien | Als solche erhalten und auf den Parent verweisen. Vorhandene Exportkopien werden nicht wegdedupliziert oder zu weiteren Versuchen gezählt. |
| Acht Studienreste | Erst separat übernommene Run-/Diagnoseunterbäume ausschließen, dann die verbleibenden Pläne, Auswertungen und eingebetteten Exportbelege nach `_studies/<id>/original` übernehmen. |
| Vier gelöschte Seaquest-Runs | Nur Tombstone, Löschmanifest und verbrauchte Reservierung referenzieren. Keine Wiederherstellung aus Exporten. |
| 886 Gitexportorte und historische Source-/Fixturewurzeln | Bestehende Gitorte beibehalten, zum Original verlinken, alte Scopes erhalten. Keine automatische weitere Datenmigration aus diesen Kopien. |
| Dashboardvideos, Präferenzen und übrige Berichtsoutputs | Bestehende Orte beibehalten. Pfad-/UI-Aliase ergänzen, kein Rerender. Medien-Symlink nicht als zweite Kopie behandeln. |

Alle konkreten Original-/Zielpfade sind bereits in `records[].migration`, `technical_packages[].migration`, `studies[].migration` und `proposed_prefix_locators` festgelegt. Es gibt keine ungeklärten Zielkollisionen. Die technische Durchführung benötigt daraus eine überprüfbare Dateiliste, keine neue heuristische Rundiscovery.

## Unveränderliche Herkunft und neue Leseschicht

Originale `config.json`, Reservierungen, Suchpläne, Receipts, Capsule-/Freeze-/Sessionmanifeste und die darin enthaltenen absoluten Pfade bleiben bytegleich. `sed`-Ersetzungen wären hier fachlich falsch, weil Hash-/Vertragsbindungen geändert würden. Neue Metadaten halten Originalort, aktuellen Ort, Typ/Familienschema, Run-ID, Studie/Parent, bekannte Sourcepins und relative Belegverweise fest. Die Übersicht kopiert keine Policy; sie zeigt die tatsächlich eingefrorene Auswahl samt Supportdateien und Resultaten an. Fehlende Werte bleiben fehlend.

Ein unveränderlicher Relocation-Sidecar löst alte Referenzen auf: längstes passendes `original_prefix` nach **Pfadkomponenten mit Segmentgrenze**, danach den relativen Suffix an `target_prefix` anhängen. 54 verschachtelte Präfixbeziehungen sind beabsichtigt; spezifischer Run-/Komponentenbesitz geht vor Studien-/Paketwurzeln. Kein ungeprüftes String-`startswith`, kein beliebiger erster Treffer. Dateizugriff prüft zusätzlich den erwarteten Originalhash. Der Resolver lässt nicht angelegte Ziele und gelöschte Originale ausdrücklich fehlend. Ein reconstructible Index entsteht aus den normalisierten Metadaten; er ist keine zweite Reservierungsquelle.

Die vorhandene globale Registry samt Seedzähler/Lock bleibt Autorität. Alle 202 alten Zeilen und deren Reservierungs-/Verbrauchsfelder unverändert lassen; alte Pfadfelder extern auflösen. Die neun reservierten SBR-Runs sind weiterhin reserviert. Search-Pläne besitzen außerdem hashgebundene externe Reservierungsreceipts: die Registry allein ist deshalb kein vollständiger Reservierungsvertrag. Consumptionledger und neuere Branch-/Originalfoundry-Belege gelten weiter. Keine fehlende Registry durch eine leere Datei ersetzen, keine Startzahlen neu verteilen.

## Umsetzungspakete und Reihenfolge

Die Reihenfolge ist verbindlicher Teil des Vorschlags: Leser und neue Writer zuerst außerhalb produktiver Starts vorbereiten, vorhandenen Bestand vollständig migrieren und abnehmen, danach neue Starts umstellen. Zwischenstände sind Migrationszustände; es entsteht kein weiterer dauerhaft produktiver Store.

### 1. Basis und Bestandsgrenze fixieren

Verantwortung: Koordination und Speicheradapter. Vor Umsetzung main/Branchstatus, Registry, Verfügbarkeit, Consumptionledger und die JSON-Quellen erneut feststellen. Änderungen seit diesem nicht atomaren Inventar als Delta erfassen; keinen neuen Run übersehen. Für den späteren finalen Inventarschnitt ein gemeinsames Wartungsfenster festlegen: Sämtliche alten produktiven Start- und Reservierungseinstiege werden von diesem Schnitt bis zum Cutover verbindlich gesperrt. Bereits laufende Ausführungen dürfen regulär abschließen. Die Sperre betrifft auch ad-hoc Dispatchprogramme und externe Search-Receipts; eine nur pro Run festgestellte Schreibruhe reicht gegen neue Altstore-Anlagen nicht aus. Gitexporte und Quellen aus der Migrationsmenge ausschließen. Die drei Identitätsmehrfachbelegungen genau wie oben behandeln. Die vorgeschlagenen Namespaces und Metadatenfelder als versionierten Vertrag festhalten.

Für alle tatsächlich zu übernehmenden Originaldateien ein vollständiges Manifest erzeugen: Besitzer, relativer Pfad, Typ, Bytezahl, SHA256 der Originalbytes, Symlinkzielstring sowie Datei- und Verzeichnismodus einschließlich Ausführungsbits; bei vorhandener Kompression zusätzlich Format und logischer Inhaltshash. Verzeichniseinträge ebenfalls manifestieren und restriktive Modi (etwa 0700 für neutrale/private Roots, 0600 für Sessiondateien) beim Transfer prüfen. SQLite samt notwendigen Sidecars und Retentionarchive bytegenau erfassen, keine Datenbanken/ZIPs zur Migration neu interpretieren. Ziel-Symlinks/absolute Bezüge explizit bewerten; keine Symlinks in Modellhomes, Auth- oder Installationsziele hinein dereferenzieren. Vollmanifest/Transaktionsjournal bleiben kontrollierte lokale Evidenz, keine pauschalen Gitpublikationen privater Inhalte.

Abnahme dieses Pakets: Bestand/Delta ist vollständig, jede Datei hat genau einen Übernahmebesitzer oder dokumentierten Beibehaltungsort, keine kollidierenden Identitäten/Ziele; bestehende Reservierungs- und Verbrauchsinhalte stimmen.

### 2. Zentrale Auflösung und Familienleser vorbereiten

Verantwortung: Speicheradapter und konsumierende Werkzeuge. Gemeinsamen Git-Installationsstamm worktreeunabhängig bestimmen; keine hart codierten Benutzerpfade. Sonderinstallationen explizit konfigurieren. `JAXATARI_INSTALL_ROOT` bleibt Installations-/Assetroot. Katalog, Relocation-Sidecar, Indexrekonstruktion sowie Leser für Standard, kontrollierte Suche, OCAtari, Früh-/Archivformen, Diagnostik und fehlende Resultate implementieren. Plain/gzip als logische Dateiform unterstützen, große Trajektorien bei normalem Poll nicht vollständig entpacken.

Zunächst nur offline mit kleinen kontrollierten Fixtures und gelesenen vorhandenen Metadaten prüfen; keine produktiven Starts und keine Evaluierung zur Migrationsvalidierung. Quellverweise sind in `READERS_WRITERS.json` gepinnt. Historische Snapshots bleiben unverändert.

### 3. Unterstützte Starts und Betriebskonsumenten vorbereiten

Verantwortung: Maintainer der gewählten Nachfolger und des Dashboards. Die unten genannten Anpassungen auf bewusst gewählten Nachfolgerbranches entwickeln, noch nicht für produktive neue Starts einschalten. Historische Programme später klar als Archivcode kennzeichnen/aus dem produktiven Routing entfernen. Nicht alle datierten Dispatch-/Analyseprogramme nachträglich umbauen.

| Einstieg / Quelle | Notwendige Änderung und konkreter Nachweis |
| --- | --- |
| v4.1.4 `523a1016dcf3d2c14b3f406e4f2e2c7af36c9069`, `prepare.py:39–41,101–169,236,248` | Gemeinsamer Root schon vorhanden; `start/export/resolve_run/status` auf zentralen Runresolver. Registry/Locks bewahren. Kein Ausbau zusätzlicher Continuations. Quelle über Gitpin, nicht einen vermeintlichen aktuellen main-Runner. |
| Foundation/Search `3df505d55ba827fb0ff406ce35d6badd3af533e5`, `prepare.py:182–192` | Freies Outputziel durch zentrale eindeutige Produktionsregel begrenzen; Forschungsziel und Installation trennen. |
| Information-Arme `441b67431bd9b4a7e9b0e1ca7599f4551e5bdac7` | Blind/Scalar/Trajectory sind bereits in `information_contract.py` integriert. Nachfolger bewusst mit benötigtem Betriebscode verbinden; nicht drei neue Plattformen schaffen. Search- und Information-Pin sind heute noch getrennt. |
| `search_driver.py:85–177`, `generation_runner`, `study_evaluator`, `study_final` | Neue Suchpläne von Anfang an ans neue Ziel binden. Neutrale UUID4-Kontexte außerhalb des informativen Suchroots weiterhin erzwingen. Finale Auswahl aus `final/` korrekt lesen. |
| `supervisor.py`, Broker, Evaluations-/Storage-/Telemetrycode | Übergebene Capsule-/Privatepfade prüfen, ohne alles auf globale Pfade umzuschreiben. Abschluss und Kompression gezielt korrigieren. History-Exporte unverändert erlauben. |
| `learner_context/runtime/session`, `template/environment.py`, `lab.py` | Isolation, Sandbox, Launcher/Mailbox und Sessionfingerprints korrekt am neuen Ziel. Den Forschungsroot niemals als erlaubten Learnerlesebereich freigeben. |
| Main `bb668e28`, `tools/prepare_results.py:409`, `export_run_artifacts.py:378`, `export_learning_notes.py:104` | Alten zentralen Discoveryroot durch Katalog ersetzen; Kohorten-/Exportscope erhalten, alte Exporte nicht neu erzeugen. |
| Dashboard `501169d057a89eb8289541abf4b828c30782d510`, `server.py:233–278,553–580` | Alle Katalogtypen inkl. Reservierungen/Fehler ohne Statusfile entdecken; Familienleser/Kompression anbinden. Alte UI-Keys sind Pfad-SHA256: stabile Run-/Unterdatensatzkennung und exakte alte Key-Aliase für Links, Dismissals, Auswahl und Videos vorsehen. |
| Optionaler Videoexporter `feat/run-dashboard-20261001@5ef21f5e` | Nur Eingangsauflösung für künftige manuelle Exporte anpassen; bestehende Manifest-/Runtimebelege und Videos unverändert lassen. Kein Replay zum Umziehen. |

33 Komponentenpläne und 275 Quelldateibelege begrenzen den geprüften Umstellungsumfang. V4-Werkzeuge, Baseline-APIs, v5-Aktionsregeln und OpenCode-/Reimagined-Verträge bleiben fachlich unterscheidbar. Eine Zusammenführung dieser Methoden ist keine Vorbedingung des Runroots.

### 4. Schreibruhe neu feststellen und Transaktion vorbereiten

Verantwortung: Betrieb/Koordination. Vor dem finalen Delta/Vollmanifest die in Paket 1 beschriebene Starts-/Reservierungssperre tatsächlich feststellen und bis Paket 7 halten. Die Momentaufnahme von 17:36 MESZ reicht für einen späteren Umzug nicht. Supervisoren, Broker, Learner, Dashboardwriter, Exporte, Archive-/Kompressionsjobs und offene Dateien für jeden Besitzer neu prüfen. Terminale oder als historische Unterbrechung dokumentierte, tatsächlich geschlossene Datensätze dürfen archiviert werden, ohne Status zu erfinden. Bei tatsächlich aktiven Ausführungen deren regulären Abschluss abwarten; keine automatische Unterbrechung oder vorgetäuschte Fortsetzbarkeit. Nach dem letzten regulären Abschluss den finalen Delta-/Manifeststand nochmals vollständig abgleichen. Bis alle im Scope geschlossenen Originale migrierbar sind, erfolgt kein produktiver Cutover.

Quell-/Zielvolume, freie Kapazität und maximale Batchgröße neu bestimmen. Der beobachtete freie Platz von etwa 17,45 GB reicht nicht für eine ungeprüfte zweite Kopie der drei großen Bereiche. Auf demselben Volume ist ein journalisiertes Rename mit Vor-/Nachprüfung sinnvoll; zwischen Volumes nur begrenzte Copy-to-staging-Batches mit Hashvergleich und nachfolgender Freigabe des alten Containers. Keine pauschale Ersparnis aus APFS-Dateigrößen ableiten. Pro Einheit `planned → staged → verified → committed` mit Quelle/Ziel und Rückweg protokollieren. Bestehende Ziele niemals überschreiben.

### 5. Vorhandene Originale vollständig übernehmen

Verantwortung: Migration. Je Übernahmeeinheit unmittelbar vor dem Transfer Identität/Dateimanifest und Schreibruhe erneut prüfen. Temp-/Stagingnamen sind ausschließlich für Migration. Nach Rename/Kopie alle Originaldateien gegen das Manifest prüfen, anschließend die neue Ortszuordnung veröffentlichen. Bei Kopie darf der alte Ort erst nach vollständigem Nachweis in derselben protokollierten Transaktion entfallen. Dieser künftige Schritt ist durch den jetzigen Dokumentationsauftrag nicht ausgeführt oder freigegeben.

Konkrete Abhängigkeiten:

1. 163 primäre Runcontainer übertragen, Standard-/OCAtari-/Archivstruktur erhalten; Seaquest split private/capsule gemeinsam journalisieren. Bei Paketen mit anderen zu übernehmenden Besitzern deren Ausschlussmengen beachten.
2. Zwei superseded Vorbereitungen und den alten Search-R-Admissionversuch in die bereits angelegten Parentziele einhängen. Nicht versuchen, danach einen ganzen Primärcontainer über ein schon befülltes Ziel zu renamen.
3. Technische/studienbezogene Diagnostik mit verschachtelten eigenständigen Unterpaketen von innen nach außen übernehmen; die 36 geschlossenen externen Native-Kontexte nach ihren Parentcontainern einhängen. Kandidaten, Native-Receipts, Operatorabbrüche und Verbrauchsbelege erhalten.
4. Restbelege der acht Studien übernehmen, nachdem ihre Run-/Diagnosebesitzer ausgegliedert sind. Genau `exclude_owned_paths`/`exclude_descendant_owned_paths` verwenden; vorhandene Exportkopien innerhalb des Restpakets erhalten.
5. Die zehn fehlenden Planpfade, 47 nie gestarteten Slots und vier Tombstones lediglich in Katalog/Studienverweisen darstellen. Alle 202 Registryzeilen/externen Receipts weiter auflösen. An alten Originalorten keine neuen produktiven Stores oder Aliasordner eröffnen.

Diese Reihenfolge ist ein Abhängigkeitsgraph, keine blinde Sortierung aller Pfade: verschachtelte Quellpakete brauchen Kind-vor-Eltern, vorhandene Zielcontainer brauchen Primär-vor-retained/generation. Der längste Präfixresolver ist davon getrennt.

### 6. Abnahme der Daten und Konsumenten

Verantwortung: unabhängiger lesender Review plus Maintainer. Kein Learner, Simulatorlauf, Modellaufruf oder zusätzlicher Evaluationspanel ist für diese Datenabnahme nötig.

| Abnahme | Konkretes Kriterium |
| --- | --- |
| Bestandsvollständigkeit | 166 vorhandene wissenschaftliche Datensätze/163 IDs, 36 Native-Kontexte, 13 Studiendiagnosen, 179 weitere Pakete und acht Studienreste jeweils übernommen oder mit explizitem beibehaltendem Export-/Betriebsgrund erfasst. Zehn fehlende Planpfade, 47 ungeöffnete Slots und vier Tombstones weiterhin richtig klassifiziert. |
| Datenintegrität | Jede übernommene reguläre Datei, Verknüpfung und jeder Verzeichnismodus stimmt mit dem Vollmanifest überein; keine neue Quelle, Auswertung oder Auswahl errechnet. Alte Config-/Plan-/Sessionhashbindungen stimmen unverändert. |
| Reservierung/Consumption | Alle 202 bisherigen Registryzeilen und der Seedzähler, Receipts, Verfügbarkeiten und Panelverbrauchsinhalte unverändert. Keine neue Reservation und kein „frischer“ leerer Verbrauchsstand. |
| Übersicht | Finalpolicy/Support/Resultat am Originalinhalt öffnen; bei 33 fehlenden Resultatdateien beziehungsweise 28 fehlenden Finalpolicies ausdrücklich „fehlt“. Diese Zahlen beziehen sich auf 166 physische Datensätze; primär fehlen 30 Resultate. |
| Familien | Standard-/Continuation-Metadaten, kontrollierte Suche mit `final/`, OCAtari-Nestedpolicy samt `jump_arc.py`, früher Splitrun, Archiv, Admissionfehlversuch, superseded Vorbereitung, Diagnostik und nicht angelegter reservierter Run funktionieren. |
| Pfadauflösung | Alle konkreten `proposed_prefix_locators` einschließlich der 54 verschachtelten Beziehungen liefern ihre exakten Ziele, respektieren Segmentgrenzen und weisen Fehlendes weiterhin fehlend aus. Von mindestens zwei Arbeitsworktrees identischer gemeinsamer Runroot. |
| Dashboard/Exporte | Entdeckung inklusive Fehl-/Reservierungsfällen, alte Link-/Video-/Dismissalaliase und neue stabile Identitäten funktionieren. Bewusste Exportkohorten bleiben sichtbar. Keine Neuberechnung/Rerender alter Resultate. |
| Isolation/neue Starts | Statische und kleine isolierte Routingprüfungen weisen nach: alle ausdrücklich unterstützten Starts verwenden zentralen Runroot; keine produktive Neuanlage im Worktree-/Studienstore. Neutrale Generationen und Learnerzugriffsgrenzen bleiben bestehen. Kein neuer wissenschaftlicher Lauf als Test. |

Repräsentative vorhandene Belege: `jaxatari-donkeykong-a2-gpt6-sol-xhigh-20260929-01`, `jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02`, `paper-search-baseline-v1-r-20261018` einschließlich Admissionversuch, `ocatari-kingkong-v0-sol-xhigh-20260928-02`, `jaxatari-seaquest-fresh-20260907-01`, `jaxatari-frostbite-v3-sol-high-20260907-01` und eine der neun ungestarteten SBR-Reservierungen. Quellenpins/Resultatpfade stehen im Inventar. Fehlende Sourcepins verhindern eine ehrliche Archivierung nicht; sie verhindern die Behauptung vollständiger Reproduzierbarkeit.

### 7. Neue produktive Starts gesammelt umstellen

Verantwortung: Koordination und Maintainer. Erst nach vollständiger Migration und positiver Abnahme produktive Einstiege der gewählten Nachfolger auf den neuen Resolver umschalten, koordinierende Startanweisungen/Dashboard/Exporter gemeinsam aktualisieren und die administrative Start-/Reservierungssperre ausschließlich für die freigegebenen neuen Einstiege aufheben. Vor dem ersten später beauftragten Start Quelle, Daten-/Runtime-/Evaluatoridentität nach dem bestehenden Runvertrag einfrieren und gültig reservieren. Historische Programme nicht mehr als aktuelle Startanleitung anbieten. Kein produktiver Alt-/Neumischbetrieb als Endzustand.

Bei neuen Paper-Suchen bleibt das aktive neutrale UUID-Arbeitsverzeichnis außerhalb des informativen Forschungsroots; dessen Ownership wird ab Start dem zentralen Run zugeordnet. Erst nach Ende seiner Schreiber wird der Kontext archiviert. Dies ist ein kontrollierter Lebenszyklus des zentralen Runs, kein unabhängiger vierter Produktionsstore. Das Spiel/Studienwissen darf durch den neuen Ablagepfad nicht in unabhängige Generierungscontexts gelangen.

### 8. Verlustfreie Abschlusskompression separat aktivieren

Verantwortung: Abschlussverwaltung und logische Reader. Datenumzug und Kompression in getrennten Transaktionen abnehmen. Der vorhandene Supervisor gzippt heute ohne Rückvergleich und ruft Archivierung auch im `finally` bei Fehlern auf; das erfüllt den neuen Vertrag nicht. Den unterstützten Nachfolger gezielt korrigieren, historische Pins nicht verändern.

Vorschlag zur Dateiauswahl: kleine Übersicht, Config/Plan/Status, Freeze-/Ergebniszusammenfassungen direkt lesbar lassen; große geschlossene JSON/JSONL wie History-/Trajektorienexporte komprimieren. Eine konkrete Größenschwelle ist vor Aktivierung als versionierter Selektionsvertrag festzulegen, nicht aus diesem Inventar als bereits beschlossen abzuleiten. Full-history-Exporte bleiben erlaubt. Fehler-/unterbrochene oder noch resumierbare Runs nicht pauschal als erfolgreiche Kompressionskandidaten behandeln.

Pro Datei: bestätigter erfolgreicher Abschluss aller erforderlichen Abschluss-/Reportingphasen plus belegtes Ende aller Schreiber → Originalhash/-größe erfassen → temporäres gzip schreiben und schließen → vollständig dekomprimieren und Bytefolge/Hash/-größe mit Original vergleichen → atomar finalen Kompressionsnamen veröffentlichen → erst dann Original entfernen und Manifestzustand aktualisieren. Wiederholung nach Unterbrechung muss den vorhandenen verifizierten Zustand erkennen und darf niemals ungeprüft das letzte Original entfernen. Transporthash und logischer Originalhash getrennt halten. Bereits vorhandene gzip-/SQLite-/Retention-ZIP-Strukturen erhalten ihren eigenen Vertrag.

## Rückweg und Abschlusskriterien

Vor produktivem Cutover kann jede begonnene Datentransaktion bei geschlossenen Schreibern über ihr Journal rückgängig gemacht werden: Zielhash prüfen, Rename umkehren beziehungsweise verifizierte Kopie zurückführen, Locatorveröffentlichung zurücknehmen. Nie ein fremdes/neu geschriebenes Ziel überschreiben. Nach Cutover neue Starts für eine Störungsanalyse aussetzen; nicht einen alten Registrysnapshot mit inzwischen neuen Reservierungen zurückspielen. Ein eventueller Rückweg migriert die seitdem hinzugekommenen Datensätze separat. Originalmetadaten müssen nicht „zurückeditiert“ werden, da ihre Bytes nie geändert wurden.

Abgeschlossen ist die Migration erst, wenn alle Besitzer/Reservierungen/Fehlstellen eindeutig erreichbar sind, der gemeinsame Überblick die tatsächlichen Inhalte öffnet, alle Quellen-/Verbrauchsbindungen stimmen, die alten Originalstores keine aktive Autorität mehr haben und die unterstützten neuen Starts ausschließlich den neuen Vertrag nutzen. Kompression ist erst mit eigener Integritätsabnahme erledigt. Gitexporte, Installation und Originalfoundries müssen dafür weder gelöscht noch verschmolzen werden.
