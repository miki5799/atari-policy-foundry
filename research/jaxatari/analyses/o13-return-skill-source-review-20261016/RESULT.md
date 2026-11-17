# O13: unabhängiger Quellenreview vor kontrollierter Ausführung

Geprüft ist Quelle `1834baccff7b59773f31e75e9b679150d639b499` im isolierten
v4.1.2-Checkout. Dieser Review liest Git-/Quellbytes und den Qualifiercode;
er importiert weder Collector, Observer, Policy noch Runtime und führt keine
Tests, Worker, SDK-, Modell-, Auth-, Registry- oder Spielaktion aus. Die von
Operations gemeldeten11 Purechecks sind ein separater Lauf, keine Wiederholung
durch diesen Review. Originalplan `f17c24c`, Zeilen277–285, verlangt schließlich
ausführbare Wiederverwendung und einen kontrollierten Reichweiten-/Kosten-/
Nutzenvergleich. Das wird durch Quellenvorbereitung allein nicht geschlossen.

## Passende Frage und gebundene Quelle

Die gewählte Frage bleibt eine konkrete Wiederverwendung des tatsächlich
learnergeschriebenen Rückkehrplaners. Originalpolicy `e21f2876…` und
Koordinator-Bypass `48c1d5b2…` unterscheiden sich exakt durch Originalzeilen40–61:
der Methodenrumpf wird durch `return x` ersetzt. Alle Bytes davor/danach sind
gleich. Die sieben neuen Sourceclosure-Einträge stimmen in Hash und Größe mit
den gepinnten Gitbytes überein. Sieben ausgewählte Runtime-/Worker-/Broker-/
Supervisor-/Projection-/Evaluationsdateien sind jeweils bytegleich zu40786df.
Keine A3.2-/Pi-/O17-/O18-Integration, Policyreparatur oder Skillarchitektur ist
hinzugekommen. Historische AST-Dumphashes sind keine normative Identität.

Die Reihenfolge original796, bypass796, bypass797, original797, gleiche4096
Decisions/16384 Frames je Fall,65536 gesamt,120s/Fall und600s/Serie entsprechen
dem Vorschlag. Beide Starts sind ausdrücklich bereits verbrauchte Entwicklung;
keine Finals, frischen Starts oder neue unabhängige Learner. Ein Null-, Negativ-
oder Nichtaktivierungsbefund erlaubt keine Nachwahl oder Verlängerung.

## Observer und tatsächlicher Umfang der Purechecks

`observer.py:22–39` folgt dem Original: fehlender Player kehrt vor HUD/Lives
zurück; jede Livesänderung setzt Surface/Cache zurück, bevor derselbe Input
erneut einen Trigger setzen kann; Surface endet bei y<=46/Oxygen>=63 und Cache
wird bei y<=46 geleert. Die Abstraktion speichert nur, ob die Rückkehrspalte
gesetzt ist; beide konkreten Methoden liefern eine Spalte. Sie greift nicht auf
private Methodencalls oder Nativezustände zu.

`after:61–93` verwendet die tatsächlichen aufeinanderfolgenden Liveswerte,
zählt fehlenden Player gesondert, priorisiert Loss vor Success und enthält den
256. Afterzustand. Die vereinbarte öffentliche AABB-Gapformel und Samples mit
y<=46 enthalten keine zusätzliche Oxygen-/Surfacebedingung; unsichtbare Patrol
ergibt N/A statt Nullabstand. `finish:95–99` begrenzt offene Fenster ohne neue
Simulation. Overlapgruppen sind ausdrücklich keine unabhängigen Replikationen;
sie sind keine zusätzliche Kennzeichnung jedes Surfacezyklus. Nach einer
Aktionsabweichung bleiben Ereignisse die jeweilige eigene Trajektorie.

Der Qualifier bindet das unabhängige Oracle `2c9979a`/`e13cb551…` und die beiden
komprimierten Tracebytes. Er vergleicht die17 erkannten Aktivierungen,
Inputindices, Outcomes, Endindices, Fensterlängen, Refillminima/-Samplezahlen und
fehlenden Player. Die Trigger-/Patrolfelder werden im Observerquellcode direkt
gegen die ursprünglichen Bedingungen geprüft; der Oraclecheck assertiert diese
einzelnen Felder nicht zusätzlich. Synthetische Dictionaries prüfen Player-
Frühreturn, Cache-/Bonusreset, Erfolg am256. Afterzustand, Fensterablauf,
Casecensor, Bonus vor Loss und Gap-N/A. Die alten realen17 Fenster allein decken
weder Bonus noch fehlenden Player oder Casecensor ab.

Die Collectorfixtures verwenden konstante CannedCallbacks: bestätigtes
natürliches2-Frame-Ende, pending Repeat bei ursprünglichem Stepfehler plus
Worker-/Resultfehler, vollständiges Gameplay plus Close-/Observerfehler,
Shortguard, vorab abgelaufene Admission, vollständige Nullnutzenpaare und
Missingness/Duplikate. Das sind keine ausgeführten Policies oder Spiele. Ein
vollständiger4096/16384-Horizon, reale Lade-/Seatbelt-/Outerclosure und tatsächliche
Kosten-/Nutzenevidenz werden durch diese Fixtures nicht behauptet.

## Drei konkrete noch zu korrigierende Fehlerpfade

1. **Resultwrite nach Dateiwirkung erlaubt falsche lokale Folgefreigabe.**
   `collector.py:286–290` setzt `next_case_allowed=True` vor dem Resultwriter.
   Scheitert das echte Speichern erst nach vollständigem Write/Flush, etwa bei
   Fsync oder Close, kann auf Disk gültiges JSON mit diesem True liegen. Der
   Catch ändert nur RAM/Stderr. `:163–168` akzeptiert anschließend diese Datei
   als Vorbedingung eines neuen Falles. Der bisherige Writerfake `qualify_pure.py:
   175–190` wirft vor Dateiwirkung. Die Leaf-Ackgrenze muss dies ehrlich behandeln;
   ein weiterer positiver Marker allein verschiebt denselben Rand nur. Die
   spätere Rootfolgeautorität muss tatsächlichen Childexit0, bekannte Closure,
   gebundene Resultbytes und Postfreeze verlangen. Kein universelles Filesystem-
   oder Powerlossprotokoll ist dafür nötig.

2. **Technischer Abschluss bleibt trotz nachgelagertem Fehler completed.**
   Nach `:259` ändern Workerclose-/Resultwritefehler `:279–294` zwar weitere
   Fehlerfelder und die Folgefreigabe, aber nicht `technical_status`. Das kann
   Gameplay-completed und Technical-completed trotz technischem Fehler tragen.
   Der bestätigte vollständige Return soll erhalten bleiben; die getrennte
   technische Abschlussdimension muss den Fehler abbilden. Der Closefixture
   überprüft Returnerhaltung/Reporting/Blockierung, nicht diese Statusdimension.

3. **Impliziter Streamclose kann den Primärfehler weiterhin ersetzen.**
   `:198` öffnet Progress und Gziptrace in einem `with` innerhalb des äußeren
   `try`. Scheitert der Body beispielsweise mit ursprünglichem Stepfehler und
   danach der implizite Trace-/Progressclose, erreicht `except:263–265` der
   spätere Closefehler. Das Original liegt nur noch im Exceptionkontext; das
   Result erfasst den falschen Primärfehler. Der Schutz in `finally` beginnt
   erst danach. Den Bodyfehler vor Streamexit sichern und zusätzliche
   Streamclosefehler getrennt erhalten. Die vorhandenen Worker-/Resultfakes
   decken diesen früheren Pfad nicht ab.

Diese Befunde beruhen auf gelesenem Kontrollfluss, nicht auf hier ausgeführten
Gegenfällen. Operations und Root wurden vor Abschluss informiert. Sie erfordern
nur enge Collector-/Fixturekorrekturen, keine Änderung an Common oder Worker.
Die gepinnte Erstquelle und ihr eigener Purelauf bleiben historische Vorstände.

## Schlussgrenze

Die konkrete Frage, Policyablation, Publicdefinitionen und Oraclebasis sind
passend. Quelle1834 ist wegen der genannten Collectorfehler noch keine
abgenommene Ausführungsbasis. Ein späterer Quellfix, gezielte Gegenfälle und
Rootprüfung müssen getrennt zugeordnet werden. Die tatsächliche Source-/Loading-/
Runtime-/Authority-/Mainledger-/Registry-/Outerabschlussprüfung ist ohnehin ein
separater deklarierter Rootschritt. Es wird kein zusätzliches Architektur-,
Freshlearner- oder Finalkriterium erfunden und keine Ausführung freigegeben.
