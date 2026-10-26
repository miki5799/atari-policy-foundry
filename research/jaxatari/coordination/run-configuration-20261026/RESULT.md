# Vereinfachung der Run-Konfiguration

26. Oktober 2026. Vom Nutzer beauftragte Implementierung; kein Experiment.

## Umgesetzt

- Eine kleine Eingabe mit `task`, `learner`, `method`, `budget`; alle akzeptierten
  Felder und Vorgaben stehen in [RUN_CONFIGURATION.md](../../../../docs/RUN_CONFIGURATION.md).
- Vier methodische Werkzeugprofile statt neuer Profildateien je Spiel,
  Seedbreite und Studienarm. Gemeinsame generierte Capsule-/Transportregeln;
  eingefrorene Quellassets bleiben erhalten.
- Keine Studienzugehörigkeit im neuen Runvertrag. Studien können jede vorhandene
  Run-/Evaluationsevidenz referenzieren, ohne diese umzuschreiben.
- Unabhängige Evaluationskonfiguration und eigener Reservierungs-/Ausführungspfad.
  Lernreservierungen verbrauchen keine Finalseeds. Nach dem Lernen wird die
  Policy eingefroren; weitere Evaluationen verändern den Elternrun nicht.
- Automatischer `runtime.json`-Nachweis mit effektivem Vertrag, Reservierung,
  ausgewählter Laufzeitidentität und Abschluss-/Verbrauchsdaten. Policyformat,
  Historykapazität, Quellenpins und technische Zeitgrenzen sind keine neuen
  wissenschaftlichen Eingabefelder.
- Verlustfreie externe Ansicht vorhandener Rezepte über `run split` und
  kanonisch identische Wiederherstellung über `run restore`.

Der Compiler verwendet den vorhandenen Broker und Lebenszyklus. `recipe.json`
bleibt dafür ein erzeugtes internes Kompatibilitätsformat. Historische
Schnittstellen sind nicht gelöscht und kein bestehendes Rezept wird konvertiert.

## Abgleich mit dem tatsächlichen Bestand

[INVENTORY.json](INVENTORY.json) enthält die28 direkt in der gemeinsamen `.runs/`
Ablage vorhandenen Runrezepte des Rezeptschemas, ihre Hashes, kompakte Ansichten
und die geprüften Gleichheiten. Das Inventar behauptet keine vollständige
Erfassung aller älteren Foundry-Runs oder Brancharchive.

- **28/28** Rezepte lassen sich aufteilen und unverändert auf kanonischer
  JSON-Ebene wiederherstellen. Der Rundlauf wurde zusätzlich für alle155
  katalogisierten historischen Profilverträge geprüft.
- **25/28** werden als `interactive` oder `rollout` vom neuen Compiler
  angenommen. Die ausgewählten Lernfelder stimmen mit dem Bestand überein:
  Spiel/API, Policyformat, Repeat/Sticky/Startup-/Seedsemantik, Upstream,
  Historykapazität, Frame-/Zeitbudget, Auswahlregel, Capabilities,
  Lern-/Validierungspanels, Abschlussbedingungen, Ressourcen-/Returnvertrag.
  Modellkatalog und Kontextadapter stimmen ebenfalls überein.
- Die25 enthalten auch vier vor dem Start zurückgezogene Reservierungen.
  Das ist eine Konfigurationsprüfung, keine nachträgliche Ausführungsbehauptung.
- Die drei technischen Core-Qualifikationsruns (Trajectory, Search-S, Search-R)
  bleiben auf ihren eigenen historischen Verträgen. Ihre Ansichten sind
  verlustfrei, ihre speziellen Forschungsverfahren werden vom kleinen Compiler
  nicht stillschweigend als allgemeine Profile übernommen.
- Alle28 verwenden tatsächlich `single-file`. Das Format kann aus der
  editierbaren Konfiguration entfernt werden, aber nicht aus der ausführenden
  Implementierung oder dem historischen Nachweis. Auch alle25 neu darstellbaren
  Lernbedingungen verwenden bereits512MiB History.

Echte Beispiele:

| Vorhandener Run | Kleine Runansicht | Separate Evaluation |
|---|---|---|
| `seedaccess-seaquest-fixed0-free-20261021-01` | Seaquest, Start0, Sol6.1/xhigh, `interactive`, 1M Frames/7.200s | 20 frische Starts mit800K Frames; frühere Zusatzdiagnostik Start0 bleibt im Originalvertrag |
| `seedaccess-seaquest-broad8-rollout-20261021-01` | Seaquest, Starts0–7, derselbe Learner/Budget, `rollout` mit100K Frames je Aufruf | Gleicher primärer Evaluationshorizont; unabhängig vom Lernzugriff |
| `expdesign-donkeykong-free-20261020-01` | DK, Starts0–7, `interactive`, zusätzlich A-/B-Pflichtfolds | Der frühere deterministische Finalvertrag bleibt im historischen Nachweis |

Die vergleichbaren ausgewählten Lernfelder sind **kein Beweis identischer
Experimentresultate**. Die neuen generierten Instruktionen und Clientdateien
haben andere Bytes. Evaluation ist zeitlich/technisch entkoppelt. Ungenutzte
Obergrenzen geschützter Pools werden aus den tatsächlich konfigurierten Folds
abgeleitet; der alte Kontextvertrag bekommt einen expliziten internen
Assetverweis. Der volle Originalvertrag bleibt für exakte historische
Rekonstruktion maßgeblich. Für frühere A2/v3/v4-Umgebungen gelten weiterhin deren
originale Backends, Prompts, Policy-/Auswahlregeln; die vier neuen Namen allein
stellen diese nicht exakt wieder her.

## Gezielte Prüfung

29 verschiedene Prüfungen bestanden, ausschließlich mit synthetischer Runtime,
temporären Installationen/Registries und eingefrorenen Quellassets:

- Acht neue Konfigurationsprüfungen: geschlossene Feldmenge und disjunkte Seeds,
 155 Profil-Rundläufe, generierte Capsules/Kontext/Defaultseeds für vier
  Methoden, vollständiges synthetisches Lernen/Freeze ohne Finalevaluation,
  Lernreservierung ohne Finalseeds, unabhängige Evaluation mit eigenem Claim
  ohne Elternmutation/Retry sowie paketgebundene Lernreservierung ohne Checkout.
- Sieben bestehende Interaktionsgrenzprüfungen; drei A3.2-Kontextprüfungen;
  eine bestehende Reservierungsprüfung; sechs Paket-/Trennungsprüfungen;
  vier bestehende autonome Ablaufprüfungen für historische Verträge.
- Öffentliche CLI-Prüfung mit `run inspect` und `evaluation inspect` über den
  gemeinsamen Starter. Keine Simulatorimporte oder Ausführung dafür erforderlich.

Testbefehle: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests/consolidation python3
-m unittest test_run_configuration -v` sowie dieselbe gezielte Auswahl mit
`test_interaction_boundary test_a32_context test_preparation test_runtime_package`
und `test_autonomous_assembly`. Nach Korrekturen wurden nur betroffene Prüfungen
wiederholt. Keine vollständige Testsuite und keine nativen Gameplaytests.

## Grenzen und unveränderter Betrieb

Die neuen mutierenden `run`-/`evaluation`-Routen benötigen eine exakt installierte
Quelle und sind **nicht produktiv aktiviert**. Die bestehenden installierten
Routen, Registry und Originalrezepte bleiben unverändert; Hashprüfungen der
Bestandsaufnahme stehen im Inventar. Kein neues Quellenpaket ist aktiviert.
Native Qualifikation und produktive Auswahl bleiben vor einer Umschaltung offen.

Weitere Paperverfahren und andere historische Policyformate bleiben lesbar und
über ihre bisherigen Schnittstellen erhalten. Ihre Entfernung/Archivierung ist
kein Bestandteil dieser Änderung. Evaluationskompatibilität älterer Policies
braucht passende Freeze-, Simulator-, Asset- und Interpreter-/Paketevidenz.
Abweichende oder fehlende Evidenz führt zu einer Ablehnung, nicht zu einer
automatisch erfundenen Ersatzumgebung. Der neue Evaluationspfad erlaubt frische
Panels oder explizite Entwicklungsdiagnostik; Wiederholung verbrauchter
Finalpanels ist damit nicht pauschal autorisiert.

**Keine** echten Lernläufe, Modelle, Spielstarts, nativen Frames, Finalepisoden,
neuen realen Reservierungen oder historischen Ergebnisänderungen.
