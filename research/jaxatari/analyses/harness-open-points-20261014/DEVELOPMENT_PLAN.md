# Entwicklungsplan für Harness, Kontext, Scaffolds und Vergleiche

Stand: 14. Oktober 2026. Grundlage: [Repository-Abgleich](RESULT.md) und [versionierte Belege](audit.json). Dieser Plan deckt alle 27 Punkte mit ihren ursprünglichen Erkenntnis- und Entwicklungszielen ab. Die Umsetzung einzelner Pakete wird nach Befunden und verfügbarem Budget konkretisiert.

Das Entwicklungsziel ist eine Forschungspipeline, in der ein Run mit dem beabsichtigten Kontext startet, Informations- und Ressourcenverbrauch nachvollziehbar bleiben und Ergebnisse die gestellte Forschungsfrage beantworten. Darauf aufbauend sollen Scaffold-Komponenten, Harnesses und wiederverwendbare Fähigkeiten gezielt verbessert und vergleichbar untersucht werden.

Die nächsten Arbeiten konzentrieren sich auf Startfähigkeit, Ergebnisverträge und Messbarkeit. Größere Vergleichsserien folgen, sobald ihre Bedingungen belastbar definiert sind. Pi, neue Spiele und spezielle Policy-Reparaturen können danach anhand ihres erwarteten Nutzens priorisiert werden. Vorbereitende Quellen- und Artefaktanalyse kann parallel beginnen.

## Ausgangslage und Umgang mit erledigten Punkten

Der Abgleich enthält vier erledigte, zwölf teilweise erledigte und elf offene Punkte. Erledigt sind O04, O05, O21 und O23 innerhalb ihres angegebenen Berichts-, Vertrags- oder Ergebnisumfangs. Ihre Ziele werden als dauerhafte Anforderungen weitergeführt. Sie begründen keinen allgemeinen Methoden- oder Leistungsvorteil.

Die drei 20M-Ergänzungen und alle sechs Donkey-Kong-/King-Kong-A3.2-Wiederholungen besitzen abgeschlossene Finals. Sie werden ausgewertet und erhalten; neue Läufe sind für einen Ergebnisnachtrag unnötig. Die ursprüngliche Frage, weshalb jeweils drei Wiederholungen gewählt wurden, wird durch ihre Fertigstellung nicht beantwortet. Der Umfang künftiger Studien braucht eine eigene Begründung.

Die aktuelle technische Blockade ist konkret: A2 verwendet einen fehlenden CLI-Pfad. A3.2 verlangt CLI 0.160.0, während der konfigurierte Hostpfad im Audit 0.162.0-alpha.17.2 lieferte. Diese Angaben sind datierte Befunde und vor einer Implementierung erneut zu prüfen. Historische Runs behalten ihre ursprünglichen Runtimeidentitäten.

## Was feststeht und was während der Entwicklung offenbleibt

Feststehen müssen die Forschungsfrage, die zulässigen Informationen, Ressourcen- und Bewertungsregeln sowie der Nachweis, mit dem ein Ziel als erreicht gilt. Innerhalb dieser Grenzen können Schnittstellen, Speicherformate, Adaptertechnik, Suchverfahren und Reihenfolge anhand der tatsächlichen Probleme gewählt werden.

- Jede Arbeit startet mit einer kurzen Frage: Welches Problem soll gelöst werden, welche Beobachtung würde die nächste Entscheidung ändern und welcher kleinste sinnvolle Arbeitsumfang beantwortet diese Frage?
- Zuerst vorhandene Artefakte nutzen. Neue Tests beantworten konkrete neue Unsicherheiten; vorhandene unveränderte Verifikation wird wiederverwendet. Es gibt keine Pflichtzahl an Tests, Dokumenten oder Hypothesen.
- Ein negativer Befund kann eine Erkenntnisfrage beantworten. Er ersetzt keine fehlende Implementierung. Wird eine Funktion zurückgestellt oder ein Ziel geändert, bleibt diese Entscheidung mit Grund sichtbar.
- Technische Wartung und wissenschaftliche Intervention werden getrennt beschrieben. Änderungen an Informationszugang, Lernkosten, Startverteilung, Stoppregeln oder Bewertung werden vor neuen Runs als neue Versuchsbedingungen festgelegt.
- Die konkreten Laufzeit- und Auswertungsverträge werden vor Ausführung eingefroren. Neue Erkenntnisse können den nächsten Vertrag verändern; sie verändern keine bereits laufende oder abgeschlossene Studie rückwirkend.
- Zeit-, Frame- und gegebenenfalls Tokenlimits erhalten eine explizite Bedeutung. Wandzeit, aktive Lernzeit, Lernframes, Diagnoseframes und Finalframes bleiben unterscheidbar. Obergrenzen sind keine Messung des tatsächlichen Aufwands.
- Koordinatoranalysen, dieser Plan und historische Findings bleiben außerhalb unabhängiger Discovery-Kapseln. Ein Reparaturlauf mit vorhandener Policy ist eine Fortsetzung oder gezielte Intervention und wird entsprechend benannt.
- Dokumentation und Koordination gehören auf einen Arbeitsbranch von `main`. Runtime- und Policy-Arbeit startet vom passenden, gepinnten Implementierungsbranch. Die beiden Foundry-Implementierungen und das ursprüngliche Seaquest-Repository bleiben getrennt verfügbar; gemeinsame Verträge bewirken keine automatische Codeintegration.
- Vor neuer Evaluation gelten der kanonische Ledger, neuere relevante Ergebnisse und der autoritative lokale Registry-Pfad. Reservierungen erfolgen vor Ausführung; fehlgeschlagene Starts und verbrauchte Panels bleiben erhalten. Bei gepaarten Tests wird die gemeinsame Nutzung eines Panels vorab im reservierten Vergleichsvertrag erklärt. Bereits verbrauchte Finals werden nicht nachträglich als frische Vergleichsdaten verwendet. Dieser Plan reserviert oder startet nichts.

## Abfolge und Entscheidungsstellen

| Abschnitt | Ziel | Bedingung für den nächsten Schritt |
|---|---|---|
| A · Start und Kontext | Eine qualifizierte Revision startet mit den vorgesehenen Instruktionen, Tools und Informationsgrenzen. | CLI-/Katalogidentität, Startprüfung und der relevante Kontext sind belegt; erkennbare Konfigurationsfehler werden vor Reservierung abgefangen. |
| B · Ergebnisse und Betrieb | Abschlussstatus, Budget, History und relevante Modell-/Toolarbeit sind nachvollziehbar. | Die für den geplanten Versuch benötigten Ereignisse und Aggregationsregeln funktionieren; Kapazitäts- und Unterbrechungsgrenzen sind erklärt. |
| C · Spiel- und Startprotokoll | Die ausgewählten Spiele und Starts prüfen die beabsichtigte Fähigkeit oder Generalisierung. | Seedwirkung, deterministische Ausnahmen, Adapterreife und Auswahlgründe sind dokumentiert. |
| D · Kontrollierter Vergleich | Eine klar benannte Intervention wird mit unabhängigen Learnern unter vergleichbaren Bedingungen untersucht. | Vorab erklärter Umfang, gemeinsame Evaluation, vollständige Ergebnisbasis und angemessene Unsicherheitsdarstellung. |
| E · Fähigkeiten und Policy-Reparaturen | Konkrete Verhaltensgrenzen und Wiederverwendung werden gezielt untersucht. | Der lokale Verhaltenserfolg und die Reichweite eines möglichen Leistungsgewinns sind getrennt belegt. |
| F · Alternative Harness | Pi erfüllt den gemeinsamen Forschungs- und Betriebsvertrag. | Adapterkonformität und dokumentierte Unterschiede vor einem Leistungsvergleich. |
| G · Literatur und Einordnung | Eigene Ergebnisse werden gegenüber tatsächlich vergleichbaren Referenzen eingeordnet. | Quellen- und Protokollunterschiede bleiben bei jedem Vergleich sichtbar. |

Die Abfolge ist eine Abhängigkeitsstruktur, kein starrer Kalender. A und die Grundarbeit von B haben Vorrang. Bestehende Ergebnisanalysen, Kapazitätsanalyse, Auswahlkriterien und Literaturinventar können parallel entstehen. C und die Vergleichsplanung aus D beeinflussen sich gegenseitig. E und F sind getrennte Entwicklungsrichtungen; beide müssen nicht abgeschlossen sein, bevor ein erster sinnvoller Scaffold-Vergleich stattfinden kann.

Für den ersten Arbeitsdurchgang sind fünf konkrete Ergebnisse vorgesehen: eine Entscheidung über die qualifizierte CLI-Revision, ein reparierter Start-/Freeze-Vertrag, ein eindeutiger Ergebnisvertrag, eine Bestandsanalyse von History und Replikationen sowie der Entwurf eines einzelnen kontrollierten Vergleichs. Danach werden Umfang und nächste Pakete neu priorisiert.

## A Startfähigkeit und nachweisbarer Kontext

### O11 Startpfad und Freeze-Metadaten korrigieren

**Intendiertes Ziel:** Ein vorbereiteter Run verwendet die beabsichtigte Runtime, und sein Informationsvertrag beschreibt alle tatsächlich erlaubten Zugriffe.

**Arbeitsauftrag:** Auf den passenden Baseline-Branches den CLI-Pfad, die unterstützte Version und wesentliche Runtimeidentitäten vor einer Panelreservierung prüfen. Fehler wie fehlende Datei oder inkompatible Version müssen verständlich und früh auffallen. Den Freeze-Vertrag um öffentliche History und weitere vorhandene Informationswege ergänzen und mit den exportierten Tools abgleichen. Ausgeführte Isolationstests bleiben vor dem Learnerstart verpflichtend; spätere Startfehler werden mit ihrer Reservierung erhalten.

**Abschluss:** Startmanifest und Freeze-Vertrag stimmen mit dem realen Launcher und den verfügbaren Tools überein. Gezielte Fehlerszenarien zeigen die frühe Ablehnung. Historische Freeze-Dateien bleiben unverändert; nötige Erläuterungen werden als datierte Ergänzungen geführt.

**Gestaltung und Abhängigkeit:** Expliziter Pfad, kontrollierte Auflösung oder eine andere reproduzierbare Bereitstellung sind möglich. Gemeinsam mit O19/O20 bearbeiten; Ergebnisfelder aus O06 berücksichtigen.

### O19 Kontextbereinigung unter einer verfügbaren CLI qualifizieren

**Intendiertes Ziel:** Die vorgesehenen Kontextbedingungen lassen sich mit einer verfügbaren, eindeutig identifizierten CLI reproduzieren.

**Arbeitsauftrag:** Entscheiden, ob die bereits qualifizierte CLI bereitgestellt oder eine neue CLI-/Katalogrevision vorbereitet wird. Die Wahl wird nach Reproduzierbarkeit, Wartbarkeit und verfügbaren Schnittstellen getroffen. Privaten Home, Skill-/Pluginzugriff, Delegation, Katalogeingriff, Toolangebot und verbleibende Instruktionsquellen für diese Revision prüfen. Den Versionscheck erst nach der Qualifikation anpassen.

**Abschluss:** Runtime und Katalog sind gepinnt, der Startpfad akzeptiert die qualifizierte Kombination, und der gewünschte Kontextumfang ist durch Request-/Kontextbelege dokumentiert. Frühere Nachweise bleiben ihren damaligen Versionen zugeordnet.

**Gestaltung und Abhängigkeit:** Weder ein automatisches Upgrade noch ein Downgrade der gesamten Desktopinstallation ist vorgegeben. Eine getrennt bereitgestellte qualifizierte CLI ist eine mögliche Lösung. O11, O20 und O21 bilden den gemeinsamen Vertrag.

### O20 Produktive Requests und Folgekontext nachweisen

**Intendiertes Ziel:** Nachvollziehbar ist, welche Anweisungen und Werkzeuge der Learner im tatsächlichen Ablauf erhält, einschließlich der erlaubten Capsule-Lektüre.

**Arbeitsauftrag:** Initialen Aufruf und mindestens den für die Forschungsfrage relevanten Folgekontext über den produktiven Launchpfad untersuchen. Relevant ist beispielsweise, ob nach Dokumentlektüre weitere Skills oder Anweisungen auftauchen. Modell-/Katalogkombinationen einzeln qualifizieren, soweit sie eingesetzt werden sollen. Die Aussagegrenze abgefangener Requests ohne Inferenz ausdrücklich von einem produktiven Folgeaufruf trennen. Falls dafür Modellaufrufe nötig werden, erhalten sie einen begrenzten eigenen Diagnosevertrag.

**Abschluss:** Erfassungspunkt, Runtimeidentität, Kontextquellen und beobachtbare Tooldefinitionen sind belegt. Zeichen, lokale Tokenmessung und Provider-Usage werden korrekt bezeichnet. Nicht einsehbare providerseitige Zusätze bleiben eine erklärte Grenze.

**Gestaltung und Abhängigkeit:** Receiver, Transportinstrumentierung oder eine andere belastbare Erfassung sind möglich. Keine bestimmte API wird vorausgesetzt. Grundlage sind O19/O21; O18 soll die Nachweise mit dem Ablauf verbinden.

### O21 Anweisungsquellen getrennt halten

**Intendiertes Ziel:** Eine Kontextänderung ist einer bestimmten Quelle zurechenbar.

**Arbeitsauftrag:** Die bereits erfüllte Trennung als dauerhafte Anforderung übernehmen: allgemeine Modellanweisungen, Katalog, Tooldefinitionen, Launcheroptionen, Umgebung, privater Home und Capsule-Inhalt erhalten eigene Identitäten. Bei einer Revision beschreiben, welche Ebenen geändert wurden und welche bewusst gleich bleiben. Eine allgemeine Behauptung wie „bereinigter Kontext“ reicht als Vergleichsfaktor nicht.

**Abschluss:** Ein Quellenmanifest und eine Änderungsliste machen die Bedingungen verständlich. Für unveränderte Komponenten genügt vorhandene Verifikation; neue relevante Änderungen werden gezielt geprüft.

**Gestaltung und Abhängigkeit:** Manifestformat und Granularität bleiben frei, solange Herkunft und Unterschiede rekonstruierbar sind. Diese Regel begleitet O19/O20 sowie alle Kontext- und Harnessvergleiche.

### O22 Dokumentrecherche begrenzen und Quellen wiederverwenden

**Intendiertes Ziel:** Dokumentrecherche bleibt überprüfbar und aktuell, ohne unnötige Ausgabe oder wiederholte Lektüre.

**Arbeitsauftrag:** Den persönlichen Rechercheablauf bei Bedarf um sinnvolle Such-/Fetch-Begrenzung, gezielten Abschnittsabruf und Wiederverwendung gelesener Quellen ergänzen. Quellen erhalten Datum beziehungsweise Version und einen Grund für erneute Prüfung. Vertiefung muss möglich bleiben, wenn die gekürzte Ansicht eine Entscheidung nicht trägt.

**Abschluss:** Ein typischer Ablauf zeigt, wie begrenzte Ausgaben, Quellenverweise und Aktualitätsprüfung zusammenarbeiten. Aufwand kann durch Ausgabeumfang, wiederholte Abrufe oder Kontextverbrauch beurteilt werden; bloße Anzahl gelesener Dateien ist kein Qualitätsmaß.

**Gestaltung und Abhängigkeit:** Skill-Regeln, Hilfswerkzeuge oder vorhandene Connectorfunktionen sind möglich. Dies ist eine eigenständige Effizienzverbesserung des Koordinators; persönliche Skills gelangen dadurch nicht automatisch in Learner-Kapseln. Kein Hindernis für den ersten Gameplayvergleich.

## B Ergebnisverträge, Messbarkeit und Betrieb

### O06 Abschluss, Zensierung und Fehler korrekt aggregieren

**Intendiertes Ziel:** Technischer Abschluss und wissenschaftlich relevante Episodenenden werden über die gesamte Berichtskette korrekt behandelt.

**Arbeitsauftrag:** Gemeinsam beschreiben, wie Broker, Supervisor, Archive und Benutzeroberflächen natürliches Game-over, Frame-/Entscheidungshorizont, operativen Timeout, Nutzerabbruch, Learner-/Simulatorfehler und nachgelagerten Reportingfehler repräsentieren. Ein vollständig ausgeführter Horizonlauf darf technisch erfolgreich sein und bleibt zugleich ein begrenzter Return. Aggregationen nennen Nenner, fehlende Werte und die Bedeutung natürlicher Teilmengen.

**Abschluss:** Wenige gezielte Fälle verfolgen jede relevante Endklasse durch die Berichtskette. Ein Reportingfehler entwertet kein korrekt abgeschlossenes Gameplay; Zensierung wird nicht als natürliche Episode dargestellt. Retrospektive Ableitungen aus alten Daten sind versioniert und erhalten die Originale.

**Gestaltung und Abhängigkeit:** Neue Felder, getrennte Statusdimensionen oder kompatible Zusatzmetadaten sind möglich. Die Semantik muss eindeutig sein. Früh bearbeiten; Grundlage für O01, O04, O12 und jede Ergebnisbehauptung.

### O10 History-Kapazität zum zugesagten Budget passend gestalten

**Intendiertes Ziel:** Speichergrenzen und Datenzugriff sind ein transparenter Teil des Lernvertrags; zugesagte größere Budgets scheitern nicht unerwartet an einer ungeprüften Historyannahme.

**Arbeitsauftrag:** Vorhandene Runs nach Historywachstum, Frames, öffentlichen Operationen, Kompression und Abbruchursachen auswerten. Zielbelastung und praktikable Reserve für die beabsichtigten Verträge bestimmen. Erst anhand dieser Daten über Kapazität, verlustfreie Kompression, Auslagerung oder einen bewusst begrenzten Informationsvertrag entscheiden.

**Abschluss:** Reproduzierbare Analyse und gezielte Prüfung zeigen die Tragfähigkeit der gewählten Lösung. Verfügbare Information und Quoten bleiben erhalten oder werden als methodische Änderung deklariert. Eine Hochrechnung von 1M auf 20M ohne Daten genügt nicht.

**Gestaltung und Abhängigkeit:** Keine Speicherarchitektur ist vorgegeben. Vorhandene Rohdatenanalyse kann sofort starten; O18 unterstützt Kostenmessung, O09 kann redundante Evaluationen sichtbar machen. Neue Verträge nennen mögliche bindende Limits.

### O17 Budgetcheckpoint, Unterbrechungen und Isolation absichern

**Intendiertes Ziel:** Unterbrechungen verursachen weder verlorenes Restbudget noch doppelte Wirkungen oder unbemerkte Änderungen des Forschungszustands.

**Arbeitsauftrag:** Den gewünschten Betriebsvertrag festlegen: welche Zustände pausierbar, fortsetzbar oder endgültig abgebrochen sind und wie Wandzeit gegenüber aktiver Lernzeit zählt. Für echte Wiederaufnahme müssen Learnerzustand, Broker-/Toolwirkungen, Foldverbrauch, Policyidentität, Historyposition und Restbudget konsistent zusammengehören. Isolation und Informationsgrenzen gelten nach Wiederaufnahme erneut.

**Abschluss:** Relevante Unterbrechungen, insbesondere zwischen Toolwirkung und Persistenz, zeigen korrekte Abrechnung und keine erneute Nutzung verbrauchter Folds. Alte Jobs werden nicht doppelt ausgeführt und Pause löst keine unbeabsichtigte finale Evaluation aus. Nicht fortsetzbare Fehler behalten vollständige terminale Artefakte.

**Gestaltung und Abhängigkeit:** Checkpointformat und technische Zustandsmaschine bleiben frei. Wird Resume zunächst zurückgestellt, ist das eine dokumentierte Einschränkung; das Resume-Ziel gilt dadurch nicht als implementiert. Eine Änderung absoluter Fristen zu aktiver Lernzeit ist eine neue Budgetbedingung. O18 liefert Ablaufbezüge; vor Pi-Funktionsversprechen klären.

### O18 Request-, Retry-, Tool- und Compaction-Telemetrie vereinheitlichen

**Intendiertes Ziel:** Forschungsaufwand und Kontextentwicklung lassen sich über Runs und Harnesses hinweg rekonstruieren.

**Arbeitsauftrag:** Einen gemeinsamen Ereignisvertrag entwickeln, der Requests, Toolaufrufe, Wiederholungen und Kontextverdichtung mit Zeit, Runtimeidentität und Budgetständen verbindet. Usage, Cache, Zeichen-/Tokenmaße und Framelast bleiben getrennt. Vorhandene CLI-Logs integrieren; ihren Aussageumfang nicht zu vollständigen Providerrequests aufwerten. Nicht beobachtbare oder fehlende Felder ausdrücklich kennzeichnen.

**Abschluss:** Ein synthetischer Ablauf einschließlich relevanter Fehler lässt sich konsistent rekonstruieren. Retry, Compaction, Toolwirkung und Abschluss sind unterscheidbar; rekonstruierter Aufwand stimmt mit den verfügbaren Budget- und Usagebelegen überein. Geheimnisse und private Evaluationsdaten gelangen nicht in öffentliche Logs.

**Gestaltung und Abhängigkeit:** Instrumentierung kann an Launcher, Transport, Plugin oder Broker ansetzen. Maßgeblich ist der wirksame Ablauf. Zuerst die für O20 und den ersten Vergleich benötigten Felder liefern; Ausbau nach beobachteten Lücken. Nicht jedes hypothetische Ereignis ist Voraussetzung für jede Studie.

## C Startvariation, Spielauswahl und Abdeckung

### O07 Wirksame Seedvariation empirisch belegen

**Intendiertes Ziel:** Bekannt ist, welche Seeds unter dem gewählten Runtimevertrag tatsächlich unterschiedliche Spielsituationen erzeugen.

**Arbeitsauftrag:** Für mögliche Vergleichsspiele einen kleinen, vorab budgetierten Diagnoseplan entwerfen. Gleiche Aktionsfolgen mit gleichem und unterschiedlichen Seeds wiederholen; Anfangszustände und spätere Trajektorien anhand geeigneter öffentlicher Merkmale, Rewards und Endzustände vergleichen. Unterschiedliche Seedlabels oder ein PRNG-Aufruf reichen nicht. Unterschiede können erst in späteren Spielphasen sichtbar werden.

**Abschluss:** Versionierter Befund je untersuchtem Spiel: reproduzierbar, wirksam variierend oder im untersuchten Umfang identisch. Beobachtete Effekte und nicht erreichte Phasen werden genannt. Zufällige Policies und Prozessnondeterminismus werden als getrennte Variationsquellen behandelt.

**Gestaltung und Abhängigkeit:** Merkmale, Aktionsfolgen und Diagnosehorizont werden für die jeweilige Frage gewählt. Echte Gameplaydiagnosen erhalten ihren eigenen Vertrag und ihre Abrechnung. Grundlage für O08/O09 sowie Eingabe für O27 und Paneldesign.

### O08 Beobachtungsabhängige Policy gegen festes Aktionsreplay vergleichen

**Intendiertes Ziel:** Erkennbar ist, ob eine Policy unter relevanter Startvariation durch Beobachtungen erfolgreich adaptiert oder vor allem eine feste Folge reproduziert.

**Arbeitsauftrag:** Eine auf vorher erklärten Entwicklungsstarts gewonnene Aktionssequenz einfrieren. Sie und die geschlossene Policy unter gleicher Aktionssemantik und gleichem Horizont auf denselben deklarierten Startvarianten vergleichen. Auswahl von Policy und Replay erfolgt vor der Finalmessung. Falls mehrere Replays gebraucht werden, ihre Auswahlregel vorher festlegen.

**Abschluss:** Gepaarte Returns und geeignete Traces zeigen Anpassungen, Fehlstellen und Reichweite der Aussage. Ohne nachgewiesene Startvariation ist nur Reproduktion belegt. Replay wird nach Einblick in Finalergebnisse nicht nachgebessert.

**Gestaltung und Abhängigkeit:** Auswahlmethode und Auswertung sind frei, wenn ihre Informations- und Kostenbedingungen explizit bleiben. Nach O07 und gemeinsamem Protokoll aus O03; als eigene Robustheitsfrage von der Learner-Komponentenablation trennen.

### O09 Deterministische Panels und Trainings-Folds richtig behandeln

**Intendiertes Ziel:** Trajektorienreproduktion, Startvariation und unabhängige Learnerstreuung werden auseinandergehalten; redundante Arbeit erhält keinen falschen Validierungswert.

**Arbeitsauftrag:** Bestehende deterministische Panels und Foldlabels erklären. Für neue Trainingsrevisionen entscheiden, wie identische Starts evaluiert und gegebenenfalls wiederverwendet werden und wie deren Kosten zählen. A/B-Bezeichnungen mit identischer Startdynamik schaffen keine unabhängige Validierung. Eine finale Reproduktion kann dennoch Verpackung und Runtime bestätigen.

**Abschluss:** Vertrag und Bericht benennen die drei verschiedenen Einheiten. Änderungen an Foldzugang, Kandidatenauswahl, Caching oder effektivem Suchbudget sind versioniert. Historische Reservierungen, Ergebnisse und retrospektive Panelentscheidungen bleiben nachvollziehbar.

**Gestaltung und Abhängigkeit:** Weder zusätzliche künstliche Zufälligkeit noch ein bestimmtes Cacheverfahren ist verpflichtend. Die gewählte Frage entscheidet, ob deterministische Reproduktion sinnvoll ist. O07 liefert die Grundlage; O10/O18 unterstützen Kosten- und Evidenzbewertung.

### O27 Eine begründete Kernauswahl von Spielen treffen

**Intendiertes Ziel:** Eine kleine, aussagekräftige Spielauswahl trägt die Forschungsfrage und entsteht nicht bloß aus den vorhandenen Runhistorien.

**Arbeitsauftrag:** Auswahlkriterien für Mechaniken, wirksame Startvariation, Adapterreife, bekannte Fidelitygrenzen, Kosten und erwarteten Erkenntniswert formulieren. Eine Kernauswahl und bei Bedarf eine Erweiterungsgruppe bestimmen. Erklären, welche Fragen auch mit deterministischen Spielen beantwortbar sind und welche Variation benötigen.

**Abschluss:** Entscheidungsmatrix mit Ein-/Ausschlussgründen und Anlässen für Revision. Der vorhandene Sechs-Spiele-Kohort behält seinen explorativen Status. Ein interner JAXAtari-Methodenvergleich darf auf einem einheitlichen qualifizierten Runtimevertrag stattfinden; externe ALE-Leistungsbehauptungen erfordern zusätzlich passende Mechanik- und Evaluationsbelege.

**Gestaltung und Abhängigkeit:** Zahl und Namen der Spiele bleiben offen. Frühe Kriterien können sofort entstehen, die endgültige Auswahl nutzt O07, O03 und technische Reife aus A/B. Grundlage für größere Replikationsserien und O24.

### O24 Weitere Spielanbindungen und qualifizierte Runs vorbereiten

**Intendiertes Ziel:** Die Abdeckung wächst dort, wo ein weiteres Spiel eine konkrete Forschungsfrage oder relevante Mechanik ergänzt.

**Arbeitsauftrag:** Anhand O27 entscheiden, ob Pong, Asterix oder andere Spiele gebraucht werden. Für Pong vorhandene Bindung und neuen Laufvertrag qualifizieren. Für Asterix zuerst passende Bindung samt Aktionsdecoder, öffentlichen Sensoren und Manual herstellen. Bestehende ältere Befunde dürfen die gezielte Prüfung informieren, werden aber nicht zu einem neuen Ergebnis umgedeutet.

**Abschluss:** Für tatsächlich ausgewählte Spiele sind Bindung und Aktions-/Sensorsemantik belegt; ein später beauftragter Run besitzt vollständige Abrechnung, Runtimeidentität und korrekt berichtete Finals. Vorbereitung und abgeschlossener Lernlauf bleiben getrennte Meilensteine.

**Gestaltung und Abhängigkeit:** Kein Auftrag, automatisch alle verfügbaren Spiele zu starten. Adapterarbeit kann vorgezogen werden, wenn sie die Auswahlfrage kostengünstig klärt. Lernruns folgen erst nach Start-/Ergebnisgrundlagen und festem Spielvertrag.

## D Kontrollierte Vergleiche und Nutzung vorhandener Ergebnisse

### O03 Aktions-, Ressourcen- und Evaluationsprotokolle angleichen

**Intendiertes Ziel:** Ein beobachteter Unterschied lässt sich der untersuchten Intervention zuordnen, soweit das Studiendesign diese Aussage trägt.

**Arbeitsauftrag:** Einen gemeinsamen Vertrag für Modell-, Provider- und Katalogidentität, relevante Reasoning-/Samplingparameter, Umgebungsversion, Sensoren, Aktionssemantik, Sticky Actions, Startregime, Lernbudget, Zeit-/gegebenenfalls Tokenlimits, Kandidatenauswahl, Finalhorizont und Auswertung festlegen. Modellkonfiguration und übrige Bedingungen bleiben zwischen Armen gleich, sofern sie nicht der deklarierte Untersuchungsfaktor sind. Runtime-/Schedulingeffekte kontrollieren oder als Grenze erfassen. Ein Methodenvorteil bei gleichem Framebudget und einer bei gleichem Zeitbudget sind unterschiedliche Fragen.

**Abschluss:** Eine Vergleichsmatrix erklärt sämtliche relevanten Gleichheiten und Unterschiede; aus ihr lassen sich prüfbare Runbedingungen ableiten. Derselbe qualifizierte Evaluator wird für vergleichbare Arme verwendet. Bestehende A3.2-/20M-Kohorten bleiben deskriptiv, wenn ihre Budgets und Horizonte abweichen.

**Gestaltung und Abhängigkeit:** Die primäre Ressourcenfrage wird passend zum Ziel gewählt; nicht jeder Ressourcenverbrauch muss gleichzeitig identisch sein. Unterschiede werden gemessen und interpretiert. Frühe Grundlage für O01/O02/O08 und F; finalisieren mit O27.

### O01 Unabhängige Discovery-Wiederholungen planen

**Intendiertes Ziel:** Streuung des Lernverfahrens und Unsicherheit eines Methodenunterschieds werden sichtbar.

**Arbeitsauftrag:** Mehrere frische Learner je untersuchtem Arm vorsehen. Umfang anhand gewünschter Aussage, vorhandener Streuung, Kosten und Ressourcen begründen. Regeln für Fehlläufe, Ersatzläufe, Ausschlüsse und Auswertung vorab festlegen. Alle geplanten Versuche erhalten Register- und Ergebnisstatus. Fortsetzungen und Forks mit gemeinsamer Lernhistorie werden nicht als unabhängige Entdeckungen gezählt.

**Abschluss:** Ergebnisse und Ausfälle aller vorgesehenen Learner werden gemeinsam ausgewertet. Finalepisoden sind Messungen innerhalb eines Learners; sie ersetzen keine Learnerreplikationen. Unsicherheit berücksichtigt diese Struktur und mögliche deterministische Wiederholungen.

**Gestaltung und Abhängigkeit:** Keine pauschale Mindestzahl wird aus den bestehenden drei Replikationen abgeleitet. Umfang oder sequenzielle Erweiterung werden vorab mit Entscheidungsregeln begründet. Nach O03/O06 und Runtimequalifikation; O25 liefert Bestandsdaten.

### O02 Journal, Kontextprojektion und Stoppregeln getrennt ablatieren

**Intendiertes Ziel:** Der Beitrag einer bestimmten Scaffold-Komponente zum Lernprozess und Ergebnis wird verständlich.

**Arbeitsauftrag:** Zuerst eine Komponente als Intervention auswählen. Kontroll- und Interventionsarm erhalten vergleichbare Informations-, Ressourcen- und Bewertungsbedingungen; unbeabsichtigt mitgeänderte Toolbeschreibungen oder Instruktionen werden erfasst. Prüfen, ob die Komponente im tatsächlichen Ablauf vorhanden war und verwendet wurde. Weitere Komponenten oder Wechselwirkungen abhängig vom ersten Befund untersuchen.

**Abschluss:** Eingefrorener Vertrag, belegte Intervention und mehrere Learner je Arm beantworten die erklärte Frage einschließlich Unsicherheit. Nutzung eines Journals allein belegt keinen Leistungsgewinn; ein Null- oder Negativbefund ist ein gültiges Ergebnis.

**Gestaltung und Abhängigkeit:** Kein vollständiges faktorielles Design ist vorgeschrieben. Ein kleiner, sauberer Einzelvergleich ist ein sinnvoller Start. O01/O03/O18 liefern Umfang, Vergleichbarkeit und Manipulationsnachweis. Harnesswechsel und neue Planungsmethodik werden separat gehalten.

### O04 Lernbudget, tatsächlichen Aufwand und Finalhorizont getrennt berichten

**Intendiertes Ziel:** Leistung bei einer bestimmten Laufdauer und der dafür aufgewendete Lernprozess sind verständlich auseinandergehalten.

**Arbeitsauftrag:** Die bereits erfüllte Berichtsregel fortführen: konfigurierte Lernobergrenzen, tatsächlich verbrauchte Ressourcen und Finalhorizont separat nennen. Zeit- und Framegrenzen gemeinsam interpretieren. Soll die Wirkung eines größeren Lernbudgets untersucht werden, dafür einen eigenen Vergleich mit festgehaltenem Finalhorizont entwerfen.

**Abschluss:** Jeder neue Ergebnisbericht enthält diese Größen und seine Zensierungsgrenzen. Eine Budgetwirkungsbehauptung stützt sich auf dafür geeignete Runs, nicht allein auf unterschiedliche Finalreturns bei unterschiedlichen Horizonten.

**Gestaltung und Abhängigkeit:** Berichtsformat bleibt frei. Bestandsschutz für alle neuen Analysen; O06/O18 liefern zuverlässige Angaben. Kein neuer Versuch allein zur Wiederherstellung dieser bereits erfüllten Regel.

### O05 Spielfortschritt und Fähigkeiten statt Dokumentmenge messen

**Intendiertes Ziel:** Erfolg wird anhand Leistung und zuverlässig ausführbarer Spielkompetenz beurteilt.

**Arbeitsauftrag:** Return, Episodenende und relevante Fortschrittsindikatoren gemeinsam darstellen. Für die gewählte Frage können etwa erreichte Phasen, erfolgreiche Rettungen, neue Übergänge oder wiederholbare Fähigkeiten geeignet sein. Notizen und Hypothesen dienen als Arbeitsmittel; ihre Anzahl beeinflusst keinen Leistungsscore. Den Aufwand zur Dokumentation der Entscheidung anpassen.

**Abschluss:** Fähigkeitsbehauptungen haben passende Traces oder reproduzierbare Fälle. Neue Berichte unterscheiden beobachtete Kompetenz, unvalidierte Learnernotizen und Interpretationen des Koordinators. Pflichtdateien oder Testanzahl werden nicht als Leistungsbeweis verwendet.

**Gestaltung und Abhängigkeit:** Keine allgemeine Fortschrittsmetrik für alle Spiele ist nötig. Die bereits erfüllte Regel bleibt erhalten; konkrete Indikatoren entstehen aus O27 und unterstützen O12/O13/O14.

### O23 Vorhandene 20M-Finals als vollständigen Bestand weiterführen

**Intendiertes Ziel:** Folgeanalysen nutzen die abgeschlossenen Ergebnisse samt Provenienz und Grenzen.

**Arbeitsauftrag:** Ms.-Pac-Man-, Donkey-Kong- und King-Kong-Finals in Katalog, Vergleichsansichten und nachfolgenden Analysen berücksichtigen. Source-/Runtimeidentität, Policyhash, tatsächlich genutztes Budget und natürliche Episoden bleiben verbunden. Die im Audit geprüften Originale erhalten; Ableitungen nennen ihre eigene Version.

**Abschluss:** Ein Nutzer der Ergebnisbasis findet alle drei abgeschlossenen Runartefakte und kann ihren Vertrag nachvollziehen. Je 20 natürliche Finals und die Rohdaten-/Katalogübereinstimmung sind bereits belegt; ein Nachtrag benötigt keinen neuen Run.

**Gestaltung und Abhängigkeit:** Darstellungs- und Analyseform bleiben frei. Erledigter Punkt mit Erhaltungspflicht. Seine Ergebnisse sind Kontext für O03/O04/O27, kein Ersatz für einen neuen kontrollierten Vergleich.

### O25 Vorhandene A3.2-Replikationen auswerten und weiteren Umfang begründen

**Intendiertes Ziel:** Die vorhandene Learnerstreuung wird genutzt, und künftige Wiederholungszahlen sind nachvollziehbar gewählt.

**Arbeitsauftrag:** Alle drei Donkey-Kong- und alle drei King-Kong-Learner mit ihren Kosten und Verträgen gemeinsam betrachten. Unterschiedliche Suchverläufe, Returns und mögliche Abbruchgrenzen beschreiben. Diese kleine Stichprobe kann Planung informieren, beweist aber keine generell ausreichende Learnerzahl. Die frühere Umfangsfrage als Planungsentscheidung behandeln, ohne eine ursprüngliche Nutzerabsicht aus dem Repository zu erfinden.

**Abschluss:** Alle sechs Finals werden einbezogen; kein bester Learner wird als alleiniger Vertreter ausgewählt. Zusätzliche Wiederholungen haben eine erklärte Frage, Anzahl beziehungsweise Erweiterungsregel und Ressourcenbegründung.

**Gestaltung und Abhängigkeit:** O01 und O25 teilen ein Arbeitsergebnis; keine doppelte Analyse oder neue Serie zum Nachholen fertiger Finals. Auswertungsmethode richtet sich nach dem Anspruch und der kleinen Stichprobe.

## E Bewertungsziele, Fähigkeiten und gezielte Reparaturen

### O12 Bewertungsfehlanreiz zum absichtlichen Sterben klären und beheben

**Intendiertes Ziel:** Die Bewertung bevorzugt kein künstlich frühes Game-over allein durch ihre Ausschluss- oder Aggregationsregeln; legitime Returnmaximierung bleibt beurteilbar.

**Arbeitsauftrag:** Zunächst den konkreten Mechanismus klären: Wird ein früher natürlich beendeter Lauf gegenüber einem fortgesetzten, zensierten Lauf allein deshalb bevorzugt, weil nur natürliche Episoden aggregiert werden? Ein gezielter Vergleichsfall soll dies von einer legitimen Reset-/Opferstrategie im Spiel unterscheiden. Danach das gewünschte Ziel erklären und eine passende neue Bewertungsregel wählen. Mögliche Wege sind Return bei gemeinsamem Horizont oder ein transparenter Episodenvertrag mit Zensierung; Spielfortschritt wird ergänzend betrachtet.

**Abschluss:** Der Vergleichsfall zeigt die Wirkung der gewählten Regel und keine unbeabsichtigte Bevorteilung bloß hergestellter natürlicher Enden. Ein Überlebensbonus oder Sterbeverbot wird nicht ohne Begründung eingeführt. Falls die Diagnose keinen Bewertungsfehler zeigt, wird dieser Befund festgehalten und die ursprüngliche Behauptung korrigiert.

**Gestaltung und Abhängigkeit:** Zieldefinition und Mechanismus entscheiden über die Lösung. Alte Scores bleiben erhalten und werden nicht nachträglich für den neuen Vertrag umgerechnet. Nach O06; vor einem Hauptvergleich lösen, wenn dessen Spielauswahl und Bewertung betroffen sind.

### O13 Wiederverwendbare Fähigkeiten und längere Planung entwickeln

**Intendiertes Ziel:** Nützliche erlernte Verhaltensbausteine lassen sich wiederverwenden, kombinieren oder auf längere Aufgabenfolgen übertragen.

**Arbeitsauftrag:** Aus vorhandenen Driver-/Portfolioartefakten eine konkrete Frage wählen: Wiederverwendung, Komposition oder Planungshorizont. Eingangsbedingungen, erwartete Wirkung und Erfolgsfälle einer Fähigkeit beschreiben. Dann eine geeignete Darstellung und Lern-/Suchmethode entwickeln. Vom Koordinator vorgegebene Steuerungshilfen und vom Learner entdeckte Fähigkeiten werden als unterschiedliche Bedingungen behandelt.

**Abschluss:** Ausführbare Fähigkeiten und nachvollziehbare Fälle belegen Wiederverwendung oder Komposition. Ein kontrollierter Vergleich zeigt Reichweite, Kosten und möglichen Nutzen unter erklärten Budgets. Eine Skillsammlung allein erfüllt das Leistungsziel nicht; ausbleibender Nutzen wird ebenfalls dokumentiert.

**Gestaltung und Abhängigkeit:** Zustandsautomaten, eigene Driver, hierarchische Steuerung oder andere Formen bleiben möglich. Keine Architektur oder vorgeschriebene Dokumentstruktur. Nach ausreichender Vergleichsgrundlage; nicht gleichzeitig mit einem Journal- oder Harnesswechsel als ein einzelner Faktor ausgeben.

### O14 Seaquest-Verhalten bei vertikal bewegten Haien verbessern

**Intendiertes Ziel:** Die dokumentierte Verhaltensgrenze wird konkret verstanden und bei fortbestehendem Fehler gezielt repariert.

**Arbeitsauftrag:** Zuerst vorhandene neuere Policies und öffentliche Entwicklungstraces auf entsprechende Situationen prüfen. Falls die Grenze weiter besteht, Fälle, Bewegungsannahmen und gewünschte Reaktion konkretisieren. Anhand der Evidenz zwischen besserer Bewegungsmodellierung, anderer Entscheidungslogik oder zusätzlichem Experiment wählen. Entwicklung und abschließende Messung bleiben getrennt.

**Abschluss:** Geeignete Situationen belegen Verhalten vor und nach der Änderung, inklusive relevanter Regressionen. Höhere Gesamtscores allein gelten nicht als Nachweis. Reichweite des lokalen Fixes und unabhängige finale Leistung werden getrennt berichtet.

**Gestaltung und Abhängigkeit:** Reparaturtechnik bleibt offen. Vorhandene Artefaktanalyse kann sofort beginnen; neue Evaluationen folgen einem eigenen reservierten Vertrag. Eine Weiterentwicklung vorhandener Policy wird als Reparatur/Fortsetzung geführt, nicht als unabhängige Entdeckung.

## F Pi als alternative Harness

### O16 Pi-Architekturbefunde für die gewählte Version aktualisieren

**Intendiertes Ziel:** Integrationsentscheidungen beruhen auf der tatsächlich verwendeten Version und ihren relevanten Schnittstellen.

**Arbeitsauftrag:** Gewählte Pi-Version und Quellen pinnen; Session-/Lifecycle-API, Defaults, Toolparallelität, Kontextverwaltung, Abbruchweitergabe und Persistenz gezielt prüfen. Alte Aussagen zu 0.85.1 bestätigen, korrigieren oder als nicht mehr anwendbar kennzeichnen. Die im Audit installierte 1.0.2 ist ein lokaler Befund, keine Verpflichtung auf diese Version und keine Aussage über den neuesten Release.

**Abschluss:** Versionierter, quellenbezogener Befund benennt die adapterrelevanten Möglichkeiten und Grenzen. Offene Integrationsrisiken werden konkret genug beschrieben, um den Umfang von O15 zu wählen.

**Gestaltung und Abhängigkeit:** Review auf die geplante Integration begrenzen. Vor O15; bei einer späteren Versionswahl relevante Teile neu prüfen. Installation oder allgemeine Releaselektüre ersetzt keinen Lifecycle-Nachweis.

### O15 Einen äquivalenten Pi-Forschungsadapter entwickeln und vergleichen

**Intendiertes Ziel:** Pi kann als austauschbare Harness untersucht werden, ohne dabei die Forschungsfrage durch zusätzliche Informations- oder Budgetänderungen zu verschieben.

**Arbeitsauftrag:** Auf dem gemeinsamen Vertrag einen Adapter für Launch, freigegebene Tools, Abbruch, Usage, Ereignisse und Policy-Freeze entwickeln. Standardressourcen und Erweiterungen so kontrollieren, dass sie keinen Weg um Broker- oder Capsulegrenzen schaffen. Verbleibende Unterschiede in Prompt, Toolbeschreibungen, Serialisierung oder Lifecycle offenlegen. Zuerst Konformität mit synthetischen Tools, danach einen begrenzten, vorab geplanten Forschungsvergleich vorbereiten.

**Abschluss:** Gleiche zulässige Aufgaben führen zu vergleichbaren öffentlichen Brokerwirkungen und Abrechnungen; relevante Fehler-/Abbruchpfade erhalten korrekte Evidenz. Erst unabhängige Runs nach O01/O03 beantworten Fragen zu Effizienz, Zuverlässigkeit oder Policyqualität. Ein funktionierender Adapter ist ein eigener technischer Meilenstein.

**Gestaltung und Abhängigkeit:** SDK-Einbettung, Brücke oder andere Technik sind offen. Keine identische interne Architektur erforderlich. O16, geeignete Teile von O17/O18 und die Start-/Informationsverträge sind Grundlagen. Tiefere Methodikänderungen werden als eigener nächster Versuch behandelt.

## G Literatur, Referenzen und wissenschaftliche Einordnung

### O26 Literaturhöchstwerte und Vergleichsprotokolle absichern

**Intendiertes Ziel:** Eigene Leistung wird anhand passender Referenzen eingeordnet, ohne einen ungestützten Rekord- oder Benchmarkanspruch.

**Arbeitsauftrag:** Nach einer ersten Festlegung eigener Evaluationsbedingungen aktuelle Primärquellen systematisch recherchieren. Quelle, Datum, Spiel-/Simulatorversion, Startregime, Sticky-/NOOP-Bedingungen, Action Set, Reward, Trainingsbudget, Horizont, Checkpointauswahl und Messverfahren erfassen, soweit verfügbar. Evaluierte Policies von Suchresultaten mit Restore unterscheiden. Vergleichbare Ergebnisse und nur nominal ähnliche Werte getrennt erläutern.

**Abschluss:** Eine quellenbelegte Referenztabelle erklärt ihren Rechercheumfang und fehlende Protokollinformationen. Relative Einordnung nennt die konkrete Vergleichsbasis. Ein weltweiter Rekordanspruch folgt weder aus einer unvollständigen Sammlung noch aus nominaler ALE-Normalisierung eines JAXAtari-Scores.

**Gestaltung und Abhängigkeit:** Umfang und Referenzauswahl richten sich nach O27 und der späteren Publikationsfrage. Inventarisierung kann vorher beginnen; belastbare Leistungsvergleiche nutzen O03 und die erforderlichen Fidelitybelege. Dieser Plan führt die Recherche nicht vorweg aus.

## Dynamische Steuerung und Abschluss des Entwicklungsprogramms

Nach jedem Abschnitt werden neue Befunde, offene Unsicherheiten und der nächste kleinste sinnvolle Schritt festgehalten. Ein Arbeitsauftrag darf verkleinert, geteilt, priorisiert oder mit einem gemeinsamen Ergebnis zusammengeführt werden. So teilen etwa O01/O25 die Replikationsplanung, O11/O19/O20 die Laufzeitqualifikation und O04/O23 die bestehende Ergebnisbasis. Seine ursprüngliche Zielzuordnung bleibt sichtbar.

Jede Prioritätsänderung nennt ihren Anlass: neue technische Blockade, ausreichende vorhandene Evidenz, größerer erwarteter Erkenntnisgewinn, Kostenüberschreitung oder ein für die Forschungsfrage ungeeignetes Spiel. Änderungen im zukünftigen Design sind willkommen; Änderungen an einem bereits eingefrorenen Vertrag erhalten einen neuen Lauf beziehungsweise klar deklarierten Diagnoseumfang.

Für die laufende Koordination genügt eine kleine Übersicht je Arbeitspaket mit Ziel, aktuellem Status, nächster Entscheidung, Abhängigkeiten, vorhandenem Nachweis und passendem Implementierungsbranch. Zuständigkeit und Budget werden zu Beginn konkreter Arbeit vergeben. Langfristige Termine oder feste technische Lösungen werden erst gesetzt, wenn ihre Voraussetzungen bekannt sind.

Das Programm ist abgeschlossen, wenn die priorisierten Implementierungsziele nachgewiesen sind, die vorgesehenen Erkenntnisfragen beantwortet wurden und bewusst zurückgestellte Ziele mit Grund sichtbar bleiben. Ein Arbeitspaket mit zurückgestellter Implementierung zählt dabei nicht als erledigte Funktion. Für wissenschaftliche Aussagen gelten die jeweiligen Vergleichsverträge und ihre Grenzen; die Zahl geschlossener Backlogpunkte ist kein Forschungsergebnis.

## Zuordnung aller 27 Punkte

| Paket | Punkte | Schwerpunkt |
|---|---|---|
| A | O11, O19, O20, O21, O22 | Start, Kontextquellen und Rechercheeffizienz |
| B | O06, O10, O17, O18 | Ergebnissemantik, Kapazität, Betrieb und Telemetrie |
| C | O07, O08, O09, O24, O27 | Variation, Reproduktion, Auswahl und Abdeckung |
| D | O01, O02, O03, O04, O05, O23, O25 | Vergleichsdesign, Replikationen und Ergebnisbestand |
| E | O12, O13, O14 | Bewertungsziel, Fähigkeiten und Seaquest-Reparatur |
| F | O15, O16 | Pi-Review und Adapter |
| G | O26 | Literatur und externe Einordnung |

Alle 27 Punkte sind einmal als eigener Arbeitsauftrag beschrieben; gemeinsame Abhängigkeiten erzeugen keine zusätzlichen Pflichtprojekte. Grundlage bleibt der datierte Abgleich. Dieser Plan ändert weder Runtime noch Policy, Runvertrag, Reservierungen oder historische Ergebnisse und ist kein Discovery-Input.
