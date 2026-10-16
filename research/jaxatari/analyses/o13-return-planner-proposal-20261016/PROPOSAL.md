# O13: vorhandenen Seaquest-Rückkehrplaner kontrolliert wiederverwenden

Dies ist eine Quellenwahl und ein Versuchsvorschlag, keine Ausführungsfreigabe.
Keine neue Policy, Runtime, Reservierung, Authority oder Spielwirkung wurde
erzeugt. Das ursprüngliche O13-Ziel bleibt ausführbare Wiederverwendung mit
kontrolliertem Vergleich von Reichweite, Kosten und möglichem Nutzen.

## Eine konkrete Frage

Hilft der tatsächlich vom ursprünglichen Learner geschriebene
`return_position`-Planer bei wiederholter Rückkehr wegen Sauerstoffmangel oder
sechs eingesammelter Taucher gegenüber Rückkehr auf der aktuellen x-Position,
wenn der übrige Controller unverändert bleibt?

Die Fähigkeit berechnet eine Rückkehrspalte aus öffentlicher Player-Geometrie,
OxygenBar, CollectedDivers, SurfaceSubmarine und eigener beobachtungsbasierter
Patrolbewegung. Die übrige Originalpolicy verbindet diese Spaltenwahl bereits
mit Ausweichen, Auftauchen, Auffüllen und erneutem Taucher-/Gegnersuchen. Es ist
keine neue Hierarchie oder Skillsammlung nötig. Die Frage betrifft diesen
vorhandenen Baustein in mehreren Aktivierungen und Eingangsbedingungen.

## Herkunft und Auswahl

Gewählt wird die eingefrorene Originalpolicy des Learners
`jaxatari-seaquest-v412-20m-gpt61-sol-xhigh-20261005-01`, SHA256
`e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3`.
Die Methode steht in Zeilen39–61; ihr exakter AST-Quellabschnitt hat SHA256
`7a0fcba3a2e8044deebd34888da4e92463091c1fc15d09406eba011d62f336c9`.
Normativ sind diese exakten UTF-8-Quellbytes und der vollständige Policyhash.
Der zusätzlich im Inventar erhaltene normalisierte AST-Hash ist ein historischer,
nicht portabel qualifizierter Fingerprint: Pythonversion und Dumpserialisierung
wurden bei seiner ursprünglichen Erfassung nicht mitgebunden. Eine passende
spätere AST-Reproduktion belegt diese ursprüngliche Provenienz nicht. Für die
Ablation gelten deshalb der exakte Methodenabschnitt und unveränderte Bytes
außerhalb seines Rumpfs, keine Pythonversionsübergreifende AST-Hashgleichheit.
Historischer Runtimequellstand ist `be90484e938eb777130187f98a511dff1381f9e3`.
Das ist Learnerprovenienz, keine neue unabhängige Entdeckung durch diesen
Koordinationskontext.

Im selben Learner-Capsule liegen `experiment_return.py` und
`decision_return.json` mit einem damaligen Patrolfall und vier150-Decision-
Handlungsoptionen. Die gespeicherte Utility ist ein Refilling-/Abstandsmaß;
die lokal beste Utility ging mit niedrigerem Return als die Baseline einher.
Diese Artefakte begründen die Bausteinwahl und sind kein globaler Nutzenbeweis.
Der Snapshot des Bundlers `policy_bundle.py` ist Harness-Infrastruktur und
wird nicht als vom Learner entdeckte Fähigkeit bezeichnet.

KingKong-Rep1 besitzt ebenfalls Bombtracking, Sprung- und Leitersicherheitscode
sowie eigene Farm-/Positionsvarianten. Sein eingefrorenes `farming=True` macht
eine Leiterkomposition aber zu einem zusätzlichen Taskwechsel. Der vorhandene
DonkeyKong-`route_driver.py` ist ein Environment-Script mit festem Start und
Routeparametern, keine direkt einsetzbare Policy. Deshalb wird für diesen einen
Schritt Seaquest gewählt. Die späteren Shark-/Quantisierungsreparaturen werden
nicht beigemischt.

## Genau zwei Bedingungen und vier Fälle

| Arm | Verhalten |
|---|---|
| original | Exakt die eingefrorene Originalpolicy einschließlich unverändertem `return_position` |
| bypass | Dieselbe Policy; ausschließlich der Methodenrumpf von `return_position` wird durch Rückgabe des aktuellen x ersetzt |

Die Ablation ist vom Koordinator vorgegeben. Vor einer Ausführung muss der
Quelldiff zeigen, dass alle Bytes außerhalb dieses Methodenrumpfs gleich
bleiben; weder Schwellen noch Tracker, Schießen, Zielwahl, Reset oder RNG werden
nachgebessert. Beide Arme bleiben beobachtungsabhängig und laufen geschlossen
durch denselben PolicyProcess/Seatbelt-Worker. Es gibt kein Actionreplay.

Vorab fest sind die bereits verbrauchten Entwicklungsstarts100001796 und
100001797 aus dem O14-Test. Reihenfolge: original796, bypass796, bypass797,
original797. Ihre Verwendung ist ein ausdrücklich später neu zu reservierender
Entwicklungsvergleich, keine frische/unbekannte Evaluation. Guards und Finals
werden nicht aufgerufen. Gemeinsame Horizonte:4096 Entscheidungen und16384
native Frames je Fall; insgesamt höchstens65536. Natürliches Game-over beendet
den Fall früher, ohne Neustart oder Auffüllen. Vorgeschlagene operative
Sicherungsgrenzen sind120s/Fall und600s gesamt; sie erweitern keinen Horizont.

Die beiden alten Originaltraces enthalten in ihren ersten4096 Entscheidungen
acht beziehungsweise neun aus den Originalregeln rekonstruierte
Planeraktivierungen, beide Triggerarten und vier beziehungsweise fünf
Aktivierungen mit sichtbarem Patrol. Das begründet den festen kleinen Horizont.
Es sind Source-/Publictrace-Ableitungen, keine damals protokollierten privaten
Methodencalls und kein neuer Gameplayvergleich. Frühe gleiche Bedrohungen
werden nicht als unabhängige Replikationen gezählt.

## Beobachtbare Aktivierung, Erfolg und Grenzen

Der öffentliche Beobachter folgt dem unveränderten Surface-/Return-Cache und
Life-Change-Reset der Originalpolicy. Aktivierung heißt: Player sichtbar,
y>46, Surface-Auftrag aktiv und noch keine Rückkehrspalte gesetzt. Die beiden
Trigger `carried==6` und `oxygen<10` werden als getrennte Boolfelder erhalten,
auch wenn beide zutreffen. Inputs, Patrolpräsenz, Zeitpunkt und Episodenindex
werden aus der öffentlichen Folge protokolliert. Rekonstruierte Aktivierungen
werden als solche bezeichnet; der normale Worker gibt nur Aktionen zurück.

Ein vorab festes Beobachtungsfenster von höchstens256 Entscheidungen je
Aktivierung liegt vollständig im ohnehin ausgeführten Fall und erzeugt keine
zusätzlichen Frames. Erfolg: danach y<=46, OxygenBar>=63 und CollectedDivers=0
vor einem öffentlichen Lebensverlust. Lives-Abnahme ist ein Fehlfall; Player-
Verschwinden wird als eigenes öffentliches Warn-/Unklarheitssignal erhalten.
Ein bloßer Lives-Zuwachs gilt nicht als Verlust. Wiederaufrufe/überlappende
Fenster innerhalb desselben Rückkehrvorgangs werden nicht als unabhängige
Aufgaben gezählt. Fenster am Fallende bleiben rechts begrenzt/unvollständig,
technische Fehler gesondert; keine Erfolgsergänzung durch spätere Simulation.

Zusätzlich werden erfolgreiche Auffüllungen, Lebensverluste und der kleinste
öffentliche horizontale Patrolabstand während des Auffüllens beschrieben;
Patrolabwesenheit ist N/A. Die erste Aktionsabweichung wird auf einem bis dahin
identischen öffentlichen Präfix lokalisiert. Nach der Abweichung beschreiben
die Aktivierungen die eigenen Trajektorien, keine gepaarten identischen
Gegenfaktualzustände. Es gibt keine versteckten IDs, Velocity oder Nativezustände
als Policyinput und keinen neuen Worker-Metadatenkanal.

Primär werden beide gepaarten vollständigen begrenzten Returns, deren Differenz
und natürliches Ende versus voller Horizont berichtet. Technische/operative
Präfixe sind keine vollständigen Returns; fehlen Fälle, bleibt der vollständige
Paar-/Gesamtwert unvollständig. Kosten enthalten alle tatsächlichen Wirkungen,
Obergrenzen und Unsicherheit. Aktivierungen und Episoden sind verschachtelte
Beobachtungen, keine neuen Learner-Replikationen.

Gleicher oder schlechterer Return, keine beobachtete Aktionsänderung,
Nichtaktivierung oder unzureichende relevante Fälle sind gültige Befunde.
Kein Seedtausch, keine Verlängerung, kein Nachoptimieren/Retry. Nullnutzen wird
festgehalten; Nichterreichen der relevanten Fähigkeit begrenzt die Antwort.
Erfolg stützt höchstens lokale Wiederverwendung dieser einen historischen
Fähigkeit. Es folgt kein Lern-, Architektur-, Generalisierungs- oder
Gesamtleistungsanspruch.

## Passende Basis und kleinster nächster Source-Schritt

Vorgeschlagen ist ein neuer isolierter Branch ab Seaquest-Reparaturquelle
`40786dfbf43ae2ceb391d3915a3658a60e769469` auf ihrer v4.1.2-Familienbasis
`67180a1e0e6458e02dcf59c3c2efeefb858d91ca`. Dort liegen die identische
Originalpolicy, konkrete Sourceidentitätsbelege und ein passend begrenzter
Seaquest-Public-Collector. Die belegte Seaquest-Projektionskompatibilität zum
alten20M-Run ist keine vollständige Runtimebytegleichheit. Insbesondere ist der
v4.1.2-Worker nicht still durch den A3.2-Foundation-Worker zu ersetzen.

Der kleinste spätere Implementierungsschritt wäre ein eigener Diagnosevertrag
mit zwei Policyidentitäten, der eng begrenzten Methodenablation, obigem
öffentlichem Beobachter und vier festen Fällen. Runtime/Broker/Projection/
Nativegame und alle anderen Policyteile bleiben auf der gewählten Familie.
Der bisherige O14-Sharkindikator wird nicht als Rückkehrindikator umetikettiert.
Kein A3.2-/Pi-/O17-/O18-Port und kein neues Capsule-Skillframework.

Der vorhandene Collector ist nur eine passende Übernahmebasis. Sein
`repair_eval.py@40786df` kann in `finally` einen ursprünglichen Fehler durch
`worker.close()` oder Result-Open/Write/Flush/Fsync überdecken; nach bestätigtem
Gameplay fehlen zudem eigene Cleanup-/Reporting-/Closure-Fehlerdimensionen.
Der neue Collector muss den ersten Gameplay-/Policy-/Kontrollfehler als
Primärfehler erhalten und weitere Cleanup- und Reportingfehler separat sammeln.
Bestätigte Frames, Entscheidungen und Returns sowie ein ausstehender Step mit
konservativer Wirkungsobergrenze bleiben erhalten. Ein bestätigter vollständiger
Gameplayreturn bleibt bei einem nachgelagerten Reporting-/Cleanupfehler gültig;
er allein belegt keinen erfolgreichen Prozessabschluss. Unbestätigte Präfixe
werden nicht zu vollständigen Returns, und unbekannte Workerclosure verhindert
den nächsten Fall. Ein Result-Schreibfehler bleibt über den separaten äußeren
Fehler-/Kostenpfad sichtbar, ohne den Primärfehler zu ersetzen. Dies sind noch
umzusetzende und getrennt zu prüfende Collectorregeln, keine Qualifikation des
alten Collectors oder Änderung an Common-/Worker-/Runtimecode.

Erst ein eigener Quellpin und konkrete Source-/Policy-/Python-/Worker-/Sensor-/
Native-/Ladebindung erlauben Root die Prüfung des neuen Versuchs. Root gleicht
danach kanonischen Mainledger und aktuelle Registry ab, erklärt die zwei
Startwiederverwendungen, reserviert und entscheidet gesondert über Authority.
Alte O14-Freeze-/OS-Belege behalten ihren historischen Umfang. Dieser Vorschlag
führt keine dieser Aktionen aus; ursprüngliches Seaquest-Repository und Guards
bleiben unberührt.
