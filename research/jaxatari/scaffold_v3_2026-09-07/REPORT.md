# JAXAtari Scaffold v2 und v3

Abgeschlossen am 7. September 2026. Implementierung auf **`jaxatari-scaffold-v3`**,
Commit **`093297b`**; funktionaler Implementierungsstand **`fa4b132`**, aufbauend
auf **`jaxatari-scaffold-v2@0a4315b`**. Main enthält ausschließlich diesen Bericht,
Koordinationsverweise und die Diagnoseabrechnung; die Implementierung bleibt auf
ihrem eigenen Branch. Bestehende Lernläufe und Spielworktrees wurden nicht verändert.

**Ergebnis:** umfangreichere Manuals, ein kurzes ausgewogenes Briefing und ein
programmierbarer öffentlicher Experimentierzugang. Keine vorgefertigten
Diagnoseverfahren, historischen Policies, gelernten Mechaniknotizen oder
privilegierten Zustandszugriffe wurden hinzugefügt. Kein Learner wurde gestartet.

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
Callbacks laufen ausschließlich in der Learner-Kapsel, niemals im Broker.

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

Die bisherigen CLI-Befehle `lab.py evaluate/probe` bleiben für v2-Kompatibilität
mit ihren ursprünglichen automatischen Handle-/Berichtsgrenzen bestehen.
**Der neue Environment-Zugang hebt die Experimentierbeschränkungen auf.** Seine
expliziten Checkpoints werden von alten CLI-Evaluationen nicht verworfen.
`lab.py evaluate` bleibt außerdem eine Prüfung im isolierten finalen Policyprozess.

## 4. Speicher, Gedächtnis und Isolation

- 256 explizite Checkpoints ohne stilles Verwerfen; Freigabe erfolgt ausdrücklich.
  Höchstens 16.384 Historienansichten und 256 MiB komprimierte Historiennutzlast.
  SQLite, fehlgeschlagene Mailboxanfragen und eigene Artefakte benötigen zusätzlichen
  Speicher. Das ist keine harte Obergrenze für alle Dateien eines Lernlaufs.
- Transportstücke: 256 Aktionen beziehungsweise 128 Historienzeilen. Die Bibliothek
  streamt größere Experimente. Für adaptive Stopps wird einzeln geschritten.
- Erfolgreiche v3-Mailboxhüllen werden nach Empfang entfernt, damit nicht zwei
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

## 5. Prüfung und Einordnung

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

Neue Kapseln auf `jaxatari-scaffold-v3@093297b` mit
`research/jaxatari/scaffolds/prepare.py --game <game> --run-id <id> --output <neu>`
exportieren. Die Vorbereitung startet nichts. Modell, Budgetvertrag und frisches
finales Panel müssen wie bisher vor einem Lernlauf koordiniert und reserviert werden.
Nur die exportierte Kapsel darf den frischen Learner erreichen, nicht dieser
Bericht, Git-Historie oder Prüfergebnisse. Bestehende Läufe werden nicht umgestellt.
