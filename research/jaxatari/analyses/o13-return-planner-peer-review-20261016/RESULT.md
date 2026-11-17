# O13: unabhängiger Quellen- und Vorschlagsreview

Geprüft ist ausschließlich der saubere Forschungsstand
`6e0a01cd5f5a20790c0634a8407cb086890cdc1d`, insbesondere dessen
`o13-return-planner-proposal-20261016/`. Der Vorschlag ist eine passende,
umsetzbare Auswahl für den ursprünglichen O13-Auftrag. Er ist noch kein
ausführbarer Vergleich und kein O13-Abschluss. Dieser Review importiert keine
Implementierung und führt weder Policy noch Runtime, Worker, SDK, Modell oder
Spiel aus. Registry, Authority und Reservierungen werden nicht verändert.

## Quellen und Originalkriterium

O13 im ursprünglichen Plan `f17c24c19e6d3a88a705e27da8771bd32818a673`
fordert eine konkrete Frage zu Wiederverwendung, Komposition **oder**
Planungshorizont, ausführbare Fähigkeiten sowie einen kontrollierten Vergleich
mit Reichweite, Kosten und möglichem Nutzen. Ausbleibender Nutzen ist ein
zulässiger Befund. Der historische Learnerplaner und die ausdrücklich vom
Koordinator vorgegebene Current-x-Ablation sind dafür unterschiedliche,
nachvollziehbare Bedingungen. Eine neue Skillbibliothek, unabhängige
Learnerreplikationen, ein Harnesswechsel oder finale Überlegenheit sind keine
zusätzlichen Pflichtgates für diese ausgewählte lokale Frage.

Die acht im Inventar genannten Artefakte stimmen in Größe und SHA256 mit den
vorhandenen Dateien überein. Beide eingefrorenen Originalpolicies sowie
`40786df:.../original_policy.py` haben SHA256 `e21f2876…`; der genaue
`return_position`-Quellabschnitt in Zeilen39–61 hat `7a0fcba3…`. Die damalige
Portfolioentscheidung wählte den höchsten eigenen Refilling-/Abstandsnutzen,
hatte aber Return2430 gegenüber2600 der Baseline. Der Vorschlag erklärt diesen
Unterschied korrekt und behauptet daraus keinen allgemeinen Nutzen.

Der gewählte neue Branch ab `40786dfbf43ae2ceb391d3915a3658a60e769469`
bleibt in der v4.1.2-Familie. Runtime, Projection, Broker, Evaluations,
PolicyProcess und Policyworker sind dort jeweils bytegleich zur angegebenen
Basis `67180a1e0e6458e02dcf59c3c2efeefb858d91ca`. Der historische
20M-Run `be90484e…` ist eine andere Sourceidentität: SOURCE_IDENTITY erklärt
die gezielte Seaquest-Kompatibilität und behauptet gerade keine vollständige
alte Runtimebytegleichheit. Ein Ersatz durch den A3.2-Worker wäre deshalb ein
weiterer Faktor und ist nicht nötig.

Beide komprimierten öffentlichen Traces stimmen mit den deklarierten Hashes
überein. Ein eigener ausschließlich aus Public-JSON und den gelesenen Regeln
abgeleiteter Cache-/Surface-/Lives-Zustand bestätigt die ersten4096
aufeinanderfolgenden Inputs mit exakt8 beziehungsweise9 Aktivierungen:
6/7 Six-diver-Trigger,2/3 Low-oxygen-Trigger und4/5 sichtbaren Patrouillen.
Im zweiten Fall treffen beide Trigger einmal zusammen; ihre Summen sind
deshalb keine zusätzlichen unabhängigen Aufgaben. Das sind rekonstruierte
Methodeneintritte, keine historische private Calltelemetrie. Keine Policy wurde
für diesen Abgleich ausgeführt.

## Zwei konkrete Punkte vor der Implementierung

1. **Alten Collector nicht unverändert übernehmen.**
   `repair_eval.py@40786df`, Zeilen245–255, wirft den ursprünglichen Fehler
   erneut, ruft danach aber `worker.close()` und schließlich exklusives
   `result.json`-Open/Write/Flush/Fsync ohne Fehlererhaltung auf. Ein Fehler
   dieser Cleanup-/Reportingoperationen kann den Primärfehler überdecken.
   Scheitert nur Cleanup nach erfolgreichem Gameplay, kann das geschriebene
   Result außerdem weiter `technical_status=completed` ohne eine zusätzliche
   Cleanup-/Closurefehlermeldung enthalten. Im neuen Collector müssen die
   ursprüngliche Exception und zusätzliche Cleanup-/Reportingfehler getrennt
   erhalten bleiben. Bestätigter vollständiger Return darf dabei erhalten
   bleiben; er belegt keinen erfolgreichen Shutdown. Ein unbekannt lebender
   eigener Worker erlaubt keinen Folgecase. `before_step` ohne bestätigtes
   Ergebnis bleibt als unsichere Wirkung mit bekanntem Präfix und höchstens
   einem ausstehenden Repeat sichtbar, ohne Nullkosten-, Rollback- oder
   automatischen Retryclaim. Dies ist eine enge Änderung des neuen
   Diagnosecollectors, kein Auftrag für einen Common-/Workerport.

2. **AST-Fingerprint mit Erzeugungsprovenienz versehen.**
   Das Inventarfeld `normalized_ast_sha256=99589a59…` entspricht tatsächlich
   `ast.dump(FunctionDef, include_attributes=False)` als UTF-8 ohne terminales
   LF unter Python3.14.7. Dieselbe Serialisierung unter dem ausgewählten
   Python3.12.14 ergibt `58dcfda8…`. Die erste lesende Kontrollassertion dieses
   Reviews bemerkte genau diesen Unterschied; die anschließende getrennte
   Metadatenlesung bestätigt beide Versionen. Das ist kein Policy- oder
   Runtimefehler. Pythonversion und Serialisierung müssen bezeichnet werden;
   für die spätere Ausführung sind exakte Quellbytes und der Bytevergleich
   außerhalb des Methodenrumpfs die geeignete stabile Identitätsbasis. Der
   unabhängig bestätigte Quellsegmenthash `7a0fcba3…` bleibt unverändert.

## Kleinster anschließender Vorbereitungsauftrag

Ein neuer isolierter Branch `work/seaquest-return-skill-20261016` kann direkt
ab40786df ansetzen. Nur ein neues Diagnoseverzeichnis anlegen: die bytegleiche
Originalpolicy, die aus ihr abgeleitete Current-x-Policy, ein öffentlicher
Return-Observer, der angepasste Collector/Verifier und der deklarierte
Fall-/Budgetvertrag. Runtime, Projection, Broker, Worker und ursprüngliche
O14-Artefakte bleiben unverändert. Die Ablation ersetzt ausschließlich den
Rumpf von `return_position` durch `return x`; Signatur, Reset und alle übrigen
Bytes bleiben gleich. Den neuen Quellenstand vor jeder Qualifikation pinnen.

Gezielte reine Prüfungen reichen zunächst: Byte-/Rumpfgrenze beider Policies;
Observer-Roundtrip an den bereits erhaltenen Publicpräfixen und wenigen
Public-Dictionaries zu fehlendem Player, Lives-Abnahme versus Lives-Zuwachs,
Surfacecache/Refillreset, überlappenden und am Fallende begrenzten Fenstern;
Collector-Metadatenfälle für ursprünglichen Fehler plus Cleanup-/Resultwrite-
Fehler, einen ausstehenden Repeat sowie vollständigen gegenüber unvollständigem
Horizont. Dabei keine Policy ausführen und keinen echten Worker oder Runtime
starten. Die vier Fälle, deren Reihenfolge,4096 Decisions/16384 Frames je Fall,
65536 insgesamt sowie120s/Fall und600s/Serie werden im neuen Verifier exakt
gebunden; die alten fest codierten8192/32768/131072- und Fresh-seed-O14-Gates
sind kein passender unveränderter Aufruf.

Der Observer folgt der tatsächlichen Reihenfolge des Originals: fehlender
Player beendet `act` vor HUD-/Lives-Updates; jeder Lives-Wechsel setzt Surface
und Cache zurück; y<=46 leert den Rückkehrcache; y<=46 und Oxygen>=63 beendet
Surface. Rohinputs bleiben erhalten, Rekonstruktion und Warn-/Unklarheitssignale
werden bezeichnet. Ein Refillfenster kann Erfolg, Lebensverlust, Ablauf oder
rechts begrenzte Unvollständigkeit zeigen. Nach der ersten Aktionsabweichung
sind spätere Ereignisse je eigene Trajektorien, keine identischen gepaarten
Gegenfaktualzustände. Beim Patrolabstand während des Auffüllens sind das genaue
öffentliche Geometrie-/Zeitintervall und N/A bei Abwesenheit festzulegen, ohne
zusätzliche Frames zu erzeugen.

Erst danach sind gesonderte Rootprüfung, aktuelle Reservierung der ausdrücklich
wiederverwendeten konsumierten Starts796/797, neue Source-/Python-/Worker-/
Sensor-/Native-/Ladebindung und Authority an der Reihe. Die bisherige
O14-OSqualifikation behält ihre ursprünglichen Bytes und ihren Scope. Dieser
Review erteilt keine Ausführungsfreigabe, fordert keine neue Guard-/Finalserie
und stellt keinen Nutzen oder O13-Abschluss fest.
