# Vorgaben zur Run Ablage und Scaffold Organisation

Stand: 19. Oktober 2026. Status: abgestimmte Designvorgaben und Analyse, keine Implementierungsfreigabe. Dieses Dokument ermöglicht die Fortsetzung in einer anderen Session ohne Kenntnis des ursprünglichen Chats.

## 1 Zweck und unmittelbarer Auftrag

Die gewachsene Run-Ablage soll übersichtlich, worktree-unabhängig und später remote zugänglich werden. Übersichtlichkeit hat Vorrang vor Speicheroptimierung. Der Nutzer hat eine konkrete Analyse und Planung verlangt; Migration, Codeumbau, Kompression, Löschung und neue Experimente sind durch diesen Dokumentationsauftrag nicht freigegeben.

Vor weiterer Arbeit AGENTS.md, PROJECT_STATE.md und AGENT_START.md auf canonical main lesen. Laufstatus und aktuelle Quellenpins neu feststellen; dieses Dokument ist keine Live-Prozessübersicht. Die ursprünglichen Foundries nicht beiläufig zusammenführen. Unabhängigen Learnern weder dieses Dokument noch historische Erkenntnisse übergeben.

## 2 Verbindliche Nutzerentscheidungen

- Worktrees sind kein Bestandteil der wissenschaftlichen Methode. Sie sind temporäre Werkzeuge für parallele Codeentwicklung.
- Zentrale Forschungsablage nach Variante B: `.runs/<spiel>/<run-id>/` im gemeinsamen Repository-Stamm. Kein eigener `.runs`-Ordner je Worktree.
- Studien referenzieren Runs; Worktrees enthalten bearbeiteten Code. Spiele und Runs erfordern grundsätzlich keinen eigenen Worktree.
- Pro Run einfacher Überblick über Metadaten, Status, ausgewählte Policy und Ergebnisse. Fehlende Ergebnisse ausdrücklich kenntlich machen.
- Vollständige Migration vor dem Umstellen neuer Starts. Keine vorzeitig eröffnete vierte produktive Ablage und kein dauerhafter Mischbetrieb als Endzustand.
- Learner dürfen weiterhin vollständige History-Exporte erzeugen. Weniger Exporte, Streaming oder veränderte Analysegewohnheiten sind derzeit kein Implementierungsauftrag.
- Nach erfolgreichem Abschluss und Ende aller Schreibzugriffe JSON/JSONL verlustfrei komprimieren, den Inhalt prüfen und erst anschließend Originale entfernen.
- Wissenschaftliche Nachvollziehbarkeit durch präzise Metadaten und erhaltene Originalinhalte sichern; unnötige Kopien und Berichtsschleifen vermeiden.
- Historische Runs müssen nicht generell fortsetzbar bleiben. Resume betrifft seltene externe Unterbrechungen innerhalb des ursprünglichen Laufs. Leicht identifizierbare, kleine notwendige Anpassungen können in den späteren Umfang aufgenommen werden.
- Zusätzliche Lernzeit für bereits abgeschlossene Runs und verzweigte Fortsetzungen sind außerhalb des Scopes.
- Duplikatbereinigung vorerst ausklammern. Der große Seaquest-Prior-Fall ist ein Sonderfall, keine Grundlage für allgemeine Architekturentscheidungen. Eine spätere Löschung wurde erwogen, nicht beauftragt.
- `.local` soll perspektivisch lokale Installation und Betriebszustände enthalten; `.runs` die Forschungsartefakte. Das bedeutet keine automatische Veröffentlichung privater Run-Inhalte.

## 3 Aktueller Bestand und Problem

Die Orte ergeben sich aus verschiedenen Startpfaden und historischen Entscheidungen, nicht aus einer konsistenten Run-Typologie.

| Ort relativ zum Repository | Inhalt |
| --- | --- |
| `.local/jaxatari/runs/` | 76 zentrale Forschungsruns verschiedener Spiele und Scaffold-Generationen |
| `.local/jaxatari/worktrees/<checkout>/.local/…` | Historische Runstores, technische Diagnosen und Laufzeitdateien innerhalb von Checkouts |
| `.local/jaxatari/studies/<studie>/…` | Neuere Paperstudien und Journal-Pilot; Planung, Reservierungen, Runs und Belege |
| Koordinationsworktree unter `research/` | Exportierte Ergebnisse und Archive; nicht automatisch weitere ausgeführte Runs |

Messung vom 19. Oktober 2026, 13:26 MESZ:

| Bereich | Logische Größe | Allokierte Dateiblöcke |
| --- | ---: | ---: |
| runs | 16,847 GiB | 16,904 GiB |
| worktrees | 8,206 GiB | 8,296 GiB |
| studies | 2,564 GiB | 2,589 GiB |
| Gesamt | 27,618 GiB | 27,788 GiB |

95,2 Prozent der logischen Worktree-Bytes liegen in verschachtelten `.local`-Verzeichnissen. Gefunden wurden 48 verschachtelte Runstores; das ist keine Anzahl unabhängiger Runs. Keine Hardlinks wurden gefunden; APFS-Blockteilung und tatsächlich freiwerdender Platz wurden damit nicht exakt ermittelt. Sauberer Gitstatus belegt nicht die Entbehrlichkeit ignorierter Daten.

Echte Beispiele:

- Zentral: `.local/jaxatari/runs/jaxatari-donkeykong-a2-gpt6-sol-xhigh-20260929-01/`.
- Zentraler Continuation-Run: `.local/jaxatari/runs/jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02/`.
- Verschachtelt: `.local/jaxatari/worktrees/seaquest-v4.1.4-continuation/.local/jaxatari/runs/jaxatari-seaquest-v414-cont-sol-xhigh-20260916-01/`.
- Studie: `.local/jaxatari/studies/paper-blind-scalar-v1-20261018/runs/b502061a212f417497f2dd3604cfb74a/`.
- Abweichende Studienstruktur: `.local/jaxatari/studies/paper-regime-bridge-v1-20261018/autonomous/`.
- Technische Diagnose: `.local/jaxatari/worktrees/mspacman-opencode-reimagined-20260912/.local/opencode-arm3-provider-smoke/`.

Historische Spielentwicklung bedeutet hier Entwicklung von Policies und Lernumgebungen für ein Spiel, nicht zwingend Simulatorentwicklung. Diagnosen prüfen beispielsweise Transport, Werkzeuge oder Resume; sie sind nicht automatisch Policy-Lernexperimente.

## 4 Worktree unabhängige Pfadauflösung

Ein relativer Datenpfad oder der Root des aktuellen Checkouts erzeugt je Worktree verschiedene Speicherorte. Gewünscht ist ein einziger installationsweiter Stamm, auf diesem Rechner `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.runs/`.

Standard-v4.1.4 ermittelt bereits über `git rev-parse --git-common-dir` den gemeinsamen Git-Verwaltungsort und daraus den Installationsstamm. Daran kann die zentrale Auflösung anknüpfen. Die genaue Konfiguration für andere Installationen und Sonderfälle wie bare repositories ist noch festzulegen; kein hart codierter Benutzerpfad im neuen Code.

Die globale Eindeutigkeit der Run-ID erhalten, auch mit Spielebene. Reservierungsregistry und Übersicht unterscheiden: Die bestehende Registry bleibt zunächst Autorität für Reservierungen, Locks und verbrauchte Startzustände. Ein neuer Übersichtskatalog darf sie weder ersetzen noch leer rekonstruieren.

`.runs` nicht pauschal mit Git veröffentlichen. Private Evaluatorzustände, Modellhomes und Sessiondaten verlangen eine explizite Freigabeauswahl für Remote-Zugriff. Lokale Sichtbarkeit eines Ordners ist keine Zugriffskontrolle.

## 5 Scaffold Familien und notwendige Trennungen

Gezielte Quellenprüfung, keine vollständige Äquivalenzprüfung sämtlicher Branches:

| Familie oder Variante | Unterschied und künftige Rolle |
| --- | --- |
| Ursprüngliche Mirror-Foundry und Seaquest-Framework | Eigenständige historische Implementierungsgeschichten; getrennt erhalten |
| JAXAtari v4 und v4.1.x | Reichhaltigere Werkzeuge einschließlich Checkpoints, Verzweigungen, Prediction und Repair; echte methodische Unterschiede |
| Baseline A bis A3.2 | Reduzierte öffentliche API, andere Fold-/Policyverträge; A3.2 auch isolierter Codex-Kontext |
| Foundation, Telemetrie, Abschlussverwaltung | Substantieller Betriebscode: dauerhafter Broker, Speichergrenzen, Sessions, Prozessverwaltung und Auswertung; keine neue Forschungsarmfamilie allein wegen des Namens |
| v5-Linie | Abweichende Kontroll-/Aktionsverträge; Untervarianten noch nicht ausreichend geprüft |
| Codex und OpenCode | Echte Transport-/Tool-/Startadapter auf teilweise gemeinsamem Unterbau |
| OpenCode reimagined | Zusätzlich anderer Methodenvertrag, Journal und kandidatengenaue Validierung/Submission |
| Paper Blind, Scalar, Trajectory | Bereits in gemeinsamem `information_contract.py` auswählbar; keine drei vollständigen Plattformen nötig |
| Paper unabhängige Suche und Revision | Arme S/R in gemeinsamem Suchdriver; unterschiedliche Feedback- und Phasenregeln |
| Autonomer Learner und kontrollierte Generierung | Tatsächlich unterschiedliche Controller und erlaubte Fähigkeiten, jedoch gemeinsamer Runtime-Unterbau möglich |

Notwendig sind explizite Grenzen für Simulator/Sensor, Learnertransport, Werkzeugrechte, Feedback, Fold-/Auswahl-/Scoringregeln und Abschluss. Separate dauerhafte Worktrees sind dafür nicht notwendig. Historisch gewachsene Branches können dennoch unterschiedliche Fehlerkorrekturen enthalten; nicht allein aufgrund ähnlicher Namen zusammenführen.

Datenmigration und Codekonsolidierung sind getrennte Vorhaben. Die erste darf nicht eine vollständige Verschmelzung historischer Scaffolds voraussetzen.

## 6 Architekturvorschlag für eine neue Codebasis

Dieser Baum ist ein Vorschlag, kein bereits beschlossener Umbau oder Istbestand:

```text
src/harness/
  core/          # Lifecycle, Budgets, Speicherung
  backends/      # Codex/OpenCode
  scaffolds/     # Lernschleifen und Werkzeugangebote
  games/         # Adapter und Beobachtungen
  evaluation/    # Policy-Ausführung und Auswertung
configs/
  scaffolds/
  games/
  studies/
.runs/<spiel>/<run-id>/
  capsule/       # Learner-Arbeitsverzeichnis
  private/       # kontrollierende Ausführung und Evaluator
```

Learner arbeiten in ihrer Capsule, nicht im Repository. Isolation muss den Zugriff auf Nachbarruns, private Evaluationen und Koordinationswissen verhindern. Unabhängige Generierungen benötigen voneinander getrennte Arbeitsbereiche; die genaue Unterstruktur innerhalb eines kontrollierten Suchruns ist offen. Die bestehenden neutralen Generierungsroots nicht ohne Prüfung durch informative Spiel-/Studienpfade ersetzen.

## 7 Vorhandene Metadaten statt neuer Evidenzkopien

Bereits vorhanden sind je nach Familie `config.json`, `reservation.json`, `capsule-manifest.json`, `prepared.json` oder `launch.json`, Status-, Budget- und Runtimebelege sowie `private/frozen/policy.py`, `freeze.json`, Episodeergebnisse und `private/result.json`. Studienpläne enthalten Bedingungen und Zuordnungen.

Ein vorgeschlagenes `run.json` wäre eine neue normalisierte Übersicht/Zuordnung, keine neue Quelle wissenschaftlicher Ergebnisse. Mögliche Felder: Run-ID, Spiel, Familie/Schema, Sourcecommit, ursprünglicher/aktueller Ort, Studienzugehörigkeit und relative Verweise/Hashes auf Originalbelege. Status und Kennzahlen möglichst ableiten. Keine zweite Policy-Kopie nur für die Übersicht erforderlich. Der Gesamtindex soll daraus rekonstruierbar sein.

Offen: genaue Dateinamen, Metadatenschema, Statusnormalisierung und Lage des Studienkatalogs. Laufstatus und Kompressionsstatus getrennt halten.

## 8 Konkret betroffene Einstiegspunkte

Pfadangaben beziehen sich auf geprüfte Branches bzw. lokale Quellen, nicht auf eine einheitliche aktuelle main-Runtime:

| Quelle | Befund und Anpassungsbedarf |
| --- | --- |
| Branch `jaxatari-scaffold-v4.1.4`, `research/jaxatari/scaffolds/prepare.py` | `shared()` Zeilen 39–41; Ziel `root/runs/run_id` Zeile 236; Registryeintrag Zeile 248. Gemeinsame neue Pfadwahl nötig. `resolve_run()`/`status()` Zeilen 101–169 sind bestehende Leser. |
| `.local/paper-search-storage-20261019/research/jaxatari/scaffolds/prepare.py` | `start()` ab Zeile 182 nimmt freien Output; absolute Auflösung Zeile 192; zentralen Default und eindeutige Routingregel ergänzen. |
| Derselbe Checkout, `research/jaxatari/studies/feedback-pilot-v1/search_driver.py` | `run_root` im Plan, kanonische Pfadprüfung ab Zeile 122; neue Pläne müssen neues Ziel von Beginn an binden. |
| `scaffolds/common/supervisor.py` | Liest absolute Configpfade, schreibt Freeze und Result; ausgewählte Ausgabeorte und Leser normalisieren. |
| `scaffolds/common/learner_session.py` und `durable_broker.py` | Session-/Restoreidentität bindet Pfade und Hashes; keine implizite historische Relocation vorhanden. |
| Analyse-, Status- und Archivleser | Noch vollständiger zu inventarisieren; keine Behauptung, alle hardcodierten Pfade seien bereits gefunden. |

Historische Quellensnapshots nicht nachträglich bearbeiten. Nur die künftig unterstützten Startpfade müssen auf die neue Ablage umgestellt werden; andere historische Programme dürfen nicht als unverändert portable Runner ausgegeben werden.

## 9 Resume und historische Migration

Der Production-Resume-Vertrag beschreibt kontrollierte Wiederaufnahme derselben Ausführung mit gleicher Session, bestehenden Datenbanken, ursprünglicher Deadline und verbrauchten Budgets. Er exportiert/reserviert nicht neu. Seine Qualifikation war begrenzt und belegt keine universelle Wiederaufnahme aller realen Spielruns.

Davon verschieden ist Standard-v4.1.4 `continue`: neuer Run mit Parentbezug, Artefaktübernahme und weiteren Bedingungen. Dieser historische Mechanismus ist kein Auftrag, zusätzliche Lernzeit oder neue Fortsetzungszweige auszubauen.

Historische Configs, Pläne und Manifestbytes erhalten. Absolute Herkunftspfade nicht global ersetzen, weil dies Hashbindungen ändert. Abgeschlossene Runs können mit separater Ortszuordnung migriert werden. Eine zukünftige Leseschicht muss die archivierten Inhalte am neuen Ort finden, ohne vorzugeben, die ursprüngliche Ausführung sei dort gestartet.

Für noch aktive/reservierte Runs ist vor dem finalen Umstieg eine konkrete Entscheidung nötig: Abschluss abwarten oder ausdrücklich geplante Behandlung. Keine automatische Unterbrechung. Dass historische Runs nicht resumierbar bleiben müssen, erlaubt keine unkontrollierte Verschiebung laufender Prozesse.

## 10 Abschlusskompression

Beschlossenes Prinzip: erfolgreicher Abschluss, alle Schreibzugriffe beendet, komprimieren, dekomprimierten Inhalt gegen Original prüfen, anschließend Original entfernen.

Noch festzulegen sind die genaue Abschlussbedingung und die Auswahl der Dateien. Vorgeschlagen: kleine Verwaltungs-/Übersichtsdateien unmittelbar lesbar lassen, große abgeschlossene JSON-/JSONL-Artefakte komprimieren. Diese Ausnahme ist ein Implementierungsvorschlag, kein bereits endgültig abgestimmtes Schema. Nicht erfolgreich abgeschlossene, noch resumierbare Runs nicht pauschal behandeln.

Der Vorgang muss nach Unterbrechung ohne Datenverlust wiederholbar sein. Hashnachweise beziehen sich auf Originalbytes nach Dekompression; komprimierte Dateien können eigene Transporthashes haben. Leser müssen Original oder komprimierte Darstellung verstehen. Vorhandene Retention-ZIPs und Manifeste gemeinsam bewahren.

Gemessene Größen: Capsule-JSON/JSONL zentral 4,665 GB, in Worktrees 0,022 GB, in Studies 1,667 GB. Der größere Study-Kompressionstest umfasste auch Dateien außerhalb der Capsules: 2,066 GB zu 58,4 MB, 1.839 Dateien, bytegleiche Rückprüfung. Die aktive Search-Studie war ausgenommen. Historischer zentraler Test vom 13. Oktober: 4,665 GB zu 79,2 MB; am 19. Oktober gleiche Anzahl und Gesamtgröße beobachtet, Test nicht erneut ausgeführt. Diese Werte sind kein Versprechen exakt freiwerdender APFS-Blöcke.

## 11 Duplikate außerhalb des aktuellen Umfangs

SHA-Prüfung der Dateien ab 1 MiB fand unter anderem Run-/Forschungsarchivkopien (234,3 MB redundante Bytes), interne JSON/Log-Duplikate (15,9 MB), OpenCode-Bibliothekskopien (72,3 MB) und den ausgeklammerten Seaquest-Fall (998,5 MB). Nicht mit allgemeiner Kompressionsersparnis ungeprüft addieren. Keine Deduplizierungsengine oder Löschaktion aus diesen Befunden ableiten.

## 12 Nächste Analyse und spätere Abnahme

Unmittelbarer nächster Schritt ist eine vollständige Run-Inventarliste, keine Migration:

1. Run-ID, Spiel, Implementierungsfamilie und Originalspeicherort erfassen.
2. Export-/Archivkopien von eigenständigen Ausführungen unterscheiden.
3. Technische Diagnosen getrennt von wissenschaftlichen Lernruns klassifizieren.
4. Status, relevante Leser, absolute Pfadbindungen und Zielpfad je Run festhalten.
5. Unklare Identitäten, fehlende Ergebnisse und Sonderstrukturen explizit ausweisen.
6. Daraus einen zusammenhängenden Migrations- und Umstellungsplan erstellen.

Für eine später freigegebene Migration gilt als vorgeschlagene Abnahme:

- Alle im vereinbarten Umfang enthaltenen Runs sind eindeutig zugeordnet und zentral erreichbar.
- Metadaten, finale Policies und Ergebnisse lassen sich über den gemeinsamen Überblick öffnen.
- Originalbelege und logische Inhalte sind geprüft erhalten; fehlende historische Daten werden nicht erfunden.
- Kein künftig unterstützter Startpfad erzeugt neue Runstores in Worktrees oder Studienordnern.
- Alle Worktrees lösen denselben Datenstamm auf.
- Reservierungen und verbrauchte Panels bleiben unverändert gültig; keine neuen Runs durch die Migration.
- Kompression und Leser wurden an repräsentativen unterschiedlichen Familien geprüft.
- Resume wird nur im ausdrücklich gewählten aktuellen Vertrag geprüft, nicht pauschal für alle historischen Runs behauptet.
- Produktive neue Starts wechseln erst nach abgeschlossener Migration und Abnahme.

## 13 Quellen und Routing

Repositoryrelative Einstiege auf canonical main:

- `AGENTS.md`, `AGENT_START.md`, `PROJECT_STATE.md`, `BRANCHES.md`.
- `docs/STORAGE.md` und `implementations/README.md`.
- `implementations/baseline-a32/README.md` und `implementations/jaxatari-v412-20m/README.md` (Lesesnapshots, keine vollständigen Installationen).
- `research/jaxatari/coordination/storage-audit-20261013/evidence.json`.
- `research/jaxatari/development/harness-20261014/diagnostics/production-resume/PRODUCTION_RESUME_CONTRACT.md` und `PRODUCTION_RESUME_RESULT.md`.

Lokale zusätzliche Codequellen zum Stand dieser Analyse:

- `.local/paper-search-storage-20261019/`, Source `3df505d5`, für Paper/Foundation; aktuelle Identität vor Änderungen erneut prüfen.
- `.local/paper-blind-scalar-20261018/research/jaxatari/scaffolds/common/information_contract.py` für gemeinsame Blind/Scalar/Trajectory-Auswahl.
- `.local/jaxatari/worktrees/opencode-scaffold-optimization-20260912/` für OpenCode-Transport und Reimagined-Vertrag.
- Branch `jaxatari-scaffold-v4.1.4` über `git show`, nicht der alte Root-Checkout als vermeintlich aktuelle Implementierung.

## 14 Arbeitsweise in Folgesessions

Nutzer bevorzugt klare Architekturentscheidungen und wissenschaftlich sinnvolle Artefakte vor zusätzlicher Infrastruktur und wiederholten Absicherungsberichten. Konkrete Beispiele mit echten Pfaden/Code belegen; Entwurfsbäume als Vorschläge kennzeichnen. Bei delegierter Arbeit nur GPT-6.1-Sol, bevorzugt xhigh; Koordinator übernimmt vorwiegend Analyse und Koordination. Aktuell ist ausschließlich Dokumentation/Analyse beauftragt. Eine spätere Implementierungsanweisung ersetzt diese Scopegrenze für den dann konkret freigegebenen Umfang.
