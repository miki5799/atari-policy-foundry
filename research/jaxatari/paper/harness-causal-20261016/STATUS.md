# Paperstudie: aktueller Einstieg

Stand: 16. Oktober 2026. Aktive Studienvorbereitung; keine neue Ausführung freigegeben. Neue Frames: 0. Neue Panels: 0. Keine Reservierung oder Registryänderung.

- [CHARTER.md](CHARTER.md): wissenschaftlicher Koordinationsauftrag und Grenzen der Autorisierung.
- [DECISIONS.md](DECISIONS.md): priorisierte Forschungsfragen, Koordinatorentscheidungen und noch fehlende Evidenz.
- [STUDY_DRAFT.md](STUDY_DRAFT.md): revidierter explorativer Studienvorschlag, kein eingefrorener Ausführungsvertrag.
- [POSITIONING.md](POSITIONING.md): datierter Literatur- und Positionsreview mit begrenztem Suchumfang.
- [RUNTIME_READINESS.md](RUNTIME_READINESS.md): datierter Runtimereview mit seinen geprüften Quellen und Grenzen.
- [EXISTING_EVIDENCE.md](EXISTING_EVIDENCE.md): abgenommener begrenzter Bestandsreview von vier Kohorten; JAX-Rohreturns, tatsächliche Kosten und fehlende kausale Evidenz.
- [GENERATION_PROPOSAL.md](GENERATION_PROPOSAL.md): datierter Generierungsvorschlag mit belegten Schnittstellengrenzen, kein angenommener Ausführungsvertrag.
- [REPORT_001.md](REPORT_001.md): erster Forschungsbericht mit Entscheidungen, begrenzter Kernabnahme und offenen Arbeitsschritten.
- [EXPLORATORY_CONTRACT_DRAFT.md](EXPLORATORY_CONTRACT_DRAFT.md): abgenommener kompakter Vorschlag, kein eingefrorener Ausführungsvertrag.
- [EVALUATION_ROUTE.md](EVALUATION_ROUTE.md): begrenzter Quellenreview des belasteten privaten A/V-Pfads; Phasen-/Fehleradapter noch offen.
- [CORE_REVIEW.md](CORE_REVIEW.md): Quellenreview des reinen Auswahl-/Feedbackkerns.
- [TOOL_BOUNDARY_EXPORT.md](TOOL_BOUNDARY_EXPORT.md): synthetischer Werkzeugexportcheck; [portables Manifest](diagnostics/tool-boundary-export/MANIFEST.json) und [Summary](diagnostics/tool-boundary-export/SUMMARY.json).
- [CODE_HOST_FUNCTIONAL.md](CODE_HOST_FUNCTIONAL.md): begrenzter funktionaler Zweifallcheck; [portables Manifest](diagnostics/code-host-functional/MANIFEST.json) und [Summary](diagnostics/code-host-functional/SUMMARY.json).
- [REPORT_002.md](REPORT_002.md): zweiter Forschungsbericht zu Versuchsgrenzen, Adapterabnahme und Werkzeugbefund.

Der [Horizonaudit](HORIZON_AUDIT.md) ist abgeschlossen: Zwölf gezielt ausgewählte lange Lerntraces zeigen innerhalb 5K Rewards von 50–550. Das belegt frühe Signalexistenz. Kandidaten-/Seedzuordnung und Rangvalidität des Selektors für frische Kandidaten bleiben unbelegt; alle 20 historischen Finals dauern länger als 5K. Die Koordinatorabnahme akzeptiert Signalexistenz, keinen Eignungsnachweis der Kandidatenauswahl. Konkrete Inferenz-/Kostenlimits, Runtime-/Evaluatorpins sowie endgültiger Fehler- und Auswertungsvertrag bleiben vor einer neuen Ausführungsentscheidung offen. R−S prüft zunächst ein kontrolliertes Rundenregime; B-Kontrolle und empirische Brücke zum autonomen Harness bleiben für weitergehende Claims erforderlich.

Kern und Generierungs-/Artefaktadapter liegen separat auf `work/paper-feedback-core-20261016` bei `ec7d60c39921dafb2509dfd768c0dc90881990e7`, ab Runtime `898ed7484edd9293fc19c03b80a0ea1d693e78fb`. Die Implementierung dieser Teile ist vorhanden und durch Quellenreview und gemeldete gezielte Tests teilweise begrenzt angenommen. Der Adapter beobachtet einen extern gestarteten Prozess; Besitz-Stoppfunktion und Deadline werden ihm übergeben. Diese Abnahmen ergeben keinen vollständigen Studiencontroller, keinen OS-Isolationsnachweis und keine vollständige Evaluations-/Ressourcenintegration. Code wird nicht in main integriert.

Der Generierungsvorschlag beschreibt K=4, äußere Zeitgrenze und begrenzte eigene Eingabe-/Capture-/Kandidatenartefakte. K zählt native Startgelegenheiten, keine Providerrequests. Harte Gesamt-Token-, Providerrequest- oder Geldcaps sind durch die geprüfte Schnittstelle nicht belegt. Die konkrete Ressourcenentscheidung und minimale Prozessintegration bleiben offen; diese Dokumentation ist keine Studienausführung oder neue Startfreigabe.

Die sechs produktiven Starts des alten Entwicklungsprogramms sind verbraucht. Diese Dokumentensicherung übernimmt dessen abgeschlossenen Befund als historischen Kontext und erteilt keine neue Start-, Provider-, Gameplay- oder Veröffentlichungsfreigabe.

Die zwei Werkzeugchecks umfassten zusammen **4 synthetische CLI-Starts und 6 Loopback-POSTs, 0 echte Modellaufrufe, 0 Gameplayframes und 0 Panels**. Shell-/Bildtools verschwinden im geprüften Export, weitere Tools bleiben angeboten. Der funktionale Gegenfall zeigt aktive Codehost-Ablehnung; die Referenz erreichte den Dateieditor, konnte die Datei aber nicht schreiben. Positive Dateikontrolle und Ursache fehlen; vollständiges Fail-closed oder versehentliche Read-only-Konfiguration sind nicht belegt. Originalpfade in den Berichten bleiben historische Provenienz; die relativen Archivlinks oben sind die portable Ablage.

Die erste Ressourcenfrage bleibt ein vorgeschlagener K-/Zeit-/Framevergleich, keine Tokenfairness. B und die vollständige empirische Harnessbrücke bleiben offen. Ein gesonderter Diagnosepaketauftrag ist als nächster Schritt in Arbeit, nicht fertig und keine Ausführung.
