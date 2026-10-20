# Experimentgestaltung: explorativer A3.2-Vergleich

Vorab festgelegt am 20. Oktober 2026, vor Reservierung und Modellstarts.
Autorisierung: Nutzerauftrag dieser Sitzung, drei Spiele und GPT-6.1-Sol/xhigh.

## Frage und abgrenzbarer Effekt

Hilft frei gewählte, schrittweise Interaktion bei der Entwicklung ausführbarer
Policies gegenüber ausschließlich abgeschlossenen, vorab begrenzten
Policy-Rollouts? Beide Bedingungen erhalten semantische Beobachtungen und die
eigenen abgeschlossenen Trajektorien. Der Vergleich isoliert daher vorrangig
die Freiheit, Experimente und deren Länge zu wählen. Er ist kein zusätzlicher
Score-vs-History-Vergleich. Er beweist nicht, dass Gegenbeispiele, ein bestimmtes
Lernverfahren oder ein Weltmodell den Effekt verursachen.

## Erste Kohorte

Sechs unabhängige frische Learner: je eine freie und eine Rollout-Bedingung in
DonkeyKong, Kangaroo und KingKong. GPT-6.1-Sol, xhigh, Codex CLI0.160.0,
original isolierter A3.2-Kontext ohne Host-Regeln, Skills, Plugins oder weitere
Agents. Keine historischen Policies, Erkenntnisse, Scores oder Koordinator-
Kontexte werden exportiert. Replikationen werden nicht aufgrund günstiger
Pilotresultate als bereits vorhandene Evidenz behandelt.

| Merkmal | Beide Bedingungen |
|---|---|
| Lernbudget | 1.000.000 native Frames; 7.200 Sekunden |
| Dynamik | A3.2-Pin c805a3db; Aktionswiederholung4, sticky0, kein Startup-NOOP, split-first Seeds |
| Sensor | ursprüngliche öffentliche semantische Objektbeobachtungen des Spiels |
| Policy | letzte gespeicherte policy.py; maximal200KB; Python-Standardbibliothek; Episodenzustand erlaubt |
| Entwicklung | wiederverwendbar0–7; A und B jeweils zwei einmalige Viererfolds; B nach A |
| Abschluss | mindestens ein verbrauchter A- und B-Fold, unveränderte gemeinsame Gates |
| Aufzeichnungen | maximal512MiB; Gebühren und Ausfälle bleiben erhalten |
| Final |20 frische reservierte Seeds, höchstens800.000 native Frames pro Episode |

Die freie Bedingung behält die A3.2-API einschließlich Sessions, Reset,
schrittweisen Aktionen, vorzeitigem Stoppen und frei gewählter Evaluationslänge.
Checkpoints, Restore und Simulatorinterna bleiben wie in A3.2 unzugänglich.

Die Rollout-Bedingung erlaubt nur synchrone Evaluation eingefrorener Policies
bis Game-over oder zum festen Grenzwert von25.000 Entscheidungen/100.000Frames.
Erst nach Abschluss der Anfrage werden erfolgreiche Episodenergebnisse und
deren Histories freigegeben. Keine laufenden oder fehlgeschlagenen Präfixe,
Sessions, asynchrone Jobs oder Abbrüche. Die Begrenzung wird im Broker erzwungen.
Die Policy kann weiterhin beobachtungsabhängige Aktionen und Gedächtnis nutzen.
Es handelt sich um vollständige **begrenzte Rollouts**, nicht zwangsläufig um
natürlich beendete Spiele. Der feste Grenzwert ist Teil der Behandlung.
Eine langlebige Policy kann acht Pflichtvalidierungen damit in höchstens800K
Lernframes durchlaufen;800K pro Entwicklungsrollout wäre bei1M inkompatibel.

## Verhältnis zu früheren Erfolgen

Die freie Bedingung ist ein A3.2-naher Nachfolger im heutigen gemeinsamen Kern.
Öffentliche Spieltexte, Sensorvokabular, Modellkatalog und isolierter Kontext
bleiben erhalten. Kangaroo erhält ausdrücklich20 frische Finalstarts statt der
historischen überlappenden festen[0]-Ausnahme. Das ist keine exakte Wiederholung
jenes Finalvertrags. Alle Finalresultate werden mit vollständigem Panel und
einheitlicher800K-Grenze gewertet. Fehlende Episoden erzeugen keinen Primärwert.

Historische Spitzenwerte sind Orientierung, keine Zulassungsschwelle.
Ein niedrigerer Score ist kein Beleg einer technischen Kompromittierung.
Bei nachgewiesenen Abweichungen in Sensor, Aktionen, Kontext, Budget oder
Ausführung: laufende Evidenz erhalten, technische Ursache dokumentieren und
vor einem Ersatzlauf eine neue versionierte Amendment-Kohorte festlegen.
Keine scoreabhängigen Wiederholungen bis zum gewünschten Ergebnis; keine
nachträgliche Vermischung unterschiedlicher Bedingungen.

## Auswertung und Kosten

Primär pro Learner: mittlerer Return auf allen20 vollständig abgearbeiteten
Finalstarts bis natürlichem Ende oder deklarierter Grenze. Zusätzlich Median,
IQM falls verfügbar, natürliche/zensierte/fehlgeschlagene Episoden und alle
Einzelergebnisse. Natürlich beendete Teilmengen sind bedingte Zusatzgrößen.
Finalseeds sind je Lauf disjunkt; Episoden sind keine unabhängigen Wiederholungen
des Lernverfahrens. Mit einem Learner pro Bedingung/Spiel gibt es noch keine
belastbare Signifikanz- oder allgemeine Überlegenheitsaussage.

Berichten: tatsächliche und belastete Lernframes, getrennte Finalframes,
verbraucht/ungenutzt/Fehler, Entwicklungswalltime und Modell-Input-/Cache-/
Outputtokens aus dem nativen Eventstrom samt Vollständigkeitskennzeichen.
Tokens und Ausführungszeit sind Kostenmaße; keine erfundenen Dollarbeträge.
Anschließend qualitativ untersuchen: Anzahl/Art der Experimente, Revisionen,
erworbene Regeln und Unterschiede bei vergleichbaren Ressourcen. Keine
Ergebnisentscheidung anhand der Anzahl besonders eindrucksvoller Beispiele.

## Ausführung und Evidenz

Der aktuelle Dispatcher und ein exakt installierter sauberer Quellpin führen
alle Runs aus. Vorab: Main-Ledger, aktuelle Registry und neue Registereinträge
prüfen. Finalstarts ausschließlich unter Registry-flock reservieren, niemals
fehlende Registry neu aufbauen. Sämtliche Ausfälle/Reservationen bleiben stehen.
Rohdaten in .runs/<game>/<run-id>, Queue und Ressourcenübersicht unter
.runs/_studies/experiment-design-v1-20261020. Die begrenzte Queue startet je ein
Spielpaar gleichzeitig, Spielreihenfolge DonkeyKong/Kangaroo/KingKong; im Paar
alterniert die Startreihenfolge rollout/free, free/rollout, rollout/free.
Neue Paare erst nach Ende beider Vorgänger, ohne automatische Wiederholung.
Maschinenkonkurrenz wird dokumentiert; keine zusätzliche Lernzeit bei Wartezeit.
Historische Analysen laufen getrennt und werden vorerst nicht vom Koordinator
reviewt oder als Learner-Input verwendet.
