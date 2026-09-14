# OCAtari-Übernahmen für eine übertragbare Reparaturmethodik

Stand: 14. September 2026, erneuter Codeabgleich gegen JAXAtari `32e89a9`
und OCAtari `ocatari-scaffold-vo-empty@f366745`. Koordinator-Dokument,
kein Capsule-Inhalt. Die Bezeichnung ist **JAXAtari v4.1**; alte .1/.2-Namen
bezeichneten Entwicklungsrevisionen, keine zusätzlichen eingefrorenen Varianten.
Der Frostbite-Lauf `jaxatari-frostbite-v41-sol-xhigh-20260914-01` verwendet diesen
Runtime-/Toolstand unverändert auf `frostbite-v4.1` (Startaufzeichnung `2b67acd`).
Diese erneute Bewertung ändert weder Lauf noch Capsule. Privilegierte Diagnose
bleibt gemäß Nutzerentscheidung außerhalb des Vorhabens.

## Ergebnis des erneuten Abgleichs

**Die beschlossenen allgemeinen Werkzeugübernahmen sind umgesetzt.**
Das bedeutet verfügbare Experimentierbausteine, noch keine automatisierte
Counterexample-Guided-Repair-Methode und keinen nachgewiesenen Leistungseffekt.

| Übernahme | Iststand in v4.1 | Verbleibende Grenze |
|---|---|---|
| Kurzer hypothesengeleiteter Arbeitsauftrag | `template/RUN.md`: Baseline, prüfbare Vermutung, Erfolgskriterium, Fehler und positive Kontraste, Reparatur an weiteren Ankünften und ganzen Episoden | Vorgehen ist angeleitet, seine tatsächliche Nutzung wird nicht erzwungen oder automatisch erfasst. |
| Modulare Policy mit eigenem Gedächtnis | `template/policy_bundle.py`, `environment.py`: Module, Factory/Policy, Aktionsnamen, Instanzkopie und Replay der Beobachtungshistorie | Kein automatischer Gedächtnistransfer zwischen inkompatiblen Architekturen; globale Zustände werden nicht kopiert. |
| Lesbarer generischer Werkzeugcode | Exportierte Environment-/Instrumente-/CLI-Module; INSTRUMENTS.md auf Abruf; gemeinsame Limits und Ergebnisnamen | API ist weiterhin an den Atari-Aktions-/Beobachtungsadapter gebunden; keine fertige Multi-Domänen-API. |
| Zustandssuche | `find_state`: expliziter Driver, öffentliches Prädikat, Budget, vier Ergebniszustände, Prüfung der Anfangs- und letzten Beobachtung | Kein Neuheitsarchiv, kein Suchalgorithmus für unbekannte Belohnungsquellen (I-03). |
| Aktionswirkung und gepaarte Experimente | `compare_actions`, `compare_policies`, exaktes Restore, explizite Baseline, Messfunktionen und Gedächtnisherkunft | Allgemeine Versuchskomposition statt OCAtaris fertiger Bewegungs-/Kollisionsauswertung. Keine automatische Kausaldiagnose. |
| Überleben, Flucht und Anschlussverhalten | `run_contract`: eigene Erfolgs-/Verletzungsprädikate, pass/fail/unknown, Anschlussphase; Wiederholung an weiteren Ankünften dokumentiert | Keine vorgegebene Definition von Gefahr, Tod oder Flucht; kein automatischer Test über eine Fallmenge (I-02). |
| Vorhersagen prüfen | `test_predictions`: vorab deklarierte Ziele/Horizonte, Toleranz und Brier-Fehler; unerreichte Horizonte unknown | Bereits vorhandener JAX-Baustein, keine OCAtari-Neuerfindung. Kein Test der Rangfolge mehrerer Handlungsalternativen (I-05). |
| Ereignisfenster und Zeitverläufe | `index_events`: öffentliche Trigger, zusammengeführte Fenster, Zählungen, Version, History-Referenz, explizite Abdeckung | Keine automatische Policy-/Modellkennung am Fenster, keine archivierte Prädikatimplementierung, kein wissenschaftliches Fallranking (I-01/I-02). |
| Kompakte Belege | `Report`, `page`, `history_page`: Kurzansicht, UTF-8-Bytegrenze, Cursor, vollständige Daten separat les-/speicherbar | Kein globales Kontextbudget. CLI beschränkt Episoden/Branches auf acht, meldet aber deren ausgelassene Anzahl nicht ausdrücklich. Token-/Leistungseffekt ungemessen (I-07). |

Nicht übernommen und auch nicht nachzuholen sind OCAtaris `drive_to`, feste
Hitbox-/Bildschirmheuristiken, `DeathWatch`-/Impact-/Todesklassifikation mit
Atari-Semantik sowie privilegierte Telemetrie. Ihre allgemeinen Anliegen sind
über öffentliche Prädikate, Messungen und Vergleiche ausdrückbar; die konkreten
Spielinterpretationen muss der Lerner entwickeln. Wiederherstellung mit anderen
Sticky-Zufallsfolgen ist ebenfalls kein Portziel der aktuellen Null-Sticky-Bedingung.

Damit bleibt keine beschlossene allgemeine Toolfamilie unimplementiert. Die
Dokumentation darf jedoch nicht suggerieren, Ereignisfenster seien bereits
versionierte Gegenbeispiele oder ein Ergebnis-JSON ein ausführbarer Regressionstest.
Die offenen Forschungsfunktionen stehen im [Ideenkatalog](IDEENKATALOG.md).

## Entscheidung und Bewertungsmaßstab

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
| Vorhersagetest | Bestehenden JAX-Test beibehalten, mit lokalen Verträgen und Vergleichsausgaben verbinden | Vorab festgelegte Prognosen, Horizonte und Messfunktionen; keine mitgelieferten Spielmodelle. Unerreichte Horizonte sind als unknown behandelt; Entscheidungsranking bleibt I-05. |
| Ereignisfenster | **Implementiert** | Öffentliche, nachvollziehbare Auslöser; kurzer Index, nachladbare Vor-/Nachgeschichte. Keine automatische Todesursache. |
| Todes-/Impact-Analyse | Alte Implementierung nicht unverändert übernehmen | Life-Counter, Sprite-Verschwinden, Freeze-Dauer, Bildschirmbänder und nächste Gegner sind keine allgemeinen Fehlersignale. Öffentliche Fehlerprädikate und beschreibende Änderungen sind geeignet; Ursachen bleiben Hypothesen. |

### Was OCAtaris Zustandssuche tatsächlich tut

`arcade/probes.py:Probe.find_state` prüft bis zu `max_steps` lang ein Prädikat
auf der aktuellen Beobachtung und spielt mit einem optionalen Driver weiter.
Ohne Driver benutzt es NOOP. Es liefert einen Checkpoint oder `None`.
Es ist eine Abbruchbedingung um einen Rollout, keine umfassende Suche nach einem
Plan zu einem beliebigen Ziel. v4.1 kann Ähnliches bereits mit `rollout(until=...)`
und anschließendem `clone()` ausdrücken; v4.1 bietet dafür den expliziten Helper `find_state`.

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
2. Erst ein kurzer Index mit Ereignistyp, Schrittindex,
   History-Referenz und verfügbarem Vor-/Nachbereich. Fenster werden bei Bedarf
   abgerufen. Auslöser, Version und Scan-Grenzen sind sichtbar. Eine explizite
   Policy-/Modellkennung muss der Aufrufer ergänzen; sie ist kein Indexfeld.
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

## Kontext: aktuelles Ausgabeverhalten

JAX `lab.py` druckt standardmäßig kurze JSON-Zusammenfassungen, höchstens acht
Episoden/Branches. Episoden enthalten unter anderem Return, Ende und History-ID.
`--output` speichert die komplette Antwort; `--verbose` druckt sie vollständig.
`Environment.history(history=..., start=..., stop=..., fields=...)` liefert einen Python-Generator;
intern werden Seiten von höchstens 128 Zeilen abgerufen. Ohne `stop` liest eine
vollständige Iteration die gesamte Historie. Paging begrenzt die Übertragung
pro Anfrage, nicht die Gesamtausgabe oder LLM-Kontextmenge.

`step` und Rollouts liefern detaillierte öffentliche Übergänge mit Beobachtungen.
`test_predictions` gibt Ziele, Vorhersagen, Istwerte und Fehler je Horizont sowie
eine History-Referenz zurück, nicht die vollständige Trajektorie. Die Anzahl der
gewählten Ziele/Horizonte kann die vollständige Antwort trotzdem vergrößern.
`Report` druckt standardmäßig eine Kurzfassung. Unerreichte Horizonte bleiben
unknown, ohne Bewertung auf einem kürzeren Präfix und ohne benutzerdefinierte
Messfunktion auf diesem Präfix.

Diese Python-Werte werden nicht automatisch LLM-Nachrichten. Der Kontext wächst,
wenn der Lerner sie ausgibt oder Dateien liest. Ein kompletter `print(list(history))`
kann daher viel Kontext beanspruchen; Analyse in Python mit kleinem Ergebnis nicht.
Die 512-MiB-Historienquote ist kein LLM-Tokenbudget. Ohne neue Laufmessung gibt es
keine belastbare Aussage zum tatsächlich verbrauchten Kontext dieser Variante.

OCAtaris EventRecorder begrenzt Daten, kann aber ebenfalls große Ausgaben erzeugen:
Defaults 12 vorherige/3 folgende Schritte, 128 Ereignisse und 8 MiB JSON; überlappende
Fenster können sich wiederholen. Bei Überschreitung entfernt er alte Fenster und
zählt sie. Das Konzept übernehmen, nicht diese Ausgabe-/Löschstrategie.

Umgesetzt für die neuen Instrumente: kompakte Zusammenfassung → Ereignisindex → begrenztes Detailfenster →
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

Lokale Quellen: `template/environment.py` (history/rollout/restore),
`template/instruments.py` (Suche/Verträge/Vergleiche/Vorhersagen/Ereignisse/Paging),
`template/lab.py` (summarize/main), `template/RUN.md`; auf OCAtari f366745
`arcade/probes.py`, `arcade/recording.py`, `arcade/life.py`, `arcade/forensics.py`.
Die ursprüngliche Bewertung war reine Quellenprüfung. Die anschließende
Implementierung und ihre synthetischen/Isolationschecks sind in verification.json
getrennt dokumentiert (31 Tests und fünf Sandbox-Exporte am Stand 32e89a9).
Dieser erneute Abgleich ist statisch: keine zusätzlichen Tests, Lerneraufrufe,
Gameframes oder Panels. Der separat gestartete Frostbite-Lauf ist kein
kontrollierter Wirksamkeitsnachweis der einzelnen Übernahmen.
