# Vorab festgehaltener Capabilitycheck

2026-10-16. Genau zwei synthetische Konfigurationen, kein echtes Modell:

1. `existing_features`: gepinnte native CLI 0.160.0 und unveränderter A3.2-Modellkatalog, Modell `gpt-6.1-sol`, Effort `xhigh`, vorhandene Fähigkeitssperren.
2. `builtin_off_candidate`: zusätzlich die lokal gelisteten Features `shell_tool`, `view_image`, `sleep_tool`, `skill_search`, `tool_suggest`, `code_mode_host`, `workspace_dependencies` deaktivieren. `unified_exec` wird nicht als Werkzeugabschaltung behauptet: aktuelle offizielle Dokumentation sagt, Benutzer-Opt-outs würden ignoriert.

Beide: frisches separates `CODEX_HOME`, keine Authübernahme, ausschließlich Dummycredential aus eigens benannter Variable; `--no-daemon exec --ignore-user-config --ignore-rules --skip-git-repo-check --ephemeral --json`; Websuche aus, keine automatischen Skillinstruktionen, Hostskilldiscovery aus, Login-Shell aus, read-only Toolsandbox. Zusätzlich Shellsnapshot und Requestkompression aus, um keine Shellinitialisierung beziehungsweise zusätzliche Kompressionsbibliothek zu benötigen. Kein Provider-Toolcall wird geliefert: die lokale Antwort ist allein der Text `ok` mit ausdrücklich erfundener Usage.

Server bindet ausschließlich `127.0.0.1` an einen vom OS gewählten Port. Der CLI-Prozess erhält eine äußere macOS-Seatbelt-Netzwerkregel: Netzwerk verboten, nur ausgehendes TCP an genau diesen Loopbackport erlaubt. Kein Proxy und kein importierter Credential. Server speichert nur Methode/Pfad/Body, keine Header. Pro Konfiguration maximal ein erlaubter POST, Prozessdeadline 35 s, danach bekannte Prozessgruppe stoppen. Kein Modell-/Spiel-/Kandidatenprogramm wird ausgeführt. Keine Produktivroute qualifiziert.

Beobachtung: tatsächlich in der nativen Responses-Anfrage angebotene Tooldefinitionen plus natürlicher CLI-Abschluss. Erwartete Entscheidungsgrenze: Falls Filetools trotz vorhandener Schalter bleiben, keine universelle Unmöglichkeit folgern; nur die belegte konkrete Abschaltlücke benennen und hier stoppen.

Setupkorrektur: Die erste Ausführung beider Konfigurationen scheiterte im Seatbelt-Parser vor CLI-Start (Exit65, null Requests): `remote ip` verlangt den Hostnamen `localhost`. Nur diese Profilsyntax wird berichtigt; keine dritte Konfiguration. Die beiden ursprünglichen Artefaktverzeichnisse bleiben als `setup_failure-*` erhalten.

Zweiter Setupversuch: Die korrigierte Profilsyntax wurde innerhalb der bestehenden Exec-Sandbox mit `sandbox_apply: Operation not permitted` abgewiesen (Exit71, null Requests, weiterhin vor CLI-Start). Artefakte bleiben als `nested_sandbox_failure-*` erhalten. Derselbe begrenzte Check soll deshalb außerhalb dieser äußeren Exec-Sandbox starten und selbst das geprüfte restriktive Netzwerkprofil setzen; die zwei Konfigurationen bleiben unverändert.
