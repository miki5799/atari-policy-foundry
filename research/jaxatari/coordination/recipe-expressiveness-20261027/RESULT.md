# Scaffold-Designs und Ausdruckskraft der Rezeptstrukturen

27. Oktober 2026. Analyse auf `recipe-simplification`, Ausgangsstand
`c1b6e152`. Keine Implementierungsänderung, Aktivierung, Reservierung,
Learner-/Modellaufrufe oder Spielevaluation. Die Vereinfachung ist ein
Reviewstand dieses Branches, kein produktiv eingeführter Standard auf main.

## Ergebnis

Die Trennung von Lernen, nachträglicher Evaluation und Ausführungsnachweis
trägt. Die vier neuen Profilnamen reichen jedoch nicht aus, um die wichtigen
bisherigen Lernbedingungen auszudrücken. Sie vermischen Werkzeugfamilie und
Zugriffsbedingung und lassen Informations-, Controller- und Kontextvarianten
weg. Einige historische Konfigurationen werden sogar angenommen, obwohl der
Compiler relevante Bedingungen verändert.

Ein Profil bezeichnet deshalb zweckmäßig eine verständlich benannte,
versionierte **Zusammenstellung von Lernbedingungen**. Das ist eine Folgerung
dieser Analyse, noch kein beschlossenes neues Schema. Nicht jede darunter
liegende Bedingung braucht ein frei editierbares Feld.

## Evidenz und Geltungsbereich

- [Historisches Inventar](https://github.com/miki5799/atari-policy-foundry/blob/ed816101583c7c8f02295d7d17bb0b8d34693b32/research/jaxatari/coordination/scaffold-porting-matrix-20261019/MATRIX.md),
  insbesondere [CLASSIC](https://github.com/miki5799/atari-policy-foundry/blob/ed816101583c7c8f02295d7d17bb0b8d34693b32/research/jaxatari/coordination/scaffold-porting-matrix-20261019/CLASSIC.md),
  [RECENT](https://github.com/miki5799/atari-policy-foundry/blob/ed816101583c7c8f02295d7d17bb0b8d34693b32/research/jaxatari/coordination/scaffold-porting-matrix-20261019/RECENT.md) und
  [OPERATIONS](https://github.com/miki5799/atari-policy-foundry/blob/ed816101583c7c8f02295d7d17bb0b8d34693b32/research/jaxatari/coordination/scaffold-porting-matrix-20261019/OPERATIONS.md): belegte
  Unterschiede und genaue Quellpins; damalige Portierungsvorschläge bleiben
  historische Planungen. Kein aktueller Auftrag, alle Varianten nachzubauen.
- Ausführbarer heutiger Vertrag:
  [recipes.py](../../../../src/jaxatari_harness/recipes.py),
  [Profile und Assets](../../../../configs/scaffolds/),
  [Broker](../../../../src/jaxatari_harness/broker.py) und Capability-Verbraucher.
  Die aktuelle produktive Auswahl ist enger als dieser Entwicklungskatalog;
  [PAPER_SCAFFOLDS](../../../../docs/PAPER_SCAFFOLDS.md) und
  [RUN_STORAGE](../../../../docs/RUN_STORAGE.md) erklären die installierten Routen.
- Vereinfachung:
  [configuration.py](../../../../src/jaxatari_harness/configuration.py),
  [simple_capsule.py](../../../../src/jaxatari_harness/simple_capsule.py),
  [Feldreferenz](../../../../docs/RUN_CONFIGURATION.md).
- [AUDIT.json](AUDIT.json) und [audit.py](audit.py): alle **146 katalogisierten**
  Profile lassen sich auflösen und über den vollständigen Originalvertrag
  wiederherstellen. Es gibt **155 Profildateien**, davon neun ohne Katalogeintrag.
  Die ältere Formulierung „155 katalogisierte Profile“ ist ungenau.
  81 Projektionen nimmt der neue Compiler an, 65 weist er ab. Annahme ist keine
  Gleichwertigkeits- oder Ausführungsqualifikation.

Profilhäufigkeiten sind keine Runhäufigkeiten. Der Audit erfasst nicht sämtliche
alten Foundry-Runs oder Archive; er begründet insbesondere noch keine konkrete
Lösch-/Archivierungsliste. Für tatsächlich verwendete neuere Verträge bleibt
das datierte28-Run-Inventar eine gesonderte Evidenzquelle.

Der Audit löst nur Daten auf und inspiziert einen ressourcenfreien Konstruktor.
Er startet weder CLI noch Simulator und liest keine Authentifizierungsdateien.
Die fest verwendeten Modellparameter dienen der Resolverprüfung; sie behaupten
nicht, dass alle historischen Runs dieses Modell verwendet haben.

## 1. Was die Scaffold-Versionen tatsächlich unterscheiden

| Familie | Wesentlicher Unterschied | Art des Unterschieds |
|---|---|---|
| v1/v2 | Evaluation/Probe mit begrenzten Checkpointfenstern, keine frei programmierbaren Sessions; v2 auch Isolation/CLI-Reparaturen | Kleineres Werkzeugangebot und technische Änderungen |
| v3 / v3.0.1 / v3.0.2 | Sessions, Schritte/Rollouts, Clone/Checkpoints, Policy-/RNG-Kopien und History; danach asynchrone Evaluation; danach History 256→512 MiB | Werkzeugmethode, Parallelität, technische Kapazität |
| v4, frühes v4.1 | v3-artige Arbeit plus `test_predictions`, geänderte `MODEL.md`/`FRONTIERS.md`, geordnete Modellvalidierung/Promotion und bedingtes STOP-Zertifikat; frühes v4.1 repariert STOP und verändert Budget | Erkenntnisauftrag und verbindlicher Arbeits-/Abschlussvertrag |
| Instrumentiertes v4.1 | Zustands-/Ereignissuche, ausführbare Verträge, Aktions-/Policyvergleiche, Instrumente und Policy-Bundles; häufig wiederverwendbarer Pool statt geschützter Folds | Andere Werkzeug-/Policyfamilie; **nicht** dasselbe wie frühes v4.1 |
| v4.1.2 | Reparaturfälle, Replay und Prüfung von Entscheidungsalternativen/Regret | Zusätzliches Experimentierangebot, kein automatisch ausgeführter Reparaturalgorithmus |
| v4.1.3 / v4.1.4 | v413 gewichtet/selektiert Fälle; v414 bietet aktive Hypothesen-/Disagreement-Tests | Zwei Forschungsrichtungen; v414 übernimmt die v413-Auswahlheuristik nicht |
| v4.2 | Originales v4 mit sticky=0 | Dynamikänderung; kein Superset der späteren Instrumente |
| v5 / v5.1 / v5.1.2 / v5.2 | Natürliche Kontrolle: zufällige 0–30 Start-NOOP-Entscheidungen, direkte Seedabbildung, Natural-only-Auswertung; Budget/Finalumfang ändern sich. v5.1 hat Fortsetzungen, v5.1.2 sparsamere Pflichtfolds; v5.2 entfernt Modell-/STOP-Pflichten und behält Promotion | Startverteilung, Auswertung, Abschluss-/Validierungsvertrag, teils Run-Lineage |
| A / A2 | A entfernt gegenüber reicheren Scaffolds u.a. Checkpoints/Restore, Predictions und Forschungs-/STOP-Pflichten; A2 ergänzt lesbare eigene Trajektorien | Werkzeugablation und Informationsangebot |
| A3 / A3.1 / A3.2 | A3 setzt sticky auf0; A3.1 erhöht Lern-/Finalhorizont auf20M Frames; A3.2 kommt direkt von A3 und isoliert/pinnt den Codex-Kontext | Dynamik, Budget, Learner-Kontext; A3.2 erbt **nicht** automatisch20M |

Versionen waren also nie nur Methodenbezeichnungen. Sie bündelten Prompts,
Werkzeuge, Dynamik, Pflichtabläufe, Ressourcen und Infrastruktur unterschiedlich.
Auch ein Spielzweig oder tatsächlicher Startpin kann vom späteren Familientip
abweichen, etwa bei geschützten Folds, Historyskalierung oder Kangaroo-final[0].
Die Zahl allein stellt keinen eindeutigen Vertrag her.

„Baseline“ ist relativ zu einer konkreten Ablation. A3.2 ist kein generell
werkzeugloser Agent; es hat Sessions, Evaluation und History. „Vollständig“
bezeichnet ebenfalls kein eindeutiges Superset: v414 enthält nicht alle
v413-Werkzeuge, v42 keine spätere Repair-API. Eine solche Kennzeichnung wäre
lesbare Orientierung, aber kein Ersatz für eine versionierte Capability-Angabe.

## 2. Später hinzugekommene Experimentstrukturen

| Bedingung / echtes Beispiel | Was gegenüber einer reinen Scaffold-Version dazukommt |
|---|---|
| [Free/Rollout](../../studies/experiment-design-v1/STUDY.md), z.B. `study-experiment-rollout-kingkong-v1` | Gleiche A3.2-Basis; Free erlaubt Sessions/Reset/Schritte, frei gewählte Horizonte und asynchrone Jobs/Abbruch. Rollout erlaubt ausschließlich synchrone, eingefrorene Policy-Rollouts bis natürlichem Ende oder25K Entscheidungen/100K Frames; nur erfolgreiche abgeschlossene eigene History, keine Präfixe/Abbrüche. Beide erhalten Trajektorien. A3.2/Free hat **keine** Checkpoints/Restore. |
| [Fixed0/Broad8](../../studies/seedbreadth-access-v1/CONTRACT.json), z.B. `seedaccess-seaquest-fixed0-free-20261021-01` und `seedaccess-seaquest-broad8-rollout-20261021-01` | Zugriffsbedingung × verfügbarer wiederverwendbarer Seedpool. Keine Pflicht, alle Seeds zu nutzen. Im Unterschied zur ersten Free/Rollout-Kohorte keine geschützten A/B-Folds. Deterministische Spiele machen neue Seednummern nicht zu neuer Gameplayvariation. |
| [Fixed-seed King Kong](../../studies/fixed-seed0-v1/CONTRACT.json) | Wiederverwendbar nur Seed0, keine A/B-Pflichtfolds. Gegenüber der ersten Kohorte ändern sich Seedbreite **und** Validierung; kein isolierter Seedbreiteneffekt. |
| Aktuelle Paper-Autonomie `paper-autonomous-{blind,scalar,trajectory}-kingkong-v1` | Gemeinsamer autonomer Ablauf, aber durchgesetzte Rückmeldung: neutrale Quittungen / skalares Ergebnis / Ergebnis plus eigene History. Evaluate-only statt freier Sessions; beschränkte Panelversuche/Horizonte und verbindliche Abgabe-/Finish-Regeln. Das `capabilities`-Array allein beschreibt die sichtbare Oberfläche nicht vollständig. |
| Aktuelle Search-S/R-K4, `current-search-{independent,revision}-kingkong-v1` | Externer Controller generiert vier frische Kandidatenkontexte und wählt nach privater V-Validierung. S ohne Vorgängerkontext, R mit eigener vorheriger Policy und A-Feedback. Anders als autonomes Abgeben der letzten Policy. Generationstools, Kandidaten-/Zeitbudgets und Auswahl sind eigener Versuchsaufbau. |
| Frühere S/B/R-F8 und C4-Brücken | Historische Information-/Controller-Kompositionen mit eigenen Budgets, Tools, Auswahl- und Finish-Verträgen. Die heutigen K4-Profile sind keine beliebig parametrisierte Wiederholung dieser Quellen. |
| Foundation, OpenCode, Pi, Journal | Dauerhafte Zustände, Budget-/Fehlerabschluss und Telemetrie einerseits; andere Agenten-Backends/Tooltransporte/Kontextansichten andererseits. Journal bindet akzeptierte Quellbytes und Abgabezustand verbindlich und ist damit mehr als Logging. |

Quellen der Paper-/Search-Bedingungen: [PAPER_SCAFFOLDS](../../../../docs/PAPER_SCAFFOLDS.md),
[RECENT](https://github.com/miki5799/atari-policy-foundry/blob/ed816101583c7c8f02295d7d17bb0b8d34693b32/research/jaxatari/coordination/scaffold-porting-matrix-20261019/RECENT.md),
[information.py](../../../../src/jaxatari_harness/capabilities/information.py),
[Search-Controller](../../../../src/jaxatari_harness/controllers/search.py)
und die gleichnamigen JSON-Profile. Historische Fundorte sind Evidenz, keine
aktuellen Zulassungen neuer Runs.

## 3. Abbildung in beiden Rezeptstrukturen

„Heutiges Rezept“ meint hier den bestehenden benannten Resolver des gemeinsamen
Kerns, „vereinfacht“ den Compiler auf diesem Reviewbranch. Auch ein vorhandenes
benanntes Quellprofil behauptet keine vollständige identische Wiederholung der
alten Foundry-Laufzeit.

| Familie/Bedingung | Bestehender Resolver | Vereinfachter Compiler |
|---|---|---|
| A/A2/A3/A31/A32 | Benannte Varianten; API, Sticky/Budget/Kontext separat im effektiven Vertrag erkennbar | A32-nahe `interactive`/`rollout`; Sticky und Budget variabel. A bekommt jedoch zusätzliche History; ältere Kontexte werden durch A32 ersetzt. |
| v3/v301/v302 | `sessions-v3`, Async-Schalter und256/512MiB explizit | `sessions` nur Frostbite/Kangaroo; immer synchron und512MiB, immer A32-Kontext. Keine unveränderte v301/v302-Abbildung. |
| v4/frühesv41/v42 | `classic-v4` mit Gates und geschützten Folds | `system-identification` nur Frostbite/Kangaroo/MsPacman. Klassische Werkzeugfamilie vorhanden; Prompt/Kontext verändert, jedes angegebene Pflichtfold-Gruppenziel fest1. |
| Instrumentiertesv41/v412/v413/v414 | v412/v413/v414 haben eigene APIs und Bundle-Assets. Die `v41-*-source-v1`-Profile bezeichnen die frühe klassische v41-Linie; kein eigenständiger reicher v41-Vertrag daraus ableitbar | Instrumente, Repair, Discovery, Hypotheses und Bundle-Policy fehlen. |
| v5/v512/v52 | Natural-start/-scoring und v52-Promotion-only als gekoppelte Sonderverträge | Nicht getreu darstellbar. Manche v5/v512-Projektionen werden angenommen, verlieren aber Start-NOOPs und direkte Seedabbildung; v52-Foldform wird abgewiesen. |
| Free/Rollout, Fixed0/Broad8 | Explizit durchgesetzte, aber an vollständige benannte Studienprofile gebundene Verträge | Forschungsachsen grundsätzlich vorhanden: Zugriff, Rollouthorizont, Startpool, optionale Folds. Free ohne Folds hat jedoch den unten belegten Protokollfehler; neue Prompts sind kein historischer Gleichheitsnachweis. |
| Blind/Scalar/Trajectory, S/R-K4 | Eigene Informations-/Controller-Verträge; nur bestimmte vollständige Profile zugelassen | Nicht darstellbar; nur autonom, normale Rückmeldung, letzte gespeicherte Policy. |
| OpenCode/Pi/Journal/Foundation-Kontext | Eigene benannte Kompositionen und Runtimeprüfung, keine beliebigen Backendkombinationen | Erzwingt Codex/A32; Pi wird abgewiesen, neun OpenCode-Projektionen werden dagegen angenommen und zu Codex. Journal entfällt. |

Weitere ausdrückliche Grenzen: sechs Spiele, Repeat immer4, kein Startup-NOOP,
Seedabbildung immer `v4-split-first`. Pong, Montezuma und Asterix fehlen. Das ist
eine mögliche künftige Supportgrenze, aber keine Abbildung dieser Altbedingungen.
Original-OCAtari und die beiden früheren Foundries benötigen ohnehin andere
Simulator-/Sensorverträge; kein JSON-Schalter macht daraus die heutige Umgebung.

## 4. Konkrete Auffälligkeiten und Korrektur bisheriger Aussagen

1. **Verlustfrei lesen ist etwas anderes als neu erzeugen.** `split_recipe`
   behält den vollständigen Originalvertrag in `runtime.effective_recipe`.
   Darauf beruht der exakte Restore für146/146. `compile_run(parts['run'])`
   nutzt nur die kleine Projektion und hat andere Vorgaben. Daraus folgt keine
   Lernbedingungsparität.
2. **Free-Protokollfehler ohne geschützte Folds.** Beispiel
   `study-experiment-free-seaquest-fixed0-v2`: original `pool-retained`, nach
   Compile nicht gesetzt. `Evaluations.__init__` wählt dann `pool-persisted`.
   Async-Horizontfeld wird `max_steps` statt `max_decisions`, Ergebniszählung
   `steps` statt `decisions`, Retention/Release ändern sich. Der A32-Client
   verwendet das ursprüngliche Protokoll, und die Free-Grenze reicht Anfragen
   unverändert weiter. Das ist eine tatsächliche Schnittstellenabweichung;
   die synchrone `evaluate`-Route ist davon getrennt. Konstruktorprüfung ohne
   Worker/Spielstart in AUDIT. Die frühere Aussage „25/28 stimmen bei den
   ausgewählten Lernfeldern überein“ ließ dieses relevante Feld aus und ist
   kein ausreichender Paritätsnachweis.
3. **Annahme kann Bedingungen still ändern.** Unter den81 akzeptierten
   Projektionen ändern neun das Backend, vier den Async-Schalter, sechs
   Startup/Seedabbildung, drei den Journalvertrag. Hinzu kommen neue
   Kontext-/Ressourcen-/Returnvorgaben und generierte Prompts. AUDIT zählt
   deklarative Unterschiede; nicht jeder fehlende Default oder technische
   Zusatz bedeutet allein einen wissenschaftlichen Effekt.
4. **Die Feldreferenz überschätzt `interactive`.** Ihre Formulierung
   „Zustände/Checkpoints“ passt nicht zu A32/`baseline-a2`: Broker und
   Capability-Satz verbieten Checkpoints/Restore. Die richtige Abgrenzung
   steht bereits im Free/Rollout-Studienvertrag.
5. **Nicht alles ist ein frei kombinierbares Feld.** Der alte Validator
   kennt feste API-/Capability-/Policy-/Panelkombinationen; aktuelle
   Studienprofile müssen teils vollständig byteinhaltlich dem benannten
   Profil entsprechen. Er ist kein geschlossenes allgemeines JSON-Schema:
   vorhandene/akzeptierte Zusatzmetadaten garantieren keinen Verbraucher.
   Die neue Eingabe ist dagegen geschlossen und bewusst klein.

Die alte [Bestandsaufnahme](../run-configuration-20261026/RESULT.md) bleibt mit
ihrem damaligen Prüfumfang erhalten; dieser Bericht schränkt ihre Aussagen ein.
Ein Fix ist hier ausdrücklich noch nicht implementiert.

## 5. Felder und die tatsächlichen konzeptionellen Grenzen

Die vollständigen **vorgefundenen** Profilfeldnamen samt Häufigkeiten stehen in
AUDIT unter `profile_field_occurrences`. Das ist ein Inventar, keine Zusage,
jedes Feld sei einzeln konfigurierbar. Modell und Reasoning stehen im alten
Rezept außerhalb des Profils. Die kleine Eingabe akzeptiert genau:

| Abschnitt | Felder |
|---|---|
| `task` | `game`, `starts`, optional `sticky` |
| `learner` | `model`, `reasoning` |
| `method` | `profile`, optional `validation`, nur bei Rollout `rollout_frames` |
| `budget` | `frames`, optional `seconds` |
| Separate Evaluation | `starts` mit entweder `fresh` oder `development`, sowie `frames` |

Für verständliche Profile ergeben sich aus dem Bestand diese unterscheidbaren
Inhalte; ihre genaue zukünftige Syntax bleibt offen:

| Inhalt | Heutige konkrete Träger | Konsequenz |
|---|---|---|
| Versioniertes Scaffold | `public_api`, `capabilities`, `capsule`/Assets, `policy_format`, Forschungs-/STOP-Artefakte | Prompts, Toolbeschreibungen und erzwungene Rechte müssen zusammenpassen. Ein kurzer Versionsverweis kann viele technische Felder ersetzen. |
| Experimentbedingung | `interaction_contract`, `information_contract`, `controller`, `search_contract`, `selection`, Generationstools/-kontext | Zugriff, Rückmeldung und Auswahl sind eigenständige Unterschiede; `interactive` und `sessions` liegen heute auf verschiedenen begrifflichen Achsen. |
| Lernen/Validieren | `panels`, `panel_contract`, `completion.required_folds`, `completion` | Geschützte Validierung mit Learnerfeedback beeinflusst die gelernte Policy und bleibt im Lernvertrag, auch bei separater Finalevaluation. |
| Aufgabe/Dynamik | `game`, `action_repeat`, `sticky_probability`, `startup_noops`, `native_seed_mapping`, Sensor-/Upstreampin | Seedzahl allein beschreibt die Startverteilung nicht. Spiel und Modell gehören begrifflich nicht zum Werkzeugprofil. |
| Ressourcen | `learning_native_frames`, `learning_seconds`, Aufrufhorizonte, Kandidatenzahl | Gesamtframebudget, Länge einzelner Experimente und Anzahl externer Kandidaten sind unterschiedliche Größen. |
| Nachträgliche Evaluation | Finalpanel, Horizont, `return_aggregation`, HNS/IQM, Zusatzdiagnostik | Vergleichbare eingefrorene Policies können unter demselben neuen Protokoll erneut ausgewertet werden. Andere Lernbedingungen werden dadurch nicht gleich. |
| Ausführungsnachweis | Quellen-/Manifest-/Interpreter-/CLI-/Assetidentität, effektive Kapazitäten und Timeouts, Verbrauch/Fehler | Automatisch erfassen. Gleiche technische Werte müssen nicht als wiederholte Nutzerfelder im Profil stehen; wirksame Unterschiede dürfen im Vergleich nicht verschwinden. |

### Seeds und Evaluation

Es gibt wiederverwendbare Entwicklungsseeds, geschützte einmalige Lernfolds und
Final-/Diagnostikpanels nach Freeze. Search weist Panels außerdem verschiedenen
Kandidaten/Rollen zu. Native RNG/Sticky-RNG/Startup-RNG und ihre Ableitung sind
Implementierung des Startprotokolls, nicht zwingend drei manuelle Seedfelder.
V3-Checkpoint-/RNG-Kopien sind ein Werkzeugrecht. Ein separat steuerbarer
Modellsamplingseed wird durch die betrachtete Codex-Schnittstelle nicht angeboten.

„20 Finalseeds“ sind20 Umgebungsepisoden derselben Policy, nicht20 unabhängige
Learner-Replikationen. Bei deterministischem DK/Kangaroo/Pong unter den jeweiligen
Bedingungen können Seedlabels ohne Gameplayvariation bleiben. Verfügbarkeit eines
breiten Pools und tatsächliche Nutzung sind getrennt zu berichten.

Die neue separate Evaluation ist eine gute Grundlage, unterstützt aber derzeit
nur frische Panels oder Entwicklungsdiagnostik mit begrenztem Return. Es fehlen
allgemeine ausdrückliche Panelreferenzen für gepaarte Policyvergleiche,
Interventionen/Mods und auswählbare Natural-only-/Censoring-Protokolle.
Ein konkreter heutiger Bedarf ist der auf main dokumentierte
`research/jaxatari/evaluations/frostbite-mspacman-mod-transfer-20261027/README.md`
(gelesen aus main@385edb09): sechs eingefrorene Policies teilen je Spiel denselben
reservierten20er-Seedpanel über Basis und Mods. Das ist autorisierte Paarung,
keine beliebige Wiederverwendung alter Finals. Die kleine Evaluationskonfiguration
erzeugt diesen Vertrag nicht. Er ist aktuell separat diagnostisch implementiert.

### Codex-Kontext und CLI-Pinning

Die lokal implementierten Forschungsadapter pinnen `codex-cli 0.160.0`; die
Version der gerade laufenden Desktop-App wurde für diese Analyse nicht geprüft.

- **A32:** frisches privates `CODEX_HOME`, nur Authentifizierung als importierter
  Nutzerzustand; gepinnter Modellkatalog/Adapter; keine Hostregeln/-Skills,
  Plugins, Apps, Hooks, weiteren Agents, Browser/Computer/Image-Tools oder
  Websuche. Explizite Capsule/Python-Sandbox, Modell und Reasoning; ephemerer
  `codex exec`. Version, ausgewählte ausführbare Datei und ihr Hash werden
  geprüft/gebunden; der A32-Kontext schreibt nicht selbst einen universellen
  erwarteten Binärhash vor.
- **Foundation/current Paper:** gleiche CLI-Versionsnummer, zusätzlich exakt
  qualifizierter Binärhash, andere Adapter-/Qualifikationspins, persistente
  private Session und eigene Capture-/Abschlussnachweise. Gleiche Modell- und
  CLI-Versionsnamen bedeuten daher nicht denselben Lernkontext.
- **Vereinfachung:** setzt A32 für alle vier Methoden voraus, auch v3/v4.
  Foundation/Paper-Kontext ist damit nicht ausdrückbar. Eine Versionsangabe für
  das gesamte Kontextpaket wäre verständlicher als Hashlisten im Präsentationsprofil;
  die vollständigen effektiven Identitäten bleiben im Ausführungsnachweis nötig.

Quellen: [codex_context.py](../../../../src/jaxatari_harness/backends/codex_context.py),
[foundation_codex_context.py](../../../../src/jaxatari_harness/backends/foundation_codex_context.py),
[preparation.py](../../../../src/jaxatari_harness/preparation.py).
Das friert keine serverseitigen Modellgewichte oder Antworten ein. Eine künftig
andere qualifizierte CLI wäre eine neue Kontextversion; historische Lesbarkeit
verlangt nicht automatisch, alle alten CLIs weiter produktiv anzubieten.

## 6. Was gemeinsam ist, was historisch bleiben kann und was offen ist

Gemeinsam sind bereits Vorbereitung, Broker/Capabilities, Budgetierung,
Backendadapter, Freeze/Auswahl, Evaluation, Abschluss, zentrale Runablage,
Registry und Quellen-/Identitätsnachweise. Spieltexte/Sensoren und versionierte
öffentliche Assets bleiben unterschiedlich. Studien bestimmen Vergleichsfrage,
Kohorte, Zuordnung/Paarung und Auswertung; sie brauchen dafür keinen technischen
Runbesitz. Bestehende historische Runs lassen sich unverändert referenzieren.

Die wissenschaftliche Kurzansicht sollte Bedingungen und tatsächliche Nutzung
sichtbar machen: Werkzeug-/Kontextversion, Zugriff/Rückmeldung/Auswahl,
Spiel-/Startprotokoll, Modell/Reasoning, verfügbares und genutztes Seedangebot,
Framebudget und belastete/abgeschlossene Lernframes; bei Evaluation Panel,
Horizont, Scoredefinition, Vollständigkeit sowie natürliche/Guard-/Fehlerenden.
Learner-Replikationen, Episodenzahl, Walltime und Tokens sind unterschiedliche
Kennzahlen. Eine Hashabweichung allein erzwingt keinen Unvergleichbarkeitsstempel.

Kapazität und Timeout brauchen differenzierte Behandlung: unberührte technische
Obergrenzen sind kein zwingender Profilparameter. Bindet die Historygrenze oder
die Zeitgrenze, verändert sie Feedback bzw. nutzbare Arbeit und muss erklärt
werden. Auch ein „Sicherheitstimeout“ ist dann eine tatsächliche Runbedingung.

**Diskutierbare Supportgrenzen, nicht beschlossen:** alte Minimal-APIs,
spezielle Continuation-/Parentfallback-Verfahren, einzelne historische
Final[0]-Sonderfälle und nie wieder verwendete Backendkompositionen könnten
lesbar archiviert bleiben. Aus ihrer Existenz folgt kein Auftrag für neue
öffentliche Schalter. `single-file` ist dagegen kein bloßer Altbestand:
alle28 Rezepte der jüngsten Run-Bestandsaufnahme verwenden es. Das Nutzerfeld
kann entfallen, wenn ein Scaffold das Format festlegt; Bundle-Policies sind
aber eine reale Fähigkeit der reicheren v412+-Familie.

Offen bleiben die gewünschte Auswahl unterstützter Scaffolds, ihre kurzen
Versionsnamen, die Trennung von Werkzeugfamilie und Versuchsbedingung und der
Umfang künftiger Evaluationsprotokolle. Der Befund spricht für wenige benannte,
validierte Zusammensetzungen mit nachvollziehbaren Versionen. Er begründet weder
ein vollständig freies Feldkombinationssystem noch die Einschränkung auf die
derzeitigen vier vereinfachten Namen.
