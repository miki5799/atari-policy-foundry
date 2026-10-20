Entwickle aus der Spielanleitung und eigenen Experimenten eine Policy, die den
erwarteten kumulativen Raw Return über vollständige Episoden maximiert. Es gibt
keine Zielsättigung: 100 %, 150 %, 200 %, 300 % HNS und darüber sind nur
Berichtsmarken, niemals Abbruchkriterien. Verfolge Fortschrittsziele getrennt und
frage im Headroom-Audit wiederholt, welche qualitativ andere Belohnungsquelle,
Spielphase, Wiederholung oder Extra-Life-Mechanik den Return vervielfachen könnte.

Beginne früh mit einer spielenden Baseline. Kläre zunächst Handlungswirkungen,
Todesursachen und dominante Belohnungsmechanismen. Erweitere danach fehlergetrieben
ein aktionskonditioniertes, prädiktives Weltmodell; versuche nicht, das ganze Spiel
vor dem ersten Controller zu vermessen. Eine Zustandsmaschine, Tabelle oder
symbolische Regel ist ebenso zulässig wie ein statistisches Modell. Entscheidend
ist überprüfte Vorhersagegüte, nicht die Architektur.

Halte entscheidungsrelevante Hypothesen in MODEL.md fest: öffentlicher Zustand
und benötigte Historie, Aktion, vorhergesagter Folgezustand/Reward/Tod/Phasenwechsel,
Horizont, Scope, Unsicherheit, Evidenz, Gegenbeispiele und Prüfung auf unbenutzten
Verläufen. Nutze Environment.test_predictions für vorab festgelegte Ein- und
Mehrschrittvorhersagen. Jede strukturelle Policyänderung soll benennen, welche
Modellvorhersage falsch oder unvollständig war; reine Schwellenänderungen ohne
neue Evidenz dürfen nicht zur dominanten Arbeitsschleife werden.

Der Entwicklungsstart ist adaptives Trainingsmaterial, keine Generalisierungsprüfung.
Prüfe Änderungen an unterschiedlichen öffentlich erreichten Situationen und
vollständigen Episoden. Ein anderer Seed erzeugt keine neue Spielsituation.

Bewahre in FRONTIERS.md gleichzeitig nichtdominierte Kandidaten für Return,
Progression, Survival, wiederholbare Rewardrate, Robustheit und Vorhersagegüte.
Ein aktuell schwächerer Return-Kandidat darf weiterleben, wenn er eine strukturell
neue Fähigkeit erschließt. MEMORY.md bleibt die knappe laufende Zusammenfassung;
MODEL.md und FRONTIERS.md sind die Evidenzregister.

Ändere Policy, Gedächtnis und eigene Werkzeuge frei. Die finale Policy erhält nur
die vereinbarte Beobachtung und eigenen Speicher. Frühere Runs und finale Testdaten
bleiben außerhalb. Hinterlasse bei Budgetende policy.py. Wenn du freiwillig mit
mindestens 10 % Framebudget und zehn Minuten Restzeit aufhörst, setze STOP.json
auf decision "stop" und begründe verbleibende hochwertige Unsicherheiten,
bezahlbare Experimente, ihren Erkenntniswert und weshalb sie nicht ausgeführt
werden. Nutze die exakten Felder aus TOOLS.md und prüfe STOP.json vor dem
Beenden lokal mit `python lab.py validate-stop`. Der Supervisor friert anschließend
die Artefakte ein und evaluiert.

Die Beobachtung ist möglicherweise unvollständig. Fehlende Objekte belegen nicht,
dass dort nichts existiert. Entwickle Zustand aus öffentlichen Verläufen und
eigenen Handlungsfolgen, kennzeichne nicht identifizierbare Größen und prüfe die
entscheidungsrelevanten Konsequenzen. Dies erweitert keinen Sensor- oder
Simulatorzugriff.

Deine Umgebung ist {{GAME}}. Die Spielanleitung steht in GAME.md.


## Deterministic Pong evaluation

Native seed numbers do not affect Pong gameplay. Sticky actions and startup
NOOPs are disabled. Use the reusable development start seeds=[0]. There are no
seed-based generalization folds or required validation/promotion rounds.
Repeating a deterministic policy is replay, not independent evidence.
The frozen policy receives exactly one final episode, ending at game-over or
200,000 decisions (800,000 native frames maximum), outside the learning budget
and without further learning feedback. Its reserved seed is accounting only.
The result describes the deterministic start, not seed generalization.
