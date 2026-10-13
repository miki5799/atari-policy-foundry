# Vom Spielversuch zur überprüfbaren Entdeckung

Forschungssynthese vom 12. September 2026. Ausgewählte Atari-Experimente aus den erhaltenen Projektunterlagen bis einschließlich 11. September; ergänzende Prüfung lokaler v5-Aufzeichnungen am 12. September. Koordinatoranalyse, kein neuer Lernlauf. Die Quellkopien und ihre Git-Commits beziehungsweise Dateihashes stehen in [sources.json](sources.json).

**Die zentrale Erkenntnis:** Ein Sprachmodell kann unter begrenztem Spielzugriff ausführbare, teilweise leistungsfähige Atari-Strategien entwickeln. Unser bisheriges Verfahren findet solche Strategien jedoch nicht zuverlässig in jedem unabhängigen Anlauf. Der Fortschritt liegt deshalb sowohl in einzelnen Policies als auch darin, Leistungsfähigkeit, Entdeckungszuverlässigkeit und experimentelle Gültigkeit zunehmend auseinanderzuhalten.

**1. Was wir untersucht haben**

Die gemeinsame Forschungsfrage lautet: Kann ein KI-Agent aus einer Spielbeschreibung, erlaubten Beobachtungen und selbst gewählten Experimenten ein brauchbares Verständnis einer dynamischen Umgebung aufbauen und daraus eine eigenständig ausführbare Steuerung programmieren?

Der Agent entwickelt während des Lernens Programmcode und Hilfswerkzeuge. Eine Policy ist das resultierende Steuerungsprogramm: Es entscheidet anhand der aktuellen Beobachtung und gegebenenfalls eines eigenen Gedächtnisses über die nächste Aktion. In den hier betrachteten JAXAtari-Verträgen ist das finale Artefakt eine isoliert ausgeführte Python-Datei. Das Sprachmodell ist der Entwickler dieses Artefakts; die finale Policy muss die Episoden innerhalb der erlaubten Schnittstelle selbst spielen.

Damit untersuchen wir insbesondere vier Fähigkeiten: aus Beobachtungen eine handlungsrelevante Darstellung bilden, Bewegungen und Folgen von Aktionen vorhersagen, Fehlversuche in bessere Steuerung übersetzen und auf zuvor nicht benutzten Spielstarts erfolgreich bleiben. Das ist eine Untersuchung agentischer Programmentwicklung und empirischer Modellbildung. Die dokumentierten Scores sind kein Beleg für das Training eines universellen neuronalen Atari-Spielers.

Wir haben unterschiedliche Informationsbedingungen erprobt. Historische RGB-Versuche mussten aus Bildpixeln selbst Objekte gewinnen. OCAtari-Versuche verwendeten aus dem Emulator abgeleitete Objektinformationen. JAXAtari-Versuche verwendeten eine gesonderte Spielimplementierung mit einer definierten öffentlichen Objektbeobachtung. Objektpositionen und semantische Klassen erleichtern Wahrnehmung; sie geben aber nicht automatisch verlässliche Kollisionsgeometrie, Geschwindigkeiten oder versteckte Phasen preis. Diese Versuchsarten stellen unterschiedliche Aufgaben und dürfen nicht als einheitlicher Benchmark zusammengelegt werden.

**2. Wie sich das Verfahren entwickelt hat**

| Entwicklung | Konkreter Schritt | Wissenschaftliche Bedeutung |
|---|---|---|
| Frühe spielbezogene Versuche | RGB-Wahrnehmung, Objektcontroller, Routen, Planer und kumulative Reparaturen in getrennten Entwicklungslinien | Zeigten, welche Verhaltensweisen grundsätzlich erreichbar sind; vorhandene Policies und Briefings begrenzen Aussagen über unabhängige Entdeckung. |
| Reproduzierbare Ausgangslage | Historien erhalten, Testseed-Verbrauch zusammengeführt, Laufzeit und Policies eingefroren; Seaquest-Planer vollständig validiert | Ein Resultat erhält eine nachvollziehbare Identität; ein zurückgesetzter Branch macht benutzte Testdaten nicht wieder frisch. |
| Minimales JAXAtari-Gerüst | Spielhandbuch, generische Anleitung, definierte Beobachtung, leeres Gedächtnis, kein geerbter Lösungsprogrammcode | Neue Kontexte erlauben Entdeckungsversuche ohne Übertragung der bisherigen projektspezifischen Lösungen. Vorwissen des vortrainierten Sprachmodells bleibt vorhanden. |
| v2 bis v3.0.2 | Schnittstellenprüfungen, kompaktere Historien, ein gemeinsamer Experimentierkern, begrenzte parallele Auswertungen und größere Historienquote | Technische Fehler und Verwaltungsaufwand sollen weniger Lernmöglichkeiten verbrauchen. Eine bestandene Softwareprüfung belegt noch keinen Lernfortschritt. |
| v4 | Explizites Aktionsmodell, Vorhersagetests über mehrere Zeithorizonte, Kandidatenvergleich, einmalig nutzbare geschützte Entwicklungsgruppen und begründeter früher Stopp | Hypothesen und Auswahlentscheidungen werden überprüfbarer. Die Strukturprüfung der Dokumente garantiert keine inhaltlich richtige Theorie. |
| v4.1 und v4.2 | Exaktes STOP-Format öffentlich gemacht; v4.2 bewahrt die ursprünglichen Budgets, entfernt Sticky Actions und verwendet keine zufälligen Startwartezeiten | Behebt einen realen Schnittstellenfehler und ermöglicht einen engeren Vergleich der Steuerungsbedingungen. |
| v5.x | Keine Sticky Actions, zufällige NOOP-Starts, kürzere frische Budgets; v5.2 entfernt verpflichtende Modell-/Frontier-/STOP-Dokumente | Erprobt andere Suchbedingungen und geringere Dokumentationspflicht. Mehrere Bedingungen ändern sich zugleich; daraus folgt kein isolierter Effekt einer einzelnen Änderung. |
| Replikation und Ablation | Eine neue unabhängige v4-Entdeckung; anschließend beide festen v4-Policies unter beiden Sticky-Bedingungen auf gemeinsamen Seeds getestet | Trennt die Wiederholung der Entdeckung von der Wirkung der Steuerung auf bereits entwickelte Policies. |

Die Versionsnummern bezeichnen verschiedene Verträge und Entwicklungszweige. Sie sind weder eine lückenlose zeitliche Reihenfolge noch eine Leistungsskala. Die drei Ms.-Pac-Man-v5.x-Entdeckungen starteten beispielsweise in der Reihenfolge v5.2, v5.1.2, v5.1.

Der ideale Arbeitszyklus lässt sich als folgende Folge lesen:

**Beobachten → konkrete Fehlerhypothese → Vorhersage → kleines Experiment → Policy ändern → vollständige Entwicklungsepisoden → einmalige Endprüfung.**

Ein Beispiel für einen strukturellen Eingriff stammt aus dem historischen RGB-Asterix: Die Spielerlokalisation wechselte von einer Zusammenfassung aller gelben Pixel zur größten zusammenhängenden gelben Komponente. Der Bericht dokumentiert für Seed 1 einen Anstieg von 21.400 auf 415.500 Punkte und auf einem separaten Fünf-Seed-Panel einen Mittelwert von 763.900 am festgelegten Zeithorizont. Das illustriert eine nützliche Wahrnehmungsreparatur; es ist keine neue kontrollierte Replikation und kein isolierter Wirksamkeitsnachweis für ein allgemeines Reparaturverfahren. [Entdeckungsprotokoll mit historischen Quellen](sources/discovery-protocol.md)

Beim Lernen waren je nach Vertrag undurchsichtige Zustandskopien erlaubt: Der Agent konnte alternative Aktionen vom gleichen Ausgangspunkt ausprobieren, ohne den privaten Spielzustand auszulesen. In der finalen Auswertung fehlte dieser Zugriff. Auch dieser Unterschied gehört zur Ressourcenbeschreibung des Lernverfahrens.

**3. Was die Ergebnisse zeigen**

Die folgende Auswahl zeigt unterschiedliche Fähigkeiten und Grenzen. Rohpunkte verschiedener Spiele sind nicht miteinander vergleichbar. „Natürlich“ bedeutet ein tatsächliches Spielende; ein Sicherheitsabbruch bei noch laufendem Spiel ist zensiert und kein vollständiger Episodenreturn.

| Spiel und Versuch | Finaler Mittelwert | Median | Evidenz und Grenze |
|---|---:|---:|---|
| Seaquest, vorhandener OCAtari-Planer | 98.845,5 | 96.560 | 20 natürliche Enden; validierte geerbte Fähigkeit, keine unabhängige Neuentdeckung. |
| Seaquest, JAX, Astra/high | 152.897,5 | 161.695 | 20 natürliche Enden; eine frische Entdeckung, andere Modell-/Laufzeitbedingungen. |
| Seaquest v4.2, JAX, Sol/xhigh | 24.886,5 | 19.280 | 20 natürliche Enden; eine andere unabhängige Entdeckung. |
| Pong, JAX, Sol/high | 18,6 | 18,5 | 20 natürliche Enden, alle 20 gewonnen. |
| Kangaroo, früher JAX-Sol/high-Lauf | 10.640 | 11.300 | 20 natürliche Enden; wiederholte Zyklen durch drei Layouts in Entwicklungsverläufen, im Finale nicht gesondert gezählt. |
| Frostbite v2, JAX, Sol/high | 3.173 | 3.000 | 20 natürliche Enden; frischer Lauf mit 30-Minuten-/500.000-Frame-Limit. |
| Frostbite v3, JAX, Sol/high | 2.884,5 | 2.835 | 20 natürliche Enden; Lernen auf Nutzerwunsch nach etwa 35 Minuten beendet. |
| Frostbite v4.2, JAX, Sol/xhigh | 5.406,5 | 5.450 | 20 natürliche Enden; andere Bedingungen und ein unabhängiger Lernlauf. |
| Asterix, JAX, Sol/high | 4.126.085 | 4.493.300 | 18 von 20 Episoden am Sicherheitslimit abgeschnitten; diese historischen Aggregate enthalten zensierte Returns. |
| Montezuma v3.0.1, JAX | kein gültiger Panelmittelwert | — | Nullbelohnung in der Entwicklung; Finale nach vier abgeschlossenen Guards und zwei Teilverläufen abgebrochen. |
| Montezuma v5, lokaler Ergebnisrecord | 100 | 100 | 100 natürliche Enden, alle genau 100 Punkte; hier Einzelrecords geprüft, kein erneuter vollständiger Laufzeitaudit. |

Quellen: [kanonischer Projektstand](sources/project-state.md), [Seaquest-Planer](sources/seaquest-ale.md), [Seaquest v4.2](sources/seaquest-v42.md), [Frostbite v4.2](sources/frostbite-v42.md), [lokales Montezuma-v5-Ergebnis](sources/montezuma-v5-local-result.json). Der lokale v5-Record hebt die Diagnose zum anderen, früheren Montezuma-Build nicht auf. Die Aussage über eine unpassierbare Startkollision ist ausdrücklich an v3.0.1 gebunden.

Bei Frostbite v4.2 beschreiben die eingefrorenen Lernnotizen vorausberechnete Landepositionen auf bewegten Eisschollen, während eines Sprungs beibehaltene Ziele sowie zeitlich abgestimmten Iglu-Eintritt und eine Bärenpassage. Bei Seaquest v4.2 kombinieren sie Kollisionsprognose, Taucherrettung und Ressourcen-/Phasenerkennung. Das macht die Entwicklung anschaulich: Aus „zum nächsten sichtbaren Objekt gehen“ wird „eine Aktion auf ihre spätere Landung oder Auszahlung abstimmen“. Diese Verhaltensbeschreibungen stammen aus erhaltenen Lernunterlagen; diese Synthese hat sie nicht neu abgespielt.

**4. Ms. Pac-Man als wichtigster Vergleichsfall**

![Alle finalen Ms.-Pac-Man-Returns, Mittelwerte und Mediane](mspacman-ergebnisse.png)

Jeder graue Punkt ist eine natürliche finale Episode. Die 260 Einzelreturns wurden aus den gespeicherten Ergebnisdateien neu aggregiert. Raute und Strich markieren Mittelwert und Median; sie sind keine Unsicherheitsintervalle. Die Gruppierung nach Verfahren ist keine gemeinsame Lernkurve.

| Versuch | Mittelwert | Median | IQM | Natürliche Episoden |
|---|---:|---:|---:|---:|
| v3.0.1, frisch | 2.468,5 | 2.470 | 2.438 | 20 |
| v3.0.2, kumulative Fortsetzung | 3.233,5 | 2.815 | 3.026 | 20 |
| v4, erste Entdeckung; Finale nachträglich autorisiert | 6.565,5 | 4.940 | 5.496 | 20 |
| v4, zweite unabhängige Entdeckung | 6.062 | 6.025 | 5.887 | 20 |
| v4.2, frisch | 1.850,5 | 1.670 | 1.601 | 20 |
| v4.2, kumulative Fortsetzung | 2.378 | 2.125 | 2.239 | 20 |
| v5.1, frisch | 1.394,9 | 1.160 | 1.167,2 | 100 |
| v5.1.2, frisch | 1.744,5 | 1.270 | 1.410 | 20 |
| v5.2, frisch | 1.517,5 | 1.170 | 1.243 | 20 |

IQM ist hier der Mittelwert der mittleren Hälfte der sortierten Episodenreturns. Er reduziert den Einfluss einzelner Extremepisoden, ersetzt aber keine unabhängigen Entdeckungsreplikate. [Daten und Nachrechnung](metrics.json)

Die erste v4-Policy verband begehbare Pelletpositionen zu einem Graphen, bewertete Geistergefahr bewegungsabhängig und passte Risikoentscheidungen an die verbleibenden Leben an. Die Entwicklungsberichte dokumentieren das Leeren des ersten Labyrinths auf sechs von acht wiederverwendeten Seeds. Die zweite Entdeckung fand ebenfalls brauchbare Routen, eine unmittelbare Kollisionsprognose und situationsabhängige Power-Pellet-Nutzung. Sie reproduzierte eine hohe finale Leistung; ein stabiler beliebig langer Zyklus durch spätere Labyrinthe ist damit nicht gezeigt.

Die drei v5.x-Policies fanden nützliche Teilmechanismen: Wege zu Pellets, lokale Gefahrenerkennung und die steigenden Belohnungen einer Geisterkette. Ihre wiederholt aus ungefähren Wandrechtecken berechneten Pixelrouten waren jedoch fragil. Ein rechnerisch freier Weg ist noch kein ausführbarer Abbiegevorgang bei vier Frames pro Aktion. Lernverläufe zeigten Stillstand, Oszillation und schlecht übertragbare Verbesserungen. Einzelne Varianten erreichten sogar die vierte Geisterbelohnung; das wurde nicht zu einer verlässlich hohen Episodenleistung. [v5.x-Code- und Ergebnisanalyse](sources/v5x-analysis.md)

Die Fortsetzungen halfen deskriptiv: v3.0.1 → v3.0.2 um 31,0 % im finalen Mittel, v4.2 → Fortsetzung um 28,5 %. Die Testpanels waren jeweils verschieden. Die zweite v4-Entdeckung blieb mit 586.183 Lernframes deutlich stärker als die v4.2-Linie nach insgesamt 1.472.372 verrechneten Lernframes. Damit erklärt zusätzliche Interaktion allein das beobachtete Leistungsgefälle nicht; ein kontrollierter Effizienzvergleich ist das ebenfalls nicht.

**5. Der gezielte Kontrollversuch zu Sticky Actions**

Sticky Actions bedeuten, dass gelegentlich die zuvor ausgeführte Aktion statt des neuen Befehls wiederholt wird. Solche stochastischen Aktionsstörungen gehören zu etablierten Atari-Evaluationsprotokollen; im ursprünglichen v4 lag ihre Wahrscheinlichkeit bei 0,25. [ALE-Dokumentation](https://ale.farama.org/environments/), [Machado et al., 2018](https://arxiv.org/abs/1709.06009)

Die schwachen v4.2-Resultate ließen zunächst die Vermutung zu, dass starke Leistung ohne diese Zufälligkeit schwieriger sei. Der dafür aussagekräftigere Versuch hielt die beiden v4-Policies unverändert und prüfte jede auf denselben 20 frischen Seeds mit und ohne Sticky Actions.

| Feste Policy | Mit Sticky Actions | Ohne Sticky Actions | Gepaarte Differenz ohne minus mit |
|---|---:|---:|---:|
| Erste v4-Policy | 5.389 | 4.901 | −488 |
| Zweite v4-Policy | 5.560,5 | 5.523 | −37,5 |

![Gepaarte Mittelwertdifferenzen mit archivierten Bootstrapintervallen](sticky-ablation.png)

Alle 80 Episoden endeten natürlich. Die deskriptiven gepaarten 95%-Bootstrapintervalle lauten −1.368,5 bis +369,0 beziehungsweise −936,5 bis +794,5 Punkte. Beide enthalten null. Es ist damit weder ein eindeutiger allgemeiner Vorteil einer Bedingung noch Äquivalenz bewiesen. Die Intervalle betreffen die festen Policies und die Seedpaare; sie messen keine Streuung des Lernverfahrens und sind nicht für zwei Vergleiche korrigiert. [Vollständiger Ablationsbericht](sources/sticky-ablation.md)

Die belastbare Beobachtung ist enger und zugleich nützlich: **Beide starken Policies können auch ohne Sticky Actions weit oberhalb der schwachen v4.2-Entdeckungen spielen.** Ein grundsätzlich niedriges erreichbares Punktelimit durch fehlende Sticky Actions erklärt diese Ergebnisse nicht. Ob Zufälligkeit während des Lernens hilfreiche Situationen erzeugt oder robustere Strategien begünstigt, bleibt offen. Ausführungseffekt und Entdeckungseffekt sind verschiedene Fragen.

**6. Wissenschaftliche Diskussion**

**Fähigkeit ist besser belegt als Zuverlässigkeit des Verfahrens.** Zwanzig oder hundert Endepisoden beantworten, wie eine bestimmte eingefrorene Policy auf dem ausgewählten Panel abschneidet. Sie sind keine zwanzig oder hundert unabhängigen Neuentdeckungen. Für viele Kombinationen aus Spiel, Modell und Vertrag haben wir nur einen Lernlauf, für ursprüngliches Ms.-Pac-Man-v4 zwei. Ein allgemeiner Erfolgssatz oder eine präzise Verteilung der Entdeckungsqualität lässt sich daraus nicht ableiten. Die Literatur zur RL-Evaluation zeigt, warum wenige Trainingsläufe und reine Punktschätzer leicht überzogene Rangfolgen erzeugen; sie empfiehlt Unsicherheitsintervalle und robustere Aggregate. [Agarwal et al., 2021](https://arxiv.org/abs/2108.13264)

**Die Repräsentation ist ein plausibler Engpass.** Die Kontraste zwischen ausführbaren Korridorplänen und fragilen Pixelrouten sowie zwischen Landungsprognosen und kurzfristigem Springen legen nahe, dass eine zweckmäßige Darstellung der Situation entscheidend sein kann. Das ist eine durch Quellcode und Lernberichte gestützte Erklärungshypothese. Ihre kausale Prüfung verlangt gezielte Komponentenvergleiche oder mehrere kontrollierte Entdeckungen. Ein schöner Modelltext oder eine erfüllte Pflichtdatei garantiert keine richtige Vorhersage; im v4-Gerüst prüft der geschützte Modellvalidierungs-Fold die Policy, kein separat vertrauenswürdig ausgeführtes Weltmodell.

**Entwicklungsfortschritt kann Auswahlverzerrung enthalten.** Beispielsweise standen beim ursprünglichen Ms.-Pac-Man-v3.0.1 einer ausgewählten Entwicklungsleistung von 4.013,75 nur 2.468,5 Punkte im Finale gegenüber. Wiederholte Auswahl auf denselben Seeds kann deren Besonderheiten begünstigen; unterschiedliche Panels und Episodenstreuung tragen ebenfalls zur Differenz bei. Die Lücke ist ein Warnsignal, kein isolierter Beweis für Overfitting. Bei v5.1.2 und der zweiten v4-Entdeckung gehörten die geschützten Tests Vorläufer-Policies. Erst das unberührte Finale prüfte die tatsächlich gewählte Endfassung.

**Mehr Gerüst ist nicht automatisch mehr Forschungserfolg.** v4 erreichte starke Ms.-Pac-Man-Ergebnisse; das beweist nicht, dass die verpflichtenden Modell- und Frontier-Dateien deren Ursache waren. v5.2 blieb auch ohne diese Dokumentationspflicht schwach; daher erklärt Dokumentationslast die schwachen Ergebnisse nicht allein. Modelleinstellung, Seed-Zuordnung, Startwartezeiten, Budgets, Entdeckungsverlauf und Implementierung unterscheiden sich. Ein universeller Gewinner lässt sich aus diesen Versionsvergleichen nicht bestimmen.

**Punkte und die gewünschte Fähigkeit können auseinanderfallen.** Der historische Kangaroo-Controller mit 30.600 Punkten sammelte vor allem Belohnung durch wiederholtes Schlagen von Affen, ohne Screen 2 zu lösen. Das ist erfolgreicher Punkterwerb, aber kein Beleg für Navigation durch das Spiel. Umgekehrt zählen ein erstmals erreichter Raum, eine Labyrinthleerung oder eine zuverlässig ausgeführte Rettung als zusätzliche Verhaltensbelege. Sie sollten neben Episodenreturn gemessen und als Entwicklungs- oder Finalbeobachtung gekennzeichnet werden.

**Fehler der Umgebung und des Verfahrens sind eigene Ergebnisse.** Montezuma v3.0.1 zeigte eine im nachträglichen Entwicklungsseed-Audit unpassierbare Startkollision. Der ursprüngliche v4-Supervisor wies sinnvolle Stoppbegründungen wegen nicht veröffentlichter exakter JSON-Feldnamen zurück. Ms.-Pac-Man-v3.0.1 stoppte an der Historienquote unterhalb seiner Spielbudgets. Diese Ereignisse sind weder reine Policy-Schwäche noch erfolgreiche vollständige Versuche. Die erste v4-Endauswertung wurde erst nach expliziter späterer Autorisierung durchgeführt; diese Herkunft bleibt sichtbar. Frühere Fehler werden durch spätere Reparaturen nicht rückwirkend aus dem Experiment entfernt.

**JAXAtari-Scores und HNS brauchen eine begrenzte Interpretation.** Frostbite v4.2 erreicht auf der verwendeten Original-Atari-Referenzskala 125,10 % HNS im Mittel; Seaquest v4.2 erreicht 59,11 %. Die Formel normiert mit historischen Zufalls- und Menschenwerten. Sie verwandelt andere Dynamiken, Sensoren und Laufbedingungen nicht in ein Experiment unter identischen Bedingungen. „Übermenschliches Atari-Spiel unter gleichen Bedingungen“ wäre deshalb stärker als die vorhandene Evidenz. Auch der hohe JAX-Asterix-Return bleibt wegen 18 zensierten Episoden eine andere Messgröße als ein Mittel vollständiger natürlicher Spiele.

**Kosten sind mehrdimensional.** Die häufigen Grenzen von zwei Stunden und einer Million nativen Lernframes begrenzen verschiedene Ressourcen. v5.x nutzte 45 Minuten und 500.000 Frames; Fortsetzungen erben zusätzlich Arbeit. Tatsächliche Tokenmengen, Wartezeiten, CPU-Konkurrenz, Unterbrechungen und frühe Stopps variieren. Viele Läufe endeten vor Ausschöpfung der Framegrenze. Die Ergebnisse erlauben deshalb keine saubere Behauptung über Token-, Rechen- oder Stichprobeneffizienz gegenüber anderen Lernmethoden. Die separate Endauswertung muss bei einer Gesamtkostenrechnung ebenfalls berücksichtigt werden.

**7. Welche nächste Untersuchung die offenen Fragen klären würde**

Ein informativer nächster Versuch wäre ein vorab festgelegter Vergleich unabhängiger Ms.-Pac-Man-Entdeckungen mit identischem Sprachmodell, Handbuch, Sensor, Budget und Startprotokoll. Als einzelne Variation bietet sich Sticky Actions während des Lernens an. Alle Endpolicies würden vor Ergebnissicht eingefroren und anschließend in beiden Ausführungsbedingungen geprüft. So ließen sich Entdeckungs- und Ausführungseffekte getrennt beschreiben. Die Anzahl unabhängiger Läufe sollte anhand erwarteter Streuung und verfügbarer Mittel geplant werden; wenige Läufe blieben zunächst ein Pilot.

Zusätzlich zum finalen Episodenreturn wären vorab definierte Verhaltensmaße hilfreich: blockierte Abbiegeversuche, Stillstand, vermeidbare Kollisionen, vollständige Labyrinthleerungen und Häufigkeit erfolgreicher Geisterketten. Solche Maße könnten die Repräsentationshypothese gezielter prüfen. Getrennte Varianten könnten danach eine ausführbare Kreuzungs-/Korridordarstellung oder Mehrgeisterprognosen untersuchen. Alle Varianten und Fehlversuche gehören in die Auswertung; Auswahl und nachfolgende Bestätigung brauchen getrennte Daten.

Diese Vorschläge sind nicht ausgeführte Experimente. Der aktuelle Beitrag besteht aus belegten Fähigkeiten, einer begrenzten Replikation starker Entdeckung, einer aussagekräftigen Ausführungsablation und einer zunehmend überprüfbaren Forschungsroutine. Die noch offene Hauptfrage ist, wie diese Routine gute Darstellungen und Strategien zuverlässig neu findet.

**Prüfumfang und Wiederherstellung**

Für diese Synthese wurden 260 gespeicherte finale Ms.-Pac-Man-Episoden auf natürliche Enden und eindeutige Seeds geprüft und Mittelwert, Median und IQM neu berechnet. Weitere 40 finale Frostbite-/Seaquest-v4.2-Records wurden auf natürliche Enden und Mittelwerte geprüft; 100 lokale Montezuma-v5-Records auf eindeutige Seeds, natürliche Enden und den konstanten Return 100. Die Sticky-Intervalle sind unverändert aus dem bereits auditierten Vergleich übernommen, keine neue Bootstrapberechnung. Quellberichte anderer Spiele werden als historische Evidenz wiedergegeben; kein erneuter vollständiger Policy-/Laufzeitaudit wird behauptet.

Lokale Statusdateien vom 8. September zeigen für Kangaroo v5/v5.1 und Montezuma v5.1 nur Zwischenstände der Evaluation. Sie werden hier weder als aktuelle laufende Prozesse noch als vollständige Endresultate ausgegeben. Diese Synthese ist eine gezielte Übersicht, kein vollständiger Audit sämtlicher historischen Spiele oder unarchivierten Fragmente.

[build_evidence.py](build_evidence.py) liest ausschließlich vorhandene Dateien beziehungsweise Git-Blobs und erzeugt [metrics.json](metrics.json), Quellenkopien, [sources.json](sources.json) und beide Abbildungen als PNG/SVG. Keine Spiele, neuen Modellaufrufe als Lerner, Evaluationen, Seedreservierungen oder automatischen Neustarts. Die Analyse gehört nicht in eine unabhängige Entdeckungskapsel.
