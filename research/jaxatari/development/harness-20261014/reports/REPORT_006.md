# Entwicklungsbericht 006 — 15. Oktober 2026

Der [27-Punkte-Plan](../../../analyses/harness-open-points-20261014/DEVELOPMENT_PLAN.md)
bleibt aktiv: **15 Punkte sind im erklärten Umfang verifiziert, zwölf bleiben
offen.** Neu hinzu kommen eine lokal akzeptierte Pi-Ereigniskomponente,
gezielte Resume-Kompositionsprüfungen und eine King-Kong-Prozessvorbereitung.
Zwei tatsächliche Integrationsversuche bleiben ausdrücklich fehlgeschlagen.
Die Anzahl abgeschlossener Ziele steigt dadurch nicht.

Seit Bericht005: **0 native Spielframes, 0 Modellinferenz, 0 Authimporte und
0 echte Reservierungen**. Die tatsächlichen lokalen CLI-/SDK-/OS-Prozesse werden
im Folgenden von geskripteten Antworten und Toyrechnung unterschieden. Es gelten
weiterhin vorerst lokale Tests und höchstens1 Mio. Lernframes pro Learner-Run.
O20 sowie unabhängige Modelllearner bleiben zurückgestellt; der100K-Pilot samt
separaten Finals ist ungestartet. Frühere Spielframekosten werden nicht erneut
verbucht. Das [Statusregister](../status.json) erhält alle27 Ziele und ihre
intendierten Ergebnisse.

## Pi: begrenzte Ereignisse und tatsächliche Requestzuordnung

Die ausdrückliche Auswahl `foundry-pi-adapter-event-v2.1` bindet13 Quelldateien
vor Reservation, Start und Childausführung. Der ursprüngliche v1-Pfad bleibt
getrennt. Das SDK-`result()`-Messageobjekt bindet über WeakMap das Requestende an
seinen aktiven Request, Session, Modell und Provider. Fehlende, verspätete oder
doppelte Callbacks bleiben unzugeordnet; Reihenfolge ersetzt keine Identität.

Neun tatsächliche SDK1.0.2-/Fauxaufrufe, dreizehn SDKprüfungen und sechs deaktivierte
Exportprüfungen gehören zur Quelle `57331b1`. Vier eindeutig zugeordnete
SDKrequests, darunter ein Streamabbruch, lassen sich paaren; drei zusätzliche
unbekannte Callbackfixtures erhöhen diese Zahl nicht.
Die weitere Quelle `c322de3` ist **kein erneut ausgeführter SDKgesamtlauf**:
separate0SDK-Metadaten-/Cleanupprüfungen mit sechs, sieben und zuletzt acht Fällen
bleiben ihren drei Quellen zugeordnet. Retry-/Compactionfixtures werden nicht
als tatsächlich beobachtete produktive Lifecycles ausgegeben.

Root fand einen Cleanupfehler: Schlug die Ownerfreigabe fehl, konnte der Writer
intern offen bleiben. `e9ab284` erhält den terminalen Zustand und prüft den
idempotenten zweiten Abschluss. Betrieb ergänzte danach in `c322de3` die
primärfehlerbewahrende SDKsetup-/Managerbereinigung mit einer engen Callbackfixture.
Der unabhängige Forschungsreview fand im gelesenen lokalen Komponentenpfad keinen
weiteren erforderlichen Fix.

Die Metadaten besitzen eigene persistente nicht rückerstattende16KiB-Slots,
Byte-/Stream- und Controlgrenzen. Admission erfolgt vor Wirkung. Ein späterer
Writerfehler erhält das bekannte Toolresultat beziehungsweise den ursprünglichen
Toolfehler und sperrt weitere Arbeit. Unbekannte Owner erlauben keinen Reopen.
SDKsession-/Toolinhalte gehören nicht vollständig zu dieser Metadatenquota.
Usage bleibt ausdrücklich synthetisch; SDKinput bedeutet uncached input,
inklusiver Input und vollständige Provider-/HTTPusage bleiben unbekannt.

Root verifizierte18 portable Dateihashes,52 historische Quellhashes,
127 unveränderte Scaffolddateien und15 bytegleiche tatsächliche öffentliche
Dateien. Fünf rohe Ereignislogs stimmen mit den kuratierten Bytes überein;
der unveränderte gemeinsame Reconstructor reproduziert alle fünf Ergebnisse.
Nur freigegebene Metadaten wurden übernommen, keine privaten Sessions oder
Requests. [Ergebnis](../diagnostics/pi-events-v2/RESULT.md),
[Rootreview](../diagnostics/pi-events-v2/ROOT_REVIEW.json),
[unabhängiger Review](../diagnostics/pi-controlled-peer-review/PI_CONTROLLED_PEER_REVIEWS_20261015.md).
O15 bleibt für vollständigen Lifecycle und unabhängigen Vergleich offen.

## Resume: lokale Teilprüfungen bestanden, Nativeversuch fehlgeschlagen

Die ausgewählte Revision
`jaxatari-baseline-A3.2-foundation-controlled-learning.1` kombiniert Foundation,
begrenzte Telemetrie und kontrolliertes Learning-Resume. Sie sperrt automatische
Finals. Ursprüngliche Deadline einschließlich Downtime, Session-/Stop-/Capture-
Siegel, Foldverbrauch, unsichere Kosten und persistente Metadatenadmission werden
beim Takeover erhalten. Zwei CASbewerber können nicht beide einen Learner starten.
Native stdout/stderr hängen mit erhaltenen Generationsgrenzen kumulativ an;
unterbrochene alte Präfixe bleiben ausdrücklich unvollständig.

Acht lokale Prüfungen gehören zu `0d8db108`; Ownership-/Authorityteile der
Metadatenfälle sind dort ausdrücklich gemockt. Root fand beim Quellenreview eine
zusätzliche Ressourcenlücke: Ganze möglicherweise GiB-große Logdateien wurden
zum Siegeln eingelesen. `f0e5bec` verwendet höchstens64KiB pro Read und prüft
Dateiidentität, Größen-/Inventaränderung sowie Hash/Parse aus denselben begrenzten
Budgetbytes. Drei gezielte Streaming-/Siegel-/CASnachprüfungen bestanden auf
dieser Quelle. Es werden keine elf neu wiederholten Volltests behauptet.

Der tatsächliche nachfolgende CLI0.160-Loopbackversuch auf `5a6f31b` erreichte im
ersten Fall zwei Generationen mit derselben Session, vier geskriptete Requests,
einen CASverlierer und den gespeicherten Reply ohne erneute Wirkung. Vor dem
Fehler waren zwölf Toyeinheiten charged/observed/completed/public erhalten,
der geschützte Fold blieb verbraucht, Streams stiegen1→2 und Slots9→32.
**Der Fall ist trotzdem failed-partial:** Beim abschließenden Stop verweigerte
der Prozesswächter einen Nachfahren mit anderer Benutzerkennung. Kein zweiter
Fall wurde gestartet, keine automatische Wiederholung ausgeführt.

Die auslösende damalige ps-/Kernelzeile wurde nicht gespeichert. Fremde UID,
Snapshotrennen oder eine andere konkrete Ursache sind deshalb nachträglich
nicht beweisbar. Zusätzlich verschluckte das alte Diagnosefinally Cleanupfehler.
Eine spätere reine Kernelprüfung fand alle vier bekannten gespeicherten
Identitäten nicht mehr vor; das beweist keine vollständige unbekannte Lineage.
Die nächste Korrektur erhält streng dieselben UID-/Ownershipgates, protokolliert
jedoch den begrenzten auslösenden Identitätsbefund und sämtliche eigenen
Cleanupresultate. Zuerst folgt ein0Native-Gegenfall. Eine neue Nativequalifikation
braucht wieder einen konkreten Quellpin und begrenzten Probeplan.

[Lokale Teilabnahme](../diagnostics/controlled-learning/PRELIMINARY_ROOT_REVIEW.json),
[exakter Fehlerbeleg](../diagnostics/controlled-learning/evidence/native-attempt01-failed.json).
Vollständige O17-Wiederherstellung, reales Spielcheckpoint und Naturalclosure
bleiben offen. Die frühere db09-Komponente behält ihre historische Qualifikation.

## King Kong: OSwächter qualifiziert, erster Bytefreeze abgebrochen

Der ursprüngliche Driver `88e4257` bestand den tatsächlichen120s-Pausefall mit
Host und normalem Seatbeltworker: äußerlich120.224s, Kernel-Lifetimes/PGID
beobachtet, Timeout, SIGSTOP/SIGKILL, keine lebenden beobachteten Gruppenmitglieder.
Das waren0 Spiel-/Toyframes und0 Resets.600s wurden nicht tatsächlich abgewartet.
Weitere lokale Gegenfälle prüfen fehlende Autorität, falschen Clientpin,
Ladealiasretarget trotz gleicher Bytes und konservative Read-only-Abrechnung.

Root fand danach einen Start-Cleanup-Gap: Nach erfolgreichem Popen, aber vor der
ersten qualifizierten Kernelidentität, konnte der eigene Host übrig bleiben.
`7904650` beendet und reapet ausschließlich dieses eigene Popen, ohne unbewiesene
Gruppensignale. Zwei echte gezielte Popen-Gegenfälle erhalten primären Fehler und
sekundären Cleanupfehler getrennt; unbekannte mögliche Kinder bleiben unbekannt.
Der erfolgreiche120s-Lauf bleibt seiner ursprünglichen Quelle zugeordnet.

Der erste tatsächliche Bytefreeze auf `0fe175f` ist **failed**. Ein vorhandener
Python-Stdlib-Verzeichnislink `site-packages` wird vom exakten6883-Clientvertrag
abgelehnt; der Mach-O-Scan wurde danach nicht erreicht. Installation und Prüfung
wurden nicht still verändert. Als nächste eigene Revision wird dieser deklarierte
Alias einschließlich Linkidentität, aufgelöstem Ziel und vollständigem Zielbaum
gebunden und vor/nach gleich geprüft. Undeklarierte, kaputte, zyklische und selbst
bei gleichen Bytes umgebogene Links müssen weiterhin verweigert werden.

Root prüfte zunächst acht exakte ursprüngliche OS-/Metadatenrecords sowie138
unveränderte Foundationdateien; der spätere Fehlerbeleg ergänzt drei Records.
[Rootreview und Quellen](../diagnostics/kingkong-root/ROOT_REVIEW.json),
[Ergebnis](../diagnostics/kingkong-root/RESULT.md).
Die24.576-Frame-Diagnose bleibt unreserviert und ungestartet. Vollständige aktuelle
Runtime-/Asset-/Loaderidentität, öffentlicher Export, Rootauthority und kanonische
Reservation sind weiterhin vor echter Ausführung nötig. Kein Seedersatz,
Policywechsel, Retry oder automatische Verlängerung folgt aus dem Fehler.

## Seaquest und Studienvertrag: Ziele eng erhalten

Betrieb bestätigte beim erneuten Planreview: O14 verlangt einen lokalen konkreten
Vorher-/Nachherbeleg und relevante Regressionen, keine unabhängige Finalüberlegenheit
und keine zwingende Gesamtreturnsteigerung. Die bisherigen gemischten Returns
belegen trotzdem noch keine gezielte lokale Verbesserung. Im erhaltenen
öffentlichen Prefix85–87 steuert der aktuelle Kandidat nach quantisiertem
Null-Delta sofort zurück. Belegt ist diese Oszillation; ein Kollisionsnachteil
ist bisher nicht gezeigt.

Ein neuer separater0Frame-Mechanikvertrag untersucht deshalb begrenzte
Unsicherheitsintervalle statt erfundener Punktgeschwindigkeit. Original,
aktueller und neuer Controller erhalten dieselben chronologischen öffentlichen
Inputs. Geometrischer Abstand/Feuerlinie, echter Stillstand, Richtungswechsel,
Reset, Mehrdeutigkeit und Ablauf der kurzen Hypothese werden vorab geprüft.
Teacherforcing ist keine tatsächlich entstandene Spieltrajektorie. Diese neue
Messung liegt außerhalb dieses Berichtschnitts; neue Spielframes wurden dafür
nicht reserviert.

Der erste Journalpilot bleibt eine isolierte Instruktionsablation mit100K je
Learner und ohne Pause/Resume. Die optionale O17-Arbeit ist **keine zusätzliche
Pflicht für diesen Pilot**. Vor Auswahl der Studie sind ihre genaue Runtime,
Evaluator-/Kontextidentität, relevanten Starts und Panels einzufrieren. Reale
Modellantworten und unabhängige Learner bleiben durch die Nutzerentscheidung
zurückgestellt. Technische Revisionen werden nicht automatisch in diese Studie
gemischt.

## Kritischer Teamreview und nächste Arbeit

Betrieb hat die Requestidentität und Unknownfälle präzise umgesetzt; die getrennte
Usageprovenienz und Quellenzuordnung machen den Pi-Beleg nachprüfbar. Rootreview
und anschließender Selbstreview mussten zwei Cleanupfehler ergänzen. Zukünftige
Änderungen müssen die tatsächlich erneut geprüften Pfade weiterhin eng benennen.
Der Seaquestvertrag verbessert die Zielklarheit durch Geometrie und Regressionen.

Infrastruktur hat kumulative Admission/Capture und atomaren Takeover in lokalen
Gegenfällen gezeigt. Positiv ist der sofortige Abbruch nach dem realen Stopfehler.
Die gemockten Ownershipfälle reichten für die tatsächliche Integration nicht aus;
der fehlende Identitätsbefund und verschlucktes Cleanup sind konkrete
Diagnoseschulden. Ein erfolgreicher Reply allein genügt nicht zur Lifecycleabnahme.

Forschung hat beide Komponenten unabhängig gelesen und exakte Quellen geprüft.
Der tatsächlich exportierte King-Kong-Client und der echte OSwächter waren die
richtigen Prüfstellen. Der gewöhnliche Pythonlink zeigt, dass ein strenger Freeze
mit realen Installationspfaden vor Reservation nötig ist; Abbruch wird erhalten
und die Closure explizit erweitert. Historische Toy-/OSbelege werden dadurch
nicht zu neuen Nativebeweisen.

Root hält den Planmaßstab bei: Keine fehlgeschlagene Integration wird abgenommen,
keine unabhängige Modellstudie aus lokalen Fixtures abgeleitet und kein optionaler
Lifecyclepfad zum zusätzlichen Studiengate erklärt. Als Nächstes folgen die
eng begrenzte Ownershipdiagnose, deklarierte Aliasclosure und0Frame-Seaquest-
Mechanik. Erst nach erfolgreichem King-Kong-Freeze kommen Ledgerabgleich und
separat vorab reservierte native Diagnose infrage.
