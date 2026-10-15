# Lokale Werkzeuge für Replay, deterministische Auswertung und eigene Fähigkeiten

Stand: 15. Oktober 2026. Koordinator-/Entwicklungsarbeit, kein unabhängiger Discovery-Kontext. Aktuelle Nutzersteuerung: nur lokale Tests, keine neuen Modell-Learner oder externen Providerrequests. Es wurden hier keine Simulatorframes ausgeführt und keine Seeds reserviert. Die Werkzeuge sind vorbereitet; drei tatsächliche native Worker sind jetzt mit synthetischen öffentlichen Eingaben qualifiziert. Das schließt die wissenschaftlichen Ziele O08/O09/O13 nicht ab.

## O08: eingefrorene Policy gegen eingefrorenes Replay

`replay_diagnosis.py` erzeugt standardmäßig nur einen Vorschlag: eine vorab ausgewählte Policy nimmt eine Referenzfolge bis 8.192 nativen Frames auf; vier ausdrücklich erklärte Teststarts werden danach mit Policy und Replay bis zum selben Horizont geprüft. Höchstens 73.728 Frames einschließlich Referenzgewinnung. Reihenfolge, Starts, NOOP-Padding nach früher Referenztermination und Ressourcen werden vorab erklärt. Die Replaydatei muss vor jedem Teststart persistiert werden; sie wird nicht nach Ergebnisansicht nachgebessert.

Beide Steuerungen benutzen denselben eingefrorenen nativen `PolicyProcess` mit Seatbelt-Isolation und denselben öffentlichen Beobachtungsweg. Policy, Process, Worker und tatsächlicher Pythoninterpreter sind gehasht. Der Rootnachweis bindet die vor Ausführung geprüfte Runtime/Broker-/Isolationidentität, während der öffentliche Runner keine laufende Betriebssystemgarantie aus seiner Receiptdatei ableitet. Fälle und unklare Toolwirkungen bleiben im Progressjournal erhalten.

Der tatsächliche Konstruktor der ausgewählten Quelle `ee7fe74` wurde importiert und als `(source: str, *, python=None, timeout=2.0)` geprüft. Beide Arme übergeben denselben zuvor gehashten tatsächlichen Interpreter ausdrücklich mit `python=qualified_python`; der relative Defaultpfad des Source-Worktrees wird nicht benutzt. `O08_INTERPRETER_PIN.json` belegt Sourcehash, Signatur und beide Aufrufstellen bei null Konstruktor-, Simulator- und Provideraufrufen. Das qualifiziert die Schnittstelle, noch keine reale Sandbox-/Controllerausführung.

Die anschließende tatsächliche Workerqualifikation ist in [worker-qualification-20261015/RESULT.json](worker-qualification-20261015/RESULT.json) separat erhalten. Zwei native Seatbelt-Worker führen adaptive Toypolicy und aus ihrer festgelegten Referenzfolge erzeugtes Replay aus. Auf denselben veränderten öffentlichen Toyeingaben sind die Aktionen `[3,4,3,4]` bzw. `[3,3,4,0]`; Padding und Reset sind geprüft. Das belegt diese Programme unter dem tatsächlichen Process-/Worker-/Pythonweg, keine erreichte Spielvariation oder Policyrobustheit. Kein Runtimeimport, Broker, Simulator oder Modell ist beteiligt.

Kritisch verbleibt: relevante wirksame Startvariation zuerst belegen; eine Policy ohne Auswahl nach Testresultaten bestimmen; konkrete qualifizierte Capsule/Runtime und Sandboxroute pinnen; Rootlaufvertrag, Ledgerprüfung und frische Reservierung. Das Referenzstart-Replay ist ein Reproduktionskontrollfall und kein ungesehener Robustheitstest. Ohne Variation bleibt ein Generalisierungsvergleich offen. Ein solcher Diagnosevergleich untersucht einen vorhandenen Controller, keine unabhängigen Learner und keinen Architekturvorteil.

## O09: neue deklarierte Cache-/Foldrevision

`deterministic_cache.py` ist eine vorbereitete Primitive, noch nicht in Broker oder Capsule integriert. Kandidatenbasis für eine eigene Revision ist die saubere A3.2-Pilotquelle `ee7fe749692107f20bfc4d3956f57666a991fa70`. Historische Laufverträge und Ergebnisse werden nicht geändert. Kangaroo ist der erste Gegenstand einer begrenzten Fixed-start-Frage; die laufende Root-O07-Diagnose allein liefert keinen vollständigen Cacheäquivalenzbeweis.

Ein Cacheeintrag benötigt die vom vertrauenswürdigen Broker abgeleitete Identität: Policy-, Source-, Runtime-, Evaluator-, Projektions- und Aktionsmappinghashes, Repeat/Sticky/Startaktionen, Horizont, Entscheidungslimit, operative Timeoutgrenze, Endvertrag, effektiver nativer Startzustand samt Zufallsmechanismen und Zugangsbereich. Zusätzlich muss die konkrete Policy deterministisch qualifiziert sein. Endliche öffentliche Tracegleichheit genügt nicht. Nur nach vollständigem nativen Äquivalenzbeweis dürfen verschiedene Seedlabels denselben physischen Schlüssel teilen.

Standardmäßig bleibt Wiederverwendung innerhalb desselben Runs und derselben Variante. Varianten/Runs dürfen ausschließlich ein ausdrücklich vor Ausführung gemeinsam reserviertes Panel teilen; Eigentümer, Seeds, Zugangsbereich und Rootreservierungsnachweis sind gebunden. Öffentliche Entwicklung und private Finals bleiben verschiedene Bereiche. Ein Lookup benötigt bereits beanspruchten Fold/Panelzugang, auch bei Hits. Gleiche Trajektorien sind keine unabhängigen Replikationen.

Es werden nur natürliche Enden oder vollständig erreichte erklärte Horizonte gespeichert. Unvollständige Präfixe, operative Fehler und Timeouts werden abgelehnt. Horizon-, Budget- und Timeoutwerte müssen positiv bzw. endlich sein, Boolwerte gelten nicht als Zahlen; Provenienz muss echte SHA256 enthalten. Einträge sind unveränderlich und integritätsgeprüft. Unterschiedliche Ergebnisse unter gleichem Schlüssel bleiben ein Fehler statt einer Überschreibung.

Root hat inzwischen separat O07 ausgeführt: drei frische Kangaroo-Explorationseeds, zwölf Fälle, tatsächlich 16.764 native Frames. Nach Rootmitteilung sind je Aktionsfolge alle Seeds und Wiederholungen exakt tracegleich: NOOP endet bei 1.416 Frames, Bewegung/Fire bei 1.378, jeweils Return 0 und `game_over`. Zwei reservierte geschützte Seeds blieben unbenutzt. Dies liefert im begrenzten beobachteten Scope keine Startvariation und hält einen Kangaroo-Replay-Generalisierungsvergleich offen. Es ersetzt weder den vollständigen nativen Cachebeweis noch eine Aussage über längere oder andere Aktionsfolgen. Die Root-Evidenz wird separat archiviert; dieses Werkzeugcommit hat selbst keine Frames ausgeführt oder reserviert.

Kritisch verbleibt: vollständigen effektiven Start-/RNG- und Policybeweis auf exakt eingefrorener Runtime erstellen; eine eigene Budget-/Foldrevision mit entweder tatsächlichen Frames oder ausdrücklich äquivalent verrechneten Frames wählen; Lookup, Anspruch, Belastung und Cacheprovenienz im Broker atomar vor Antwort verankern; neue Revision samt öffentlicher Ressourcenbeschreibung qualifizieren. Beide Abrechnungsarten ändern die Kosteninterpretation und dürfen nicht ungeplant in den Journalvergleich eingehen. Kein Finalstart darf als Entwicklungsinformation zurückfließen.

## O13: eigene Fähigkeiten wiederverwenden

`capability_library.py` stellt eine leere Bibliothek je Run bereit. Der Learner kann ausschließlich eigene Driver mit unveränderlichen Versionen/Hashes, eigenen öffentlichen Evidenzverweisen und einem Entscheidungslimit pro Aktivierung registrieren. Fremde Runs bzw. nicht leere Bibliotheken für frische Discovery werden abgelehnt. Evidenzlabels beweisen noch keinen Erfolg.

Eine ausdrücklich angegebene Folge wird in eine geschlossene Policydatei gepackt. Wiederholte Aktivierung setzt Driver zurück; öffentliche Beobachtungen steuern optionale Start-/Abschlussbedingungen, und jede Aktivierung ist begrenzt. Nach dem Plan folgt eine erklärte Fallbackaktion. Finalausführung liest keine Entwicklungsbibliothek oder historischen Artefakte. Das erzeugte Programm muss über den qualifizierten Sandboxworker ausgeführt werden.

`qualify_local_workers.py` hat eine vollständig selbst verfasste synthetische Bibliothek in eine Policy gepackt und diese im dritten tatsächlichen Seatbelt-Worker ausgeführt. Die gespeicherte Aktionsfolge `[0,1,2,4,4,1,0,0]` belegt öffentliche Start-/Abschlussbedingungen, feste Aktivierungsgrenze, Reset bei Wiederverwendung und Fallback nach Planende. Vollreset liefert wieder `[1,2,4]`. Dataclass-Modulregistrierung und ein innerer `make_policy()`-Driver funktionieren im gepackten `Policy()`-Programm. Diese Toybibliothek ist als Entwicklerqualifikation markiert; sie ist keine gelernte Fähigkeit und kein späterer Discoveryinput.

Kritisch verbleibt: eigene Runtime-/Capsulerevision mit garantiert leerem Ausgangszustand erstellen, konkrete innerhalb eines Runs entwickelte Fähigkeiten und ihren Wiederverwendungsnutzen untersuchen. Die qualifizierten Toyprogramme ersetzen weder das Einbinden in eine neue Capsule noch eine wissenschaftliche Nutzenevaluation. Dieser Faktor wird separat vom Journal-Instruktionspilot deklariert. Es werden keine Koordinatorfähigkeiten, historischen Spielpläne oder Policies als ungeplanter Coachinput an unabhängige Learner geliefert.

Vor dem erfolgreichen lokalen Workerstart lehnte der Bytegate einen irrtümlich aus der älteren Seaquestquelle übernommenen Workerpin ab, noch vor Modulimport oder Workerstart. [WORKER_PREFLIGHT_CORRECTION.json](WORKER_PREFLIGHT_CORRECTION.json) erhält Fehler, Ursache und tatsächlichen A3.2-Workerhash. Die Sourcebytes wurden nicht geändert: Der A3.2-Worker verlangt außen `Policy()` und Integeraktionen; die ältere Seaquestquelle akzeptiert zusätzlich eine Factory und Aktionsnamen. Die getrennten Quellen bleiben getrennt.

Die erfolgreiche Qualifikation ist abgeschlossen und muss nicht routinemäßig wiederholt werden. Bei einer relevanten Source- oder Programmänderung ist der gezielte Aufruf mit einem neuen, noch nicht existierenden Ausgabepfad:

```sh
/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python research/jaxatari/analyses/harness-research-milestone-20261014/qualify_local_workers.py --source-root /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-context-20261014 --output /ABSOLUTER/NEUER/QUALIFIKATIONSPFAD
```

## Gezielte lokale Prüfung und O07-Korrektur

Die lokale Prüfung umfasst 16 Forschungstests und zunächst elf neue Tooltests; nach dem Review wurden die beiden konkreten neuen Sicherheitsfälle gezielt geprüft. Insgesamt enthalten die Dateien jetzt 28 Tests. Authored Toyenvironment/-policies ersetzen in diesen Tests keine echte Simulator-/Sandboxqualifikation. Belegte Mechanismen sind Freeze vor Teststart, harte Framegrenzen, Cacheidentitäts-/Bereichstrennung, deklarierter geteilter Panelzugang, Kosten-/Korruptionsbehandlung sowie begrenzte Wiederverwendung eigener Driver.

Die neue O07-Kapselprüfung erlaubt zusätzlich zu den sechs exakt gehashten öffentlichen Dateien ausschließlich reale operative Verzeichnisse `mailbox/` und `.python-bin/`, ohne Symlinks auch unterhalb dieser Verzeichnisse. Unbekannte Dateien/Verzeichnisse bleiben abgelehnt. Das erhält die vollständige Manifest-/Dateibyteprüfung und akzeptiert den tatsächlich vom Broker/Launcher erzeugten Arbeitszustand. Der gezielte Test akzeptiert diese beiden Verzeichnisse und lehnt einen verschachtelten Symlink sowie einen unbekannten Ordner ab. Der Cache-Reviewtest lehnt Bool-/negative-/unendliche Grenzen, unvollständigen Horizontabschluss und ungültige SHA-Provenienz ab.

Reproduktion der lokalen Tooltests, ohne Simulator oder Provider:

```sh
python3 -m unittest discover -s research/jaxatari/analyses/harness-research-milestone-20261014 -p 'test_local_development_tools.py' -v
python3 research/jaxatari/analyses/harness-research-milestone-20261014/replay_diagnosis.py
python3 research/jaxatari/analyses/harness-research-milestone-20261014/deterministic_cache.py
python3 research/jaxatari/analyses/harness-research-milestone-20261014/capability_library.py
```
