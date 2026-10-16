# Forschungsbericht 002 — Ausführbarer Abschlussweg und konkrete Versuchsgrenzen

16. Oktober 2026. **Der wissenschaftliche Vergleich bleibt offen; der erste Versuch ist jetzt als endlicher Vorschlag formuliert.** Zwölf S/R-Suchläufe mit je vier Versuchsplätzen würden bei maximal 100K Vorfinalframes und acht 200K-Finals pro Suchlauf höchstens 20,4M native Frames benötigen. Eine zusätzliche Z-Auswertung ist separat optional. Es gibt keine neue produktive Freigabe und keine neuen Policyresultate.

## Wissenschaftliche Entscheidung

Der frühe 5K-Horizont wird im kompakten Explorationsvertrag als Bestandteil der zu untersuchenden Suchmethode deklariert. Die Archivbeobachtung positiver früher Rewards ist kein Nachweis optimaler Kandidatenrangfolge. Die spätere Finalleistung misst, wie gut die unter diesem Suchvertrag ausgewählte Policy tatsächlich abschneidet. Ein ungünstiger Befund begrenzt zunächst dieses Verfahren; er widerlegt nicht jede autonome Experimentierschleife.

Gleiche Startgelegenheiten, Gameplayobergrenzen und erklärte Zeitgrenzen sind eine mögliche konkrete Ressourcenfrage. Harte Gesamt-Token-/Providerrequest-/Geldcaps bleiben unbelegt. Native gemeldete Usage ist zusätzliche Beobachtung, kein Beweis identischer Inferenz oder vollständiger Providerkosten. Die genauen Zeit-/Artefaktgrenzen bleiben Vorschläge bis zur Annahme des Ausführungsvertrags.

Der R−S-Kontrast umfasst Feedback und serielle Codekontinuität. B bleibt für die engere Feedbackaussage nötig; eine eigene Brücke zum frei experimentierenden Harness bleibt Teil des Gesamtauftrags. Historische Scores oder technische Checks ersetzen diese Experimente nicht.

## Delegierte Umsetzung und Abnahme

Der Generierungsadapter auf `work/paper-feedback-core-20261016`, zunächst `170f6b3c5cc5e0c8364c68ad1aceac9b98165e08`, aktueller Stand `ec7d60c39921dafb2509dfd768c0dc90881990e7`, ergänzt den zuvor angenommenen reinen Datenkern. Root hat Adapter, Tests, den Folgefix und die wiederverwendete NativeCapture-Quelle gelesen. Er startet keinen Prozess selbst, sondern beobachtet einen extern gestarteten Prozess mit übergebener Deadline und Besitz-Stoppfunktion. Danach akzeptiert er nur einen passenden natürlichen Turn-/Exit-/Captureabschluss und eine streng geprüfte JSON-Quellantwort. Regulärer Abschluss ohne Policy bleibt getrennt vom Abbruch; keine Reparatur, kein Ersatz und keine Teilantwort als Fallback.

Der Implementierer meldet fünf erfolgreiche gezielte Tests einschließlich lokaler Python-Toys für natürlichen Exit, Timeout und Captureoverflow. Der anschließende Vergleich mit genau zwei erhaltenen nativen Dummy-Captures bestätigte die Ereignisform; ein fehlendes Cache-write-Usagefeld wurde mit einem weiteren gezielten Test ergänzt. Unveränderte grüne Tests wurden nicht wiederholt. Native Warnungsitems sind keine fehlgeschlagenen Turns; synthetische Usage bleibt als solche bezeichnet. Diese begrenzte Abnahme beweist Artefaktannahme und beobachteten Prozessabschluss, keine Besitzkontrolle, Werkzeugisolation, Syntaxzulassung, vollständige Kostenbegrenzung oder fertigen Studienlauncher.

Der Quellenreview der A/V-Evaluation zeigt einen nutzbaren bestehenden Weg: ein privater dauerhafter Broker je Suchlauf, A∪V als wiederverwendbare Exploration und der vorhandene belastete Evaluator. Die alten einmaligen geschützten Folds passen nicht zur wiederholten Bewertung aller vier Kandidaten. Offen bleiben der schmale Phasenadapter, Informationsgrenzen und private Fehlerklassifikation. Gameplayfehler dürfen S/B nicht rückwirkend als öffentliche Syntaxinformation erreichen. Vorfinalmessungen dürfen nicht über den unmetered Finalhelper laufen.

## Werkzeugbefund und Konsequenz

Der erste Capabilitycheck mit genau zwei lokalen synthetischen Konfigurationen bestätigt: `shell_tool=false` entfernt die angebotenen Shellwerkzeuge, `view_image=false` den Bilddateileser. `apply_patch` bleibt exportiert. Bei diesem Katalog stehen Werkzeuge in `input.additional_tools`; ein fehlendes Top-Level-Feld `tools` wäre ein falscher Beleg für Werkzeugfreiheit gewesen. Dieser Befund verhindert eine konkrete Fehlfreigabe.

Die synthetische Customproviderroute verwendet Dummyantworten und erfundene Usage. Sie ist kein echter Modelllauf und kein Beleg für produktive Providerkosten. Ein separater funktionaler Zweifallcheck zeigte die aktive Ablehnung desselben Codeaufrufs bei ausgeschaltetem Host. Die Referenz erreichte den Dateieditor, konnte ihren Marker jedoch nicht schreiben. Die verlangte positive Dateikontrolle fehlt; beide tatsächlichen Befehle hatten workspace-write, das äußere Profil beschränkte Netzwerk. Die Schreibfehlerursache bleibt ungeklärt. Root akzeptiert den beobachteten Ablehnungspfad, keinen vollständigen Nachweis der Werkzeuggrenze. Export- und Funktionscheck zusammen umfassen vier native Dummy-Starts und sechs lokale POSTs, keine echten Modellaufrufe, Gameplayframes oder Panelreservierungen.

## Nächster Schritt und Teambeurteilung

Der kompakte Vertrag, der begrenzte Abschlussadapter und die A/V-Route erlauben eine konkrete Prozessintegration. Vor einem ausdrücklich genehmigten einzelnen Generierungsdiagnosetest ohne Spiel müssen deren tatsächlicher Pfad, Informationsgrenzen, Pins und Stopregeln zusammenpassen. Dieser Test ist getrennt von der Discoveryserie; weder sein Kontext noch seine Antwort gehen in spätere Learner ein.

Die Agents haben die Aufgaben begrenzt gehalten: Der Implementierer reused vorhandene Capturelogik und trennte den neuen Adapter von Startautorität; der Quellenreview vermied eine unpassende Wiederverwendung geschützter Folds; der Werkzeugcheck fand die tatsächliche verschachtelte Tooldefinition. Die Grenze bleibt, dass diese Teilbefunde noch keinen integrierten Studienlauf tragen. Weitere Arbeit muss diese konkrete Lücke schließen und darf keine allgemeine Robustheitskampagne werden.
