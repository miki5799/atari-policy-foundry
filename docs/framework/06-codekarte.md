# Codekarte und Nachweisgrenzen

## Einen vollständigen Pfad im Code lesen

Für einen autonomen Run ist diese Reihenfolge besonders ergiebig:

1. [tools/run.py](../../tools/run.py) und
   [launcher.py](../../src/jaxatari_harness/launcher.py): Einstieg, Paketauswahl,
   registrierte Ausführung, gegebenenfalls nachgelagerte Evaluation.
2. [configuration.py](../../src/jaxatari_harness/configuration.py):
   `compile_run` übersetzt Felder und Defaults in einen `ResolvedRecipe`.
3. [tool_offers.py](../../src/jaxatari_harness/tool_offers.py),
   [resources.py](../../src/jaxatari_harness/resources.py),
   [capsule_conditions.py](../../src/jaxatari_harness/capsule_conditions.py),
   [capsules.py](../../src/jaxatari_harness/capsules.py): Rechte, Dateien,
   Instruktionen und exportierte Capsule aus demselben Vertrag.
4. [preparation.py](../../src/jaxatari_harness/preparation.py),
   [autonomous.py](../../src/jaxatari_harness/autonomous.py):
   Reservierung, Backendvorbereitung, Lernen, Freeze und Lernabschluss.
5. [lab.py](../../configs/scaffolds/templates/lab.py),
   [broker.py](../../src/jaxatari_harness/broker.py),
   [capabilities/evaluations.py](../../src/jaxatari_harness/capabilities/evaluations.py):
   öffentliche Anfrage, Berechtigungen und Testjob.
6. [environments/runtime.py](../../src/jaxatari_harness/environments/runtime.py),
   [policies/policy_process.py](../../src/jaxatari_harness/policies/policy_process.py):
   tatsächliche Spielschritte und isolierte Policyaufrufe.
7. [completion.py](../../src/jaxatari_harness/completion.py),
   [policies/policy_bundle.py](../../src/jaxatari_harness/policies/policy_bundle.py):
   unveränderliche Quellen und Abschlussprüfung.
8. [assessments.py](../../src/jaxatari_harness/assessments.py),
   [evaluation.py](../../src/jaxatari_harness/evaluation.py),
   [scoring.py](../../src/jaxatari_harness/scoring.py): separate Bewertung,
   Subprozess und vollständige Panelstatistik.

## Wo gehört eine Änderung hin?

| Änderung | Primärer Ort | Direkt betroffene Schnittstelle |
|---|---|---|
| Neue Forschungsoption oder Default | `configuration.py` | Aufgelöster Vertrag und exportierte Bedingungen |
| Andere erlaubte Operationen | `tool_offers.py` | Client und Broker müssen dieselben Rechte verwenden |
| Andere Learneranleitung | `capsule_conditions.py` | Tatsächlich exportierter Text; keine impliziten Rechte |
| Neues Spiel | `configs/games/`, Sensor/Runtime | Öffentliche Beobachtung, Aktivierung und Assets |
| Neue öffentliche Untersuchungsmethode | `configs/scaffolds/templates/` | Messsemantik, Budgetzugang über vorhandene Sessions |
| Startvergabe | `storage.py`, `contracts/panels.py` | Claims, Rollen und Wiederholungsrechte |
| Testjobs oder Feedback | `capabilities/evaluations.py`, `capabilities/information.py` | Teilresultate, Projektion und Historienbesitz |
| Journal | `capabilities/journal.py` | Deklaration vor Belegen und deren Herkunft |
| Backendintegration | `backends/` | Prozessende, Authentifizierung, öffentlicher Transport |
| Custom Learner | [`backends/custom/`](../../src/jaxatari_harness/backends/custom/) | Requests, explizite Historie, Shell-Aufrufe und privates Transcript |
| Externe Suche | `controllers/search*.py` | Gelegenheiten, A/V-Information, Auswahl und Freeze |
| Paket-/Laufidentität | `runtime_package.py`, `identity.py`, `installation.py`, `preparation.py` | Exact source, manifest and dependency lock; locked-environment check |
| Speicherung / betriebliche Grenzen | `foundation_storage/`, `foundation_telemetry/`, `runtime_resources.py` | Dauerhafte Messungen und begrenzte Ressourcen |

Ein neuer lokaler Messcallback benötigt oft keine Brokeroperation. Erst wenn
tatsächlich neue Rechte oder vertrauenswürdige Ausführung nötig sind, muss die
privilegierte Schnittstelle erweitert werden. Das hält wissenschaftliche
Erweiterungen als gewöhnlichen, lesbaren Python-Code nachvollziehbar.

## Eigenheiten dieses Implementierungsstands

- Der Code verwendet intern teilweise die Variable `profile`, obwohl sie den
  neuen aufgelösten Vertrag enthält. Der Name allein bezeichnet keinen weiteren
  öffentlichen Auswahlmechanismus.
- `free` liefert interaktive Sessions, aber keine Checkpoints. Der gemeinsame
  Client enthält trotzdem die Methoden; Zulässigkeit entscheidet die Operationstabelle.
- `RUN.md` and `TOOLS.md` both name `policy.py` or a `policy/` directory; a
  submission needs exactly one of them. `TOOLS.md` also states the limits on
  active test jobs and workers (`Evaluations.MAX_ACTIVE_JOBS`, `WORKERS`).
- Der Compiler setzt für autonome und Suchrezepte immer `python-bundle`; der
  isolierte Policy-Worker (`policy_process.py`, `policy_worker.py`) akzeptiert
  nur dieses Format. Die Policy-Bundlebibliothek enthält weiterhin einen
  `single-file`-Pfad zum Einfrieren. Sie liegt jeder autonomen Capsule bei, ihre
  Bytes sind also Teil der Learnersicht; der Pfad ist keine Forschungsoption.
- Die Fresh-Option bedeutet neue Train-Starts, keine automatische frische
  Validation und keinen universellen Wiederholungszugang für jedes Angebot.
- Snapshot, Journal und Quellenmanifeste sind Herkunfts-/Darstellungshilfen;
  sie ersetzen kein Urteil über die wissenschaftliche Bedeutung einer Messung.

## Nachweisgrenzen und Pflege

Diese Dokumentation beruht auf Quellinspektion. Die Beispielrezepte werden mit
dem Compiler dieses Checkouts geprüft und daraus Capsules gerendert. Lokale Links
werden geprüft. Das führt keine Spiele, Learneraufrufe oder Reservierungen aus.
Es zertifiziert weder alle Runtimepfade noch allgemeine Informationssicherheit.

Für Verhaltensänderungen sind gezielte Prüfungen an den betroffenen Grenzen
sinnvoll: Quellenidentität, Frameabrechnung, Informationsprojektion, Claimvergabe,
Policyabschluss und vollständiges Scoring. Eine vollständige Testsammlung nur
wegen einer Textänderung erneut auszuführen, beantwortet diese Fragen nicht besser.

Bei Weiterentwicklung zuerst prüfen, ob die beschriebene Quellidentität noch gilt.
Dann die betroffenen Regeln und Beispiele zusammen ändern. Die Dokumentation
soll den aktuellen ausführbaren Weg erklären, nicht als zweiter unabhängiger
Katalog aller denkbaren Varianten wachsen.

Zurück zum [Einstieg](README.md).
