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

Der [Horizonaudit](HORIZON_AUDIT.md) ist abgeschlossen: Zwölf gezielt ausgewählte lange Lerntraces zeigen innerhalb 5K Rewards von 50–550. Das belegt frühe Signalexistenz. Kandidaten-/Seedzuordnung und Rangvalidität des Selektors für frische Kandidaten bleiben unbelegt; alle 20 historischen Finals dauern länger als 5K. Die Koordinatorabnahme akzeptiert Signalexistenz, keinen Eignungsnachweis der Kandidatenauswahl. Konkrete Inferenz-/Kostenlimits, Runtime-/Evaluatorpins sowie endgültiger Fehler- und Auswertungsvertrag bleiben vor einer neuen Ausführungsentscheidung offen. R−S prüft zunächst ein kontrolliertes Rundenregime; B-Kontrolle und empirische Brücke zum autonomen Harness bleiben für weitergehende Claims erforderlich.

Der reine Auswahl-/Feedbackkern liegt separat auf `work/paper-feedback-core-20261016` bei `52f8347d9c693065ee31b182de9f5397d6954afd`, ab Runtime `898ed7484edd9293fc19c03b80a0ea1d693e78fb`. Root hat Code und Tests gelesen und die reinen Datenfunktionen begrenzt abgenommen. Nach einer Statuskorrektur meldet der Implementierer acht erfolgreiche gezielte Tests; Root hat sie nicht unverändert wiederholt. Diese Abnahme umfasst weder einen ausführbaren Studiencontroller noch Betriebssystemisolation, Evaluationsanbindung oder Ressourcenlimits. Der Code bleibt auf seinem separaten Branch und wird nicht in main integriert.

Der Generierungsvorschlag beschreibt K=4, äußere Zeitgrenze und begrenzte eigene Eingabe-/Capture-/Kandidatenartefakte. K zählt native Startgelegenheiten, keine Providerrequests. Harte Gesamt-Token-, Providerrequest- oder Geldcaps sind durch die geprüfte Schnittstelle nicht belegt. Die konkrete Ressourcenentscheidung und minimale Prozessintegration bleiben offen; diese Dokumentation ist keine Studienausführung oder neue Startfreigabe.

Die sechs produktiven Starts des alten Entwicklungsprogramms sind verbraucht. Diese Dokumentensicherung übernimmt dessen abgeschlossenen Befund als historischen Kontext und erteilt keine neue Start-, Provider-, Gameplay- oder Veröffentlichungsfreigabe.
