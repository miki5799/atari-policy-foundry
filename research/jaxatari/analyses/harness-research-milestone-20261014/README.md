# Forschung: erster ausführbarer Meilenstein

Stand: 14. Oktober 2026. Entwickelt auf `work/harness-research-20261014`, Koordinationsbasis `main@1e1a0a0`. Kein unabhängiger Discovery-Kontext und kein Learnerinput.

- [Bestandsanalyse aller neun vorhandenen Learner](INVENTORY_RESULT.md): sechs A3.2-Replikationen und drei20M-Finals, vollständige Einzelverträge, tatsächlich verbrauchte Ressourcen und Unsicherheit auf Learner-Ebene. Keine beste Replikation ausgewählt.
- [Synthetische Diagnose des Natural-only-Aggregators](SCORING_DIAGNOSIS.md): fünf künstliche Fälle führen genau vier pure AST-Zuweisungen aus Montezuma-v5.1@a11b776 aus. Belegt Eligibility/Selektion, keine reale Learnerabsicht.
- [Einzelvergleich und Spielauswahl](STUDY_DESIGN.md) samt [noch ungefrorenem Pilotvertrag](journal_pilot_contract.json): Journal-Instruktion als einziger Faktor, kleiner deskriptiver Pilot mit geklärtem Budget und offenen Startgates.
- [Lokale Entwicklungswerkzeuge für O08/O09/O13](LOCAL_TOOLS.md): ausführbare Replaydiagnose, qualifikationsgebundene Cacheprimitive und leere Bibliothek eigener Fähigkeiten; keine Leistungsnachweise.
- `seed_diagnosis.py`: begrenzter öffentlicher identischer-Aktions-Seedtest, standardmäßig nur Plan; Ausführung braucht Rootbinding und vorherige Reservierung.
- `study_tools.py`: sanitisierten Armpreview exportieren, Vertragsgates prüfen und Ergebnisse auf Learner-/Blockebene reduzieren. Kein Launcher und kein Reservierungswerkzeug.
- `qualify_public_api.py` samt `PUBLIC_API_QUALIFICATION.json`: tatsächliche exportierte King-Kong-Public-API gelesen/importiert und Signaturen geprüft, ohne Constructor-/Brokercall. Vor echter Diagnose bleiben Root-Broker-/Runtimebeleg und exakte zukünftige Capsulemanifestprüfung nötig.
- [Seaquest-Mechanismuskandidat](SEAQUEST_MOTION.md): Originaltrackfunktion der neueren eingefrorenen Policy mit synthetischen und kleinen gespeicherten öffentlichen Beobachtungspaaren geprüft; kein lokaler Gameplayfix behauptet.

Reproduktion im Repository ohne Runtimeinstallation:

```sh
python3 research/jaxatari/analyses/harness-research-milestone-20261014/analyze_inventory.py
python3 research/jaxatari/analyses/harness-research-milestone-20261014/scoring_diagnosis.py
python3 -m unittest discover -s research/jaxatari/analyses/harness-research-milestone-20261014 -p 'test_research_tools.py' -v
python3 research/jaxatari/analyses/harness-research-milestone-20261014/seed_diagnosis.py
python3 research/jaxatari/analyses/harness-research-milestone-20261014/study_tools.py validate-contract research/jaxatari/analyses/harness-research-milestone-20261014/journal_pilot_contract.json
```

Der letzte Befehl liefert aktuell absichtlich Exit1 mit offenen Source-/Runtime-/Panel-/Diagnosegates; das erste Pilotbudget und die spätere Obergrenze von 1M Lernframes pro Learner-Run sind ausdrücklich entschieden. Die aktuelle Nutzersteuerung erlaubt nur lokale Tests; unabhängige Modell-Learner und externe Providerrequests bleiben ungestartet. Für lokale Neuaufnahme von Kostenfeldern kann `analyze_inventory.py --capture-raw-root ABSOLUTER_REPOSITORYPFAD` verwendet werden. Diese Option liest nur native abgeschlossene Usageevents und ausgewählte nicht geheime Identitäten der neun angegebenen Runs. Gespräche, Credentials, Policies, laufende Prozesse und native Zustände werden nicht exportiert. `cost_inputs.json` ermöglicht anschließend dieselbe Offlineanalyse ohne lokale Rohdaten.

Rohdaten, historische Verifikation, Policies, Laufzeit-/Bewertungsverträge, Registry und Ledger bleiben unverändert. Keine neuen Modellaufrufe, reservierten Panels oder Gameplayframes. Die Ausführung der synthetischen Tests zählt nicht als Simulatorvalidierung oder wissenschaftlicher Piloterfolg.
