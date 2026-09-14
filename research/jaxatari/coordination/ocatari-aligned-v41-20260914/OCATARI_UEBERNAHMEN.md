# OCAtari-Übernahmen für eine übertragbare Reparaturmethodik

Stand: 14. September 2026. Koordinator-Dokument, kein Capsule-Inhalt.
Geprüfte Quellen: JAX `jaxatari-scaffold-v4.1-ocatari@b08e9d3`,
OCAtari `ocatari-scaffold-vo-empty@f366745`.
Umsetzung: v4.1-ocatari.2 verschlankt die öffentlichen Instrumente und den Lernprompt.
Keine Runs gestartet; siehe IMPLEMENTATION.md und verification.json.
Privilegierte Diagnose bleibt gemäß Nutzerentscheidung außerhalb des Vorhabens.

## Entscheidung und Bewertungsmaßstab

**Die empfohlenen öffentlichen Instrumente sind in v4.1-ocatari.1 implementiert:**
Zustandssuche, lokale Verträge, Vergleiche, Ereignisfenster und kompakte Belegansichten.
Die .2-Revision behält diese Funktionen mit Dictionaries und gemeinsamer
Seitenausgabe bei; Klassenhierarchie und eigene Speicher-Wrapper entfallen.
Der folgende Bewertungstext begründet die Auswahl. Neue Forschungsansätze stehen im
[Ideenkatalog](IDEENKATALOG.md).

Ziel ist eine Methode für Gameplaying Agents und andere interaktive Aufgaben.
Generische Werkzeuge dürfen Experimentierarbeit vereinfachen; eine Zusicherung,
dass sie keinerlei Leistungseffekt haben, wäre falsch. Entscheidend ist, welche
Leistung untersucht wird: Reparatur mit einer deklarierten Experimentierbibliothek
oder zusätzlich die Fähigkeit, diese Bibliothek selbst zu entwickeln.
Gemeinsame Messwerkzeuge werden zwischen Bedingungen konstant gehalten; gezielte
Fallauswahl und Reparaturfeedback können die ausdrücklich variierte Intervention
sein. Keine aus alten Runs abgeleiteten Mechaniken, Schwellen oder Lösungen.

## Bewertung der zuvor markierten Bestandteile

| Bestandteil | Empfehlung | Übertragbare Form und Grenze |
|---|---|---|
| Arbeitsauftrag | OCAtaris falsifizierbare Hypothese und explizites Erfolgskriterium stärker nutzen; kurze v4.1 beibehalten | Erwartung, öffentlicher Trigger, alternatives Verhalten, Auswertung, Budget. Nicht auf den frühesten Tod festlegen: Vorhersagefehler, Zielverletzung, verpasste Gelegenheit und erfolgreiche Kontraste berücksichtigen. Kein Formularzwang vor jeder Codeänderung. |
| Schnittstelle und lesbarer Werkzeugcode | Generische Bibliothek mit kurzer Übersicht und gezielt nachladbarer Referenz | Beobachtung, Aktion, Feedback, Episode, Versuch und Ressourcen. Objektboxen, HUD, 18 Aktionen und Sticky-Folgen gehören in den Atari-Adapter. Ein API-Format allein macht den Sensor nicht domänenneutral. |
| Policy-Format | Bereits übernommene modulare Policy und eigenes Gedächtnis beibehalten | Factory/Reset/Act als Verpackung; keine Architekturpflicht. Aktionsraum und Beobachtung hängen vom Adapter ab. Das aktuelle 200-KB-/Standardbibliothek-Format ist eine Atari-Run-Beschränkung, kein universeller Vertrag für Minecraft oder andere Modellarchitekturen. |
| Zustandssuche | `find_state` als begrenztes Suchen nach einer öffentlichen Bedingung empfehlen | Driver spielt; Prädikat prüft Beobachtung bzw. eigene Historie; Budget begrenzt Suche. Kein Zugriff auf verborgene Zustände, keine Teleportation, kein gelöster Planner. Driver und Prädikat stammen vom Lerner oder aus klar deklarierter gemeinsamer Aufgabeninformation. |
| Vorhersagetest | Bestehenden JAX-Test beibehalten, mit lokalen Verträgen und Vergleichsausgaben verbinden | Vorab festgelegte Prognosen, Horizonte und Messfunktionen; keine mitgelieferten Spielmodelle. Entscheidungsranking und nicht erreichte Horizonte benötigen weitere Arbeit. |
| Ereignisfenster | **Implementiert** | Öffentliche, nachvollziehbare Auslöser; kurzer Index, nachladbare Vor-/Nachgeschichte. Keine automatische Todesursache. |
| Todes-/Impact-Analyse | Alte Implementierung nicht unverändert übernehmen | Life-Counter, Sprite-Verschwinden, Freeze-Dauer, Bildschirmbänder und nächste Gegner sind keine allgemeinen Fehlersignale. Öffentliche Fehlerprädikate und beschreibende Änderungen sind geeignet; Ursachen bleiben Hypothesen. |

### Was OCAtaris Zustandssuche tatsächlich tut

`arcade/probes.py:Probe.find_state` prüft bis zu `max_steps` lang ein Prädikat
auf der aktuellen Beobachtung und spielt mit einem optionalen Driver weiter.
Ohne Driver benutzt es NOOP. Es liefert einen Checkpoint oder `None`.
Es ist eine Abbruchbedingung um einen Rollout, keine umfassende Suche nach einem
Plan zu einem beliebigen Ziel. v4.1 kann Ähnliches bereits mit `rollout(until=...)`
und anschließendem `clone()` ausdrücken; v4.1-ocatari.1 ergänzt dafür `find_state`.

Für einen Port sollten Driver, Budget und Ergebnisstatus ausdrücklich sein:
`found`, `not_found_within_budget`, `terminated`, `truncated`. Fehler werden als
Ausnahmen weitergegeben; bereits ausgeführte Schritte bleiben dokumentiert.
Die initiale sowie die letzte erreichte Beobachtung müssen geprüft werden.
`not_found` bedeutet nicht unerreichbar. Exaktes Restore bleibt eine bewusst
bereitgestellte Fähigkeit dieser Untersuchung. Varianten ohne Restore sind kein
Umsetzungsziel dieser v4.1.

`drive_to(x,y)` ist dagegen bereits ein Controller: Es wählt UP/DOWN/LEFT/RIGHT
aus Zielkoordinaten. Diesen und Bildschirm-/Kollisionsheuristiken nicht zum
allgemeinen Methodenkern machen. Auch NOOP ist kein universeller neutraler
Vergleich; eine Referenzpolicy oder ausdrücklich gewählte Aktion ist allgemeiner.

### Umgesetzte Anforderungen an öffentliche Ereignisfenster

1. Öffentliche Übergänge bleiben die Belege. Auslöser können Reward-Ereignisse,
   natürliches Ende, Abbruch oder lernerdefinierte Prädikate sein. Ende ist nicht
   automatisch Misserfolg; Abbruch beweist keine Zielverletzung.
2. Erst ein kurzer Index mit Ereignistyp, Zeitpunkt, Versuchs-/Policykennung,
   History-Referenz und verfügbarem Vor-/Nachbereich. Fenster werden bei Bedarf
   abgerufen. Auslöser, Version, Grenzen und weggelassene Einträge sind sichtbar.
3. Überlappende Fenster zusammenführen, Wiederholungen zusammenfassen; Rohdaten
   bleiben im Rahmen des deklarierten Speichervertrags abrufbar. Kein stilles
   Verwerfen zugunsten eines letzten, vermeintlich repräsentativen Ereignisses.
4. Vor-/Nachlänge ist aufgaben-/lernerkonfigurierbar; keine übernommene
   Atari-Todesanimationskonstante. Fehlende Nachgeschichte wird markiert.
5. Ereignisse sind Hinweise, noch keine Gegenbeispiele oder Ursachenbeweise.
   Nicht-Ereignisfenster und erfolgreiche Verläufe bleiben zugänglich, um
   Auswahlverzerrung und übersehene Möglichkeiten untersuchen zu können.
6. Allgemeine Ereignisindizierung ist von einer Rangfolge nach wissenschaftlichem
   Nutzen getrennt. Letztere ist eine offene Forschungsintervention (Idee I-01).

## Kontext: Ausgangsstand vor dem Instrumenten-Port und neue Ausgabe

JAX `lab.py` druckt standardmäßig kurze JSON-Zusammenfassungen, höchstens acht
Episoden/Branches. Episoden enthalten unter anderem Return, Ende und History-ID.
`--output` speichert die komplette Antwort; `--verbose` druckt sie vollständig.
`Environment.history(start, stop, fields)` liefert einen Python-Generator;
intern werden Seiten von höchstens 128 Zeilen abgerufen. Ohne `stop` liest eine
vollständige Iteration die gesamte Historie. Paging begrenzt die Übertragung
pro Anfrage, nicht die Gesamtausgabe oder LLM-Kontextmenge.

`step` und Rollouts liefern detaillierte öffentliche Übergänge mit Beobachtungen.
`test_predictions` gibt Ziele, Vorhersagen, Istwerte und Fehler je Horizont sowie
eine History-Referenz zurück, nicht die vollständige Trajektorie. Die Anzahl der
gewählten Ziele/Horizonte kann die Antwort trotzdem vergrößern. Bei vorzeitigem
Ende meldet es `ended_before_horizon`, berechnet aber weiterhin Werte auf dem
verfügbaren Präfix. Dieser Defekt ist in v4.1-ocatari.1 behoben: Nicht erreichte
Horizonte bleiben unknown und werden nicht auf dem kürzeren Präfix bewertet.

Diese Python-Werte werden nicht automatisch LLM-Nachrichten. Der Kontext wächst,
wenn der Lerner sie ausgibt oder Dateien liest. Ein kompletter `print(list(history))`
kann daher viel Kontext beanspruchen; Analyse in Python mit kleinem Ergebnis nicht.
Die 512-MiB-Historienquote ist kein LLM-Tokenbudget. Ohne neue Laufmessung gibt es
keine belastbare Aussage zum tatsächlich verbrauchten Kontext dieser Variante.

OCAtaris EventRecorder begrenzt Daten, kann aber ebenfalls große Ausgaben erzeugen:
Defaults 12 vorherige/3 folgende Schritte, 128 Ereignisse und 8 MiB JSON; überlappende
Fenster können sich wiederholen. Bei Überschreitung entfernt er alte Fenster und
zählt sie. Das Konzept übernehmen, nicht diese Ausgabe-/Löschstrategie.

Empfohlen: kompakte Zusammenfassung → Ereignisindex → begrenztes Detailfenster →
vollständige Belege auf Abruf. Ausgabegröße/Tokenbudget separat vom Datenspeicher
begrenzen, Auslassungen benennen und Exaktdaten referenzieren. Die neue Toolschicht
implementiert dies mit UTF-8-Bytegrenzen; eine gemessene Tokenersparnis steht aus. Ein Ausgabe-Budget darf Belege nicht still
abschneiden oder aus unvollständigen Fällen ein Bestehen erzeugen.

## Übertragbarkeit und Grenzen der Aussage

Der Methodenkern sollte auf öffentlichen Interaktionen, Hypothesen, Tests,
Reparaturen und Wiederholungsbelegen beruhen. Er darf weder Objektboxen noch
Todesfälle, NOOP, diskrete Aktionen oder feste Bildraten als universelle Semantik
voraussetzen. **Restore bleibt nach Nutzerpräzisierung bewusst Teil des
Untersuchungsraums:** eine erleichterte Abstraktion für Experimente über simulierte
Weltmodelle. Ein No-Restore-Nachweis ist keine Voraussetzung der Forschungsfrage.
Gymnasium trennt bereits Beobachtungs-/Aktionsräume und `terminated`/`truncated`;
sein allgemeiner Env-Vertrag garantiert kein Clone/Restore. Das dient als
Schnittstellenorientierung, nicht als zusätzliche zu exportierende Abhängigkeit.
[Gymnasium Env](https://gymnasium.farama.org/api/env/).

Für unser heutiges Setup bleibt die Aussage enger: LLM-gestützte Reparatur von
Code-Policies mit semantischen Beobachtungen, Simulatorzugriff und messbaren
Returns. Vorgegebene Objektextraktion übernimmt Wahrnehmungsarbeit. Übertragbarer
Versuchsaufbau ist eine Voraussetzung, kein empirischer Transfernachweis.
Vorverarbeitetes Wissen aus Anleitungen und Sensoren ist pro Domäne zu dokumentieren.

Später dieselbe eingefrorene Kernmethode mit dünnen, deklarierten Adaptern in
unterschiedlichen Aufgabenfamilien prüfen; neue Level eines Spiels sind eine
andere Generalisierungsfrage als neue Spiele oder Domänen. Procgen untersucht
unter anderem Generalisierung über prozedural erzeugte Spielinstanzen, ersetzt
aber keinen Minecraft-/Domänentransfernachweis.
[Procgen, Cobbe et al. 2020](https://proceedings.mlr.press/v119/cobbe20a.html).

Für Minecraft wären längere Aufgaben, Inventar/Aktionsfolgen und spärliches
Feedback relevante Anforderungen; diese dürfen nicht durch mitgelieferte Rezepte
oder einen fertigen Navigationscontroller bereits gelöst werden. Robotik ist
zunächst höchstens als Simulation/Offline-Reparatur anschlussfähig: Reset,
Kosten und zulässige Experimente müssen gesondert behandelt werden. Kein
Atari-Ergebnis allein belegt reale Robotikfähigkeit oder allgemeine Agentenleistung.

## Quellen und Prüfung

Lokale Quellen: `template/environment.py` (history/test_predictions/rollout),
`template/lab.py` (summarize/main), `template/RUN.md`; auf OCAtari f366745
`arcade/probes.py`, `arcade/recording.py`, `arcade/life.py`, `arcade/forensics.py`.
Die ursprüngliche Bewertung war reine Quellenprüfung. Die anschließende
Implementierung und ihre synthetischen/Isolationschecks sind in verification.json
getrennt dokumentiert; weiterhin keine Lerneraufrufe, Gameframes oder Panels.
