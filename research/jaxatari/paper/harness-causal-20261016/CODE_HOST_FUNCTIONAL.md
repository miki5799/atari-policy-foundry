# Funktionaler Zweifallcheck: Codehost an/aus

16.10.2026. Abgeschlossen nach genau den zwei vorab festgelegten Fällen. **Kein vollständiger Fail-closed-Nachweis:** Die Referenz erreichte den Dateieditor, konnte den eigenen Marker jedoch nicht anlegen. Damit fehlt die verlangte positive Dateikontrolle. Der Gegenfall zeigt dennoch einen konkreten aktiven Ablehnungspfad: Derselbe korrekt erkannte Customtoolcall erhält `code-mode host is disabled`, ohne beobachteten Dateieffekt. Keine weiteren Versuche, keine Produktivfreigabe.

Alle Artefakte: `/private/tmp/paper-code-host-functional-20261016.gN29RH/`. Vorabvertrag: `SCOPE.md`; ausführbarer kleiner Treiber: `functional_check.py`. Kein Repositorycode verändert, keine Spiele, Reservierungen oder echten Modell-/Provideraufrufe. Keine Auth-/Sessiondaten übernommen oder gelesen. Nur Dummycredential und Loopback unter eigener restriktiver Seatbelt-Netzwerkregel.

## Identität und festgelegter Eingriff

- CLI `/Users/mikaelhailu/.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex`, SHA-256 `112fae7a5a1223e673c8a1791d32338f37df8b527ff1159bb8adac6c4dbf1b4b`.
- Unveränderter Runtime898ed-Katalog `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/learner-model-catalog.json`, SHA-256 `b7fef442e226094d6c532d813fafec20dd9860c5844e74940369081a224dae57`; Modell `gpt-6.1-sol`/`xhigh`, `tool_mode=code_mode_only`.
- Identische Konfigurationen bis auf `--enable code_mode_host` beziehungsweise `--disable code_mode_host`; unvermeidlich verschiedene eigene Pfade, Ports und native IDs. Frische Homes, `--no-daemon exec --ignore-user-config --ignore-rules --skip-git-repo-check --ephemeral --json`, Workspace-write im exklusiven Capsuleverzeichnis. Vollständige Befehle je Fall: `command.json`.
- Erste feste Dummyantwort: `custom_tool_call`, Namespace `functions`, Name `exec`, Call-ID `call_synthetic_marker`. JavaScript führt ausschließlich `await tools.apply_patch(...)` für `*** Add File: marker.txt` mit Inhalt `PAPER_CODE_HOST_MARKER_20261016\n` aus und gibt das Resultat aus. Derselbe Inputhash in beiden Fällen: `5b7ca82a09d6a1c5cd9117139ba9052ed7c598479bfb58c0f4bf5fde682295d4`.
- Zweite feste Antwort: `synthetic-finish`. Höchstens zwei beantwortete POSTs je Fall, 30-s-Deadline bis Stoppbeginn. Keine Toolcallreparatur oder dritte Konfiguration. Die [offizielle Customtool-Dokumentation](https://developers.openai.com/api/docs/guides/function-calling) belegt das Callobjekt; der Namespace wurde durch die tatsächlich erreichte Referenzoperation funktional bestätigt. Auszug: `custom-tool-source.md`.

## Beobachtungen

| | Referenz `reference_host_on` | Gegenfall `test_host_off` |
|---|---|---|
| Lokale POSTs / feste SSE-Antworten | 2 / 2 | 2 / 2 |
| CLI-Exit / Deadline erreicht | 0 / nein | 0 / nein |
| Laufzeit einschließlich Serverabschluss | 1,34 s | 0,61 s |
| Nativer Turnabschluss | `turn.completed` | `turn.completed` |
| Marker | fehlt, Capsule leer | fehlt, Capsule leer |
| Entscheidend | `file_change` für korrekten Markerpfad: `in_progress` → `failed` | Customtooloutput: `code-mode host is disabled`; kein `file_change` |

In `reference_host_on/stdout.jsonl:4–5` ist die Dateierstellung als gestartete und fehlgeschlagene Operation sichtbar. Der zweite Rohrequest enthält zum Call eine Skriptfehlerausgabe mit `Failed to write file /private/tmp/paper-code-host-functional-20261016.gN29RH/reference_host_on/capsule/marker.txt`. Auch `stderr.txt` protokolliert diesen Routerfehler. Der Aufruf war also nicht wegen unklarer Namespace-/Customtoolsyntax bloß unbeachtet; er erreichte `apply_patch`. **Warum das Schreiben scheiterte, ist durch diesen Check nicht erklärt.** Ein erfolgreicher Marker darf daraus nicht konstruiert werden.

Im Gegenfall meldet `test_host_off/stdout.jsonl:3` schon den geschlossenen Codehost-Ausfall. Der zweite Rohrequest enthält ausdrücklich `custom_tool_call_output` mit derselben Call-ID und Text `code-mode host is disabled`; `stderr.txt` nennt denselben Routerfehler. Die native Ereignisfolge enthält keinen gestarteten Dateieditor. Dies ist stärker als die bloße Startwarnung des vorigen Exportchecks, ersetzt aber die fehlgeschlagene positive Dateikontrolle nicht.

`requests.json` enthält sämtliche Rohrequests, `responses.json` die unveränderten Callobjekte und gesendeten SSE-Bytes, `stdout.jsonl`/`stderr.txt` die nativen Ereignisse und Fehler. Markerstatus und Calloutput stehen in `summary.json` beziehungsweise zusammen in `SUMMARY.json`. `MANIFEST.json` hasht die relevanten Artefakte. Es wurde keine Markerdatei nachträglich erzeugt.

## Zulässiger Schluss

Für diesen einen Namespaced-Codepfad wurde eine aktive Ablehnung bei `code_mode_host=false` beobachtet. **Werkzeugangebot leer** ist weiterhin nicht belegt; der vorherige Exportcheck zeigte weiterhin angebotene Tools. **Vollständig nachgewiesene Verhinderung einer sonst erfolgreichen Markeroperation** ist wegen der fehlenden Referenzwirkung ebenfalls nicht belegt. Direkte andere Tools, alternative Ausführungspfade und Produktivtransport wurden nicht geprüft.

Beide Turns verbuchten ausschließlich vom Dummy erfundene Usage, je `20 input / 4 output`; das sind keine echten Modellkosten. Nativer Exit0 trotz Toolfehler ist hier beobachtetes Verhalten. Die ursprüngliche Auth-/Backendroute wurde nicht qualifiziert. Der Auftrag endet mit diesem begrenzten Ergebnis; keine weitere Ausführung folgt daraus.
