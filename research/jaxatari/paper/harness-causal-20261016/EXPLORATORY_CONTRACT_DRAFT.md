# Explorationsvertrag S/R — kompakter Entwurf

**16.10.2026 · Vorschlag, nicht eingefroren, keine Ausführungsfreigabe.** Grundlage: angenommene Forschungsentscheidungen und revidierter Studienentwurf unter `research/jaxatari/paper/harness-causal-20261016/{DECISIONS,STUDY_DRAFT}.md`, dokumentiert auf main `0c27111df4c87912b4512bef460a081c166b181f`. Dieser Entwurf konkretisiert die erste Tranche; offene technische Voraussetzungen unten sind keine erfüllten Abnahmen.

## 1. Frage, Zuweisung und Informationsvertrag

**Frage:** Verbessert rückgekoppelte serielle Policyentwicklung R gegenüber unabhängiger Programmsuche S die Lieferung und Finalleistung bei gleichen Kandidatengelegenheiten, Gameplayobergrenzen und gemeinsamem Selektor? R−S betrifft das **Paket aus eigener Rückmeldung und serieller Codekontinuität**. Kein isolierter Feedbackeffekt, gleicher Inferenzverbrauch, Pretraininganteil oder Erklärungsnachweis historischer Hochscores.

Vorgeschlagen: **6 gepaarte Blöcke, 12 Suchläufe, GPT-6.1-Sol/xhigh**, zunächst King Kong/JAXAtari mit öffentlichen semantischen Objekten. Vor Start Modellroute, Briefing, Sensor-/Aktionsvertrag, Runtime, Evaluator, Assets und CLI/Katalog exakt pinnen. Zwei anonyme Laufslots je Block erhalten S/R und serielle Reihenfolge durch vorab archivierte Randomisierung. Frische Kontexte; keine historischen Policies, Findings oder Gesprächsverläufe. A-/V-/F-Starts innerhalb jedes Blocks zwischen S/R gleich, zwischen Blöcken disjunkt; A, V und F getrennt. Variation und private F-Zugriffsgrenze im konkret gepinnten Regime belegen.

- **S:** vier getrennte frische Generierungskontexte mit gleichem Grundbriefing; keiner sieht andere Kandidaten, Gameplaywerte oder Auswahlstände.
- **R:** vier frische Generierungskontexte, die ausschließlich eigene frühere Code-/Statusverläufe und vollständige skalare A-Mittelwerte erhalten. Keine Trajektorien, V-/F-Daten oder zusätzlichen Probeaufrufe. Fehlendes A-Panel ergibt Fehlstatus, keinen Teilmittelwert. Exportfelder und Darstellung vorab fixieren.

## 2. Endliche Ressourcen und Auswahl

**K=4 Versuchsplätze je Suchlauf.** Vor jedem Start Platz verbuchen; höchstens ein frischer nativer Generierungsstart je Platz. Startfehler, ungültige Quelle, Timeout und Abbruch verbrauchen den Platz. Kein Ersatz, Resume, Nachprompt, Modellwechsel oder zusätzlicher Repair-/Retryversuch; interne native Requests/Retrykosten bleiben soweit unbeobachtbar unbekannt. R darf den nächsten regulären Platz zur Revision nutzen. Nicht verbrauchte Kontingente werden nicht übertragen.

| Ressource | Je S/R-Suchlauf | Gesamte erste Tranche |
| --- | ---: | ---: |
| Generierung | 4 Plätze | 48 Plätze/native Startgelegenheiten |
| A: Entwicklung | 4 × 2 Starts × 5K native Frames = 40K | höchstens 480K Frames |
| V: Auswahl | 4 × 3 andere Starts × 5K = 60K | höchstens 720K Frames |
| F: ausgewählte Policy | 8 Starts × 200K = 1,6M | höchstens 96 Episoden / 19,2M Frames |
| **S/R gesamt** | **100K vor Final + 1,6M Final** | **höchstens 20,4M native Frames** |
| **Z, separat OPTIONAL** | erstes S-Slot, keine neue Generierung | zusätzlich höchstens 48 Finalepisoden / 9,6M Frames; insgesamt höchstens **30M** |

Alle tatsächlichen Start-/NOOP-/Fehlversuchsframes zählen mit; Admission muss Überschreitung verhindern. Kein Reset/Restart zum Auffüllen früh beendeter Episoden. **5K ist Bestandteil einer frühen Suchmethode**, keine Behauptung optimaler Rangfolge oder validierter Selektion frischer Kandidaten. Vorhandener Horizonaudit belegt nur frühe Signalexistenz.

**V erst nach endgültigem Generierungsende.** Wählbar sind ausschließlich gültig eingereichte Policies mit vollständig gültigem Drei-Start-V-Panel. Selektor: höchster arithmetischer V-Mean, Tie: kleinster Slotindex. Keine Teilmittel-/Nullimputation. Leere wählbare Menge: keine Endpolicy. Danach Policyhash einfrieren; kein F-bedingter Wechsel, Repair oder Generatorfeedback. Optionales Z ist ausschließlich S-Slot 1, auch wenn ungültig; kein späterer Ersatz. Z benötigt gesonderte Annahme und Ressourcenentscheidung, zählt nicht als unabhängiger Learner.

**Generierungsgrenzen bleiben zu prüfen:** vorgeschlagen 300 s monotone Deadline je Platz bis Stoppbeginn, insgesamt höchstens 14.400 s solcher Generierungsintervalle; Cleanup separat, kein garantierter Gesamt-Wallzeitcap. Vorgeschlagene eigene Grenzen: Eingabepaket 2 MiB; gespeicherter stdout-/stderr-Präfix 32/2 MiB; Antwortzulassung 1 MiB; Policyquelle 200.000 UTF-8-Bytes. Antwortprüfung begrenzt keine vorausgehenden Schreibvorgänge. Native gemeldete Usage mit Herkunft/Coverage erfassen; fehlende Werte unbekannt, Cache nicht doppelt zählen. **Kein belegter harter Gesamt-Token-, Providerrequest- oder Geldcap.** Die erste Ressourcenfrage darf daher gleiche K-/Zeitgelegenheiten und Gameplaycaps betreffen; tatsächliche Inferenz wird beobachtet, nicht als gleich behauptet. Diese Kostenexposition muss vor Freigabe ausdrücklich angenommen werden.

## 3. Ergebnis, Fehler, Stopp und Entscheidung

**Finalestimand je gelieferter Policy:** Mittel über genau acht vorab bestimmte Starts, je unmodifizierter Rohreturn bis natürlichem Ende oder 200K nativen Frames. Natürliche Enden und gültige Horizonprefixe zählen; nach natürlichem Ende kein Restart/Bonus. Technisch fehlende/ungültige Episode: kein gültiger Episodenscore und kein vollständiger Policy-Finalmean. Nullreturn ist ein möglicher gültiger Spielwert, keine Fehlerimputation. Endklassen getrennt berichten.

**Auswertungsvorschlag für diese Exploration:** alle 12 Zuweisungen und 48 Slotstatus; Policy-Lieferquote pro Arm mit Nenner 6 und R−S-Risikodifferenz. Lieferung bedeutet eingefrorene wählbare Endpolicy; vollständige Finalpanelquote zusätzlich ausweisen. Sämtliche vorhandenen Policymeans und vollständigen Paardifferenzen, deren Anzahl, Mittel und Median berichten. Bei fehlenden Panels sind diese Returns bedingt/selektiert; kein all-assignments-Returneffekt ohne Zusatzannahmen. Episoden sind keine Learnerreplikationen. Kein bestätigender Test oder präziser Intervallclaim aus sechs Paaren; Streuung, Ausfallzahl und begrenzte Aussagekraft offenlegen.

Regulär beendeter Turn ohne extrahierbare Policy bleibt `completed/not_submitted`, nicht technischer Abbruch. Syntax-/Schnittstellen-/Gameplay-/Capture-/Accountingfehler getrennt erhalten. Einzelner zuordenbarer Platz-/Rolloutfehler verbraucht sein Kontingent, erzeugt Fehlstatus und keine Wiederholung; weitere planmäßige Plätze bleiben möglich. Bei Informationsleck, Freeze-/Pinabweichung, Frameüberschreitung, ungeklärter Kostenwirkung, fehlendem Capture oder ungeklärten Nachkommen **Serie suspendieren, keine weiteren Starts**, vorhandene Daten/Charges sichern. Generationdeadline: nur bekannten eigenen Baum stoppen, tatsächliches Ende/Drain protokollieren; keine Teilantwort als Ersatzpolicy. Evaluations-/Cleanup-Wallgrenzen sind vor Freeze noch numerisch festzulegen. Keine Betriebserlaubnis bei ungeklärter Begrenzung.

Nach sechs Blöcken endet die Tranche unabhängig von Scores. Hohe S-Werte, kleiner/negativer R−S-Unterschied oder geringe Lieferquote werden vollständig berichtet und begrenzen das untersuchte Verfahren; fehlende Signifikanz beweist keine Gleichwertigkeit. Kein 250-Punkte-Gate, keine Positivpaarregel, keine Verlängerung bis Signifikanz. Bei breiter Unsicherheit bleibt die Frage offen; auch ein positiver Befund verlangt unabhängige Bestätigung. Weitere Arbeit benötigt eine neue begründete Präzisions-/Ressourcenplanung. **B für isoliertes Feedback und die empirische Brücke zum autonomen Harness bleiben offene Teile des Gesamtziels**, unabhängig vom Vorzeichen dieser Tranche.

## 4. Vor Freeze und separater Diagnose

Noch fehlen: qualifizierte native CLI-Toolgrenze, natürlicher Turn-/Artefaktadapter, Informationsisolation, exakte Runtime-/Evaluatorpins, Evaluations-/Cleanup-Wallgrenzen sowie passende konkrete Ressourcenannahme, Autorisierung und Panelreservierung nach Ledger-/Registryprüfung. Der separat begrenzt abgenommene reine Auswahl-/Feedbackkern ist kein Controller und kein OS-Isolationsnachweis.

Ein **einzelner später ausdrücklich genehmigter Generierungsdiagnosetest ohne Spiel** dient ausschließlich Turnabschluss, Capture, Artefaktextraktion, Usage und sicherem Ende. Eigenes Receipt/Quell-/Input-/Kostenprotokoll, null Gameplayframes, keine Discovery-/Finalpanels; weder Kandidat noch Kontext/Output darf in S/R übernommen werden. Er ist kein 49. Studienplatz, keine erste unabhängige Replikation und autorisiert keine Serie. Diagnoseerfolg allein erfüllt die übrigen offenen Gates nicht. Dieser Redaktionsauftrag führt auch diesen Test nicht aus.
