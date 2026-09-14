# Counterexample-guided repair: diagnosis, world models and study design

> Aktualisierung v4.1-ocatari.1: Öffentliche Zustandssuche, lokale Verträge,
> Vergleiche, Ereignisfenster und kompakte Ausgaben sind umgesetzt.
> Restore bleibt gemäß Nutzerpräzisierung eine bewusst bereitgestellte
> Abstraktion für Experimente über simulierte Weltmodelle; ein No-Restore-Nachweis
> ist keine Anforderung dieser Studie. Historische Vergleiche unten behalten
> ihren damaligen Geltungsbereich. Aktueller Stand: IMPLEMENTATION.md.

14. September 2026. Koordinatoranalyse für die OCAtari-nahe JAX-Variante.
Diese Datei und die zitierten historischen Befunde sind keine Learner-Inputs.
Die wissenschaftlichen Vorschläge sind noch keine gestartete Studie.

Aktuelle Nutzerentscheidung: Privilegierte Diagnose und ein Vergleich von
Diagnosezugriffsrechten bleiben außerhalb dieser Variante und Untersuchung.
Der öffentliche Beobachtungsvertrag bleibt konstant. Die technische Einordnung
der alten Werkzeuge unten ist Hintergrund, keine noch offene Diagnosefrage.

## Forschungsfrage zuerst präzisieren

Drei Fragen sind zu unterscheiden:

1. Wie gut entdeckt und repariert ein Agent Verhalten aus öffentlichen
   Beobachtungen und selbst gewählten Experimenten?
2. Verbessert gegenbeispielgeleitete Auswahl von Experimenten und Rückmeldungen
   das Reparieren gegenüber gleich teurem, weniger zielgerichtetem Feedback?
3. Wie leistungsfähig kann Reparatur mit zusätzlichen Simulator-Diagnosen sein?

Für Frage 2 ist privilegierte Diagnose nicht automatisch unzulässig. Ein
Verifikationsverfahren mit Gegenbeispielen ist Teil der Aufgabenstellung, kein
Betrug. Aber sein Informationsgehalt muss festgelegt und zwischen Vergleichsarmen
konstant sein. Eine Policy ohne internen Zustandszugriff bei der Ausführung kann
trotzdem aus privilegiertem Lernen stammen. Ihre Laufzeit-Isolation entfernt
bereits in die Policy übersetztes Wissen nicht.

Für die aktuelle Studie gelten nach Nutzerentscheidung öffentliche Beobachtungen
und opake Checkpoints in allen Armen. Frage 3 bleibt außerhalb des Vorhabens;
ein separater Orakelarm wird nicht weiter vorbereitet. Die folgende Einordnung
begründet, welche Teile alter Werkzeuge unter dem öffentlichen Vertrag nutzbar
sind, ohne das Diagnosezugriffsrecht erneut zum Untersuchungsgegenstand zu machen.

## Diagnosewerkzeuge: Informationsquelle statt Werkzeugname

| Werkzeug / Rückmeldung | Öffentliche Umsetzung | Zusätzliche Information / Grenze |
|---|---|---|
| Aktionswirkungen, relative Bewegung, Reward-Verlauf | Gleichen opaken Checkpoint mit vorab gewählten Aktionen und NOOP vergleichen; Boxen aus Historien auswerten | Native Geschwindigkeit, Sprungflag oder interner Timer wären zusätzliche Labels. NOOP-Vergleich isoliert beobachtete Wirkung unter den gewählten Bedingungen, keine globale Mechanik. |
| Eventfenster und Zeitverlauf | Öffentliche Beobachtungen nach vorab festgelegten Ereignissen auswählen | Auswahl durch einen verborgenen Todes-/Schwierigkeitsindikator liefert bereits indirekt Zusatzinformation, selbst wenn das Fenster nur öffentliche Daten zeigt. |
| Todeserkennung | Sichtbare Lebensanzeige, Reset-Signatur und öffentliche Terminierung verwenden; Unsicherheit ausgeben | OCAtari DeathWatch liest den Emulator-Lebenszähler. Dieser macht den Zählerwechsel verlässlich, aber nicht den früheren tödlichen Kontaktzeitpunkt. Die Rückverfolgung über Freeze-/Abwesenheitsanimation bleibt eine Heuristik. |
| Primitive survival / escapability | Aktionsfolgen ausprobieren und öffentliche Kriterien über ausreichend lange Anschlussfenster bewerten | Viele alte Verfahren benutzen Telemetrie zum Überlebenslabel. Nicht gefundenes Entkommen ist bei endlicher Suche kein Beweis der Unvermeidbarkeit. Ein vor dem verzögerten Tod endendes Fenster ist kein Überlebensbeweis. |
| Hitbox scan / collision envelope | Durch normale Aktionen Positionen erreichen, von Checkpoints aus Risiken vermessen | Auslesen interner Kollisionsmasken oder Setzen beliebiger Spielerpositionen wäre ein anderes Orakel bzw. ein stärkerer Eingriff. Das alte hitbox_scan ist eine experimentelle Positions-/Überlebenssuche, kein bloßes Auslesen einer Kollisionsmaske. |
| Gepaarter Policyvergleich | Gleiche natürliche Ankunft, passendes Policygedächtnis, gleiche Startzufallszustände, gleiche Messkriterien | Das Experimentieren mit Restores ist privilegierte Interaktionsfähigkeit gegenüber reinem Online-Spiel, auch ohne sichtbaren Rohzustand. Alle verglichenen Arme müssen denselben Zugriff und dieselbe Kostenabrechnung erhalten. |
| RAM, native Zustände, realisierte Aktionen | Nicht Bestandteil des öffentlichen Vertrags | Labels für versteckte Phase, Bewegung, effektive Aktion oder Todesursache können Diagnose stark vereinfachen. Sie dürfen nur die deklarierte Diagnosebedingung erreichen. RGB ist ein zusätzlicher Beobachtungskanal relativ zu einer reinen Objektbedingung, nicht automatisch allwissend. |

Das alte OCAtari-Scaffold bündelt oft eine generische Versuchsmethode mit einem
privilegierten Messsignal. Diese Teile können getrennt werden. Die bloße
Bereitstellung einer guten Versuchsmethode ist keine Informationsleckage; sie
ist aber algorithmisches Vorwissen und muss als Bestandteil der Methode berichtet
werden. Auch ein vorgefertigter Tracker, Ereignisdetektor oder Suchalgorithmus
kann einen beträchtlichen Teil der Leistung liefern.

Eine neutrale Portierung darf keine alten spielbezogenen Mechanikregeln, bereits
gefundenen Fehlerfälle, abgestimmten Schwellen oder erfolgreichen Aktionsfolgen
in neue unabhängige Kapseln übernehmen. Generische Heuristiken müssen als solche
sichtbar sein und ihre Fehlermöglichkeiten besitzen. Ein Diagnosewert sollte
mindestens Informationsquelle, zeitliche Reichweite und Unsicherheit tragen.

Ein geeignetes dreistufiges Ergebnis ist pass/fail/unknown. Ein Guard oder ein
zu kurzes Fenster ist unknown bezüglich einer vollständigen Überlebensaussage.
Schwierige Fälle dürfen nicht aus der Auswertung verschwinden.

## Gegenexperimente und Zufallsvariation

Exaktes Restore und Zufallsvariation beantworten verschiedene Fragen:

- Exaktes Restore: Welche Auswirkungen haben unterschiedliche Handlungen aus
  diesem erreichten Zustand? Es ermöglicht gepaarte Vergleiche und Fehlersuche.
- Weitere natürliche Ankünfte: Funktioniert die Reparatur unter anderen
  tatsächlich erreichbaren Vorgeschichten, Positionen, Phasen und Ressourcen?
- Alternative zukünftige Sticky-Folgen: Hält sie zusätzlicher Steuerungsunsicherheit
  stand, während die gespeicherte Ausgangssituation gleich bleibt?

OCAtari lab.branch verbindet diese Möglichkeiten mit Policygedächtnis-Kopien,
vorab benannten Erfolg-/Verletzungsprädikaten und Anschlussfenstern. JAX v4.2 hat
exakte opake Restores und Policykopien, aber keinen Sticky-Override mehr. Das ist
keine allgemeine Unfähigkeit zu Counterexamples: deterministische Gegenbeispiele
sind legitim. Es fehlt diese konkrete Robustheitsvariation.

Wiederholtes exaktes Replay ist keine neue unabhängige Stichprobe. Auch mehrere
Sticky-Folgen aus einem Checkpoint sind keine unabhängigen natürlichen Ankünfte.
Gleiche Start-RNGs garantieren bei aktionsabhängigem RNG-Verbrauch nicht identische
spätere exogene Ereignisse; die Kopplung ist zu beschreiben. Beliebiges Tauschen
von JAX-internen RNG- oder Phasenfeldern darf nicht als natürliche Fortsetzung
etikettiert werden. Jede Intervention benötigt einen geprüften Vertrag.

Für Politikvergleiche muss der interne Speicher zu Zustand und Vorgeschichte
passen. Das Abspielen alter Beobachtungen für eine neue Policy rekonstruiert einen
konditionierten Speicher, beweist aber nicht, dass sie diese Situation selbst
sicher erreicht hätte. Deshalb lokale Vergleiche und vollständige Episoden
getrennt messen; auch das Weiterreichen nach einem lokal erfolgreichen Manöver
prüfen. Alle tatsächlich simulierten Zweige werden berechnet, Restore erstattet
kein Budget.

## Wie counterexample-guided sind die vorhandenen Systeme?

| Bestandteil | OCAtari-Foundry / bereinigtes v0 | JAX v4.2 |
|---|---|---|
| Fehlergetriebener Arbeitsauftrag | Explizit | Explizit |
| Fehlerfälle reproduzieren | Replay-Rezepte, Checkpoints | Checkpoints und öffentliche Historien |
| Lokale Gegenexperimente | Fertige Probes, paired branches, teils privilegierte Labels | Allgemeine API; überwiegend selbst geschriebene Analysen |
| Erfolg, Verletzung und Anschlussfenster | SkillContract im bereinigten v0 | Vom Learner formulierbare Prädikate |
| Modellvorhersage testen | Über spezialisierte Probes und eigene Modelle | Expliziter generischer Vorhersagescorer |
| Dauerhafte Gegenbeispielsammlung | Ordner/Rezepte vorgesehen | Historien/Notizen; kein verpflichtender ausführbarer Korpus |
| Alle alten Fehler bei jeder Reparatur prüfen | Keine allgemeine automatische Garantie | Keine allgemeine automatische Garantie |
| Gegenbeispielsuche außerhalb bereits besuchter Situationen | Agent-/Suchheuristik | Agent-/Suchheuristik |
| Vollständiger Verifikator oder Korrektheitsbeweis | Nein | Nein |

Beide Systeme sind empirisch fehler- und gegenbeispielorientiert, aber kein
klassischer vollständiger CEGIS-Zyklus. Dort erzeugt ein Prüfer Gegenbeispiele zu
einer Spezifikation, und weitere Kandidaten müssen die bisherigen Fälle erfüllen.
Unsere endlichen, oft stochastischen Versuche beweisen keine universelle
Korrektheit. Ein Tod allein widerlegt auch keine sinnvolle Policy: Er kann
unvermeidbar oder eine profitable Entscheidung sein. Das lokale Gegenbeispiel
braucht eine Aussage, gegen die es spricht, etwa eine falsche Vorhersage, eine
verletzte Erfolgsbedingung oder eine gemessene bessere erreichbare Alternative.
[Begriffsgrundlage: Solar-Lezama, CEGIS](https://people.csail.mit.edu/asolar/SynthesisCourse/Lecture17.htm).

Den Wirkungsgrad des Frameworks sollte man nicht als erfundene Prozentzahl
angeben. Messbar wären verknüpfte Repair-Events: auslösender Fall, alte
Vorhersage/Policy, geplantes Experiment, tatsächlich sichtbare Rückmeldung,
Codeänderung, Ergebnis am Fall, Transfer auf neue Fälle und Regressionen.

## World Models und Counterexamples gehören zusammen

Eine starke Reparatur korrigiert häufig nicht nur eine Aktion, sondern die
Repräsentation oder Erklärung, die viele Aktionen bestimmt. Der Ablauf kann sein:

Beobachteter Fehlschlag → widerlegte Modellannahme → unterscheidendes Experiment
→ korrigiertes ausführbares Modell/Gedächtnis → andere Planung → Transferprüfung.

Illustratives Beispiel, kein nachträglich gemessener Effekt: Ein geometrisch
nahezu identisches Objektbild erfordert je nach vorheriger Bewegungsrichtung eine
andere Ausweichaktion. Der Gegenbeispielsatz zeigt, dass eine rein momentane
Abstandsregel nicht ausreicht. Ein Tracker mit Geschwindigkeit oder Phasenwissen
kann dann eine ganze Familie von Fehlern lösen. Patcht man stattdessen einzelne
Koordinaten, bleibt die Ursache bestehen.

Das erklärt, warum der Aufbau eines World Models große Sprünge bringen kann:
Er verallgemeinert viele Einzelbeispiele zu einer gemeinsamen handlungsrelevanten
Struktur. Die Gegenbeispiele steuern, welche Struktur hinzugefügt oder geändert
werden muss. Neues latentes Gedächtnis, ein Belohnungsmodell oder eine andere
Abstraktion sind vollwertige Repairs; die Architektur darf wechseln.

Zu messen ist die ausführbare Vorhersage bzw. Handlungsentscheidung, nicht die
Länge von MODEL.md. Interessant sind Fälle, in denen ein Modell die falsche Aktion
besser bewertet als eine empirisch gute Alternative, außerdem zeitliche Fehler,
verpasste Ressourcen und Unsicherheit. Ein Modell kann viele triviale Größen
richtig vorhersagen und beim einzigen entscheidenden Kollisionsereignis versagen.
Der Value-Equivalence-Ansatz behandelt die Relevanz eines Modells für Planung;
er beweist keinen Leistungseffekt unseres LLM-Scaffolds.
[Grimm et al., 2020](https://proceedings.neurips.cc/paper/2020/hash/3bb585ea00014b0e3ebe4c6dd165a358-Abstract.html).

Auch bessere lokale Vorhersage garantiert keinen höheren Episodenreturn. Ein
übervorsichtiges Kollisionsmodell kann alle lohnenden Wege blockieren. Deshalb
Vorhersagefehler, lokale Entscheidungsgüte, Fähigkeitserwerb und Episodenreturn
nebeneinander berichten und keine Proxyverbesserung zum eigentlichen Ziel erklären.

## Was wir möglicherweise übersehen

1. **Verpasste Möglichkeiten erzeugen oft keinen sichtbaren Fehler.** Ein Agent
   kann konsistent schwach spielen. Nur Todesfenster zu sammeln entdeckt keine
   nie versuchte Belohnungsquelle. Positive Vergleichsverläufe, konkurrierende
   Hypothesen und gezielte Erkundung neuer Fähigkeiten gehören dazu. Solche Fälle
   sind zunächst Opportunity-Hypothesen, keine bewiesenen Counterexamples.
2. **Die Besuchsverteilung begrenzt die Entdeckung.** Reparaturen an derselben
   frühen Phase erreichen eventuell nie die nächste Mechanik. Separate Fähigkeits-
   kandidaten und abgesicherte Übergänge können neue natürliche Ankünfte liefern.
3. **Mangelndes Gedächtnis kann wie ein Kontrollfehler aussehen.** Wenn die aktuelle
   Beobachtung mehrere Zustände zusammenfasst, benötigt die Policy neue historische
   Merkmale oder Unsicherheitsrepräsentation; zusätzliche Schwellen helfen wenig.
4. **Das Orakel kann falsch oder zu kurzsichtig sein.** Verzögerter Tod,
   ungenaue Boxen und ungeprüfte Endbedingungen verfälschen die Repair-Richtung.
   Öffentliche unbekannte Labels müssen unbekannt bleiben. Privilegierte Labels
   können zunächst nur im Koordinator zur Messinstrumentprüfung dienen; sobald
   deren Resultate Auswahl oder Learner-Rückmeldung beeinflussen, ist dieser
   Einfluss Teil der deklarierten Bedingung.
5. **Einzelreparaturen haben Wechselwirkungen.** Lokaler Erfolg kann spätere
   Anschlüsse zerstören oder seltene Fehler vermehren. Korpus-Regression plus
   frische natürliche Episoden statt nur Wiederholung des reparierten Falls.
6. **Arbeitsbudget ist nicht nur Framezahl.** Instrumentenbau, Kontextgröße,
   Transport, Modellaufrufe und Prüfaufwand können unterschiedliche Strategien
   begünstigen. Gleiche Frames und gleiche Zeit messen verschiedene Effizienzfragen.
7. **Ohne Vergleichsarm kennen wir den Beitrag von Counterexamples nicht.** Ein
   besseres Modell kann durch gezielte Widerlegung oder durch allgemeine Erkundung
   entstanden sein. Vollständige Lernreplikate und passende Gegenbedingungen fehlen.

Die Annahme von weiterem Potenzial ist plausibel. Seine Größe ist aus diesen
Fallstudien nicht bestimmt; ein besserer Scaffold kann helfen, garantiert aber
keinen bislang unentdeckten hohen Score oder Transfer über Spiele.

## Eine untersuchbare Versuchsstruktur

Zuerst die Spielimplementierung, Sensorversion, Modell/Effort, Policyformat,
Arbeitsauftrag und Budgets fixieren. OCAtari gegen JAX allein ist keine Ablation
des Reparaturverfahrens: dabei ändern sich zugleich Dynamik und Beobachtungen.

Ein möglicher erster Vergleich bei konstantem öffentlichen Informationszugang:

| Arm | Rückmeldung / Experimentauswahl |
|---|---|
| Baseline | Budgetangepasste, nicht gezielt fehlergerichtete Fenster und Tests |
| CE-Methode | Gegenbeispielgerichtete Fenster und Tests mit Repair-Prüfung |

Modell/Effort, Ausgangspolicy, Werkzeugmöglichkeiten, Arbeitsbudget und
Informationsrechte müssen übereinstimmen. Weitere Faktoren wie ausführbares
World Model, automatische Regression, Suchhorizont oder Sticky Actions danach
separat variieren. Nicht alle Werkzeuge und den Prompt gleichzeitig ändern und
den gesamten Unterschied als CE-Effekt ausgeben. Kein privilegierter Diagnosearm.

Für einen kleinen Mechanismustest kann ein eingefrorener gemeinsamer Fehlerkorpus
mit gleichem Startcontroller verwendet werden. Das misst Reparaturleistung gegeben
diese Fälle, nicht autonome Entdeckung. Die spätere End-to-End-Studie lässt Agenten
selbst Fälle erreichen/auswählen und berechnet alle Suchkosten. Ein Agent im
Baselinearm kann selbst Gegenbeispiele analysieren; dann misst der randomisierte
Vergleich das Angebot des Werkzeugs/Workflows, nicht ein garantiertes Verbot jeder
gegenbeispielartigen Denkweise. Tatsächliche Nutzung wird zusätzlich protokolliert,
ist für sich aber kein randomisierter kausaler Vergleich.

Randomisierungseinheit sind unabhängige Lernläufe bzw. vorab definierte gepaarte
Repair-Aufgaben, nicht einzelne Seeds aus derselben fertigen Policy. Mehrere
Spiele und Startläufe verwenden; konkrete Replikatzahl erst mit Budget und
gewünschter Präzision festlegen. Gemeinsame Finalpanels nur nach unabhängigem
Freeze aller Kandidaten und ohne Weitergabe früherer Finalinformationen.

Primär: vollständige natürliche Episodenreturns und HNS, mit Guard-/Fehleranteilen
separat. Zusätzlich: Transfer auf neue Fehlerfälle, Wiederauftreten alter Fehler,
Fähigkeitsreichweite, Kosten pro bestätigter Verbesserung und Anteil unknown.
Über Fälle/Seeds innerhalb eines Lernlaufs nicht so bootstrappen, als wären es
unabhängige Lernläufe. Auch fehlgeschlagene Lernläufe gehören zum Methodenvergleich.

Privilegiertes Training mit eingeschränkter Ausführung ist eine etablierte
Fragestellung; asymmetric actor-critic demonstriert dieses Prinzip, ist aber
kein Nachweis speziell für gegenbeispielgeleitete Programmreparatur.
[Pinto et al., 2017](https://arxiv.org/abs/1710.06542).

## Umsetzung und Prioritäten

Bereits umgesetzt: mehrteiliges Policyformat mit vollständigem Source-Freeze,
make_policy(), Aktionsnamen, kürzerer Auftrag, optionale Modell-/Frontiernotizen.
Noch offen und nicht ausgeführt: öffentliche portierte Probes, automatischer
CE-Korpus, gezielte Suche, veränderte Zufallsregimes oder Lernstudie.
Privilegierte Diagnose ist ausdrücklich ausgenommen.

Empfohlene nächste Reihenfolge: (1) öffentliches ausführbares Gegenbeispiel- und
Regressionsformat samt Prädikat-/Unknown-Vertrag; (2) mehrere Ankünfte und
Anschlussfenster, Policyzustand und Kosten korrekt koppeln; (3) ausführbare Modell-/Entscheidungsprüfungen; (4) kontrollierte Lernarme
bei gleichem öffentlichem Informationsvertrag.
Ein kleiner Automatismus sollte das Identifizieren und Wiederprüfen übernehmen;
der Agent entscheidet weiterhin, ob Modell, Gedächtnis, Planer oder Policy zu
ändern sind. Harte Pflicht zur Erfüllung jedes alten lokalen Tests ist in einer
Returnoptimierung ungeeignet: eine global bessere Policy darf einen lokalen Tradeoff
machen, muss ihn aber benennen und außerhalb des Trainingskorpus bestätigen.

## Lokale Quellen und Prüfumfang

Direkt gelesen: `ocatari-scaffold-vo-empty@f366745` README, AGENT_START,
RUN_PROMPT, arcade/lab.py, probes.py, life.py, measure.py, promote.py und audit.py;
`source/seaquest-framework/main@0d95aaf` AGENT_START und object_env.py;
`jaxatari-scaffold-v4.2@179d639` V4.md, V4_2.md, SENSOR.md, RUN/TOOLS,
environment.py, broker.py, supervisor.py und Policyworker; frühere Reflexion
`26f0f44:research/jaxatari/sol_pair_2026-09-07/REFLECTION_REVIEW.md`.

Die Einordnung beruht auf Code-/Vertragsprüfung und erhaltenen Lernberichten,
nicht auf neu ausgeführten Spielen oder kontrollierten Wirkungsnachweisen.
