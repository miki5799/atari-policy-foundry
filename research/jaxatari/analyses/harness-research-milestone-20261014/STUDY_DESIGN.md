# Kleiner Journal-Instruktionspilot und Diagnosevorbereitung

Stand: 14. Oktober 2026. Dies ist ein Koordinator-/Entwicklungsdokument und kein Learnerinput. Der ausführbare Vertragsentwurf ist `journal_pilot_contract.json`; er ist absichtlich noch nicht startbar. Dieser Meilenstein enthält keine neuen Modellaufrufe, Gameplayframes oder Reservierungen.

## Forschungsfrage und einziger Faktor

Untersucht wird eine **explizite kurze Journal-Instruktion** unter einem kleinen gemeinsamen Lernbudget. Die Frage lautet, ob Fragen/Vorhersagen vor Messungen und Ergebnis-/Entscheidungseinträge danach den Lernverlauf oder begrenzten Finalreturn ändern. Untersucht werden weder die Journalarchitektur insgesamt noch automatische Kontextprojektion, Erzwingung, neue Werkzeuge oder andere Stoppregeln.

Beide Arme verwenden dieselbe qualifizierte A3.2-Wartungs-/Studienrevision, frische unabhängige Kontexte und genau sechs öffentliche Eingangsdateien. Im Kontrollarm bleibt das Briefing unverändert; im Interventionsarm wird nur die kurze Arbeitsanweisung an `RUN.md` angehängt. `study_tools.py prepare-arm` kopiert ausschließlich diese sechs Dateien und erzeugt separate Koordinatorprovenienz. Frühere Policies, Journale, Findings, Projektdokumente und Gespräche werden nicht kopiert.

Journaleinträge sind im Interventionsarm angefragt, aber weder technisch erzwungen noch zusätzlich in Folgekontext projiziert. Auch im Kontrollarm bleiben gewöhnliche Notizen erlaubt. Nach Freeze werden tatsächliche Vorhersage-/Ergebniseinträge und ihre zeitliche Beziehung zu Messungen als Manipulationsnachweis ausgewertet. Nichtbefolgung bleibt im zugewiesenen Arm erhalten. Ein vorhandenes Journal oder mehr Dokumente begründen keinen Leistungsgewinn.

## Erste Spielauswahl

| Spiel | Entscheidung für den ersten Pilot | Erkenntnis und Grenzen |
|---|---|---|
| King Kong | Vorgesehene Kernauswahl, vorbehaltlich Seeddiagnose und qualifizierter Studienrevision | Reife Bindung und drei vollständige Learner verfügbar. Zwischen-Learner-CV bei 1M etwa 11,1%; Finals haben unterschiedliche Outcomezusammenfassungen. Das ersetzt keinen identischen-Aktions-Seedtest. Vergleichsaussage bleibt auf dieses JAXAtari-Spiel und den erklärten Vertrag beschränkt. |
| Donkey Kong | Spätere optionale Replikation einer klaren Frage | Zwischen-Learner-CV etwa 54,9% bei 1M; hoher Aufwand für Präzision. Je Learner identische Finalzusammenfassungen. Deterministische Starts können Learnerkomponenten prüfen, liefern aber keine Startrobustheit. Kein Ausschluss allein wegen Determinismus. |
| Ms. Pac-Man | Mögliche spätere Erweiterung für längerfristiges Lernen und Arbeitsgedächtnis | Vorhandene Ergebnisse und Bindung verfügbar. Ein neues Budget- und Startprotokoll wäre nötig; mehrere Methodenkomponenten nicht gleichzeitig variieren. |
| Kangaroo | Eigenständige deterministische Reproduktions-/Budgetfrage | Bekannte fixed-start-Ausnahme und historisch redundante Finals. Lernfold-/Cachingänderungen sind neue Trainingsrevisionen, keine stillschweigende Wartung. |
| Pong | O24 zunächst als fachliche Auswahlentscheidung | Kann einen schnellen reaktiven Gegenfall zur vermuteten Journalhilfe oder Replayrobustheit liefern. Für diese Frage erst Seedwirkung, Aktions-/Sensorsemantik und gemeinsame Bindungsreife prüfen; Exporterunterstützung allein rechtfertigt keinen Lernlauf. |
| Asterix | Vorerst zurückgestellt | Fehlt in der geprüften 20M-Bindungsfamilie. Erst bei einem konkreten zusätzlichen Erkenntnisziel Adapter entwickeln. |
| Montezuma | Vor Hauptvergleich zunächst Bewertungsziel und konkrete Mechanismusgrenzen klären | Natural-only-Selektionsproblem synthetisch nachgewiesen; keine unbelegte Erklärung historischer absichtlicher Tode. |
| Seaquest | Gezielte bestehende Verhaltensgrenze getrennt bearbeiten | Neuere Policies/Traces auf vertikale Haie prüfen. Gesamtscores gelten nicht als Nachweis lokaler Reparatur. |

Diese Auswahl priorisiert einen kleinen interpretierbaren internen Methodenpilot. Sie ist keine finale wissenschaftliche Benchmarkliste und keine ALE-Fidelitybehauptung.

## Umfang, Budgets und Interpretation

Der aktuelle konservative Entwurf sieht **drei unabhängige Learner je Arm bei je 100.000 maximalen Lernframes** vor: sechs Learner und 600.000 Lernframes insgesamt. Gleiche 1.800 Sekunden Wandzeit als Sicherungsgrenze sind vorgeschlagen. Root muss sowohl diese Grenze als auch die getrennte Finalbelastung vor Freeze festlegen. Tatsächlich bindende Grenzen und verbrauchte Ressourcen werden berichtet; ein durch Zeitgrenzen limitierter Lauf wird nicht als reiner Framebudgeteffekt ausgegeben.

Vorgeschlagen sind drei zeitliche Blöcke mit je einem Learner pro Arm, zufällig festgelegter Armreihenfolge und serieller Ausführung zur Begrenzung gleichzeitiger CPU-Konkurrenz. Root reserviert pro Block vier neue private Finalstarts, die in beiden Armen desselben Blocks gepaart verwendet werden. Blöcke haben disjunkte Panels. Finalhorizont im Entwurf: 200.000 native Frames pro Episode, repeat4, höchstens vier Episoden je Learner; maximale zusätzliche Finalbelastung 4.800.000 Frames. Dies ist **eine separate noch nicht freigegebene Obergrenze**. Die früheren 800K-/20M-Finals werden dadurch weder ersetzt noch neu interpretiert.

Die Learnerzahl ist eine Ressourcenentscheidung für Machbarkeit, tatsächliche Interventionsnutzung und grobe Streuungsdiagnose. Sie ist keine Powerbegründung. Drei gepaarte Blöcke erreichen selbst im idealen exakten zweiseitigen Randomisierungstest nur p≥0,25. Daher bleibt der Pilot deskriptiv. Die kleine historische Streuung bei 1M kann die Varianz bei 100K nicht vorhersagen.

Eine spätere relevante Effektschwelle soll vor ihrem Versuch anhand der Frage und des vergleichbaren Kontrollmaßstabs erklärt werden. Etwa 20% Unterschied kann eine Planungsreferenz sein; beim alten 1M-King-Kong-Mittel wären das ungefähr 295 Punkte. Diese Zahl wird nicht blind auf den unbekannten 100K-Maßstab übertragen. Größere Stufen, etwa 250K und abschließend höchstens 1M je Run, sind nur nach Klärung der Budgetbedeutung und neuem festen Vertrag möglich. Keine automatische Erweiterung und kein wiederholtes Pooling bis Signifikanz. Stufen werden getrennt ausgewertet.

## Gleichheitsvertrag und Auswertung

Vor Start müssen in beiden Armen übereinstimmen: Modell/Provider/Katalog, Reasoning-/Samplingbedingungen, CLI, allgemeine Instruktionen, privater Home und Skill-/Plugin-/Delegationsgrenzen, Tools, Sensoren, Manual, Aktionsdecoder, Spiel-/Asset-/Interpreterversion, repeat/Sticky/Startregime, Entwicklungszugang, Historyquote, Lern-/Zeitlimits, Kandidatenauswahl, Freeze, Finalhorizont und Ergebnisaggregation. Einziger erklärter Unterschied ist die Journal-Arbeitsanweisung. Hashidentitäten stehen im JSON-Vertrag zunächst offen; sie werden erst nach Qualifikation der gemeinsamen neuen Revision eingefroren.

Die derzeit qualifizierte Kontextwartung `a0af1c5` verwendet CLI0.160.0 und den bestehenden Sol6.1-Katalog. Der bisherige A3.2-Supervisor erzwingt weiterhin7200s/1M. Für den kleinen Pilot ist deshalb eine **neue deklarierte Budgetrevision erforderlich**. Ein stiller Konfigurationsoverride reicht nicht. Produktiver Folgekontext und die neuen Ergebnisdimensionen müssen für die gemeinsame Studienbasis qualifiziert werden. Unterschiedliche Foundryfamilien werden dafür nicht pauschal integriert.

Primär werden alle zugewiesenen Learner, vollständige/unvollständige Paare und Unterschiede der Learner-Finalmeans dargestellt. Natürliche Episodenreturns, gültige begrenzte Horizonreturns und Betriebsfehler erhalten getrennte Nenner. Technischer Fehler wird nicht als erfundener Return0 ersetzt; Fehlversuche bleiben sichtbar, ohne automatische Wiederholung. Der ursprüngliche Freeze-Kandidat bleibt ausgewählt. Notizmenge und beste Replikation bilden keine Erfolgskriterien.

`study_tools.py reduce-pairs` reduziert bereits numerische Learnerzusammenfassungen, nicht einzelne Episoden als unabhängige Fälle. Sein exakter Signflipwert ist eine deskriptive Diagnose unter vorher randomisierter Blockzuweisung und fester Analyse; Ausfälle vollständiger Paare können Selektionsbias erzeugen und bleiben ausgewiesen. Der endgültige Pilotbericht braucht zusätzlich Interventionsnutzung, alle Einzelkosten, Endklassen und technische Fehlquoten.

## O07: ausführbarer begrenzter Seedtest

`seed_diagnosis.py` zeigt standardmäßig einen reservierungsfreien Plan: drei frische Diagnosestarts, je zwei Wiederholungen, zwei feste Aktionsfolgen und512 Entscheidungen pro Fall bei repeat4. Obergrenze: **24.576 native Frames**. Verglichen werden öffentliche Beobachtungs-/Reward-/Endklassentraces mit transportneutralen Hashes. Ein Seedlabel oder Historyhandle gilt nicht als Spielsituationsvariation. Gleicher Seed muss zunächst reproduzierbar sein; erst dann kann beobachtete Mehrseedvariation Seeds zugeordnet werden.

Echte Ausführung ist nur mit explizitem `--execute`, vollständigem eingefrorenem Rootbinding, passendem zuvor reserviertem Receipt, qualifizierter öffentlicher Capsule und neuem Ergebnis-/Progresspfad möglich. Root prüft kanonischen Ledger, neuere relevante Branch-/Quellreservierungen und lokale Registry und startet den Diagnosebroker separat. Das Skript erzeugt keine Reservierung und importiert standardmäßig keine Spielumgebung. Es übernimmt auch keinen Learnerstart. Unterbrechungen behalten einen Progressjournal-Pfad; unklare Toolwirkungen werden mit Brokerhistory abgeglichen, nicht als Rollback angenommen.

Ein endlicher identischer Trace bedeutet nur fehlende Variation im beobachteten Umfang. Wenn relevante Spielphasen nicht erreicht werden oder Same-seed-Wiederholungen differieren, bleibt das Gate offen; kein automatischer längerer Test folgt. Die nächste Diagnose erhält eine neue Frage und ein neues Budget.

## O08: anschließender Replaytest

Erst nach belegter relevanter Variation eine auf vorab erklärten Entwicklungsstarts gewonnene Aktionsfolge samt Quellpolicy einfrieren. Policy und Replay auf denselben Starts, mit gleicher Aktionssemantik und gleichem Horizont vergleichen. Vorschlag für einen separaten kleinen Diagnosevertrag: eine Referenzfolge bis8.192 native Frames, danach vier Starts × zwei Steuerungsarten ×8.192 Frames = maximal73.728 Frames einschließlich Referenzgewinnung. Root muss diesen zusätzlichen Umfang separat wählen und reservieren.

Sequenzwahl erfolgt vor Testresultaten; nach Einblick in sie wird Replay nicht nachgebessert. Gleiche Final-/Diagnosestarts dürfen nicht ungeplant als Entwicklungskontext dienen. Gemessen werden Anpassungen, Returns und konkrete Divergenzen; ohne Variation folgt keine Generalisierungsbehauptung. Eine Wiederverwendung bereits konsumierter Starts braucht expliziten deklarierten Vertrag, keine angenommene Frische.

## Verfügbare Nachweise und verbleibende Gates

Neue Offlineanalyse, Originalfilterdiagnose und synthetische Tooltests sind umgesetzt. Noch offen sind Budgetentscheidung, neue kleine gemeinsame Source-/Budgetrevision, produktive Kontextqualifikation, Ergebnisvertrag auf dieser Revision, Rootreservierung, realer Seedtest und tatsächliche unabhängige Pilotdurchführung. Dieser Entwurf ist die ausführbare Vorbereitung dafür; er markiert diese Arbeiten nicht als erledigt.
