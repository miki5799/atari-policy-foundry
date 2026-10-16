# Forschungsbericht 001 — Übernahme und erster kausaler Studienkern

16. Oktober 2026. **Der zusätzliche Beitrag eigener Gameplayrückmeldung ist weiterhin offen.** Die Vorbereitung hat die prüfbaren Kontraste und ihre Grenzen präzisiert; es liegen keine neuen Wirksamkeitsdaten vor. Der vollständige Paperauftrag bleibt aktiv.

## Erkenntnis und Entscheidungen

Der abgeschlossene Journalpilot wird als explorativer Bestand übernommen, nicht erneut gestartet. Seine zwei vollständigen Paare widersprechen einer einfachen positiven Journalgeschichte; der dritte Vergleich fehlt technisch. Die Kontrollen konnten selbst Notizen führen. Der Befund betrifft deshalb die Zusatzinstruktion, nicht Gedächtnis an sich.

Rückgekoppelte Kandidatenerzeugung gegen unabhängige Kandidaten mit gemeinsamer Auswahl ist die erste priorisierte Frage. Dieser R−S-Kontrast umfasst sowohl Feedback als auch serielle Kontinuität. Eine blinde serielle Kontrolle B bleibt für den engeren Feedbackclaim nötig. Feste Generierungsrunden erklären das historische autonome Harness erst mit einer eigenen empirischen Brücke. Vorwissen lässt sich durch diese Kontraste nicht in Prozent zerlegen.

Zwölf gezielt lange archivierte Lerntraces enthalten Rewards vor 5.000 nativen Frames. Das erlaubt einen frühen Signalhorizont als begrenzten Versuchsvorschlag, belegt aber weder Rangvalidität für frische Kandidaten noch Reproduktion langer Finalergebnisse. Die Stichprobe besitzt keine sichere Kandidaten-/Seedzuordnung. Die Horizonwahl wird im späteren Vertrag ausdrücklich als Bestandteil des Suchverfahrens und seiner Reichweite behandelt.

Unbegründete 250-Punkte- und Positivpaar-Schwellen wurden aus dem Studienvorschlag entfernt. Sechs Paare wären eine explorative Tranche, kein automatisch ausreichend gepowerter Bestätigungstest. Inferenzlimits bleiben vor einer Ausführungsentscheidung konkret zu bestimmen; gleich viele Kandidatenplätze allein bedeuten nicht gleichen Inferenzverbrauch.

## Begrenzte technische Abnahme

Der delegierte reine Auswahl-/Feedbackkern liegt auf `work/paper-feedback-core-20261016` bei `52f8347d9c693065ee31b182de9f5397d6954afd`, ab Runtime `898ed7484edd9293fc19c03b80a0ea1d693e78fb`. Dateien: `research/jaxatari/studies/feedback-pilot-v1/{feedback_core.py,test_feedback_core.py,README.md}`. Er wird nicht als Runtime in main integriert.

Root hat Code und Tests gelesen. Vollständige K-Slotinventare, wählbare vollständige V-Panels, gebundene Codehashes, deterministische Ties und neu konstruierte S/B/R-Feedbackobjekte entsprechen dem begrenzten Datenvertrag. Ein Rootbefund wurde korrigiert: Ein regulär abgeschlossener Turn ohne extrahierbare Policy bleibt `completed/not_submitted`; er wird nicht als technischer Abbruch umetikettiert und verbraucht seinen Slot. Nach dieser Änderung meldet der Implementierer acht gezielte erfolgreiche Tests. Root wiederholte unveränderte Tests nicht.

Diese Abnahme betrifft reine Datenfunktionen. Sie beweist weder Betriebssystemisolation noch einen ausführbaren Studiencontroller, richtige Evaluationseingaben, Ressourcenlimits oder unabhängige Generierungen. Eine produktive Startfreigabe folgt daraus nicht.

## Team und nächster Schritt

Der Literaturreview hat die Nähe zu bestehender Atari-Codeoptimierung und den notwendigen Bezug zum freien Harness herausgearbeitet. Der Horizonaudit beantwortet eine konkrete Unsicherheit aus bestehenden Daten, ohne weitere Spielausführung. Der Implementierer hat einen kleinen Kern geliefert und den Statusfehler gezielt behoben. Beim Studienentwurf waren Zählung, Retrybudget und unbegründete Entscheidungsschwellen zu korrigieren; diese Präzisierung ist wissenschaftlich wichtiger als zusätzliche Funktionen.

Als nächstes werden der konkrete Generierungsprozess und dessen tatsächlich durchsetzbare Ressourcen festgelegt. Der vorhandene Evidenzbestand wird nach erlaubten Claims eingeordnet. Erst danach folgen die noch nötige minimale Prozessintegration und ihre gezielten lokalen Prüfungen. Vor produktiven Aufrufen muss ein prüfbares Paket aus Vertrag, Quellen, Budgets, Fehlerregeln und Auswertung samt passender Autorisierung vorliegen.

Keine neuen produktiven Provider-/Spielaufrufe, Frames, Panels oder Reservierungen. Das alte Sechs-Run-Kontingent bleibt verbraucht. Keine Behauptung einer abgeschlossenen Paperstudie oder eines einreichungsfähigen Manuskripts.
