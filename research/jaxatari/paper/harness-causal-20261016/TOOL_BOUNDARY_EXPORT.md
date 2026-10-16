# Werkzeuggrenze des gepinnten nativen Codex CLI

16.10.2026. Begrenzter Capabilitycheck, abgeschlossen. Keine echten Modelle, Provider, Logins, Auth-/Sessiondateien, Spiele oder Reservierungen. Kein Repositorycode geändert. Alle Checkartefakte liegen unter `/private/tmp/paper-tool-boundary-20261016.3s8mHE/`.

**Entscheidung:** `--disable shell_tool` ist ein konkreter vorhandener Schalter gegen die angebotenen Commandtools; `--disable view_image` entfernt den angebotenen Bilddateileser. Der synthetische Check bestätigt das für den gepinnten Katalog. **Eine vollständige toolfreie Konfiguration ist damit nicht hergestellt:** `apply_patch` bleibt exportiert. Auch `code_mode_host=false` liefert keinen leeren Werkzeugexport. Der geforderte Startvertrag bleibt hinsichtlich vollständiger Werkzeugabschaltung offen. Eine universelle Unmöglichkeit aller denkbaren Konfigurationen wurde nicht bewiesen; erfundene Configkeys sind keine Lösung.

## Quellen und Identität

Onboarding über `main:PROJECT_STATE.md`: Die reine Kernabnahme auf `52f8347d9c693065ee31b182de9f5397d6954afd` ist keine Controller-/Isolations- oder Ausführungsfreigabe. Runtimebasis bleibt `898ed7484edd9293fc19c03b80a0ea1d693e78fb`.

- Binary: `/Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex`; SHA-256 `112fae7a5a1223e673c8a1791d32338f37df8b527ff1159bb8adac6c4dbf1b4b`.
- Unveränderter Katalog: `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/learner-model-catalog.json`; SHA-256 `b7fef442e226094d6c532d813fafec20dd9860c5844e74940369081a224dae57`. Der gewählte Eintrag `gpt-6.1-sol` hat `shell_type=unified_exec`, `apply_patch_tool_type=freeform`, `tool_mode=code_mode_only`, `use_responses_lite=true`, `multi_agent_version=null`. Keine Katalogänderung zum Entfernen von Tools.
- Lokale öffentliche Hilfe und `features list` mit frischem temporärem `CODEX_HOME`; Beleg `features-list.txt:4,19,115,139,147`: `apply_patch_freeform` ist **removed**, während `shell_tool`, `unified_exec`, `view_image` und `code_mode_host` bekannte aktive Features sind. `--disable FEATURE` entspricht laut Hilfe `features.FEATURE=false`.
- Öffentliche Schemaerzeugung: `app-server generate-json-schema --experimental --out …/schema`. `schema/v2/ConfigReadResponse.json:1059–1076` beschreibt unter `ToolsV2` nur Websuche; daraus folgt kein allgemeiner Builtin-Toolfilter. Die vorhandenen Launcherstellen `…/scaffolds/common/learner_context.py:20–23,92–96,119–125` und `learner_runtime.py:36–46` bleiben die Quelle für bestehende Feature-/Datei-/Netzwerkgrenzen, enthalten aber keinen belegten allgemeinen Dateitool-Aus-Schalter.
- [OpenAI Docs Skill](/Users/mikaelhailu/.codex/skills/.system/openai-docs/SKILL.md) verwendet, gemäß Auftrag zuerst lokale Belege. Die anschließend abgerufene [offizielle Konfigurationsreferenz](https://developers.openai.com/codex/config-reference/) beschreibt `features.shell_tool` als Commandtool-Schalter. Bei `features.unified_exec` warnt sie, Benutzer-Opt-outs würden ignoriert; selbst eine verwaltete Abschaltung lässt einmaliges `exec_command` bestehen. Diese aktuelle Dokumentation ist kein historischer Versionsbeweis; die CLI-Beobachtung ergänzt sie. Gezielt gespeicherte Auszüge: `official-config-excerpts.md`.

## Genau zwei synthetische Konfigurationen

Scope vor dem Check in `SCOPE.md`, vollständiger kleiner Treiber in `capture_tools.py`, genaue Flags je Fall in `command.json`. Frische getrennte Homes, unveränderte Katalogkopien, Modell `gpt-6.1-sol`/`xhigh`; `--no-daemon exec --ignore-user-config --ignore-rules --skip-git-repo-check --ephemeral --json`. Customprovider `paper_synthetic`, `wire_api=responses`, Dummycredential ausschließlich aus `PAPER_SYNTHETIC_DUMMY`, Server nur `127.0.0.1`. Äußeres Seatbelt-Profil verbietet Netzwerk außer dem jeweiligen Loopbackport. Keine Header gespeichert.

| Beobachtung | `existing_features` | `builtin_off_candidate` |
|---|---|---|
| Native Starts / HTTP-POSTs | 1 / 1 | 1 / 1 |
| Natürlicher CLI-Exit / `turn.completed` | 0 / vorhanden | 0 / vorhanden |
| In `functions.exec` deklarierte Shelltools | `exec_command`, `write_stdin` | keine |
| Deklarierter Bilddateileser | `view_image` | keiner |
| Deklarierter Dateieditor | `apply_patch` | `apply_patch` |
| Weiterer Export | `functions.exec`, `wait`, zwei Inputtools, Clock | `functions.exec`, `wait`, zwei Inputtools, Clockzeit |

Gemeinsame Sperren entsprechen der vorhandenen `DISABLED_FEATURES`-Liste; zusätzlich sind Shellsnapshot und Requestkompression für diesen lokalen Check aus. Die zweite Konfiguration deaktiviert außerdem die lokal belegten Features `shell_tool`, `view_image`, `sleep_tool`, `skill_search`, `tool_suggest`, `code_mode_host`, `workspace_dependencies`. Kein dritter Konfigurationsversuch. Zwei vorherige reine Setupfehler sind erhalten: zuerst ungültige Seatbelt-Adresssyntax, dann untersagte verschachtelte Sandbox; jeweils **vor CLI-Start und null Requests**. Der freigegebene äußere Start setzte anschließend selbst das restriktive Netzwerkprofil.

Wichtig für die Auswertung: Bei diesem Modell liegen Definitionen in `body.input` als `type=additional_tools`, insbesondere Namespace `functions` mit dem JavaScript-Orchestrator `exec`. Ein bloßer Blick auf das fehlende Top-Level-Feld `tools` hätte fälschlich Werkzeugfreiheit ergeben. `functions.exec` ist nicht dasselbe wie das verschwindende verschachtelte Shelltool `exec_command`. `SUMMARY.json` erfasst beide Ebenen; `requests.json` enthält die unveränderten Anfragen.

`builtin_off_candidate/stdout.jsonl` meldet zusätzlich: „Code Mode is unavailable because code-mode host is disabled.“ Der anschließende Hinweis auf geschlossenen Ausfall belegt in diesem Check **keine geprüfte Dispatchsperre**, denn der Dummy lieferte ausschließlich Text `ok` und keinen Toolcall. Der Export enthält weiterhin den Dateieditor. Es wurde weder ein Schreibversuch noch ein versteckter/unerlaubter Aufruf getestet. Dateirechte können Operationen beschränken, sind aber eine andere Behauptung als Werkzeugabschaltung.

## Grenze zur Produktivroute und Empfehlung

Dies war ein lokaler Customprovider mit erfundener SSE-Antwort und ausdrücklich erfundener Usage `10 input / 2 output`; keine Produktivauthentifizierung, kein reales Modell und keine Kostenmessung. Verändert gegenüber dem Launcher sind außerdem read-only Toolsandbox statt dessen benanntem Lernprofil, deaktivierte Kompression/Snapshot und kein Backend-/Daemonweg. Die vorhandene experimentelle Inputtool-Konfiguration wurde nicht mit übernommen; daraus wird keine Aussage über diese Inputtools auf der Produktivroute abgeleitet. Der gemeinsame Kontrast belegt das Angebot beziehungsweise Wegfallen der genannten Tools, keine vollständige produktive Transport-, Dispatch- oder OS-Qualifikation.

Für den nächsten Vertragsentscheid kann `shell_tool=false` konkret übernommen werden; `unified_exec=false` darf nicht als Ersatz gelten. Für vollständige Werkzeugfreiheit fehlt weiterhin ein belegter Ausschluss von `apply_patch` und des verbleibenden Exports. Weder ein Promptverbot, ein entferntes Featureflag noch Stop nach Toolstart schließt diese Lücke. Keine weitere Konfiguration, Quellenkampagne oder Ausführungsfreigabe folgt aus diesem Bericht.
