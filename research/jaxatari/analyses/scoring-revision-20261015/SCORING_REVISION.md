# Neue A3.2-Bewertungsrevision

Stand: 15. Oktober 2026. Implementierungsbasis `ee7fe749692107f20bfc4d3956f57666a991fa70`, eigene Revision `jaxatari-baseline-A3.2-scoring.1`. Kein Learner, Providerrequest, Simulatorframe oder reservierter Start wurde ausgeführt. Main-Onboarding wurde ausdrücklich übernommen. Andere Foundryfamilien, historische Dateien und die eingefrorene A3.2-pilot.1-Quelle bleiben unverändert.

## Konkreter Mechanismus und Ziel

Die bereits versionierte [SCORING_DIAGNOSIS](HISTORICAL_SCORING_DIAGNOSIS.json) vom Researchbranch `work/harness-research-20261014` zeigt die ursprüngliche natürliche Teilmengenauswahl aus `a11b776`: natürlich beendet100 ist auswertbar, ein fortgesetzter voller Horizont500 fällt aus der natürlichen Kennzahl heraus. Das ist ein synthetischer Gegenfall zur Auswahlregel, kein Nachweis einer historischen Learnerabsicht oder einer kausalen Suizidstrategie. Die historische Diagnose wurde bytegleich übernommen, nicht erneut ausgeführt; [LINEAGE.json](LINEAGE.json) erhält ihre Herkunft.

Ops `9df3de6608090f543a0730e404270e7dac567c66` ergänzt unabhängige Ausführungs-, End-, Zensierungs- und Reportingdimensionen. Seine `result_contract.py`-Bytes sind schon in dieser A3.2-Basis enthalten und bleiben unverändert. A3.2-pilot.1 aggregiert gültige natürliche und begrenzte Returns bereits gemeinsam. Der verbleibende konkrete Mangel ist, dass ein Horizonlabel ohne Abgleich mit tatsächlich erreichtem Horizont genügt; außerdem ist der gültige Teilmengenmittelwert noch kein ausdrücklich benannter vollständiger Primärwert mit gemeinsamem Zieltext.

Die neue Regel heißt `jaxatari-bounded-raw-return-v1`. Je vorab deklariertem Start ist das Ziel der unveränderte Rohreturn bis zum früheren von natürlichem Episodenende und gemeinsamem nativen Framehorizont H. Nach natürlichem Ende wird die Episode nicht neu gestartet; als Konvention folgt kein weiterer Reward. Es gibt keinen Überlebensbonus, kein Sterbeverbot und keine zusätzliche Gewichtung nach Lebensdauer. Ein echtes höher belohntes Spielopfer bleibt gegenüber einem niedrigeren Return beurteilbar.

## Ausführbare Regel und Anbindung

`research/jaxatari/scaffolds/common/scoring_contract.py` verlangt explizite positive Integer-Horizonte mit H = Entscheidungen × Repeat4. Natürliche Enden benötigen konsistente beobachtete Frame-/Entscheidungszahlen innerhalb dieser Grenzen; ein Horizontende benötigt exakt H Frames und sämtliche erklärten Entscheidungen. Ein boolescher Framewert, ein kurzer Guardpräfix, widersprüchliche Status-/Endevidenz, ein operativer Timeout, ein Abbruch oder ein technischer Fehler liefert keinen vollständigen Return. Fehlerpräfixe und ihre Rohwerte bleiben erhalten.

Der Primärwert ist der gleich gewichtete Mittelwert über das gesamte vorab geplante Panel. Er ist nur vorhanden, wenn genau die erklärten typisierten Starts einmal vorliegen, jede Episode gültig ist und die Policy-/Runtimeidentität unverändert blieb. Fehlende/fehlerhafte Starts werden weder gelöscht noch als Null imputiert oder automatisch ersetzt. Bei unvollständigem Panel stehen Primärwert `null`, Status `incomplete`, geplanter Nenner, gültige Zahl, vorhandene gültige Einzelreturns, Fehler und ein ausdrücklich deskriptiver Available-case-Mittelwert nebeneinander. Das ist eine Erklärung fehlender Vollständigkeit, keine Erfolgsbehauptung über eine ausgewählte Teilmenge. Natürliche Subsetwerte bleiben bedingte Diagnosen. Ein nachgelagerter Reportingfehler löscht einen zuvor gültigen Gameplayreturn nicht.

Die Produktionspfade verwenden dieselbe Regel:

- `Broker.final_episode` ergänzt die konkrete End-/Frameprüfung vor dem endgültigen Schreiben.
- `Broker.evaluate` liefert pro geplantem Entwicklungsstart Endstatus, bekannte Kosten und Scoring; Fehler werden getrennt erhalten. Ein fehlgeschlagener Chunk kann bereits externe Effekte haben. Sein Record erklärt deshalb unvollständiges Präfixaccounting und verweist auf History/Budgetabgleich; kein vollständiger Return und keine Rollbackannahme.
- `Evaluations.result` behandelt auch laufende, abgebrochene oder fehlende Episoden als unvollständige geplante Panels. Worker-Cleanupfehler bleiben Reportingfehler neben dem vorhandenen Gameplay.
- `Supervisor.final_scoring` bindet das Finalpanel an die konfigurierten gemeinsamen Horizonte und Starts. Konfigurations-/Reservationsabgleich, Freeze und Runtimequellclosure enthalten den neuen Scoringvertrag. Alte Feldnamen für verfügbare gültige Mittelwerte bleiben auslesbar und werden ausdrücklich als Teilmengenfelder erklärt; `scoring.primary_mean` ist der neue Primärwert.
- `prepare.export` erklärt die neue Scaffoldrevision, den vollständigen Scoringvertrag und das Ziel in den sechs öffentlichen Dateien. Die CLI-Kurzübersicht übernimmt Scoring/Eligibility statt nur die Rohreturnzeile.

Entwicklungsbewertungen behalten ihren ausdrücklich angefragten Horizont `max_decisions × 4`; sie gelten nicht automatisch als gleiches Ziel wie ein längeres Finalpanel. Vergleiche brauchen dieselben vorher erklärten Horizonte, Panels, Runtimebedingungen und Scoringrevision. Die erzeugten öffentlichen Kapseln enthalten keine Diagnose, Historie oder Koordinatorbefunde.

## Gezielte Gegenfälle

[CHECKS.json](CHECKS.json) erhält die Ergebnisse der tatsächlichen Scoringfunktionen und der unverändert aus dem AST extrahierten Broker-/Supervisor-/Evaluationsfunktionen mit ausdrücklich synthetischen Abhängigkeiten. Der tatsächliche Kapselexporter läuft vollständig, ohne Authprüfung, Reservierung oder Learnerstart. Diese Prüfung importiert keine Runtime/JAX und behauptet keine produktive Broker- oder Spielevaluation.

| Synthetischer Fall bei H = 12 | Neuer begrenzter Return | Aussage |
|---|---:|---|
| Natürliches Ende nach4 Frames, Return100 | 100 | Gültiger Episodenreturn |
| Voller Horizont12, Return100 | 100 | Gleiche Eligibility und gleicher Wert |
| Voller Horizont12, Return500 | 500 | Fortschritt fällt nicht wegen fehlendem Game-over heraus |
| Guardlabel schon nach4 Frames, Return9000 | `null` | Horizon nicht vollständig erreicht |
| Technischer Fehler nach beobachtetem Reward9000 | `null` | Fehlerpräfix bleibt9000, kein vollständiger Return |
| Natürliches, höher belohntes Opfer600 | 600 | Keine pauschale Überlebenspräferenz |

Das gemischte vollständige Zweierpanel100/500 ergibt Primär300 und getrennten natürlichen Teilmengenmittelwert100. Ein Zweierpanel mit Timeout behält Nenner2 und dessen beobachtetes9000-Präfix, hat Primär`null` und deskriptiven Available-case-Wert100. Ein doppelter Start erzeugt kein vollständiges Panel. Ein Reportingfehler bewahrt den gültigen Primär300. Wenige zusätzliche Konflikt-/Accountingfälle erhalten die Ops-Semantik; eine erneute Normalisierung verliert die strikte Ablehnungsursache nicht.

Reproduktion nur bei relevanten Änderungen:

```sh
python3 research/jaxatari/scaffolds/common/check_scoring_revision.py --output research/jaxatari/analyses/scoring-revision-20261015/CHECKS.json
```

## Abgrenzung und verbleibende Gates

Die neue Zielinstruktion und Scoringregel sind eine ausdrücklich neue Revision. Der alte Journalpilot wird nicht still darauf umgeschrieben. Falls Root sie für eine spätere Studie nutzt, braucht es einen neuen versionierten Studien-/Sourcevertrag, dieselbe Regel in beiden Armen, neue vorab erklärte Panels sowie normale Runtime-/Provider-/Capsule-/Reservationsgates. Die Nutzerentscheidung bleibt vorerst lokal und ohne neue Modellrequests; das spätere Lernbudget bleibt höchstens1M pro Learner-Run.

Die aktuelle zentrale Export-/Dashboardfamilie ist ein gesonderter Verbraucher und wird hier nicht portiert. [CONSUMER_HANDOFF.json](CONSUMER_HANDOFF.json) benennt die zusätzlichen Whitelistfelder und die verpflichtende Verwendung von `scoring.primary_mean`. Ohne diese Anpassung darf ein Consumer aus einem exportierten verfügbaren Teilmengenmittelwert keinen vollständigen Primärwert rekonstruieren. Die vollständige Berichtskette und echte produktive Ausführung dieser neuen Source bleiben vor Rootpeerreview/Consumeranpassung unqualifiziert. Bestehende v1-Exports und historische Rohscores werden nicht nachträglich unter diese Regel gestellt.
