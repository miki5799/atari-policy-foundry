# Deterministische Panels: Entscheidung ohne Trajektoriencache

Koordinatorentscheidung vom 15. Oktober 2026, Revision
`harness-no-trajectory-cache.1`; O09-Abnahme wartet auf unabhängigen Kriterienreview.
Die Runtime-Referenz ist Foundation `1d7cc0a`. Dies ändert weder Runtime,
Foldzugang, Kandidatenauswahl noch historische Ergebnisse oder Reservierungen.
Es führt keinen Episodecache ein. Künftige Studien übernehmen die Entscheidung
in ihren jeweils vollständig eingefrorenen Vertrag.

Drei Einheiten bleiben getrennt: Eine **Trajektorienreproduktion** wiederholt
festgelegte Aktionen/Policy und effektive Startbedingungen. **Startvariation**
betrifft tatsächlich relevante unterschiedliche öffentliche Spielsituationen
unter gleichen Aktionen, abgesichert durch Reproduktionskontrollen. Ein
**unabhängiger Learner** beginnt in frischem bereinigtem Kontext ohne übernommene
Policies, Ergebnisse oder Lernhistorie. Mehrere Finals sind verschachtelte
Messungen desselben Learners; andere Seed- oder Foldnamen allein vermehren keine
dieser unabhängigen Einheiten.

Für die gewählte Grundlage bleibt die einfachste Entscheidung bestehen:
**Jede neu angenommene Episode wird tatsächlich ausgeführt und nach dem
unveränderten Reserve-/Settlementvertrag abgerechnet.** Die gelesene
`EvaluationAPI._episode` erstellt/resetet den Policyworker, forkt/resetet die
Runtime und reserviert/settelt die Schritte über den Broker. Die statischen
Referenzhashes stehen im JSONvertrag. Es wird kein Return oder vollständiger
Episodeausgang aus einem Cache wiederverwendet. Erfolgreiche bekannte Schritte
werden normal gesettelt. Fehler oder unklare Wirkungen behalten die konservative
ursprüngliche Charge; execution-observed, completed, public und uncertain bleiben
getrennt. Es gibt keine garantierte Rückerstattung oder verlustfreies Restbudget.
Kompilierungsreuse ist eine andere technische Sache und gewährt keine Lernframes. Das ist ein beschriebener
bestehender Quellpfad, kein neuer vollständiger Spiel- oder Learnernachweis.

Exploration und einmalig zugängliche validation-a/validation-b behalten ihren
vertraglichen Zugang und Verbrauch. Gleiche Startdynamik macht A/B nicht zu
unabhängiger Validierung. Sie kann eine Fehler-/Verpackungs-/Runtimekontrolle
leisten, wenn sie als Reproduktion bezeichnet wird. Ein echtes erneutes Episode-
request kostet auch bei identischem Verlauf Frames. Dagegen ist das separate
Replaying einer bereits committed Request-ID nur die Wiederzustellung derselben
Wirkung: ursprüngliche Charge bleibt, keine neue Episode oder Evidenz entsteht.

Absichtlich gepaarte Seeds zwischen Armen müssen vorher im eigenen Rootvertrag
und Ledger stehen. Jede tatsächliche Ausführung wird berechnet; Paarung schafft
keinen weiteren Learner. Panelmittelwerte beschreiben die erklärten Starts.
Identische oder nur umbenannte deterministische Trajektorien erhalten keinen
zusätzlichen unabhängigen Stichprobenumfang oder künstlich engeren Standardfehler.
Lernvergleiche werten frische Learner beziehungsweise vorab gepaarte Blöcke aus.
Geschützte Finals bleiben dem Learner unzugänglich. Explorationsstarts werden
nicht stillschweigend zu unberührten Finals.

Die Kangaroo-Diagnose zeigt in zwölf festen Fällen endliche öffentliche
Gleichheit; daraus folgt keine globale Determinismus- oder Cacheberechtigung.
Die alte Seaquest-Reparaturfamilie hat öffentliche Variation ab Entscheidung103,
aber dieselbe frühe Haikonfiguration in beiden Mechanismusbelegen. Beide Befunde
behalten ihre ursprünglichen Quellen und gesamten Kosten. Diese Entscheidung
verbraucht keine weiteren Frames und schränkt die offene Spielwahl nicht auf
einen vermeintlichen Determinismusbeweis ein.

Der vorbereitete `deterministic_cache.py` bleibt eine **nicht adoptierte Option**.
Soll später Episodeergebnisreuse gewählt werden, benötigt sie einen neuen
expliziten Quell-/Zugangs-/Kostenvertrag, belastbare vollständige effektive
Start-/Zufalls- und konkrete Policyassurance, Herkunft, atomaren Claim-/Charge-
Commit und eigene Qualifikation. Diese Voraussetzungen betreffen die optionale
Cachefunktion. O09 verlangt laut Plan ausdrücklich kein bestimmtes Cacheverfahren.
O07-Spielqualifikation, O03-Studienfreeze und O01/O02-Learnervergleiche bleiben
separat offen. Keine Behauptung über empirischen Nutzen oder volle Provider-
beziehungsweise Betriebsabdeckung folgt aus dieser Interpretationsentscheidung.
