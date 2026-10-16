# Echte einzelne Generierungsdiagnose: begrenzter Abschluss

17.10.2026. Genau der zuvor geprüfte Einzeldiagnoseplan wurde nach der ausdrücklichen Nutzerfreigabe ausgeführt. Freigabereferenz: `user-reply-20261017-single-generation-diagnosis`. Keine Wiederholung, kein Modellwechsel, kein Spiel, keine Frames/Panels/Reservierungen und kein Codefix im Lauf.

**Ergebnis:** `bounded_diagnosis_completed`; natürlicher nativer Exit 0 nach 4,6623 s Beobachtungszeit. Genau ein `turn.started` und ein späteres `turn.completed`; stdout 1.042 Bytes und stderr 0 Bytes vollständig gedraint. Keine beobachtete Tooloperation, kein Stop nötig, keine Stop-/Drainfehler. Native Root-PID 17213, koordinierender Exec 21226, ebenfalls Exit 0. `process_tree_closure=not_verified_here` bleibt unverändert: kein Orphannachweis und kein Beweis vollständiger Informationsisolation.

Der strikte JSONadapter nahm eine Quelle von 40 UTF-8-Bytes an. Exakt empfangener Text ohne nachträgliche Reparatur: `def add_one(value):\n    return value + 1`. Syntax gültig und AST entspricht ausschließlich der vorgegebenen Funktion. Quelle wurde nicht ausgeführt/importiert. Quell-SHA256: `afb39a1bb15232f11f7811efbb6f874ea562f62057de17b8d6b51bc7027e2e93`.

## Beobachtete native Usage

Herkunft `native_cli_turn`, tatsächliches `turn.completed` in stdout Zeile 6, Capture-SHA256 `3e78edd70269b31ef94337345397c5bd8b1f8eb52979420c60c45e5070a63d9d`. Alle folgenden Felder decken genau diesen einen beobachteten abgeschlossenen Turn ab:

| Natives Feld | Wert |
|---|---:|
| input_tokens | 6.411 |
| cached_input_tokens | 0 |
| cache_write_input_tokens | 0 |
| output_tokens | 67 |
| reasoning_output_tokens | 38 |
| total_tokens | nicht geliefert / unbekannt |

Reasoning und Cachewerte werden nicht zusätzlich auf Input/Output addiert. Null beobachtete `request.retry`-Ereignisse belegen keine universelle Retryfreiheit. Gesamtproviderrequests, versteckte Retries, vollständige Providerusage und Geldkosten bleiben unbekannt. Die einzelne native Startgelegenheit und eine echte gelieferte Turnusage sind kein Beleg für genau einen HTTPrequest oder einen harten Token-/Geldcap.

## Bindung und Beobachtungsgrenzen

- Plan-SHA256 vor Start exakt als `saved == fresh` geprüft: `2d27b4c1c04ef92ba97b8993fc598924a52f785870369a259b4c50bb272f0fe9`.
- Runtimebranch `work/paper-feedback-core-20261016`, Laufstand `d9281b7dc98ac2a7ee5f569380eb027427445eca`; Diagnosecode aus `66ff7548d72b1408f5ef4d2c82ae207685cff9fb` unverändert. Alle elf im Plan gebundenen Quelldateien und das CLIbinary wurden nach Exit nochmals gegen die Planhashes geprüft.
- Modell `gpt-6.1-sol`, Effort `xhigh`; 0.160.0-Pin und Katalog identisch mit dem genehmigten Plan. Kein zusätzlicher Versions-/CLItest und keine Wiederholung vorhandener Tests.
- Vorhandene Authdatei ausschließlich über die vorgesehene explizite Dateiroute in das neue private Home übernommen; kein Authfallback. Authinhalte/-hashes, Home- oder Sessiondateien sind nicht Teil dieses Archivs.
- Zwei native `item.completed/error`-Warnitems: unter Entwicklung stehende `skip_host_skill_discovery`-Funktion und wegen deaktiviertem Host nicht verfügbarer Code Mode. Kein Top-Level-Turnfehler; vollständig erhaltene Rohereignisse statt Umdeutung der Warnungen.
- 300 s bis Stopbeginn und Capturelimits wurden nicht ausgeschöpft; Stop-/Overflowpfade sind durch diesen echten Lauf nicht getestet. Antwort-/Quellgrenzen bleiben Zulassungsgrenzen, keine harte gesamte Diskquota. Positive Dateitoolkontrolle bleibt offen.

## Nicht geheimes, explizit begrenztes Belegarchiv

Dieses Verzeichnis enthält ausschließlich acht fest benannte Dateien aus dem Lauf: Plan, fester Prompt, Schema, Receipt, empfangene Quelle und die drei ausgewählten nativen Ausgabeartefakte. Der Copyvorgang war nicht rekursiv. `MANIFEST.json` hasht diese Dateien sowie diesen Bericht; keine Credential-, Home- oder Sessiondateien wurden aufgenommen. Das Original liegt privat unter `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-generation-diagnosis-20261016-01`.

Der reale Test belegt den engen natürlichen Generierungs-/Usage-/Artefaktpfad. Er autorisiert keine Studie und löst weder die positive Dateitoolgrenze noch offene Studienbudgets oder Kausalitätsfragen. Kein automatischer weiterer Diagnosestart.
