# Unabhängiger O13-Vierfall-Analyzer: Quellvorbereitung

Status: **Quelle vor Ausführung gepinnt; noch kein Syntax-, Metadaten- oder
Ergebnislauf.** Dieses Verzeichnis enthält keine neuen Native-Daten oder
Nutzenmessungen. Es erteilt keine Ausführungs-, Folgefall- oder Registryautorität.

`analyze.py` implementiert die vorab festgelegte Analyseanweisung
`c9de586a28fe6ce5f8041334bd539e4422ffdf31` und liest nur explizite Dateien mit
der Standardbibliothek. Es importiert weder Policy noch Collector, Observer,
Runtime, JAX, SDK oder Authmodule. Ohne `--analyze` ist sein vorgesehener Default
deaktiviert. Auch dieser Default wurde in diesem Vorbereitungsschritt nicht
ausgeführt.

Die passende Collector-Komponente ist
`47dfea900c668865ccde4c707f4f4a5cf0b669a6`, ihre Fehlerfall-Evidenz
`bf415e7c5f918cd21a7df25dcde99e9030cf6681`, der unabhängige Nachreview
`3124750ce578558bd572e33056afffb4c0ddc689`. Die tatsächliche spätere
Ausführungsrevision wird ausdrücklich als `expected_execution_source` angegeben;
der Analyzer etikettiert eine Komponentenrevision nicht als bereits ausgeführten
Rootvertrag. Die unabhängige historische Oraclequelle ist `2afa9c7`, ihre
Evidenz `2c9979a9fa36d96aaaf9c8ac8f6f307fe31c3a97`. Deren alte Traces wurden
für diese Quellvorbereitung nicht erneut gelesen.

## Explizite Eingaben

Ein später gesondert autorisierter Analyseaufruf benötigt absolute `--inputs`
und `--output`-Pfade, ein noch nicht vorhandenes Outputverzeichnis und
`--analyze`. Eine Vorlage, keine vorhandenen Rawdaten oder Istkosten:

```json
{
  "schema": "o13-four-case-analysis-inputs-v1",
  "expected_execution_source": "<40 lowercase hex of actual execution source>",
  "cases": [
    {"index": 0, "result_path": null, "public_trace_path": null},
    {"index": 1, "result_path": null, "public_trace_path": null},
    {"index": 2, "result_path": null, "public_trace_path": null},
    {"index": 3, "result_path": null, "public_trace_path": null}
  ],
  "root_costs_path": "/absolute/path/to/declared-root-operation-costs.json",
  "binding_path": null,
  "reservation_path": null,
  "runtime_freeze_path": null
}
```

Die letzten drei optionalen Felder inventarisieren ausschließlich die angegebenen
öffentlichen Metadatenbytes. Sie verifizieren keine Authority oder vollständige
Loadingclosure. Keine Pickle-/Simulatorzustände, Authdateien oder Modelltraces
angeben. Kein Dateifinden, Glob oder rekursiver Scan findet statt. Pro explizitem
Pfad wird genau ein Buffer gelesen, gehasht und zum Parsen verwendet; dieselbe
Datei in mehreren Rollen behält denselben Buffer. Maximal64MiB je Datei,
maximal1MiB je Publiczeile und4096 Transitionen. Ein überschrittener Dateirahmen
wird als unlesbar erhalten, ohne einen vollständigen Dateihash vorzutäuschen.

Die feste Zuordnung lautet0=original/796,1=bypass/796,2=bypass/797,
3=original/797; die vollständigen Startnummern sind100001796/100001797.
Beide Starts sind bereits gesehene Entwicklungsstarts. Vier geplante Slots und
zwei Paare bleiben der Nenner. Fehlende Ergebnisse dürfen durch null-Pfade
ausgedrückt werden; doppelte oder fremde Slots sind keine Ersatzfälle.

## Rootkostenansicht und unabhängige deklarierte Ableitung

Die mit Infrastruktur abgestimmte passive Ansicht ist
`o13-root-operation-costs-v1` (Vertragquelle
`ea4b47455510ec63a65b750fe9e5ece703f296c4`). Sie enthält einen ausdrücklichen
Serienstatus und genau vier `cases` mit `index`, `status`, `raw_root_path`,
`raw_root_sha256`, `charged_native_frames`, `observed_native_frames`,
`completed_native_frames`, `uncertain_native_frames_upper_bound` und
`outer_elapsed_seconds`. Jede unbekannte Zahl ist null. Optional `series`
enthält `status`, `raw_root_path`, `raw_root_sha256`, `outer_elapsed_seconds`.
Es werden hier keine Beispielzahlen als tatsächlich verbrauchte Kosten ausgegeben.

Je `raw_root_path` wird ein Receipt `o13-root-case-cost-v1` mit exakt passendem
`index`/`source_commit`, `status`, `adapter_launch_attempted`, separaten
`adapter_exit_code`/`collector_exit_code`, `authority_sha256`, `accounting` und
`outer_elapsed_seconds` erwartet. Seine `raw`-Rollen sind exakt `outer`, `result`,
`progress`, `stdout_ack`; jede Rolle ist null oder `{path, sha256, bytes}`.
`stdout_ack` meint genau das einzelne abschließende Collector-JSON aus
`print(result)`, keinen heuristisch gesuchten Ausschnitt eines Streams. Der
gehashte Sonderfall exakt0Bytes bedeutet fehlendes ACK; nichtleere ungültige
Ausgabe, auch nur Whitespace, bleibt ein Fehler. Das berücksichtigt die tatsächliche
Outer-Producergrenze, die auch bei fehlgeschlagenem Collector stdout.txt anlegt.
Es behauptet keinen solchen Fehler in neuen Nativedaten. Der
Vier-Slot-Status muss denselben Receiptstatus erhalten. `authority_sha256` bleibt
eine deklarierte Referenz; der Analyzer liest oder erteilt keine Authority.

Das mit Root/Infrastruktur abgestimmte minimale Mapping lautet:

- `unstarted-no-launch`: deklarierter Rootkontrollfluss ohne Launchversuch,
  beide Exitcodes null, alle vier Rawrollen null; alle Framefelder0. Das ist
  keine unabhängige OS-Abwesenheitsprüfung.
- `started-verified-prefix`: Root meldet Launchversuch; gehashte Progressbytes
  sind vollständig newline-terminiertes JSONL mit exakt alternierenden
  `before_step`/`after_step`-Records, Decisions ab0 ohne Lücken, vorherigem
  bestätigtem Zähler und max4Admission sowie anschließendem Zuwachs1..4. Nur
  das letzte `before_step` darf offen bleiben. RawOuter muss bekannte leere
  Prozessgruppe, keine verbleibenden Mitglieder, dieselbe Leafsource und exakt
  den Fall in `--execute-case` melden. Optional vorhandene Result-/ACK-Bytes
  müssen Identität, Quelle und Zähler bestätigen, ACK außerdem genau den
  Resulthash und alle Resultfelder außer dem nach Writerreturn aktualisierten
  `reporting_status`. Ein deklarierter Lesefehler optionaler Bytes ist keine
  Abwesenheitsannahme. Die Zahl
  vollständig bestätigter `after_step`-Frames ist observed=completed; pending
  ist0 oder4, charge=bestätigter Präfix+pending, insgesamt<=16384.
- `started-unverifiable`: nach Root-gemeldetem Start konservativ charge16384,
  observed/completed null, uncertainty16384. Teilweise lesbare Dateien stufen
  diesen erklärten Sicherheitszustand nicht automatisch hoch. Ein als verified
  deklarierter Receipt ohne erforderliche Chronologie/Closure/Bytekonsistenz ist
  dagegen ausdrücklich widersprüchlich und nicht erfolgreich verifiziert.

Der Analyzer rechnet diese deklarierte Regel unabhängig aus den gleichen
gehashten Rawbuffers nach und vergleicht alle vier Felder sowohl mit
`receipt.accounting` als auch mit der passiven Ansicht. Er behält Ableitung,
Erklärungs-/Bytefehler und deklarierte Werte im JSON; widersprüchliche gültige
Kosten werden nicht behauptet. Ein Root-gemeldeter Kontrollfluss oder eine
Kernelidentität wird dadurch nicht unabhängig bewiesen. Die tatsächliche
Rootvorbereitung muss diese äußeren Fakten weiterhin selbst belegen.

`collector_exit_code` wird mit `raw.outer.evaluator_exit_code` verglichen;
`adapter_exit_code` ist eine andere Dimension. Ein späterer Adapterfehler kann
bekannte Gameplaykosten erhalten. Outerzeit wird ausschließlich aus den
gehashten `raw.outer.elapsed_seconds` nachgerechnet. Die übrigen bekannten
Outerfelder bleiben sichtbar. Leafprefix und Rootcharge werden nicht doppelt
addiert; abweichende beobachtete Zähler bleiben sichtbar.

Konkrete Producerquelle ist `4fe4f057041c8674c467ce89eff8f106631c0fb9`
(`cost_receipt.py`, zuvor unverändert in `e2eba425b165092d22859161b537c0db0c2a0f86`).
Die Serienraw-Datei besitzt kanonisch `elapsed_seconds`; daraus übernimmt die
Ansicht `series.outer_elapsed_seconds`. Auch dieses Feld bleibt vor echten
Receipts ein Quellenvertrag, keine bereits gemessene Dauer.

Für Root bleibt die besprochene konservative Abrechnung maßgeblich: bestätigter
durabler Präfix plus möglicher pending Repeat bis4Frames; gestarteter Fall mit
unaufklärbaren Kosten höchstens16384 konservativ und Unsicherheit ausdrücklich;
null Kosten nur bei belegtem NoLaunch. Der Analyzer erzeugt keinen solchen Beleg.
Ungebundene/ungültige Zahlen bleiben unbekannt. Er weist bekannte Teilsummen
neben unbekannten Slots aus und nennt nur bei vier bekannten Werten eine
vollständige Fallsumme. Ohne echten Serienreceipt ist die Summe der Falldauern
keine äußere Gesamtdauer. Alle Zeiten enthalten Setup/JIT/Reporting/Closure und
werden nicht als kausale Skill-CPU-Zeit interpretiert.

## Auswertungsregeln und Dateien

`ANALYSIS.json` erhält Rawpfade/-größen/-hashes, Fallidentität und
Collectorverification, Gameplay-/Technik-/Reporting-/Cleanupdimensionen,
Returneligibilitygründe, öffentlichen Evidenzumfang, rekonstruierte Fenster,
Paarmissingness, erste Public-/Aktionsabweichung und Rootkostendimensionen.
`TABLES.md` und `PUBLIC_WINDOWS.md` sind lesbare Ableitungen daraus;
`MANIFEST.json` bindet die drei erzeugten Dateien.

Ein endlicher vollständiger natürlicher Return oder exakter4096Decision/
16384Frame-Horizonreturn bleibt bei passender Identität zulässig. Der volle
Return muss dem bestätigten Präfixreturn entsprechen und darf keinen pending
Effekt haben. Ein späterer Cleanup-/Reportingfehler löscht bestätigtes gültiges
Gameplay nicht. Operative Präfixe füllen keinen vollständigen Return. Bei einem
unvollständigen Paar bleibt dessen Delta null; der Mittelwert ist nur bei beiden
vollständigen Paaren definiert. Kein Available-case-, Präfix- oder Natural-only-
Fallback wird eingeführt. Widersprüchliche vollständig vorhandene Trace-/Result-
Zähler, Rewards oder Endklassen werden ausdrücklich ausgewiesen.

Publicdaten werden unabhängig rekonstruiert: ursprüngliche Player-Frühreturn-/
Lives-/Surface-/Cachefolge, Trigger6/O2<10, höchstens256 tatsächliche
Afterzustände, Livesabfall vor scheinbarem Erfolg, N/A bei fehlendem sichtbarem
Player/Patrol, vereinbarter öffentlicher AABB-Abstand ohne Zusatzbedingung.
Rohereignisse, ihre Überlappungsgruppen und Reichweitenzählungen bleiben
verschachtelte Beobachtungen. Nach erster Trajektorienabweichung werden eigene
Trajektorien beschrieben, keine identischen Gegenfaktualzustände.

Ein beschädigter Publicstream kann einen validierten Prefix für deskriptive
Fenster behalten; seine Fehler und Zensur bleiben sichtbar. Fehlender Publictrace
allein erfindet keinen Return und löscht einen anderweitig bestätigten gültigen
Return nicht. Gleiche, schlechtere oder nicht aktivierte Ergebnisse sind zulässig.
Keine Seed-/Horizont-/Policyänderung oder nachträgliche Fallauswahl folgt daraus.

## Genau drei vorbereitete synthetische Prüfgruppen

Diese genau drei Gruppen sind in `qualify_synthetic.py` **als Quelle implementiert,
noch nicht ausgeführt**. Root prüft zunächst den finalen Quellpin und signalisiert
einen eventuellen einmaligen Lauf separat. Das ist kein Nativeauftrag.

Der Qualifier ist ebenfalls standardmäßig deaktiviert. Ein später freigegebener
Aufruf benötigt `--qualify --source-pin <exakter sauberer Commit> --output <neuer
absoluter Pfad>`. Er prüft ausschließlich Git-Metadaten der Quelle, führt exakt
den gehashten Analyzerbuffer aus und nutzt selbst erzeugte kleine Public-/JSON-
Fixtures. Keine Policy-/Collector-/Observer-/Runtimeimports, Codex-/Provider-CLI,
SDKs, Auth oder Registryzugriffe. Er enthält keine neue Gameplaymessung. Fehler
nach Outputanlage bleiben mit Traceback und tatsächlichen Gruppenzählern erhalten;
der Quellpin und beide Skriptbytes werden abschließend erneut geprüft.

1. **Feste vier Slots und zwei Paare:** vollständiger Null-/Negativbefund;
   fehlender Fall und operativer hoher Präfixreturn füllen weder Paar noch
   Primärmittelwert; bestätigter Return mit nachgelagertem Reporting-/Cleanupfehler
   bleibt erhalten. Falsche/doppelte Identität und kurzer Guard bleiben ungültig.
   Positiver Decisionwiderspruch trotz gleicher Framesumme (1Decision/2Frames im
   Result gegenüber2Transitionen/je1Frame im Trace) und echter Traceendpunkt bei
   anderer Länge bleiben ungültig; ein kurzer offener Publicprefix bleibt eine
   Berichtsgrenze.
2. **Unabhängige öffentliche Goldenfälle:** kleine von Hand festgelegte Inputs
   für Player-Frühreturn, Livesreset/Bonus-dann-Loss, Success/Loss-Präzedenz,
   Aktivierung und256er-Grenze, signierte negative HUDscalars gemäß gewählter
   Projektion, fehlenden Player/Patrol und sichtbaren AABB-Gap.
   Erste Aktions-/Publicabweichung direkt erwarten; nach Abweichung eigene
   Fenster. Keine Policy-/Observerimporte und kein Offline-Replay als Nutzen.
3. **Evidenz und Betriebskosten:** explizite Rawbuffer/-hashes, beschädigter
   gzip-Prefix, Rootzeitabweichung, strictProgress mit/ohne pending und falscher
   Chronologie, Receipt-/Viewabweichung, optionale Result-/ACK-Konsistenz,
   Collector0gegenAdapter1 als getrennte Dimensionen, vier unbekannte Slots
   gegenüber erklärten NoLaunch-Nullen/konservativem gestarteten Ceiling, klare
   Teilsumme statt Gesamtsumme.
   Deaktivierter Default liest keine Daten; vorhandener Output wird nicht
   überschrieben. Nur Metadatenfixtures, keine Authority oder echten Registrywrites.

## Historische Quellenreviewgrenze

Der erste ungetestete Quellpin ist `2d0b34c3e18918142ab521b3b5f3f61bc8e084ef`.
Operations identifizierte dort rein lesend die nicht sourcekompatible
Nichtnegativität der drei HUDscalars und den unvollständigen Decisionvergleich
(`badf8874e76c1d4b1a19e7ec1db67b830fe2e903`). Die vorliegenden engen
Korrekturen sowie die später ausdrücklich geforderte Kostenreceiptableitung
erweitern keine historische Qualifikation: der alte Pin hatte keinen Testlauf.
Keiner dieser Befunde behauptet ein Auftreten in neuen echten Nativedaten.
