# Bericht 006 — Arbeitsbilanz und kritische Bewertung

**17. Oktober 2026 · Dateischnitt 09:15:57 UTC.** Seit Beginn des Paperauftrags am 16. Oktober sind Forschungsfrage, Protokoll und technische Durchführung konkretisiert worden. Ein wissenschaftlicher Wirkungsnachweis fehlt. Inzwischen liegen **neun terminale native Generierungsversuche ohne Policy** vor. B1B ist damit auf Slotebene weiter als im zuvor gemeldeten 08:28-Schnitt; sein Suchabschluss ist hier noch nicht bestätigt. Es gibt keine Gameplayreturns und keinen gemessenen Feedbackeffekt.

## Wissenschaftlicher Fortschritt

Der [Auftrag](CHARTER.md) verlangt eine Erklärung tragender Komponenten der Policyentwicklung. Der [begrenzte Literaturreview](POSITIONING.md) verglich neun Primärarbeiten. Bereits die engste Atari-Vorarbeit optimiert ausführbaren Code mit Feedback und Gedächtnis. Die Kombination ist daher kein tragfähiger Neuheitsanspruch. Plausibel bleibt ein sauberer Vergleich eigener Rückmeldung, serieller Codekontinuität und unabhängiger Suche. Diese Positionierung ist ein begründeter Forschungsansatz, kein neues empirisches Ergebnis.

Der [Bestandsreview](EXISTING_EVIDENCE.md) ordnet vier historische Kohorten ein. Hohe JAXAtari-Rohreturns lassen sich wegen unterschiedlicher Dynamiken, Zugänge, Auswahlbedingungen und tatsächlicher Budgets nicht zu einem Harness-Kausaleffekt verdichten. Finalepisoden sind keine unabhängigen Learnerreplikate. Der Journalpilot hat sechs Zuweisungen, fünf Finalpanels und nur zwei vollständige Paare: Differenzen +412,5 und −275, drittes Paar fehlend. Das selektierte Mittel 68,75 belegt keinen Journalnutzen; Kontrollen durften ebenfalls Notizen führen.

Der [Horizonaudit](HORIZON_AUDIT.md) fand in zwölf gezielt ausgewählten langen Lerntraces innerhalb 5K Frames Returns von 50–550. Kandidaten-/Seedzuordnung und Rangvalidität bleiben ungeklärt; sämtliche 20 historischen Finals dauern länger. Der Befund stützt frühe Signalexistenz, nicht die Qualität unseres Selektors. Diese Grenzen und der [Manuskriptentwurf](MANUSCRIPT_DRAFT.md) sind verwertbare wissenschaftliche Vorarbeit. Das Manuskript bleibt ausdrücklich **Protocol / Results Pending**.

## Was genau untersucht werden soll

Der eingefrorene [S/B/R-Vertrag](STUDY_EXECUTION_CONTRACT_DRAFT.md) verwendet vier randomisierte Blöcke mit jeweils drei Suchläufen und **K=4** Kandidatengelegenheiten: zwölf Suchen, ursprünglich höchstens 48 Starts. S erzeugt unabhängig; B sieht eigenen vorherigen Code und Vorabprüfstatus; R zusätzlich den vollständigen skalaren A-Return oder definierten Verfügbarkeits-/Fehlstatus. **R−B** ist primär explorativ, R−S das Gesamtpaket und B−S serielle Kontinuität. Gedächtniswirkung und die Brücke zum autonomen historischen Harness bleiben eigene offene Fragen.

Je Block werden A2/V3/F8-Starts wiederverwendet; Rollen und Blöcke sind disjunkt. V bleibt bis nach Generierungsende privat; Auswahl erfolgt über vollständigen V-Mean mit festem Tie. 5K ist Bestandteil der Suchmethode. Je Suche gelten 100K A/V-Chargeframes und acht Finals bis natürlichem Ende oder 200K Frames. A/V-Charges und F-Framenachweise bleiben getrennt. Vier Blöcke erlauben keine belastbare Bestätigung oder Powerbehauptung. Missingness wird nicht nullimputiert; bedingte Returns ersetzen keine Wirkung über alle Zuweisungen.

## Infrastruktur: nötig, aber kein Ersatz für Resultate

[Berichte 001–003](REPORT_001.md) dokumentieren Kern, Adapter und Generierungspfad; [Bericht 004](REPORT_004.md) die Reservierung. Vorhandene Broker-, Capture-, Prozess-, Speicher-, Telemetrie- und Scorerfunktionen wurden wiederverwendet. Ergänzt wurden deterministische Auswahl/Feedbackobjekte, strenge Quellannahme, Vorabzulassung ohne Gameplay, private A/V-Phasensteuerung, F8-Bindung und serielle Slotbuchführung. Abnahmen und Toytests betreffen konkrete Funktionen, nicht vollständige Isolation oder reale Durchsatzkapazität.

Konkrete Validitätskorrekturen waren substanziell: Gameplayfehler dürfen S/B nicht als Syntaxfeedback erreichen; V darf erst nach Freeze laufen; geschützte einmalige Folds dürfen wiederverwendbare A/V-Panels nicht ersetzen. Native `cwd/workspace_roots` verrieten zunächst Arm und Slot. Opaque Roots entfernen diese Labels; identische erste Userpayloads beweisen weiterhin keine identischen vollständigen Modellkontexte. Das [Freeze-Paket](freeze-proposal02/READY.md) bindet Pläne, Quellen und 52 reservierte Starts. Zwölf passende Read-only-Prepares belegen Bindbarkeit, keine Forschungsleistung oder Generierungsfähigkeit.

Eine einzelne triviale Modell-/Artefaktdiagnose endete erfolgreich nach **4,6623 Sekunden** und lieferte 40 Bytes Pythonquelle. Das beweist einen engen Transport-/Abschlusspfad. Es war keine repräsentative Erzeugung einer vollständigen Spielpolicy mit Studienbrief und keine Discoveryreplikation.

## Tatsächlicher Ausführungsstand

| Zuweisung | Belegter Stand im Dateischnitt |
| --- | --- |
| B1R | Ein verbrauchter Slot; Deadline, Stop-PermissionError und Drain-Timeout. Externer Cleanup, keine rückwirkend bewiesene native Closure. Drei Slots ungestartet; kein Resume/Ersatz. |
| B1S | Vier Timeouts, Session 22305 Exit 0, `finished/no_eligible_policy`; eigene Stops verifiziert und Captures gedraint. |
| B1B | Vier vorhandene terminale Slotreceipts: Deadline, Exit −9, jeweils eigener Stop verifiziert/Drain vollständig; keine Quelle. Suchabschluss von Session 11352 noch nicht bestätigt. |

Quelle für B1R: [Bericht 005](REPORT_005.md); für B1S: [Terminalreview](diagnostics/execution01-b1s-terminal/search-02-terminal-review.json). Die vier B1B-Receipts liegen unter den im [Rootschlüssel](freeze-proposal02/generation-roots.json) zugeordneten neutralen Verzeichnissen; der [vierte Receipt](/private/tmp/native-contexts/a735e358d721439387b7ac1b767e480e/receipt.json), SHA256 `a754aea62df29f19eb57815aa5ae03d0e482ea623ce05a306ddd38fd52cc9b13`, bestätigt den gegenüber 08:28 neueren terminalen Slotstand. Ein Suchabschluss wird daraus nicht abgeleitet.

Die Studienversuche haben keine Policy, keine abgeschlossenen Modellturns, **0 Gameplayframes/Returns** und unbekannte Usage/Providerkosten geliefert. Eine Wirkung von Feedback wurde noch gar nicht exponiert. Die acht B1S/B1B-Timeouts zeigen ein Lieferproblem unter diesem Vertrag, keinen Null- oder Schadenseffekt von R−B. Die genehmigten 48 Gelegenheiten wurden nicht vollständig ausgeführt.

Die äußere `require_escalated`-Route und eine kleine eigene Childprozessprobe haben Stop/Drain operativ verbessert; die genaue ursprüngliche PermissionError-Ursache bleibt unbekannt. Ebenso unbekannt ist die ausbleibende Modellantwort. B1S-Wallzeit 01:01–04:25 UTC überschreitet rund 1.204 aktive monotone Sekunden deutlich. Hostsleep oder Clockjump sind nicht belegt; Broker `seconds_remaining=0` bleibt erhalten. Keine dieser Beobachtungen erklärt kausal die Antwortlatenz.

## Kritik und nächste Entscheidung

Die geringe wissenschaftliche Progression hat einen bekannten organisatorischen Anteil: Wir priorisierten technische Einzelprüfungen vor einem frühen repräsentativen Machbarkeitsnachweis und wiederholten anschließend Statusmeldungen, ohne rechtzeitig zur Forschungsentscheidung überzugehen. Das war eine eigene Fehlpriorisierung der Koordination, unabhängig von der unbekannten nativen Antwortlatenz. Zu viele kleinteilige Gates, Abnahmeberichte und Kommunikationspolls verstärkten sie. Einzelne Korrekturen verhinderten reale Fehlinterpretationen; wiederholte Bestätigungen unveränderter Pins und laufender Zustände lieferten zuletzt wenig neue Information. Überwachung war teilweise nötig für terminale Stop-/Weiterentscheidungen, wurde aber zu häufig selbst zum Arbeitsergebnis. Dokumentationsmenge und Testzahlen dürfen den ausbleibenden Forschungsoutput nicht verdecken.

Ein früher repräsentativer Generierungsabschluss fehlte. **xhigh mit 300 Sekunden war ressourcenpolitisch festgelegt, empirisch für diesen Studienprompt jedoch unzureichend gestützt.** Die schnelle triviale Diagnose rechtfertigte diese Übertragung nicht. Ob Modellbearbeitung, Dienst-/Transportwartezeit oder ein anderer nativer Pfad dominiert, wissen wir nicht. Eine pauschale Schuldzuweisung an Modell, Sandbox oder Prompt wäre unbelegt.

Nach gesichertem Abschluss des aktuellen Blocks sollte Root ausdrücklich entscheiden, ob die unveränderte Serie noch hinreichenden Erkenntniswert verspricht oder technisch beendet und eine prospektiv getrennte Revision benötigt wird. Keine heimliche Timeoutverlängerung, Ersatzsuche oder automatische Erweiterung. Negative Scores wären gültige Ergebnisse; fehlende Generierungen sind ein anderer Befund. Der nächste Wert entsteht aus dieser Forschungsentscheidung, nicht aus weiteren gleichlautenden Statusmeldungen.

Dieser Bericht beruht ausschließlich auf vorhandenen Unterlagen und Receipts. Keine neue Ausführung, Tests, Code-, Ledger- oder Registryänderung durch diesen Redaktionsauftrag.
