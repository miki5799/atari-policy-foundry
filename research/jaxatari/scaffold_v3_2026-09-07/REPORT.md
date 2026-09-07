# JAXAtari Scaffold v2 und v3

Abgeschlossen am 7. September 2026. Implementierung auf **`jaxatari-scaffold-v3`**,
Commit **`d5c586a`**; vereinfachte Implementierung **`ff3890d`**, aufbauend
auf **`jaxatari-scaffold-v2@0a4315b`**. Main enthält ausschließlich diesen Bericht,
Koordinationsverweise und die Diagnoseabrechnung; die Implementierung bleibt auf
ihrem eigenen Branch. Bestehende Lernläufe und Spielworktrees wurden nicht verändert.

Ursprünglicher v3-Abschluss: `093297b` / Implementierung `fa4b132`; die folgende
Vereinfachung ersetzt dessen doppelte Experimentierwege. Originale v2- und v3-
Prüfberichte bleiben erhalten.

**Ergebnis:** umfangreichere Manuals, ein kurzes ausgewogenes Briefing und ein
programmierbarer öffentlicher Experimentierzugang. Keine vorgefertigten
Diagnoseverfahren, historischen Policies, gelernten Mechaniknotizen oder
privilegierten Zustandszugriffe wurden hinzugefügt. Kein Learner wurde gestartet.

## 0. Vereinfachung nach dem Architekturreview

**Ein Experimentierweg und eine Checkpoint-Verwaltung.** `lab.py evaluate/probe`
verwenden jetzt dieselben Sitzungen, Schritte, Historien und Checkpoints wie
`Environment`. Entfernt wurden die parallele native Handle-Verwaltung, automatische
Checkpoint-Verfallsregeln und fest ausgewählte Todes-/Belohnungsfenster. Der Learner
setzt Checkpoints und definiert Ereignisse selbst. Die isolierte Prüfung einer
final geeigneten Policy bleibt erhalten.

**Weniger Verwaltung, besserer Historienzugriff.** Historien haben einen Index nach
Zweig und Schritt. Verzweigungen teilen ihre Vorgeschichte; jede Checkpointhistorie
hat einen unveränderlichen Endpunkt. Die separate Verwaltung von Historienansichten
und ihr 16.384-Limit entfallen. Beim Lesen wird nicht wiederholt vom Episodenende
zurückgelaufen. SQLite bündelt 256 Zeilen pro Transaktion; Verzweigungsdaten und
Zeilen werden gemeinsam gespeichert. Das ist weiterhin eine einfache lokale
Datenbank, kein zusätzlicher Dienst.

**Kleinere dauerhafte Logs.** Keine Reservierungs- oder Abschlussmeldung pro
Einzelschritt, keine aufbewahrten erfolgreichen RPC-Hüllen. Erhalten bleiben:
Laufkonfiguration, Eingabe-/Quellhashes, einmalig gespeicherte geprüfte Policy-
Versionen, knappe Versuchsergebnisse, Fehler, Budget, finale Policy/MEMORY/Bericht
sowie Evaluationsdaten. Der vollständige Learnerverlauf und die öffentlichen
Historien werden beim Abschluss verlustfrei komprimiert. Ein Freeze verweist per
Hash auf genau ein vollständiges Laufzeitmanifest. Historische Prüfkopien und
fremde Forschungsskripte werden nicht mehr in dieses Manifest aufgenommen.
Bestehende historische Logs wurden nicht gelöscht.

**Die verbleibenden Dateien haben konkrete Aufgaben:**

| Baustein | Dateien | Zweck |
|---|---|---|
| Öffentlicher Zugang | `environment.py`, `lab.py` | Eigene Experimente/Controller im Learner; Transport und kleine CLI |
| Laufsteuerung | `supervisor.py`, `broker.py`, `experiments.py` | Learner-Lebenszyklus, ein Ausführungspfad, Budget, Checkpoints/Historie, Freeze/Evaluation |
| Umgebung | `runtime.py`, `projection.py` | JAX, feste Wrapperregeln, öffentliche Beobachtung |
| Isolation | `learner_runtime.py`, `policy_process.py`, `policy_worker.py` | Getestete Trennung von Learner, Policy und privaten Simulatordaten |

Es bleibt bei **zehn Produktionsdateien**, mit **1.691 statt 1.746 Zeilen** gegenüber
`093297b`. Das ist keine Halbierung des Codes: Die doppelte Logik wurde entfernt,
aber indizierte Historien und verlässliche Archivierung benötigen ebenfalls Code.
Die getrennten, geprüften Isolationsmodule wurden bewusst nicht zusammengezogen.
Es wurde keine Diagnosebibliothek oder zusätzliche Controllerarchitektur ergänzt.

**Prüfung:** 42 unterschiedliche Tests bestanden, einschließlich echter isolierter
Policyprozesse und synthetischer Supervisor-Abschlüsse im Erfolgs- und Fehlerfall.
Vier neu exportierte Kapseln bestehen das reale CLI-Profil. Native Regressionen
in Pong, Frostbite, Kangaroo und Montezuma bestanden mit **672 Frames**, je 168,
und **4.200 unveränderten erfassten Dateien**. Quelle `ff3890d`, Reservierung vor
Ausführung auf main `a18d096`, Ergebnisse `d5c586a`. Keine Modellaufrufe, kein Learner,
kein neues Held-out-Panel. [Prüfnachweise und Grenzen](SIMPLIFICATION_RESULT.md).

Der synthetische 20.000-Schritt-Verlauf wird vollständig mit 157 indizierten
Seitenabfragen gelesen. 600 einzelne Schritte erzeugen zwei periodische Commits
und einen abschließenden Flush. Daraus folgt noch kein gemessener JAX-/Learner-
Geschwindigkeitsgewinn. Tiefe Verzweigungen kosten weiterhin Abstammungsabfragen.
Ein harter Prozess-/Hostabbruch kann die letzte uncommittete Historientransaktion
verlieren; ein Wiederstart des Brokers ist nicht vorgesehen. Das vollständige
Transkript kann vor der Abschlusskompression groß werden, eigene Learnerartefakte
haben weiterhin keine harte Gesamtgrößengrenze.

## 1. Was bereits v2 änderte

Die ursprünglichen Änderungen werden ausdrücklich mitgeführt, nicht als v3-Neuerungen
umetikettiert. Implementierungscommit `1bab2c6`, abschließende Korrektur `0a4315b`:

1. **Begrenzte Terminalausgabe.** Standardmäßig kompakte Zusammenfassungen,
   vollständige Ausgabe nur mit `--verbose`. Benannte Ergebnisse und
   Mailboxantworten behalten den vollständigen Inhalt in kompakter JSON-Form.
   Fehlgeschlagene Brokerantworten führen zu einem von null verschiedenen Exitcode.
2. **Geprüfter Learner-Python.** Explizite Auswahl des vorhandenen Python 3.12,
   gehashte Launcher und Tests unter genau dem späteren CLI-Sandboxprofil, bevor
   die Lernuhr startet. Beide Namen `python` und `python3` funktionieren. Kein
   Zugriff auf Simulatorinstallation, private Dateien oder Drittanbieterpakete.
3. **Policy-Vorprüfung ohne Simulationskosten.** Ein wegwerfbarer isolierter
   Worker prüft Syntax, Konstruktor, `act(observation)` und `reset`, bevor Frames
   reserviert werden. Fehlerklassen sind verständlich und geben keine privaten
   Pfade aus. Echte Episoden verwenden anschließend neue Worker. Die Vorprüfung
   kann spätere aktionsabhängige Fehler nicht ausschließen.
4. **Vorher genehmigte Diagnoseoptionen.** Wahlweise Checkpointabstand 1–50 und
   letzte statt erste Ereignisfenster. Diese Optionen waren bereits im
   Kangaroo-Werkzeugstand vorhanden und wurden in v2 übernommen.
5. **Ausgewähltes Spiel prüfen.** Die letzte Korrektur ersetzte den fest
   verdrahteten Pong-Quellpfad in der Supervisor-Vorprüfung durch den tatsächlich
   ausgewählten Spielquellpfad.

V2 änderte weder den generischen RUN-Prompt noch die Beobachtung, Spielmechanik
oder Zufallsregeln. Historischer Nachweis: **22 Tests plus fokussierte Regression,
vier Kapselprofile, null native Frames**. Auch die anfänglich fehlgeschlagenen
Prüfversuche und ihre Korrekturen sind im [übernommenen v2-Bericht](V2_RESULT.md)
enthalten: nicht unterstützte CLI-Option, nicht ausführbarer Venv-Symlink und
falscher Quellpfad in einer Testfixture.

## 2. Manuals und Briefing in v3

Frostbite und Kangaroo erhalten den vollständigen erhaltenen Manualtext ihres
jeweiligen OCAtari-Startcommits; Montezuma erhält den erhaltenen OCAtari-Manualtext.
Die Texte werden nicht mit späteren Mechanikkenntnissen ergänzt. Ein Vorspann
kennzeichnet alle Angaben zu Punkten, Leben, Steuerung und Tipps als **ungeprüfte
Hypothesen für JAXAtari**. Das Laufzeit-Aktionsschema steht separat im Werkzeugvertrag.
Exakte Herkunft und SHA-256: `research/jaxatari/scaffolds/MANUAL_PROVENANCE.json`
auf dem v3-Branch.

**Pong-Ausnahme:** Ein passendes historisches OCAtari-Manual ist nicht vorhanden.
Die bisherige Beschreibung bleibt mit ausdrücklichem Herkunftshinweis erhalten.
Es wird weder ein Originalmanual erfunden noch gleiche Quellenlage behauptet.

Das kurze Briefing nennt kumulativen Return über vollständige Episoden als Hauptziel.
In der Anleitung beschriebener Fortschritt wird mitbedacht und getrennt dokumentiert.
Es fordert einen früh spielenden Controller und erreichbare Experimente zu weiteren
Belohnungsquellen; keine Pflicht, vor dem ersten Controller jede Tabellenzeile
abzuarbeiten. Messinstrumente und Annahmen dürfen hinterfragt werden. Beobachteter
Effekt und vermutete Ursache werden unterschieden. Kein bestimmter Planer,
Suchalgorithmus oder spielbezogener Lösungsweg wird vorgegeben.

## 3. Programmierbarer öffentlicher Zugang

Die Exportkapsel enthält jetzt sieben Dateien, neu `environment.py`. Die Bibliothek
ist les- und veränderbarer Transport-/Lebenszykluscode. Der Broker bleibt Eigentümer
von Simulator, privaten Zuständen, Sensorvertrag und Budget. Eingereichte Python-
Callbacks laufen in der Learner-Kapsel beziehungsweise im isolierten Policyprozess,
niemals direkt im Broker.

| Fähigkeit | Umsetzung |
|---|---|
| Interaktive Umgebung | `Environment.reset`, `observe`, `step`; bis zu 16 unabhängige Sitzungen |
| Adaptive Steuerung | Lokale Policy und Abbruchprädikate; frei gewählte öffentliche Ereignisse |
| Lange Aktionsfolgen | Gestückelter Transport statt der früheren 128-Entscheidungsgrenze |
| Dauerhafte Gegenbeispiele | Benannte explizite Checkpoints, auch nach Probe/Restore; bleiben bei Reset, anderer Evaluation oder geschlossener Sitzung erhalten |
| Verzweigung | Jeder erreichte Zustand kann Ausgangspunkt weiterer Zweige sein |
| Vollständige öffentliche Historie | Komprimiert gespeichert, paginiert abrufbar, beliebige Zeitfenster und Felder; korrekte Abstammung verzweigter Verläufe |
| Eigene Erklärungen | Optionales `explain()` und JSON-Anmerkungen aus dem Learner, keine Simulatorerklärungen |
| Policygedächtnis | Optionale Kopie der Policyinstanz zusammen mit dem Umweltcheckpoint |
| Neue Policy am alten Zustand | Explizit bezeichnetes Konditionieren auf die öffentliche Beobachtungsvorgeschichte |
| Zufallsfortsetzungen | Exaktes Replay standardmäßig; explizit alternative zukünftige Sticky-Ströme |
| Ressourcen | Sämtliche Schritte einschließlich Zweige zählen, Restore erstattet nichts |

Keine Stillstandserkennung, Todesklassifikation, Aktionssuche, Punkteanalyse oder
sonstige generische Diagnosebibliothek wird ausgeliefert. Diese Verfahren kann
jeder Learner selbst schreiben; vorgefertigte Werkzeuge bleiben eine spätere
Versuchsvariation.

`lab.py evaluate/probe` sind jetzt schmale Adapter derselben Engine. Evaluate
liefert kompakte Episodenresultate und vollständige Historienreferenzen; es legt
keine automatischen Checkpoints an. Frühere Trace-/Checkpoint-Strides und die
Event-Retention-Option werden explizit abgelehnt. Ausgewählte Ereignisse und
Snapshots bestimmt der Learner über Python. Bis zu acht Entwicklungsseeds und
das gemeinsame Framebudget ersetzen die separaten Zwei-Seed-/27.000-Schritt-Limits.
`lab.py evaluate` prüft weiterhin im isolierten finalen Policyprozess. Alle Wege
reservieren in Stücken von höchstens 256 Entscheidungen; bereits abgeschlossene
Stücke zählen auch bei späteren Fehlern. Keine Rückzahlung durch Restore.

## 4. Speicher, Gedächtnis und Isolation

- 256 explizite Checkpoints ohne stilles Verwerfen; Freigabe erfolgt ausdrücklich.
  256 MiB komprimierte Historiennutzlast einschließlich pauschal berechneter
  Zweigmetadaten; keine separate Historienansichten-Quote.
  SQLite, fehlgeschlagene Mailboxanfragen und eigene Artefakte benötigen zusätzlichen
  Speicher. Das ist keine harte Obergrenze für alle Dateien eines Lernlaufs.
- Transportstücke: 256 Aktionen beziehungsweise 128 Historienzeilen. Die Bibliothek
  streamt größere Experimente. Für adaptive Stopps wird einzeln geschritten.
- Erfolgreiche Mailboxhüllen werden nach Empfang entfernt, damit nicht zwei
  dauerhafte Dateien je Entscheidung entstehen. Historien bleiben gespeichert;
  fehlgeschlagene und unfertige Anfragen bleiben erhalten.
- Policykopien verwenden `deepcopy` der Instanz im Learner. Instanzeigene RNGs können
  mitkopiert werden; globale Variablen, globale RNGs, Uhrzeit, Dateien und nicht
  kopierbare Ressourcen nicht. Es wird kein ganzer Pythonprozess geklont und kein
  Pickle im Broker deserialisiert.
- Eine neue Policy kann auf alten Beobachtungen ihren Speicher aufbauen. Ihre
  dabei berechneten Aktionen werden verworfen. Das beweist nicht, dass sie den
  Zustand selbst erreicht hätte; aktionsabhängiges Gedächtnis kann kontrafaktisch
  sein. Vollständige Episoden bleiben die anschließende Validierung.
- Alternative Sticky-Seeds verändern nur die zukünftige Wrapper-Zufallsfolge,
  nicht den nativen Spielzufall. Keine Schlüssel oder tatsächlichen Sticky-
  Ausführungen werden offengelegt.
- Der finale Vertrag bleibt öffentliche Beobachtung plus eigenes Episodengedächtnis,
  isolierte einzelne Standardbibliothek-Pythondatei bis 200 KB. Kein Experimentier-
  oder Dateizugriff in der Evaluation. MEMORY.md wird jetzt mit archiviert.

Checkpoints bestehen innerhalb einer Broker-Laufzeit, nicht über beliebige
Abstürze/Neustarts hinweg. Interaktive Pythonsteuerung hat IPC-Kosten; es gibt
keinen Durchsatznachweis oder vektorisierten Learner. Die unveränderten Grenzen
des semantischen Sensors, insbesondere Montezumas fehlende Hintergrundgeometrie,
bleiben bestehen.

## 5. Historische Prüfung der ursprünglichen v3-Implementierung

Die folgenden Zahlen beziehen sich auf `fa4b132` / `093297b`. Für die vereinfachte
aktuelle Implementierung gelten die zusätzlichen Prüfungen in Abschnitt 0.

**32 Vertragstests ohne Fehler oder Skips**, einschließlich echter isolierter
Policyworker. **Vier frische Exportkapseln** bestehen die tatsächlichen
CLI-Sandboxprüfungen für Python, öffentliche Clientimporte und verweigerte
Quelltextzugriffe. Die Testkapseln werden nicht als frische Lernkapseln wiederverwendet.

**Vier native CPU-Prüfungen bestanden:** Pong, Frostbite, Kangaroo, Montezuma mit
je 120, insgesamt **480 nativen Diagnoseframes**. Geprüft: exaktes Replay,
Sitzungstrennung, stabile Checkpointhistorie, reproduzierbare alternative Sticky-
Fortsetzungen, nicht zurücksetzbare Abrechnung und der isolierte finale Pfad.
**4.214 erfasste Dateien blieben unverändert.** Die Prüfung ist eine kurze
Substratprüfung nahe Reset, keine Langzeit- oder Policyqualitätsmessung.

Die Reservierung auf main (`223e69c`) erfolgte vor Ausführung, insgesamt höchstens
1.024 Frames, explizite Wiederverwendung des öffentlichen Entwicklungsseeds 0.
Kein Held-out-Panel, keine Modellaufrufe und kein Lernlauf. Die erste synthetische
Mailboxfixture scheiterte an einem nicht aufgelösten macOS-Temppfad; die bestehende
Pfadgrenze wurde beibehalten und die Fixture korrigiert. Alle Versuche bleiben
nachvollziehbar im [v3-Prüfbericht](V3_RESULT.md).

## 6. Verwendung

Neue Kapseln auf `jaxatari-scaffold-v3@d5c586a` mit
`research/jaxatari/scaffolds/prepare.py --game <game> --run-id <id> --output <neu>`
exportieren. Die Vorbereitung startet nichts. Modell, Budgetvertrag und frisches
finales Panel müssen wie bisher vor einem Lernlauf koordiniert und reserviert werden.
Nur die exportierte Kapsel darf den frischen Learner erreichen, nicht dieser
Bericht, Git-Historie oder Prüfergebnisse. Bestehende Läufe werden nicht umgestellt.
