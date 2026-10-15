# King Kong: enger Rootdriver vor einer späteren Reservierung

Diese isolierte Koordinatorrevision startet ab `d57e45f`; der spätere Client wird
**exakt** `6883c1c491a30c7eeb34bbb5a7503b704cc1d4bc` aus eigenem sauberem Freeze.
Seine sechs Phasen, unveränderte chronologisch erste Rep1policy, öffentliche
Inputs, Replaypersistenz, NOOP-Padding und Interpretation bleiben unverändert.
Foundation `1d7cc0a`, Broker/Runtime/Scoring/Storage/Worker bleiben bytegleich.
Kein O17/O18-/Capability-/Familienport. Main/AGENT_START bleiben Einstieg und
Root allein prüft den kanonischen Verbrauchsbestand und reserviert echte Starts.

## Bytefreeze ohne Spielausführung

Ohne Flags zeigt `driver.py` nur einen unreservierten Plan. `--freeze` verlangt
ausdrücklichen Clientcheckout, Policy, Python, Installation und neuen Ausgabeordner.
Es liest/hasht Dateien, importiert keine Runtime und erzeugt keinen Reset, Frame,
Seed, Credentialimport oder Reservierung. Der saubere genaue Clientpin sowie
Originalpolicy, PolicyProcess/Worker und Python3.12.14 müssen zu den bisherigen
Hashes passen. Runtime-Dateien, tatsächliche NativeKingKongquelle, vollständige
ausgewählte Upstream-/Sprite-/Sitepackage-/Stdlibbäume werden vor/nach verglichen.
Verzeichnissymlinks und unaufgelöste Byte-/Ladeabhängigkeiten sind ein Stopgate.

`macho.py` ist eine neu gebundene Kopie des generischen statischen arm64-Scanners
aus dem O14-Qualifikationscode. Der alte Seaquest-/40786df-Lauf ist **kein**
KingKong-Nachweis. Der neue Scan liest Mach-O-Loadcommands und bindet aufgelöste
externe Nichtsystemdateien sowie tatsächliche Ladealiaspfade und Zielauflösungen.
Die vollständigen gewählten Bäume binden interne Alias-/Dateibytes. System-/dyld-
Cachebytes, berechnetes dlopen, nicht beobachtete Importe und das ganze Hostimage
bleiben Grenzen. Der Draftfreeze bescheinigt keine dynamisch vollständige Closure.
Fehler behalten ihren eigenen Ausgabeordner und `DRAFT_FREEZE.json`.

## Rootautorität und tatsächlicher späterer Pfad

`--execute <authority.json>` ist nur mit `status=reviewed-frozen` und ausdrücklichem
`execution_authorized=true` startbar. Die Rootautorität bindet diesen sauberen
Drivercommit und alle Pythondateien, Draftfreeze/Runtime-/Loading-/Machomanifeste,
exakte Client-/Policy-/Pythonpfade, sechs Capsulebytes, Config, Binding,
Reservation, separat qualifizierten Runtimereceipt, Registry und committed Main-
Ledgerrevision/-Entry. Ihr `output` muss absolut und abwesend sein. Config wählt
unveränderte Foundation mit24576 Frames und Exploration R/A/B sowie genau zwei
reservierten unbenutzten Guards. Keine automatischen Seeds, Ersatzfälle oder Retry.

Root darf erst nach eigener Review/kanonischer Reservierung diese Autorität
erstellen. Nötige Felder entsprechen den Zugriffen in `verify_authority`; Pfade
`draft_freeze`, `runtime_manifest`, `loading_manifest`, `macho_manifest`, `policy`,
`python_invocation`, `source_root`, `binding`, `reservation`, `runtime_receipt`,
`config`, `capsule`, `capsule_manifest`, `registry_path`, `canonical_ledger_path`,
`canonical_ledger_commit`, `canonical_entry_key`, `output` werden explizit gesetzt.
Binding/Reservation/Runtime-/Capsulevertragsfelder bleiben diejenigen des
unveränderten Clients. Jeder der fünf Rootinputpfade Binding/Reservation/
Runtimereceipt/Config/Capsulemanifest trägt zusätzlich `<key>_sha256`.

Nach Read-only-Gates schreibt der Driver eine dauerhafte Rootclaim, konsumiert
die vorhandene Registryreservierung vor Wirkung und schreibt den Rootreceipt.
Der echte unveränderte Client führt seine vollständige Read-only-Eingangsprüfung
bereits vor jedem realen Broker-/Runtimeimport aus. Erst danach startet ein neuer
besessener Host-PGID. Host, Client und normale Seatbeltworker teilen diese Gruppe.
Die Umgebung enthält ausschließlich deklarierte Systempfade, leeren Home/Tmp,
Installationsroot und Pythonflags; keine Provider-/Auth-/Appvariablen.

Der äußere Rootprozess bleibt außerhalb der Gruppe und beobachtet Kernel-PID,
UID, Elternschaft und Startsekunden/-mikrosekunden. Unbekannte Gruppenmitglieder,
PIDwiederverwendung oder ein beobachteter Gruppenaustritt sind Fehler. Er prüft
alle20ms den allgemeinen600s-Horizont und das fsync-Clientjournal für120s je Fall.
Ein verspätetes `case_finished` löscht die Grenzüberschreitung nicht. Native
Blockaden im Host/Client können diese äußere Grenze nicht selbst blockieren.
Signalversand prüft beobachtete Lifetimes/PGID; bekannte Gruppe wird gestoppt und
getötet, danach auf lebende Mitglieder geprüft. Auch natürlicher Hostexit mit
bekannten Überlebenden ist ein Fehler. Kein allgemeiner CLI-/Setsid-/Orphanbeweis;
der unveränderte Policyworker darf selbst keine Prozesse starten.

Scheitert nach erfolgreichem Popen bereits die erste Kernelidentität, wird nur
das eigene noch unreapte Popen direkt getötet und gewartet. Es erfolgt kein
unbewiesenes Gruppensignal. Mögliche unbekannte Kinder bleiben ausdrücklich
unqualifiziert; `known_process_group_empty` bleibt false. Ein zusätzlicher
Cleanupfehler steht separat neben dem primären Identitätsfehler. Der nachträgliche
enge `qualify_start.py`-Gegenfall ändert nicht die Quellenzuordnung einer bereits
ausgeführten120s-Gruppenprobe.

## Kosten, Fehler und Stop

Jeder native Step folgt einer vorher persistenten Foundationbudgetreservierung.
Nach bestätigter Prozessclosure liest Root nur die SQLitebudgetzeilen, ohne
Runtimewiederöffnung/Repeat. Bekanntes `used` bleibt beobachtete Untergrenze;
Charges bleiben Obergrenze. Reservierte oder nicht gecheckpointete Arbeit wird
nicht als vollständiger öffentlicher Return ausgegeben. Bei fehlender/ungültiger
Ledgerdatei oder unbestätigter Closure bleibt die ganze24576-Frameobergrenze
unsicher; fehlende Evidenz heißt nicht null Arbeit. Originaldateien bleiben
unverändert. Root speichert Terminalreceipt/Registrybeleg auch bei Fehlversuchen;
ein späterer Reportingfehler darf Rootclaim/Wirkung nicht rückgängig machen.
Ein Registry-/Resultpersistenzfehler verlangt manuelle Rootklärung, niemals Retry.

Postgates vergleichen Driver/Client/Policy/Python, Runtime-/Loadingbäume und
Ladealiases erneut. Timeout, Host-/Client-/Brokercleanupfehler, fehlender Fall,
Replay-/Resetbruch oder Identitätsdrift verhindert Erfolgsstatus und Folgeversuche.
Ein erhaltenes Präfix bleibt Diagnoseevidenz ohne vollständigen Return. Der
Rootdriver interpretiert keine Überlegenheit, Learnerstreuung oder Cachegültigkeit.

## Getrennte lokale Qualifikation

Erst Sourcecommit, dann neuer `qualify.py --output ... --python <Pin>`-Versuch.
Failmatrix: isolierter Defaultplan ohne Nativeimport; falscher Clientpin; gleicher
Byteinhalt bei retargetetem Ladealias; fehlende Ledgerdatei;12 charged/4 observed
ohne Checkpoint; gültiger vollständiger4er-Checkpoint;120s-Grenze und verspätetes
Fallende; unfreigegebene Autorität vor Claim/Runtime. Ein tatsächlicher lokaler
Host erzeugt einen normalen Seatbeltworker, überträgt ausschließlich eine leere
öffentliche Toybeobachtung und hängt danach in einer nativen `pause()`-Funktion.
Der identische äußere120s-Pfad muss beide beobachteten Lifetimes beenden. Keine
Runtime, kein Reset, Frame, Provider, Auth, echte Reservierung oder Seedvergabe.
600s wird nicht als tatsächlich abgewarteter Test behauptet. Der vollständige
echte Export-/Source-/Machofreeze und autorisierte Ausführungspfad bleiben bis
Rootreview und Reservierung ein eigenes Gate.
