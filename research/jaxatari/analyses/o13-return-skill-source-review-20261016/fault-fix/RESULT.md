# O13: enger Nachreview der drei Collectorpfade

Korrigierte Quelle `47dfea900c668865ccde4c707f4f4a5cf0b669a6`, separate
Evidence `bf415e7c5f918cd21a7df25dcde99e9030cf6681`. Gegenstand ist der Diff zur
Erstquelle1834 und die drei in Review7539ead benannten Fehlerpfade. Es gibt aus
diesem engen Nachreview keine weitere erforderliche Korrektur. Die15
Manifestartefakte einschließlich neun Sourcesnapshots und vier roher
Invokations-/Ergebnis-/Logdateien sind byteweise an den kuratierten Gitstand und
die deklarierte Quelle gebunden. Kein eigener Test oder Implementierungsimport.

- **F1 geschlossen:** Leafresultate schreiben stets `next_case_allowed=false`,
  `awaiting_root_commit` und `pending_write_ack`. RAM/Stdout-ACK und Resultdateihash
  entstehen erst nach bestätigtem Writerreturn und Bytereadback. Ein vollständiges
  gültiges JSON nach Writerfehler genügt deshalb keiner Folgefreigabe. Der
  separate Rootreceipt muss erfolgreichen tatsächlichen Childexit, bekannte
  Closure, ACK, exakte Resultbytes und Postfreeze binden. Schemafelder allein
  sind ausdrücklich kein Nachweis realer Rootautorität. Kein weiterer positiver
  Leafmarker verschiebt die ursprüngliche IO-Unklarheit.
- **F2 geschlossen:** Ein Workerclosefehler lässt `technical_status=failed`,
  Cleanup fehlgeschlagen und Closure unbekannt erscheinen; gültiges bestätigtes
  Gameplay/Return bleibt erhalten. Reines Workercleanup wird nicht als vorheriger
  Reportingfehler umgedeutet. Die persistierte Reportingdimension bleibt bis zum
  separat bestätigten ACK pending; die RAMantwort kann danach complete tragen.
- **F3 geschlossen:** `evidence_streams` sichert den Bodyfehler vor dem
  Streamabschluss. Trace und Progress werden auch nach dem ersten Closefehler
  beide versucht; beide Zusatzfehler bleiben erhalten. Das ursprüngliche Objekt
  wird erneut geworfen. Ein alleiniger Closefehler kann seinerseits Primärfehler
  werden, ohne einen früheren Bodyfehler zu ersetzen.

Die neue Qualifikation enthält genau drei Testgruppen und vier kurze
Canned-Collectoraufrufe. Der Afterwritefall schreibt echtes vollständiges JSON,
schließt es erfolgreich und wirft danach den ursprünglichen OSError. Der
gespeicherte Datensatz bleibt ohne Folgefreigabe, der Fallback nennt Fehler/ACK
false und der nächste Runtimefactorycallback wird nicht aufgerufen. Die Gruppe
enthält zusätzlich einen gesunden2-Einheiten-Referenzaufruf mit gültigem Gzip
und zwei JSON-Zeilen, ACK-/Hashreadback und einem ausdrücklich synthetischen
Rootreceipt. Nichtnull-Exit sowie veränderte Resultdateibytes werden abgelehnt.
Der Closefall prüft technische/Cleanup-/Reporting-/Return-Dimensionen. Der
Stepfehlerfall assertiert beide Closeversuche, Originalexception-Identität und
0 bestätigte/4 höchstens ausstehende Canned-Einheiten.

Rawstdout/-stderr und Ergebnisrecord nennen3/3 Gruppen, Exit0, keine geladenen
verbotenen Implementierungsmodule und0 native Frames. Invokation bindet den
ursprünglichen Pythonbinaryhash `30b2a6bf…`. Diese Quelle führte keine echte
Policy, Runtime, Worker, SDK-, Modell-, Auth- oder Registry-/Authorityaktion aus.
Die historischen11 Checks gehören ausschließlich zu1834/67478ec. Sie werden
nicht als erneut bestanden auf47d etikettiert; auch das modifizierte alte
Qualifierfile ist hier kein neuer11er-Lauf.

Observer, Original- und Bypasspolicy sowie sieben ausgewählte Familiendateien
sind gegenüber1834 unverändert. Frage, Starts, Reihenfolge, Budgets und
Own-Trajectory-/Nullnutzenregeln bleiben bestehen. Der akzeptierte lokale
Collectorfix ist weder eine tatsächliche Root-/Loading-/Outerqualifikation noch
der kontrollierte O13-Nutzen-/Kostenvergleich. Root erstellt diese gesonderte
Ausführungsvorbereitung; dieser Review erteilt keine Freigabe und schließt O13
nicht. Kein universelles Filesystem-/Powerlossversprechen wird abgeleitet.
