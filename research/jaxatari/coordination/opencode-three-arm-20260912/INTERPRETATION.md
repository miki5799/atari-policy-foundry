# Warum unterscheiden sich die drei OpenCode-Ergebnisse?

Koordinatoranalyse vom 12. September 2026. Keine neuen Spiele, Modellaufrufe oder
Änderungen an Lernartefakten. Dieses Dokument und die verknüpften Befunde dürfen
keine unabhängige Lernkapsel erreichen.

## Ergebnis und Reichweite

| Arm | Finaler Mittelwert | Median | Lernzeit | Berechnete Lernframes |
|---|---:|---:|---|---:|
| 1: v4-Übersetzung | 2780 | 2300 | 79m35s | 432780 |
| 2: native Integration | 2606 | 2680 | 78m10s | 244383 |
| 3: Neuinterpretation | 5708,5 | 4275 | 60m33s | 580530 |

Je 20 natürliche finale Episoden, keine finalen Fehler oder Zensierungen.
Arm 2 ist gegenüber Arm 1 beim Mittelwert schwächer, beim Median und IQM stärker;
eine durchgehend schlechtere Verteilung ist damit nicht gezeigt. Arm 3 ist in
diesem Pilot in allen drei Kennzahlen stärker. Es gibt **einen Lernlauf je Arm**;
20 Episoden derselben Policy ersetzen keine Wiederholungen des Lernprozesses.
Außerdem sind die finalen Panels disjunkt und mehrere Komponenten gleichzeitig
verändert. Die Harness als Ursache des Abstands ist damit nicht identifiziert.

[Abschlussprüfung](completion-status.json) und
[Quellen, Hashes und extrahierte Variantenbefunde](interpretation-evidence.json).
Die Abschlussprüfung verifiziert individuelle Ergebnisse, Kennzahlen und
Policy-Hashes; sie ist keine erneute vollständige Runtime- oder Traceprüfung.

## Die unmittelbar sichtbaren Unterschiede liegen in den Policies

**Arm 1:** Die finale Policy steuert überwiegend mit direkten Manhattan-Abständen
zu Zielen. Eine Navigation entlang des Wandgraphen greift erst in einer späten
Phase ohne Power-Pellets und ohne erschreckte Geister. Blaue und weiße Geister
werden während der beobachteten Frightened-Phase verfolgt; ein eigener
zeitlicher Abbruch der Verfolgung fehlt. Das kann Umwege, blockierte Bewegungen
und riskante späte Verfolgung begünstigen. Es ist eine aus dem Code abgeleitete
Erklärung, keine nachträgliche quantitative Todesursachenanalyse.

Der Learner hatte auf seiner damaligen Basis allgemeinere Graphnavigation,
stärkere Vermeidung und weitere Varianten ausprobiert und verworfen. Er stoppte
mit der Begründung abnehmenden Nutzens und Überanpassungsrisikos, obwohl noch
rund 40 Minuten, 567220 Frames und je ein geschützter Fold verfügbar waren.
Das spricht für eine lokale Grenze dieses Suchverlaufs, nicht für einen erzwungenen
Abbruch durch ausgeschöpftes Zeitbudget.

**Arm 2:** Die finale V19-Policy besitzt durchgängige Wandgraphnavigation und
projiziert Geisterbewegungen linear mehrere Schritte voraus. Richtungswechsel
an Wänden machen diese Projektion unzuverlässig; wiederkehrende Abfangsituationen
werden auch in den Learnernotizen als offene Schwäche beschrieben. Blaue Geister
bleiben Verfolgungsziele, weiße zählen als Gefahr. Eine explizite Altersgrenze
der Verfolgung fehlt ebenfalls. Die zusätzliche Fluchtregel bei zwei nahen
Gefahren brachte auf geschützten Daten keine klare Verbesserung des unteren
Leistungsbereichs.

V19 erreichte explorativ 4160, aber auf seinen acht geschützten Episoden nur
2820. Die Alternative V11 erreichte auf anderen geschützten Folds 2828,75.
Diese Werte sind kein gepaarter Kandidatenvergleich: Die Panels unterscheiden
sich und sind klein. Die Auswahl von V19 blieb unsicher. Beide Validierungs-
und Promotionsfolds waren verbraucht; der Learner stoppte, statt weitere
Strukturänderungen ausschließlich anhand wiederverwendeter Explorationsdaten
auszuwählen. Rund 42 Minuten und erhebliche Framekapazität blieben übrig.

**Arm 3:** Die erfolgreiche Policy verbindet Wandgraphnavigation und lokale
Gefahrenvermeidung mit einem begrenzten Modus zur Verfolgung blauer Geister.
Sie schätzt das Alter der beobachteten Frightened-Phase mit einem eigenen Zähler
und verfolgt blaue Geister nur, solange dieser unter 76 liegt. Danach werden
wieder Sammelziele gewählt. Das ist eine Beobachtungsheuristik, kein Zugriff auf
einen privaten Spieltimer und keine exakt kalibrierte Zahl von Sekunden.

Alle drei Learner erkannten den hohen Wert von Geisterketten. Der Unterschied
ist somit nicht allein die Erkenntnis, dass Geisterfang belohnt wird, sondern
die konkrete Umsetzung und erfolgreiche Abstimmung dieser Strategie.

## Besonders aussagekräftig: ein lokaler Variantenvergleich

Arm 3 verwarf zunächst mehrere Änderungen an Gefahrenradius, Vorausplanung und
Tunnelbehandlung. Anschließend fand er einen produktiven Ansatz: zeitlich
begrenzte Verfolgung, dann schrittweise Abstimmung der Grenze.

| Verfolgungsgrenze | Mittelwert auf Explorations-Seeds 0–7 |
|---|---:|
| 50 | 4037,5 |
| 70 | 6363,75 |
| 75 | 7786,25 |
| 76 | 8683,75 |

Die Zuordnung wurde anhand der Policy-Hashes in den tatsächlichen
Evaluierungsereignissen geprüft; alle hier verwendeten Episoden endeten
natürlich. Zwischen der 50er- und der finalen 76er-Variante unterscheidet sich
exakt **eine Codezeile**: [Diff](chase50-to-chase76.diff). Das stützt die lokale
Bedeutung dieser Verfolgungsgrenze auf dieser Policy-Basis.

Die Werte stammen aus adaptiv wiederverwendeter Exploration. Sie beweisen weder
den Nutzen der Grenze auf einem neuen gemeinsamen Panel noch die kausale Wirkung
des Scaffolds. Auch Arm 3 zeigt einen Transferabfall: explorativ 8683,75,
geschützte Validierung 6525, Promotion 8762,5, final 5708,5. Die robuste Richtung
im Pilot ist ermutigend; die Größe des erwartbaren Vorteils bleibt unsicher.

## Was die Neuinterpretation am Forschungsprozess verändert

Arm 2 erhält die v4-Methodik mit MODEL.md, FRONTIERS.md und STOP-Zertifikat.
Native Werkzeuge und automatisch eingeblendete Notizen, Budgets und jüngste
Operationen erleichtern den Zugriff. Das ist bereits eine Kontextintegration;
Arm 3 ist nicht der erste Arm mit automatischer Kontextbereitstellung.

Arm 3 ersetzt die verpflichtenden Dokumente durch ein vom Broker geführtes,
nur ergänzbares Forschungsjournal:

1. Hypothese, Vorhersage und geplanter Test werden vor der Messung registriert.
2. Das Ergebnis verknüpft Beobachtung und Revision mit Ausführungsbelegen.
3. Der Kontext erhält eine kompakte Auswahl aus Hypothesen, Ergebnissen,
   Kandidaten und Budgets. Vollständige alte Einträge sind über IDs abrufbar.
4. Die explizite Abgabe bindet die akzeptierte Policy an genau den Quellhash,
   der auf Validierung und Promotion geprüft wurde; die Quelle wird gesichert.

Im tatsächlichen Lauf entstanden **15 Deklarationen und 15 Ergebnis-/Revisions-
Einträge**, 32 Kandidatenevaluierungen und eine akzeptierte Abgabe. MEMORY.md
blieb leer. Das Journal wurde also wirklich als Arbeitsgedächtnis benutzt.
Mehrere Erwartungen wurden durch Messungen widerlegt und die Richtung angepasst.
Eine plausible Hypothese ist, dass diese Verbindung zwischen Frage, Messung und
Revision den fokussierten Suchverlauf erleichtert hat.

Die ursprüngliche v4-Methode verlangte ebenfalls Hypothesen und Vorhersagetests.
Neu ist vor allem ihre Speicherung und Durchsetzung im Ablauf. Das Journal
prüft zeitliche Herkunft und Struktur, nicht wissenschaftliche Wahrheit oder
Qualität. Für die Abgabe genügt formal ein aufgelöster Eintrag. Ein großer Teil
des erfolgreichen Verlaufs ist Parameterabstimmung; daraus folgt noch kein
allgemein besseres Weltmodell.

Die strengere Quellhashbindung ist ein methodischer Vorteil des Designs, erklärt
aber diesen Abstand nicht allein: **Auch Arme 1 und 2 testeten jeweils genau ihre
spätere finale Policy auf Validierung und Promotion.**

## Infrastruktur, Aufwand und nächste Schlussfolgerung

Die Belege zeigen keinen dominierenden Infrastrukturabbruch der ersten beiden
Arme. Sie beendeten ihre Läufe mit gültigem STOP. Arm 3 hatte selbst zwei
protokollierte Mailboxfehler und wurde nach akzeptierter Abgabe planmäßig vom
Supervisor beendet. Die zwei abgebrochenen Evaluierungsjobs in Arm 2 und eine
zensierte Entwicklungsepisode in Arm 3 bleiben erhalten; sie sind nicht mit
finalen Fehlern gleichzusetzen.

Arm 3 benötigte weniger Lernzeit, aber mehr Spielframes. Längere überlebte
Episoden erhöhen selbst den Frameverbrauch. Seine aggregierten Modelltoken
lagen mit rund 39,2 Millionen nahe Arm 2 mit rund 38,6 Millionen; wiederholt
übertragener Kontext ist darin enthalten. Ein allgemeiner Kostenvorteil ist
damit nicht belegt, insbesondere bei unterschiedlichen Cachemeldungen.

Der Pilot begründet zwei getrennte Folgefragen: Reproduziert das strukturierte
Journal den produktiven Suchverlauf über mehrere frische Learner? Und trägt die
konkrete Verfolgungsheuristik auf vorab reservierten gemeinsamen Testepisoden?
Dafür wären getrennte, vorab eingefrorene Komponentenvergleiche sinnvoll. Diese
Analyse startet keine weiteren Versuche und reserviert keine neuen Panels.
