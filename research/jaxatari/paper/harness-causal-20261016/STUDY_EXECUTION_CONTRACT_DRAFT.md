# Studienausführungsvertrag — S/B/R, erste Exploration

**17.10.2026 · Ausführungsnaher ENTWURF / Ressourcenantrag, nicht eingefroren und keine Startfreigabe.** Gilt ausschließlich für die hier bestimmten zwölf Suchläufe; keine Reservierung oder Ausführung durch dieses Dokument. Wissenschaftliche Grundlage: [S/B/R-Vorschlag](SBR_EXPLORATORY_PROPOSAL.md), [Entscheidungen](DECISIONS.md), [Manuskript](MANUSCRIPT_DRAFT.md). Frühere S/R- und optionale Z-Budgets gelten nicht.

## 1. Umfang, Zuweisung und Information

**Vier Blöcke × S/B/R = zwölf Suchläufe; K=4 = 48 verbuchte Generierungsgelegenheiten.** Z ist aus der ersten Freigabe ausgeschlossen. Innerhalb jedes Blocks werden drei serielle Laufpositionen vorab S/B/R randomisiert zugeordnet; Zuweisung und Reihenfolge werden privat archiviert. Suchläufe seriell, keine CPU-Konkurrenz aus parallelen Studienarmen. Primär explorativ **R−B**, sekundär R−S und B−S. Keine Änderung aufgrund von Zwischenwerten, keine Verlängerung bis Signifikanz oder Ersatzserie.

Vorgeschlagen: King Kong/JAXAtari, öffentliche semantische Objekte, CPU, Repeat 4, sticky 0, keine Start-NOOPs; GPT-6.1-Sol/xhigh. Jede Generierung startet frisch mit gemeinsamem sanitisiertem Grundbrief; keine historischen Policies/Findings oder Koordinationskontexte. S erhält keine Vorgeschichte. B erhält ausschließlich eigenen Code-/Generierungsverlauf und vor Gameplay festgestellten Prüfstatus; R zusätzlich vollständigen skalaren A-Mean oder definierten A-Verfügbarkeits-/Fehlstatus. Keine Trajektorien, Seeds, V/F-Daten oder privaten Artefakte im Modellinput. Slot-1-Prompts sind bei identischem Grundbrief bytegleich; Armmetadaten bleiben privat.

Öffentlicher Syntax-/Submissionstatus wird vor Gameplay festgeschrieben. Gameplayfehler werden S/B nicht rückwirkend als Syntaxfeedback gezeigt. Fehlerphase, verfügbare Originaldiagnostik und Rohreceipts bleiben privat; ungeklärte Policy-/Infrastrukturursachen bleiben unbekannt. Der Grundbrief und seine Pre-game-Zulassung sind noch in Arbeit, nicht abgenommen.

## 2. Private Starts, Phasen und Auswahl

Je Block **A2 + V3 + F8 = 13 private Startplätze**, insgesamt **52**, innerhalb des Blocks über S/B/R und alle zugehörigen Kandidaten wiederverwendbar; zwischen Blöcken disjunkt, A/V/F gegenseitig disjunkt. Identitäten/Seeds werden erst nach Freshnessprüfung im kanonischen Ledger, neueren relevanten Branch-/Quellreservierungen und Registry festgelegt und reserviert. **Noch keine Reservierung.** Für die native nichtleere geschützte Foldkonfiguration vorgeschlagen: F8 als zwei Vierergruppen eintragen, diese Folds bei A/V niemals aufrufen. Das schafft keine zusätzlichen Starts oder Freigabe von F an Generatoren.

Je Suchlauf genau ein frischer privater dauerhafter Broker mit **100.000 charged Frames**, kein Resume, kein Reset zwischen Kandidaten. Exploration enthält nur A∪V. Höchstens vier A- und vier V-Paneljobs: `evaluation.submit/result/cancel` über native Mailbox/`Broker.poll_once`, `workers=1`, A mit zwei, V mit drei expliziten Starts, `max_decisions=1250` = höchstens 5K native Frames je Episode. Kein unmetered `final_episode` für A/V.

Caller exportiert erlaubtes Feedback und verbucht den Platz dauerhaft **vor** dem nativen Start; genau ein Start pro Platz. R erledigt A vor dem nächsten Export/Slot; S/B messen A erst nach endgültigem Bankfreeze. Freeze verlangt vier terminal registrierte Slots und geklärten Broker-/Checkpointzustand, beendet aber nicht die spätere native Admission. V ausschließlich nach Freeze; alle planmäßigen A/V-Versuche vor Auswahl. Keine Auswahl nach günstigem Zwischenstand. Vollständiges gültiges V3 ist Pflicht; höchster V-Mean, Tie kleinster Slot. Leere wählbare Menge ergibt keine Endpolicy. Danach Quellenhash/F-Roster einfrieren; kein F-Feedback oder Policywechsel.

## 3. Vollständiger Ressourcenantrag

| Ressource | Je Suchlauf | Zwölf Suchläufe |
| --- | ---: | ---: |
| Native Generierung | 4 Gelegenheiten | **48**, kein zusätzlicher Diagnose-/Repairplatz |
| A | 4 × 2 × 5K | höchstens 480K Frames / 48 Paneljobs |
| V | 4 × 3 × 5K | höchstens 720K Frames / 48 Paneljobs |
| Vorfinal gesamt | **100K charged Frames** | **1,2M charged Frames** |
| F | 8 × 200K | höchstens **96 Episoden / 19,2M begrenzte Frames** |
| Gesamt | höchstens 1,7M | **20,4M native Frames**, kein Z |

Alle A/V-Fehlversuchsreservierungen und tatsächlichen Frames bleiben im nativen Charged-Ledger; ungenutzte Kontingente sind nicht übertragbar. F nutzt den bestehenden `supervisor.py --episode`/`broker.final_episode`-Pfad mit **explizit 50.000 Entscheidungen = 200.000 native Frames**, niemals dessen größeren Default. F hat keinen eigenen Charged-Ledger: Erfolge liefern gemeldete Frames; Fehler/Timeout können nur Präfixe oder unbekannte Werte liefern. Bericht trennt **A/V charged**, **F nachgewiesen gemeldet**, Zahl gestarteter 200K-Obergrenzen und Unknowns; weder „exakt charged F“ noch vollständig gemessene Gesamtkosten behaupten.

| Zeitregel — Vorschlag | Verbindliche Bedeutung im später eingefrorenen Vertrag |
| --- | --- |
| Generierungsplatz 300 s | Monotone Deadline bis Stoppbeginn am bekannten eigenen Prozessbaum; Cleanup/Drain separat protokollieren. |
| Gesamter Vorfinalsuchlauf 7.200 s | Ab Öffnung des privaten Suchlaufs vor erster Slotvorbereitung, einschließlich Generation, A/V und Auswahl; danach keine neuen Starts, laufende eigene Arbeit stoppen/klären. |
| Einzelner A/V-Job 600 s + 30 s Cleanup | Jobdeadline spätestens Suchlaufdeadline, danach native Cancelroute; Cleanupdeadline explizit setzen. |
| F-Episode 600 s + 30 s Cleanup | Äußere eigene Prozessaufsicht beginnt Stop bei 600 s; ungeklärtes Ende nach Cleanup suspendiert weitere Episoden. |

Rechenrahmen: 4×300 + 8×600 + 8×30 = 6.240 s je Suchlauf vor zusätzlichem Generierungs-/Verwaltungsaufwand innerhalb 7.200 s. Zwölf Vorfinalfenster: 86.400 s; maximal 96 Finalfenster à 630 s: 60.480 s. **40,8 h ist nur die Summe dieser geplanten seriellen Fenster, keine garantierte harte Wallobergrenze.** Native Aufrufe können blockieren; die Fristen werden teilweise erst zwischen Aufrufen geprüft. Die äußere Prozessaufsicht und Stop-/Drainzuständigkeit sind noch zuzuordnen.

Generierung übernimmt vorhandene Limits: kompletter eigener Prompt 2 MiB, gespeicherte stdout-/stderr-Präfixe 32/2 MiB, Antwortzulassung 1 MiB, Policyquelle 200.000 UTF-8-Bytes. Dies ist keine gesamte Home-/Diskquota. Native Usage mit Herkunft/Coverage berichten; Cache-/Reasoningteilmengen nicht doppelt addieren. **Kein harter Gesamt-Token-, Providerrequest- oder Geldcap; keine Tokenfairness.** Ressourcenentscheidung muss diese unbekannte Inferenzkostenexposition ausdrücklich umfassen.

## 4. Wiederverwendetes natives 100K-Storage-/Telemetrieprofil

Aus vorhandenen `private/run-config.json` der Originalslots `kingkong-journal-v3-b1-journal-20261016-01` und `kingkong-journal-v3-b3-control-20261016-01`, unter `.local/jaxatari/studies/kingkong-journal-pilot-v3-20261016/preparation01/runs/`, Quellenpin `898ed7484edd9293fc19c03b80a0ea1d693e78fb`. Gelesene Dateihashes: B1 `f184febcb1b71a8125f545b73141ad6cd893093e10cb66d0206ef950c11c845c`, B3 `4eeaa371fe13a697630f23d614a1296a5f257d3fdb6fe1e28c4959e2b4316aae`. Keine ganzen Config-/Home-/Authkopien. Beide Profile identisch; **unveränderte Wiederverwendung je Suchlauf vorgeschlagen, keine Neuqualifikation**:

| Profil | Konkrete native Werte |
| --- | --- |
| Storage `a3.2-bounded-storage.1` | learning ceiling 100.000; history 536.870.912 Bytes / 104.096 Zeilen / 4.096 Branches; Receipts 1.073.741.824 Bytes / 116.384; Request roh 300.000 Bytes, Response roh 314.572.800 Bytes; Checkpoint 536.870.912 Bytes; Ledgerreservierungen 100.000; Datenbank 3.221.225.472 Bytes. |
| Telemetrie `a3.2-bounded-telemetry.1` | learning ceiling 100.000; Log 1.073.741.824 Bytes; 65.536 Eventslots; 32 Streams; Event maximal 16.384 Bytes; Control 65.536 Bytes; native stdout/stderr 268.435.456/16.777.216 Bytes; Archivreserve 1.595.932.672 Bytes. |

Profilinhaltshashes: Storage `5a12a4292f75d2adfb683855196ad30f331a13bd19d1b423aa86e6e8938086c6`, Telemetrie `5f2feb3ee227daabad62b0d306aa5590b6d31e8039a3090764d80630029ed2e8`. Native `telemetry_contract.py:profile/ensure_disk/preflight` und Storageadmission weiterverwenden; konservative Eventslots werden nicht erstattet, Schreibfehler vergiften terminal. Diskadmission prüft freie Kapazität, reserviert sie nicht exklusiv. Zwölf Datenbank-/Logobergrenzen entsprechen 36/12 GiB als getrennten Komponenten, **keinem gesamten Host-/Archivcap**; zusätzliche Headroom-/Capture-/Homeanteile bleiben separat.

100K-Framekapazität garantiert keine ausreichenden Eventslots: Der alte Pilot erschöpfte dieses Telemetriekontingent vor dem Frameende. Der feste neue Jobplan ist kein neuer Kapazitätsbeleg. Wiederverwendung bedeutet Akzeptanz möglicher terminaler Admissionausfälle ohne Ersatz, nicht Erfolgsgarantie. Falls diese Ausfalltoleranz nicht akzeptiert wird, ist genau die unbewiesene Eventslot-/Poll-/Archivkapazität der Grund gegen unveränderte Übernahme; kein stilles Hochsetzen oder Neustarten von Quoten.

## 5. Fehler, Endpunkt und Abschluss

Start-/Quellen-/Timeout-/Abbruchfehler verbrauchen den Slot. Regulärer Turn ohne gültige Quelle bleibt `completed/not_submitted`. Kein Restart, Repairzusatz, Replacement oder Resume. Terminaler zuordenbarer und vollständig abgerechneter Panelversuch darf mit Fehlstatus weiterführen. Ungeklärte Jobs/Accounting-/Checkpoint-/Telemetryfehler, Pin-/Freezeabweichung, Informationsleck oder ungeklärte Prozesslebensdauer suspendieren weitere Starts; Belege/Charges bleiben erhalten. Kein Fehlerreturn oder Teilpanel wird zu 0 oder gültigem Panelmean.

F-Endpunkt: Mittel über genau acht unmodifizierte Rohreturns bis natürlichem Ende oder 200K; natürliche Enden nicht neu starten, gültiger Horizonprefix bleibt begrenzter Return. Technisch fehlende Episode ergibt keinen vollständigen Policymean. Lieferung und vollständige F-Panelquote für alle vier Zuweisungen je Arm; alle Einzelwerte, verfügbaren R−B/R−S/B−S-Paardifferenzen und tatsächlichen Ressourcen berichten. Bedingte Returns bei Ausfällen als selektiert markieren; keine Nullimputation oder all-assignments-Returnwirkung. Vor Bestätigung Missingnessestimand festlegen. Vier Blöcke enden unabhängig vom Vorzeichen; Ergebnisse entscheiden über die Methode, nicht über Fortbestand des Gesamtziels. Autonome Harnessbrücke und Bestätigung bleiben offen.

## 6. Quellenstand und höchstens fünf konkrete Ausführungslücken

Separater begrenzt angenommener Implementierungspin **`247edca8015abd19a024200b0f4b82d4c88edad6`**, Runner **`a1c6df14f9f58af3c869bc1c877e68c306bb3c8c`**, native Basis **`898ed7484edd9293fc19c03b80a0ea1d693e78fb`**. Quellen: `research/jaxatari/studies/feedback-pilot-v1/{GENERATION_RUNNER,STUDY_EVALUATOR,EVALUATION_ADAPTER}.md`; finaler nativer Pfad `research/jaxatari/scaffolds/common/{supervisor,broker}.py`. Historische CLI-/Katalogidentität ist referenzierbar, aber der Studienplan muss aktuelle exakte Pins binden; Brief, Finaladapter und Gesamtplanhash fehlen noch. Keine Sourcecodeintegration in main.

1. **Study-design-Verantwortlicher:** fertiger sanitisierter Grundbrief, explizite Pre-game-Zulassung und unveränderliche Brief-/Interfacehashes; derzeit in Arbeit, nicht angenommen.
2. **Runtime-Verantwortlicher:** separater F8-Adapter mit explizit 50.000 Entscheidungen, nativer Ergebnisübernahme und gemeldeten/Unknown-Frames; äußere Prozessaufsicht für blockierende A/V-Aufrufe, Generierung/F und Cleanup eindeutig übernehmen; derzeit in Arbeit, nicht abgenommen.
3. **Root/Integration:** caller-seitige dauerhafte 48-Slotbuchführung, serielle Phasenverbindung und tatsächliche Trennung der Generatoren von privaten Broker-/V-/F-Artefakten; vollständigen Quellen-/CLI-/Katalog-/Assets-/Evaluator-/Planpin daraus einfrieren. Export-/Toyabnahmen allein erledigen dies nicht.
4. **Root/Panelkoordination:** konkrete frische private A2/V3/F8-Roster und Randomisierung für vier Blöcke nach bestehendem Freshnessverfahren reservieren, erst nach passender Entscheidung; keine Z-Ressourcen.
5. **Root/Ressourcenentscheidung:** Zeitwerte, unveränderte obige Quoten samt Ausfallrisiko und unbekannte Modellkosten für genau zwölf Suchläufe annehmen oder vor Freeze ändern; anschließend konkrete Studienfreigabe. Die frühere Einzeldiagnose und Autorität für ähnliche kleine Nicht-Gameplay-Diagnosen decken diese Serie nicht automatisch.

Dieser Redaktionsstand führt keine Starts, Tests, Reservierungen oder Registryänderungen aus.
