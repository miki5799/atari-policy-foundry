# O13: begrenzte Root-/Outer-Vorbereitung

Dieser neue Branch leitet sich direkt von Collector `47dfea9` ab. Main4900b94
und das aktuelle Mainrouting6abebd0 mit AGENTS/PROJECT_STATE/AGENT_START wurden
gelesen. Die v4.1.2-Runtime, Projektion, PolicyProcess, Worker, Policies, Observer
und Collector bleiben bytegleich. Keine A3.2-/Pi-/Resume-/Telemetrieintegration
wird übernommen. Standardaufruf gibt ausschließlich disabled aus. Es bestehen
keine neue Reservierung, Rootauthority, Spielframes oder positive Qualifikation.

Die Aufgabe ist genau die externe Folgezulassung für die vier bereits
deklarierten O13-Fälle: Original796, Bypass796, Bypass797, Original797. 796/797
sind verbrauchte Entwicklungsstarts. Obergrenzen bleiben 4096 Entscheidungen/
16384 Frames je Fall, 65536 insgesamt, Repeat4, 120s operative Fallsicherung und
die ursprüngliche absolute 600s-Serienfrist. Kein Austausch, Retry, Neustart,
Horizon-Extension oder Final. Nullnutzen, Schaden, Inaktivität und unvollständige
Fälle bleiben zulässige Ergebnisse. Diese Vorbereitung erfüllt O13 noch nicht.

## Schmale Wiederverwendung und neue Gates

`qualified/*.py.txt` sind exakte passive Gitbytes aus5845066. Der Adapter bindet
beide vollständigen Hashes vor compile/exec. Der unveränderte process_tree wird
als private Funktionseinheit geladen; die vier unveränderten FunctionDefs
write/write_result/group_members/supervise werden aus der exakt gebundenen
Outerquelle übernommen. Ihre Statements werden nicht umgeschrieben. Die alten
40786-spezifischen source_identity/run_case werden nicht auf neue Identitäten
umgedeutet. Der neue Popen-Eingang verweigert den Start, wenn die volle bereits
qualifizierte120s-Sicherung nicht mehr in die ursprüngliche Serienfrist passt.
Die vorhandene monotone Deadline beginnt weiterhin unmittelbar vor Popen.
Wandzeitkorrekturen werden dadurch nicht zu einer neuen stabilen Hostuhrgarantie.

Der alte tatsächliche120s-Stallnachweis gilt ausschließlich für diesen gleichen
Supervisionspfad und die bekannte Topologie: vertrauenswürdiger Evaluator,
synchroner PolicyProcess/Worker im geerbten PGID, Seatbelt-Policy ohne weitere
Prozessstarts. Er beweist weder den neuen Adapter noch universelle Hostclosure.
Natürlich beendeter Evaluator mit überlebendem bekannten Worker, fehlende oder
unbekannte PG-Closure, Deadline/Hardkill und Exit!=0 verweigern die Folgezulassung.
Die bekannte ps-/Kernel-Lifetime-/UID-/Strictstop-Logik wird nicht verändert;
die später gescheiterte alternative Kernelaufzählung wird nicht übernommen.

Vor jedem Fall und danach erfolgt der neue vollständige endliche Loadinggate:
exakte Snapshot-/Closure-Bytes aus demselben gelesenen JSONbuffer; alle vier
gewählten Paket-/Datenmengen, Bytes und Snapshotgrößen; Rootauflösungen und
explizite aktuelle Directoryaliasmap; rohe relative File-/Symlinkrouten samt
readlink und rohen Directorykomponenten über den exakten875-Loadinghelper;
statische externe kanonische Libraries
und tatsächliche Loaderalias-Ziele plus Bytes; venv-Invocation, deren separates
resolved Binary, pyvenv.cfg und die neu gewählten Quell-/Adapterdateien.
Mengen und Aliase werden vor/nach dem Hashen geprüft. Dateien werden mit
64KiB-Chunks und Dateiidentität vor/nach gelesen. JSON ist auf32MiB begrenzt,
Leafresult und vollständiges stdout-ACK auf2MiB; ein abgeschnittenes Präfix wird
nicht geparst oder vervollständigt. Collector.verify wiederholt seine eigene
47d-/Quell-/Policy-/Kontrollprüfung vor realen Imports.

Die alten18007Paketdateien/788214008Bytes inklusive1215pyc und ihre statische
arm64-LC_LOAD-Closure sind wiederverwendbare historische Eingaben, kein neuer
47d-Freeze. Root muss aktuelle zusätzliche Source-/Adapterdateien sowie
package_root_resolutions und package_directory_aliases explizit binden.
loading_manifest muss exakt alle vier Snapshotroots als Bäume und dieselben
vollständigen files enthalten. Die unveränderte875-verify_manifest prüft neben
den Bytehashes relative File-/Symlinknamen, rohe Linktexte, deklarierte Directory-
aliases und deren raw-component-Auflösung vor '..'. Eine neue importierbare
Dateisymlinkroute zum gleichen vorhandenen Target bleibt damit eine Änderung.
Kein
Mach-O-Rescan oder JAX-/Runtimeimport ist hierfür nötig. /usr/lib,
/System/Library, OS/dyld-Cache und berechnetes dlopen/Plugins bleiben außerhalb;
endliche Checks ersetzen keine kontinuierliche oder atomare FS-Unveränderlichkeit.

## Konkretes Interface und Rootgrenze

Root verwendet einen separaten sauberen Runtimecheckout auf exakt47dfea9:
`/Users/mikaelhailu/.codex/worktrees/harness-o13-runtime/atari_policy_foundry_mirror`.
Die neue Adapterquelle selbst hat einen eigenen sauberen Gitpin. Aufruf:

```
<venv-python> -I -B <absolut>/outer_adapter.py
<venv-python> -I -B <absolut>/outer_adapter.py --check --binding B --reservation R --runtime-freeze F --authority A --authority-sha256 SHA
<venv-python> -I -B <absolut>/outer_adapter.py --execute-case 0 --binding B --reservation R --runtime-freeze F --authority A --authority-sha256 SHA
```

Ohne check/execute bleibt der Default disabled. Check ist ausschließlich lesend.
Execute akzeptiert nur0..3; alle vorherigen Rootreceipts werden über den exakten
Collector geprüft. Der Adapter erzeugt weder Reservation/Registryänderung noch
Rootauthority oder echte ROOT_COMMITs. Je Fall erzeugt er erst nach Zulassung
eine exklusive retained ATTEMPT-Datei; vorhandene Versuche werden nicht ersetzt.
Ein fehlgeschlagener zugelassener Versuch bleibt terminal für die Serie.

Authorityschema `o13-root-series-authority-v1` bindet mindestens:

- execution_authorized=true; source_commit=47dfea9; case_indices=[0,1,2,3];
  maximum_total_native_frames=65536.
- binding/reservation/runtime_freeze je {path,sha256}; Output-, Rootcommit- und
  Outerrecordwurzeln; unveränderte series_started_unix/series_deadline_unix.
- adapter={source_commit,files}, wobei files die sechs in ADAPTER_FILES benannten
  tatsächlichen absoluten Pfade mit Hashes enthält.
- executable_invocation als Venvpfad; installation_root als tatsächliche gemeinsame
  .local/jaxatari-Wurzel; canonical_allocation_claimed_before_execution=true und
  canonical_allocation_evidence als Roots separat geprüfter Provenienzrecord.

Authority und Rootcommit-/Outerrecords liegen außerhalb des Leafoutputs.
Die vom externen Root angegebene authority-sha256 bindet genau die gelesenen
Authoritybytes. JSONflags selbst beweisen keine tatsächliche Registry-, Main-,
Isolations- oder Rootauthorityprüfung. Diese ist ausdrücklich Aufgabe des
vertrauenswürdigen exklusiven Rootcontrollers vor Allokation/Start. Der Adapter
ändert keine globale Umgebung. Der unveränderte Outer setzt ein frisches
privates HOME/TMPDIR, enge PATH/LANG und einzig JAXATARI_INSTALL_ROOT; kein Auth-
oder Modellweg. Die Invocation behält den Venvpfad mit -I -B.

Nach tatsächlichem Collector-Exit0, bekannter leerer PG, keinem Deadlinefehler,
passendem vollständigem stdout-ACK, exakten Resultbytes und erfolgreichem
Postfreeze schreibt der Adapter nur COMMIT_CANDIDATE. Dieser enthält den
vorgeschlagenen Collector-Rootreceipt, tatsächlichen Outerpfad+Hash sowie
ACK-/Result-/Postfreeze-Hashes. Er ist ausdrücklich keine Folgeauthority.
Root muss anschließend den tatsächlichen Adapter-Exit0 sehen, die exakten
Kandidaten-/Referenzbytes prüfen, seinen Rootwriter samt Close/Readback erfolgreich
abschließen und erst in demselben lebenden one-shot-Controller weitergehen.
Ein persistierter positiver ROOT_COMMIT allein gestattet keinen Wiedereinstieg
oder Retry. Jeder Adapter-/Rootwritefehler stoppt die Serie, auch wenn schon
vollständige positive Bytes auf dem Dateisystem liegen. Es wird keine universelle
IO-/Powerlossgarantie oder zweite optimistische Erfolgmarke erfunden.

Der erste Supervisionsfehler bleibt primär, wenn Postfreeze oder dessen Bericht
zusätzlich fehlschlagen; diese erhalten eine eigene Exceptionnote. Leaf-
Gameplay, Reporting, Cleanup und pending Wirkung bleiben getrennt erhalten.

## Passive Kostenansicht für die unabhängige Analyse

Schema o13-root-operation-costs-v1 enthält status und genau vier cases mit index,
status, raw_root_path/raw_root_sha256, charged_native_frames,
observed_native_frames, completed_native_frames,
uncertain_native_frames_upper_bound und outer_elapsed_seconds. Unbekannt ist
null. Die Ansicht ist keine Authority und wird vom echten Rootcontroller aus
seinen unveränderten retained Receipts aufgebaut, nicht aus fehlenden Dateien
als0 erfunden. Optional series enthält status, raw_root_path/raw_root_sha256
und äußere tatsächliche Serienzeit. Ohne Serienreceipt ist die Summe bekannter
Falldauern nur ein Teilwert, keine gesamte oder kausale Skill-CPU-Zeit.

Rootcharge bei prüfbarer Chronologie/Closure: vollständig durabler bestätigter
after_step-Präfix plus conservative pendingUpper<=4, capped durch16384. Die
bestätigten Ausführungseinheiten stehen getrennt von vollständiger Return-
Eligibility. Nach Start ohne vollständig prüfbare Costevidenz wird konservativ
der ganze Fallcap16384 charged, Observed/Completed nur bei Beleg und Unsicherheit
explizit. Ein belegter NoLaunch-Slot hat0 und Status unstarted. Outerelapsed
enthält Childsetup/JIT/Reporting/Closure und ist keine isolierte Skill-Rechenzeit.

## Noch kein Qualifikationslauf

Nach Quellreview soll Root ausschließlich fünf neue0Frame-Metadatengruppen
freigeben: unveränderte Outerfunktionsauswahl und Pre-Popen-Deadlineguard;
vollständiger synthetischer Set-/Alias-/Bytegate; echte ACK/Result-/Exit-/Closure-
Prädikate; ursprünglicher Fehler plus Postgatefehler; erfolgreiche synthetische
Kandidatenschreibung ohne ROOT_COMMIT und exklusive Wiederholungsverweigerung.
Nur temporäre selbst erzeugte Dateien/Mocks, kein tatsächlicher Popen, Kernel-
Snapshot, Worker, CLI, SDK, Runtime, JAX, Auth, Modell, Registry, Allokation,
Authority oder Spielframe. Historische120s-/Gameprüfungen werden nicht wiederholt.
Erst danach entscheidet Root über tatsächlichen Freeze/Claim/Nativeauftrag.
