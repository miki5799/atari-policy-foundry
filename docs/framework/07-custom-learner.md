# Custom Learner

> Synthetischer Stand. Der Streaming-Transport, die lokale Kontoverwaltung und
> der gemeinsame Laufpfad werden ohne Providerzugriff geprüft. Ein Forschungs-
> lauf setzt die bestätigte Zuordnung zum bestehenden Codex-Kontingent und
> einen separat autorisierten Pilot voraus.
> [Zugangsdiskussion in #10](https://github.com/miki5799/atari-policy-foundry/issues/10#issuecomment-6896144016).

`learner.backend: "custom"` wählt bei autonomen Läufen einen eigenen Modell- und
Werkzeugloop. Capsule, öffentliche Clients, Brokerrechte, Frameabrechnung,
Policy-Freeze und separate Evaluation folgen dem gemeinsamen Laufvertrag.
Codex und OpenCode bleiben als Backends auswählbar. Zeit und Reihenfolge von
Experimenten erfordern eine eigene Studienintervention. Die festen und
wählbaren Testhorizonte sind bereits über `tests.frames` konfigurierbar.

## Zugang auf der Hostmaschine

Der Transport nutzt die lokale Sign-in-with-ChatGPT-Registrierung mit der
erteilten Berechtigung `chatgpt.tokens.use.direct`. Der Standardpfad ist
`~/.config/atari-policy-foundry/siwc`. Die Setup-Umgebung und die privaten
Registrierungsdateien liegen unter diesem Verzeichnis außerhalb der
Foundry-Installation. Die Einrichtung nutzt eine eigene Python-Umgebung.

```sh
export FOUNDRY_SIWC_HOME="$HOME/.config/atari-policy-foundry/siwc"
install -d -m 700 "$FOUNDRY_SIWC_HOME"
python3.12 -m venv "$FOUNDRY_SIWC_HOME/venv"
"$FOUNDRY_SIWC_HOME/venv/bin/python" -m pip install -r src/jaxatari_harness/backends/custom/siwc-requirements.txt
"$FOUNDRY_SIWC_HOME/venv/bin/python" -B tools/siwc.py sign-in
```

`sign-in` öffnet den Browser zur Zustimmung und prüft das zurückgegebene
ID-Token gegen die veröffentlichten Signaturschlüssel. Das Setup hält eine
Registrierung pro Installationsverzeichnis. Wiederholte Anmeldung prüft die
Identität des bereits registrierten Kontos. Der Transport erneuert einen
auslaufenden Token vor dem Modellaufruf und speichert einen erhaltenen
Ersatztoken atomar im geschützten Verzeichnis. Mit denselben Setup-Befehlen
lässt sich die Sitzung über die Aktionen `refresh` und `disconnect` erneuern
oder widerrufen. Ein unterbrochener Tokenwechsel kann eine erneute Anmeldung
erfordern. API-Schlüssel sind für diesen Transport nicht vorgesehen.
[Anmeldung und Registrierung](https://developers.openai.com/siwc/token-sharing-open-source/sign-in),
[Token-Referenz](https://developers.openai.com/siwc/token-sharing-open-source/token-reference).

## Vertrag und Modellloop

Das [Seaquest-Rezept](../../configs/runs/seaquest-custom.json) enthält eine
explizite Modellkennung und eine Reasoning-Einstellung. `inspect` und
`export` arbeiten ohne Simulator und Zugangsdaten. Reservieren bindet die
unveränderliche Paketquelle, den ausgewählten Python-3.12-Interpreter, Seatbelt,
die isolierte Setup- und TLS-Laufzeit sowie die Modellkonfiguration. Der Start
prüft die Identität erneut. In der Reservierung steht nur die zufällige lokale
Registrierungskennung. Identität und Token verbleiben im privaten Setup.

Der erste Request weist auf die Dateien der frischen Capsule. Pro Runde sendet
der Loop einen POST an `https://api.openai.com/v1/responses` mit
`store: false` und `stream: true`. Nur ein gültiges `response.completed`
erlaubt einen Werkzeugaufruf. Der nächste Request übernimmt die vollständige
bisherige Historie, die originalen Ausgabeelemente in ihrer Reihenfolge
inklusive verschlüsselter Reasoning-Einträge und das Werkzeugergebnis als
`function_call_output` mit dessen `call_id`. Kontextkürzung durch den Provider
bleibt zu qualifizieren, da das SIWC-Preview den Parameter `truncation` nicht
anbietet. Der Client steuert seine Historie ohne Gesprächs-ID, Zusammenfassung,
Modellwechsel oder automatische Wiederholung.
[SIWC-Modelltransport](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference),
[Preview-Grenzen](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

Route `siwc-responses-sse-v2` adds a cache-affinity session. The run creates
one random UUID4 at start, independent of the account identity. Every request of
the run carries it as `prompt_cache_key` in the body and as the `session-id`
HTTP header, so the recorded request reconstructs the key. The ID is stored in
the private `learner-launch.json`. Route `v1` runs sent neither and obtained
almost no provider prompt-cache hits.

Das einzige Modellwerkzeug ist `capsule_shell` im Namespace `capsule`. Es
akzeptiert `command: string` (maximal 64 KiB) und führt `/bin/sh -c` mit einer
expliziten Prozessumgebung unter macOS Seatbelt aus. Der Hauptthread bedient
während der Modell- und Shell-Wartezeit die öffentliche Mailbox, sodass
asynchrone Testjobs weiterlaufen. `python3 finish.py` meldet die Abgabe. Der
Broker schließt zuerst die aktive Arbeit des Backends und erfasst dann die
ausgewählte Policy im privaten Bereich.

| `learner.limits` | Standard | Bedeutung |
|---|---:|---|
| `requests` | 128 | Anzahl versuchter Modellrequests |
| `request_bytes` | 1 MiB | Serialisierter Request inklusive Verlauf |
| `response_bytes` | 512 KiB | Empfangene SSE-Bytes bis zum Terminalereignis |
| `tool_seconds` | 30 | Laufzeit je Shell-Aufruf |
| `tool_output_bytes` | 48 KiB | Erfasste kombinierte Shell-Ausgabe |
| `transcript_bytes` | 64 MiB | Private JSONL-Evidenz pro Lauf |

`budget.seconds` begrenzt den Lernlauf zusätzlich. Werkzeug-Timeout und
Ausgabelimit beenden den jeweiligen Werkzeugprozess und erzeugen einen
markierten Werkzeugwert. Ein bereits zugelassener synchroner Policy-Test kann
danach weiterlaufen und wird mit den tatsächlich erbrachten Frames im Broker
abgerechnet. Modell-, Kontext-, Transcript- und Zeitgrenzen enden
mit einem eigenen `learner_stop_reason`. Bei einer Unterbrechung kann eine
vorhandene gültige Policy gesichert werden. Die Auswertung unterscheidet
diesen Status von der angenommenen Abgabe. Das SIWC-Preview unterstützt
`max_output_tokens` nicht. Lokale Byte- und Zeitgrenzen begrenzen den Empfang
und die Ausführung. Providerverbrauch kann höher liegen.

## Private Evidenz und Prüfumfang

Das private Transcript enthält die serialisierten Requests und beobachteten
SSE-Bytes als Base64 sowie erfasste und für den Modellverlauf formatierte
Werkzeugausgaben. Ein Ergebnis erreicht einen Folgerequest erst, wenn dieser
wirklich versucht wird. Bei unterbrochenem Transport kann Providerverbrauch
entstanden sein, dessen Werte unbekannt bleiben. Die begrenzte Telemetrie
verknüpft Modellversuche und Werkzeugaufrufe. Die Zuordnung von
Mailbox-Anfragen zu einem Aufruf bezeichnet den Zeitpunkt der Beobachtung.
Das Transcript ist Teil der gemeinsamen Speicherplatzzulassung. Es bleibt
beim Archiv-Upload lokal.

Die Preflight-Probe prüft den Zugang zu ausgewählten geschützten Dateien und
Netzverbindungen durch denselben Seatbelt-Launcher. Die Prozessgruppe und
beobachtete Nachkommen werden beendet. Eine vollständig unbeobachtet
abgelöste Prozesskette kann in der Capsule weiterarbeiten. Der Broker kann
nach der angenommenen Abgabe keine weiteren Effekte zulassen, und die private
Policy-Kopie liegt außerhalb der Schreibrechte des Werkzeugs.

Die [synthetischen Prüfungen](../../tests/consolidation/test_custom_learner.py)
verwenden einen skriptgesteuerten Provider und Simulatorersatz mit der
tatsächlichen Seatbelt-Shell und öffentlichen Mailbox. Der
[Studienentwurf](../../research/jaxatari/studies/custom-harness-horizon/PROTOCOL.md)
beschreibt den nächsten Forschungsvergleich. Live offen sind die Quotenzuordnung,
Modell- und Toolkompatibilität, Kontextkapazität und zuverlässige Policy-Erzeugung.
