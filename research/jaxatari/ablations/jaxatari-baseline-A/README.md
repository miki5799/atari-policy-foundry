# jaxatari-baseline-A

Status: Entwurf, 23. September 2026. Keine Runtime implementiert, keine Kapsel
exportiert, keine Spiele oder Learner gestartet und keine Seeds reserviert.

## Forschungsfrage und Bezug

Welchen Nutzen hat das v4-Gesamtpaket aus methodischen Anweisungen und
spezialisierten Experimentierhilfen gegenüber methodenoffener Policyentwicklung
bei gleicher Spielinformation, Dynamik und gleichem Ressourcenbudget?

Referenz ist original JAXAtari v4.0.0 auf `jaxatari-scaffold-v4` bei
`98577979e7df84e2a47184a0d013ef7a005cec17`, insbesondere
`research/jaxatari/scaffolds/{V4.md,template/}`. Nicht gemeint sind v4.1.x,
v4.2 oder die spätere OCAtari-aligned Instrumentierung. Die historischen
spielgebundenen v4-Runtime-Freeze-Identitäten bleiben eigenständige Referenzen.
Die spätere Implementierung muss auf einem passenden v4-Branch erfolgen;
main ist hier nur der Ort des Entwurfs, keine Runtime-Basis.

Dies ist eine gemeinsame Ablation mehrerer Bestandteile, keine isolierte
Schätzung des Counterexample-Repair-Effekts. Die Baseline verbietet keine
selbst entwickelte Strategie: spontan geschriebene Werkzeuge, Notizen,
Zustandstracker, Weltmodelle oder Reparaturverfahren sind zulässig. Sie werden
weder vorgeschlagen noch vorstrukturiert. Sandbox und Broker setzen die
verfügbaren experimentellen Rechte technisch durch.

## Unveränderter Aufgabenkern

- Gleiche Spielanleitung und öffentliche Objektsensorik pro Spiel.
- Gleiche 18 Aktionen, Repeat vier, Sticky-Wahrscheinlichkeit 0,25 pro
  nativem Frame; keine automatischen NOOP-Starts; originales v4-Seedmapping.
- Erwarteten vollständigen Episoden-Raw-Return maximieren, keine HNS-Zielsättigung.
- Standardbudget 7200 Sekunden / 1.000.000 native Lernframes. Jeder ausgeführte
  Schritt wird angerechnet; keine gesonderten kostenlosen Entwicklungsprüfungen.
- Identisches Modell, Reasoning, Harness, Host-/Worker-Ressourcen und gemeinsame
  technische Dokumentation in einem neuen Vergleich festlegen. Die Sprache
  der beiden Learner-Kapseln muss gleich sein; Vorlagen hier sind Deutsch.
- Gleiche isolierte Ein-Datei-Policy: höchstens 200 KB, Standardbibliothek,
  `Policy()`, optional `reset()`, `act(observation) -> int`.
- Zustand auf der Policyinstanz ist möglich, aber nicht vorgeschrieben.
- Gleiche Storage-/Session-/Job-Limits soweit die jeweilige Fähigkeit vorhanden
  ist. Insbesondere unverändertes internes v4-History-Accounting von 512 MiB;
  fehlender öffentlicher Abruf bedeutet keine kostenlose Simulatorhistorie.

## Ablation gegenüber v4

| v4-Bestandteil | baseline-A |
|---|---|
| Frühe Baseline, Mechanismen zuerst klären | Keine Reihenfolgevorgabe |
| Fehlergetriebenes aktionskonditioniertes Weltmodell | Keine Anweisung oder Vorlage |
| Modellfehler für strukturelle Reparaturen benennen | Keine Anweisung |
| Vorab deklarierte Ein-/Mehrschrittvorhersagen | Keine Anweisung oder Scoring-Hilfe |
| MEMORY.md, MODEL.md, FRONTIERS.md | Nicht exportieren; keine Pflichtprüfung |
| Historienbasierte Zustandsrekonstruktion empfehlen | Empfehlung entfernen |
| Eigene Analyseprogramme/Werkzeuge ausdrücklich anregen | Hinweis entfernen |
| Capability-Portfolio und Headroom-Audit | Entfernen |
| Clone/Restore und alternative Sticky-Fortsetzungen | Nicht öffentlich verfügbar |
| Broker-History-Abruf und Memory-Replay | Nicht öffentlich verfügbar |
| test_predictions und probe | Nicht öffentlich verfügbar |
| Methodisches STOP-Zertifikat | Entfernen |

Auch Clientquellcode, CLI-Hilfe, Beispiele, Fehlermeldungen und Startnachrichten
dürfen die entfernten Hilfen nicht weiterhin als verfügbare Optionen zeigen.
Ein versteckter, aber weiterhin akzeptierter RPC ist keine Entfernung:
der Broker benötigt eine Baseline-Allowlist. Keine Diagnosevorschläge in
Fehlermeldungen und keine geerbten Methodenhinweise in AGENTS.md.

## Minimale öffentliche Oberfläche

Beibehalten werden Budget-/Limitstatus, Reset auf erlaubten Entwicklungsseeds,
aktuelle Beobachtung, einzelner Schritt, Aktionsfolgen, Policy-Rollout und
isolierte Policy-Evaluation mit Ergebnisabfrage/Freigabe/Abbruch. Die bestehende
asynchrone Ausführung darf ohne methodische Empfehlung erhalten bleiben, damit
Workerzugang und Durchsatz nicht zusätzlich absichtlich beschnitten werden.

Interaktive Schritte liefern die üblichen öffentlichen Übergänge. Der Agent
kann diese selbst speichern; es gibt keinen historischen Abruf oder gespeicherte
Umgebungszustände. Evaluationen liefern pro Episode Return, Status und Kosten,
aber keinen nutzbaren History-Handle. Interne Archivierung bleibt für den
Koordinator erhalten und ist für den Learner nicht lesbar.

Normale erlaubte Resets können selbst programmierte Wiederholungen vom
Episodenanfang ermöglichen. Das ist zulässig und kostet alle ausgeführten Frames;
es ist kein kostenloses Wiederherstellen eines Zwischenzustands.

## Datenzugang und Brokervertrag

Die v4-Aufteilung bleibt erhalten, damit nicht zusätzlich der Seedzugang
vergrößert wird. Die geschützten Stufen heißen öffentlich neutral A und B:

| Stufe | Seeds im Standardvertrag | Zugriff |
|---|---|---|
| Entwicklung | 0–7 | Wiederverwendbar, interaktiv und per Evaluation |
| Validierung A | 8–11, 12–15 | Zwei einmalige Policy-Evaluationsfolds |
| Validierung B | 16–19, 20–23 | Zwei einmalige Folds; nach mindestens einem A-Fold |
| Finale Auswertung | Vorab separat reserviert | Nur Koordinator nach Freeze |

Mindestens ein A- und ein B-Fold bleiben für die reguläre Finalfreigabe Pflicht.
Das ist ein gemeinsames Auswahlprotokoll, keine Modellprüfung. Wie unter v4
verbraucht ein ungültiger Policy-Preflight keinen Fold; eine danach akzeptierte
Ausführung verbraucht ihn auch bei Fehlern. Foldkosten zählen zum Lernbudget.
Keine stille Ersatzprüfung oder nachträgliche Reparatur bei Nichterfüllung.

Der Baseline-Supervisor verlangt weder Forschungsdateien noch ein STOP.json.
Normales Learner-Ende bedeutet Abgabe; das Zeit-/Framelimit beendet die Arbeit
automatisch. Die zuletzt gespeicherte policy.py wird eingefroren. Fehlende oder
ungültige Policies und nicht erfüllte technische Gates bleiben dokumentierte
Fehler; der Koordinator wählt keinen anderen Kandidaten nachträglich aus.

Für einen neuen methodischen Vergleich wird auch im v4-Vergleichsarm die
methodische STOP-Zertifikatssperre deaktiviert, bei sonst erhaltenen v4-Inhalten.
Diese gemeinsame Brokeränderung explizit als `v4 + neutraler Abgabevertrag`
kennzeichnen; nicht als byte-identische historische v4-Replikation ausgeben.
Damit wird der historische STOP-Schemafehler nicht zum Erfolgskriterium der Studie.

## Export und Isolation

Die drei Dateien unter `learner/` sind nur Entwurfsvorlagen. Hinzu kommen beim
späteren Export GAME.md sowie ein reduzierter environment.py-/lab.py-Client.
Das Beobachtungsschema wird in TOOLS.md eingefügt. Keine vorbereitete Policy,
Ergebnisse, Modell-/Memory-Datei oder methodische Beispielprogramme mitgeben.
Den Namen baseline-A, diesen Vergleichsentwurf und Versionshistorie nur in
Koordinatormetadaten führen, nicht im Aufgabenbriefing des Learners.

Die konkrete Actions-/Sensorreferenz ist eine mechanische API-Beschreibung.
Partielle Beobachtbarkeit und Grenzen werden sachlich beschrieben, ohne
Zustandsrekonstruktion oder einen Umgang damit zu empfehlen. Verbotene
Informationsquellen nicht im Aufgabenbriefing aufzählen. Die Zugriffssperren
werden vor dem Lauf geprüft und technisch erzwungen; Logs allein reichen nicht.

## Auswertung und nächste Implementierung

Mehrere frische unabhängige Learner pro Spiel und Arm, keine Übernahme von
Policies oder Erkenntnissen. Modell, Versionen, Budget, Workerzahl und
Abgabeprotokoll vorab pinnen. Finale Panels vorab auf Frische prüfen und
reservieren; gewünschte gemeinsame Panelanwendungen beider eingefrorener
Policies ausdrücklich vorab deklarieren. Keine Finaldaten zurückspielen.

Raw Return, HNS, Median/IQM, natürliche/abgeschnittene/fehlgeschlagene Episoden,
verbrauchte Frames, Lernzeit, Tokens und Abgabestatus berichten. Abgeschnittene
Returns separat ausweisen; ein Natural-only-Mittelwert ist bei vorhandenen
Zensierungen eine bedingte Teilstichprobe. Episoden ersetzen keine unabhängigen
Lernreplikate. Spontan entstandene Methodenbausteine nachträglich protokollieren,
ohne während des Runs einzugreifen oder solche Runs auszusortieren.

Vor Implementierungsfreigabe prüfen: vollständiger neutraler Export ohne
Resthinweise; tatsächliche Ablehnung entfernter RPCs; unveränderte Sensorik,
Dynamik und Accounting; Foldregeln; isoliertes Laden/Freeze; Fehlererhaltung.
Zuerst synthetische Checks ohne Spielverbrauch, echte Diagnostik erst mit
reserviertem Budget. Dieser Entwurf ist weder ein verifizierter Export noch
eine Startanweisung.
