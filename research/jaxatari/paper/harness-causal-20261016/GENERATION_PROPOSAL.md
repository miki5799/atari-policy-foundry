# Nativer Generierungsvertrag: K=4, abgeschlossene Turns und beobachtete Usage

16.10.2026. Begrenzter lokaler Quellen-/Help-Review, keine Modelle, Provider-/Auth-/Sessionzugriffe, Spiele, Reservierungen, Tests oder Implementierung. Nur dieser Bericht wurde geschrieben.

**Entscheidung:** Vorhandenes natives `codex exec` weiterverwenden. Policyquelle als finale strukturierte Antwort erzeugen, den Turn natürlich abschließen lassen, native Ereignisse und letzte Antwort sichern und erst dann koordinatorsseitig `policy.py` schreiben. Tatsächlich erzwingbar sind vier eigene Startgelegenheiten, äußere Deadline und begrenzte eigene Capture-/Kandidatenartefakte. **Ein harter Gesamt-Token-, Providerrequest- oder Geldcap ist durch die gelesene Schnittstelle nicht belegt.**

## Konkrete Belege

`main:PROJECT_STATE.md` wurde erneut gelesen: Papervertrag und Ressourcen sind offen; keine Ausführung ist freigegeben. Quellenbasis `898ed7484edd9293fc19c03b80a0ea1d693e78fb`, vollständiges Präfix:

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/common/`

Gelesene Dateien unter diesem Präfix:

- `learner_context.py:19–23,30–62,65–127`: vorhandener CLI-/Katalogpin, frisches Home, Featuregrenzen und `exec --json --output-last-message … -`.
- `learner_runtime.py:18–47`: Toolsandbox; aktuell ist die gesamte Kapsel schreibbar. Für den Generator muss sie auf lesbar eingeschränkt werden.
- `learner_session.py:1–13,35–67`: persistenter Resumeweg; nur Quelltext gelesen, kein Sessionartefakt. Dieser Weg wird im K=4-Vertrag nicht verwendet.
- `telemetry_capture.py:14–79`, `telemetry.py:127–143,218–234`: begrenzte native Pipecaptures, Drainstatus, Import tatsächlich vorhandener Turn-/Usagefelder; vollständiger Providertransport bleibt unbekannt.
- `process_tree.py:64–96,123–148`, `supervisor.py:377–439`, `completion.py:27–58,146–162`: bestehender Stop verlangt einen lebenden bekannten eigenen Baum; natürlicher Exit ist kein qualifizierter Abschluss des alten held-finish-Supervisors.

Öffentliche Hilfe direkt vom erhaltenen Binary `/Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex` mit `--help`, `exec --help`, `app-server --help`, `app-server generate-json-schema --help` gelesen. Keine andere CLIoperation. Der Schemaexport verlangt ein Ausgabeverzeichnis und wurde nicht ausgeführt. Die Helpaufrufe meldeten erfolglose PATH-Aliasanlage (`Operation not permitted`); dies war kein Modell-/Providerfehler.

Belegte `exec`-Flags: `--ignore-user-config`, `--ignore-rules`, `--skip-git-repo-check`, `--ephemeral`, `--json`, `--output-schema FILE`, `--output-last-message FILE`, stdin `-`; globale Hilfe nennt `--no-daemon`. Kein dokumentierter Gesamt-Token-/Requestbudgetschalter. Beliebige `-c key=value`-Syntax beweist keine Wirkung eines erfundenen Budgetschlüssels. [OpenAI Docs Skill](/Users/mikaelhailu/.codex/skills/.system/openai-docs/SKILL.md) gelesen; gemäß engerem Lokalauftrag keine Websuche.

## Minimaler vorgeschlagener Prozessvertrag

Die Zahlen sind neue gemeinsame Vertragsvorschläge, keine empirisch bestätigten ausreichenden Budgets:

| Parameter | Gemeinsame Grenze |
|---|---|
| Plätze | Genau K=4, seriell, kein Repair/Replacement/Resume/Nachprompt |
| Native Starts | Höchstens ein frischer `codex exec`-Prozess je Platz |
| Modell | GPT-6.1-Sol/xhigh, bestehende gepinnte CLI-/Katalog-/Backendroute |
| Deadline | 300 s monotone Zeit je Platz bis Stoppbeginn; tatsächliche Cleanupdauer separat |
| Eingabepaket | ≤2 MiB UTF-8 inklusive Brief, erlaubter Vorpolicies und Feedback |
| stdout/stderr | ≤32 MiB / ≤2 MiB gespeicherter Capturepräfix |
| letzte Antwort / Policy | ≤1 MiB UTF-8 JSON / nichtleere Quelle ≤200.000 UTF-8-Bytes |

1. **Vor Start Platz verbuchen.** Exklusives Slotverzeichnis und Receipt mit Nummer, Quellen-/CLI-/Katalog-/Eingabe-/Feedbackhash, Modell und Grenzen. Konservativ zählt auch ein Startversuchsfehler als verbrauchte Gelegenheit; tatsächliche Modellnutzung separat null/unbekannt. Fehler erzeugen keinen fünften Platz. Alle S/R/B-Arme verwenden denselben Adapter; nur die vorab erlaubten Informationen unterscheiden sich.
2. **Bestehende Anbindung nutzen.** Frisches Home und bewährte Konfiguration aus `learner_context` übernehmen, aber einen finalen Generierungsprompt statt held finish verwenden. `--output-schema` fordert genau `{"source": string}`, required und ohne Zusatzfelder. Öffentliche Generierungskapsel nur lesbar; kein Broker, Historyzugriff, fremder Kandidat oder Ergebnisarchiv. Antwort und Captures liegen privat. `--ephemeral` ist verfügbare neue Auswahl, keine bereits gesetzte Eigenschaft des alten Launchers. Kein `resume`, `fork` oder `--last`.
3. **Natürliches Turnende sichern.** Rootexit 0, genau ein passendes erfolgreiches `turn.completed`, keine nachfolgende neue Runde, vollständiger fehlerfreier Capturedrain. Reguläre nonsymlink letzte Antwort streng als JSON prüfen; keine Fence-/Codeblockreparatur. `source` unverändert als UTF-8 encodieren, Größen-/Syntaxcheck, koordinatorsseitig exklusiv speichern und hashen. Eingabe, native Ausgabe, Antwort, Policy und Ereignisfundstellen gemeinsam binden. Alter Supervisor bleibt unverändert; neuer Generator bekommt einen separaten natürlichen Artefaktabschluss.
4. **Zwei Statusdimensionen erhalten.** Native Turnbeendigung und Kandidatenzulassung sind getrennt. Ein normal abgeschlossener Turn mit leerem, unparsebarem oder fehlendem Policyoutput bleibt `completion=completed`, etwa `submission=not_submitted`, `code=None`. Er wird weder in `aborted` umetikettiert noch repariert. Timeout/technischer Abbruch bleibt dagegen tatsächlich abgebrochen; jeder Fall bleibt in einem der vier Plätze.
5. **Deadline/Fehler behandeln.** Bei laufendem Root vorhandenen identitätsgeprüften `process_tree.stop` für den bekannten eigenen Baum verwenden, dann Captures drainen und wirklichen Exit/Fehler erhalten. Teilantworten liefern keinen Fallbackkandidaten. Ein schon beendeter Root mit ungeklärten Toolnachkommen hat keinen nachträglich belegten Baumabschluss; keine PIDs erraten.

## Durchsetzung und offene Grenzen

**Tools – offenes Startgate:** In den gelesenen lokalen Quellen und der öffentlichen Hilfe ist **kein konkreter Schalter zur Abschaltung von Shell-/Exec-/Dateitools belegt**. `DISABLED_FEATURES` in `learner_context.py:20–23,92–96` deaktiviert andere benannte Fähigkeiten; Shell/Exec/Dateitools fehlen. `web_search="disabled"` betrifft Websuche (`:121`); `allow_login_shell=false` verhindert keine normale Shell/Exec-Nutzung, und die Dateirechte/Netzwerksperre in `learner_runtime.py:36–46` begrenzen Ressourcen, nicht die Werkzeugbereitstellung. Die freie `-c`-Syntax belegt keine Wirkung weiterer vermuteter Schlüssel. Promptverbot und JSONschema sind ebenfalls keine Werkzeugabschaltung. Ein beobachteter Toolstart darf als Fehler protokolliert und gestoppt werden, ist aber **keine ausreichende Startlösung für den geforderten toolfreien Generator**: Vor dem Ereignis könnte bereits etwas ausgeführt worden sein. Der K-/Zeitvorvertrag ist daher noch kein vollständig ausführbarer toolfreier Vertrag. Vor einem Start muss eine konkrete durchsetzbare Werkzeuggrenze gewählt und belegt werden; dieser begrenzte Review lässt sie offen. Keine weitere Quellenkampagne und kein universeller Orphannachweis.

**Caps:** K zählt native Generierungsgelegenheiten, nicht interne Modell-/HTTPrequests. Der äußere Watchdog erzwingt Stoppbeginn; entfernte Providerarbeit und unbekannte Retrykosten sind damit nicht hart begrenzt. `NativeCapture` schreibt höchstens seinen Präfix und latcht danach Fehler; der Controller muss darauf stoppen. Eingabebytes sind vor Start, Policybytes vor Annahme kontrollierbar. Eine nachträgliche 1-MiB-Antwortprüfung ist nur Zulassung, kein harter Schreibcap. Für einen harten Dateicap wäre zusätzlich ein OS-`RLIMIT_FSIZE` vor Start möglich, aber pro Datei, kein gesamtes Homequota. Alternativ Antwort aus begrenztem geprüftem JSONL extrahieren. Keine dieser neuen Varianten ist hier implementiert oder qualifiziert. `--ephemeral` garantiert laut Hilfe keine Sessionpersistenz, kein universelles Null-Diskwachstum.

**Syntax:** Ein lokaler zeit-/speicherbegrenzter Checker darf `ast.parse`/`compile` ohne `exec` durchführen. Kein Import der Kandidatenquelle, Instanziieren, `reset`, `act`, JAX oder Spiel. Das prüft Syntax/gegebenenfalls ASTform, keine Laufzeitkorrektheit. Ein Fehler kostet den Platz; kein Modellrepair. Bestehende PolicyProcess-Initialisierung gehört zur späteren Evaluationszulassung, nicht zur reinen Syntaxprüfung.

**Usage:** Rohe tatsächlich gelieferte native Felder samt Ereignisfundstelle erhalten. `turn.completed`-Usage mit Herkunft `native_cli_turn` berichten; native Schlüsselnamen vor Normalisierung prüfen, Cacheanteile nicht doppelt addieren, unbekannt nicht auf 0 setzen. Ein sonst gültiger Kandidat kann im vorgeschlagenen K-/Zeitvertrag trotz unbekannter Usage zulässig bleiben. Bei fehlender Usage in einem Platz ist die vollständige Serientokensumme unbekannt; beobachtete Teilsumme bekommt Coverage. Selbst vollständige native Turnusage belegt keine universelle HTTP-/Retry-/Providerkostenbilanz.

Ein kleiner Generationadapter kann die vorhandenen Launcher-/Capturebausteine wiederverwenden. Zusätzlich bleibt das konkrete Werkzeug-Startgate zu entscheiden. Danach genau den gewählten natürlichen Ein-Turn-/Artefaktpfad prüfen; keine neue APIplattform oder allgemeine Qualifikationskampagne erforderlich. Die 300 s sind ein konfigurierbarer Entwurf, kein Beleg gleicher Tokens, Rechenarbeit oder Kosten. Hier wurde nur die Ressourcenentscheidung vorbereitet und nichts ausgeführt.
