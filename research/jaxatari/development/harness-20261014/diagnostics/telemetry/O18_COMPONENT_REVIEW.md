# Unabhängige O18-Komponentenabnahme

15. Oktober 2026, gegen Quellcommit `bb9074e7244f0494706529cbd56c95258eba8e1d`.
Der im Entwicklungsplan erklärte **lokale synthetische Abschluss ist erfüllt**.
Es bleibt keine konkrete Lücke zu diesen Abschlusskriterien. Die Abnahme gilt
für den geprüften Ereignisvertrag und die rekonstruierten Abläufe; sie qualifiziert
keinen produktiven Modelllauf. Maschinenlesbare Pins, Einzelkriterien und
ausgeführte Prüfungen stehen in `O18_COMPONENT_REVIEW.json`.

## Rekonstruktion und Abrechnung

Die bereinigten 13 Metadatenstreams ließen sich unabhängig mit
`telemetry_checks/verify_evidence.py` exakt einschließlich komprimierter und
unkomprimierter Dateihashes rekonstruieren. Die Qualifikation enthält elf
gezielte Telemetriegegenfälle sowie fünf Recoverygates. Ihre sieben gepinnten
Quellhashes stimmen mit dem tatsächlichen Commit und den gelesenen Bytes überein.

Native CLI-Turns, SDK-Aufrufe, explizit beobachtete HTTP-Versuche,
Kontextprojektion, Brokercheckpoint und Supervisorabschluss haben eigene Grenzen.
Ein gespeicherter Dispatch-/Replycheckpoint wird nicht zum Abschluss späterer
asynchroner Episoden erklärt. Retry, Toolfehler und fehlende Kontext-/Usagefelder
bleiben unterscheidbar. Die verfügbaren CLI-Usagewerte und beide getrennten
Ledgervergleiche stimmen überein: jeweils zwölf synthetische Einheiten charged
und observed, einmal zwölf completed, einmal zwölf uncertain und null completed.

Pi-Usage bleibt ein eigenes SDK-Maß. Beim ausgewählten Responses-Adapter ist
`input` bereits um Cachewerte vermindert und wird deshalb als
`uncached_input_tokens` erhalten. Die sechs historischen Abschlüsse ohne
Request-ID bleiben ausdrücklich ungepaart; Reihenfolge erfindet keine Zuordnung.
Providerrequestzahl, verborgene Retries/Compactions und vollständige Providerusage
bleiben unbekannt. Synthetische Loopback-Usage wird kein realer Modellpreis.
Importzeit ist keine historische Quelldauer; monotone Uhren gelten nur in ihrem
bekannten Stream.

## Tatsächlicher Fehler vor und nach dem Fix

Der erhaltene Gegenfall auf `80ed9e2` zeigt einen echten Brokerfehler: Ein
einmaliger `effect_started`-Logfehler wurde als gewöhnlicher Requestfehler
gespeichert, der Receipt wurde completed und ein Folgerequest gelang nach
Erholung des Loggers. Die damalige erfolgreiche Rekonstruktion deckte diesen
Fehlerpfad nicht ab. Der Vorbefund bleibt erhalten.

Die beiden neuen Gegenfälle auf `bb9074e` wurden unabhängig erneut ausgeführt
(2/2 bestanden, ausschließlich temporäre synthetische Toydaten):

- Ein Fehler vor der Wirkung erhält die ursprüngliche Exception als Cause,
  verhindert Antwort und Completed-Receipt und blockiert danach Poll, Dispatch,
  Reservierung sowie asynchrone Checks und Scheduling. Der Poisonzustand bleibt
  nach Erholung des Loggers wirksam.
- Ein Logfehler nach vier ausgeführten Toyeinheiten erhält Charge und beobachtete
  Arbeit. Es gibt keine erfolgreiche Antwort. Explizites Cleanup darf die
  bekannte History checkpointen; Reopen liefert einen unterbrochenen Receipt,
  erhält Foldverbrauch und führt die Arbeit nicht erneut aus. Der getrennte
  Accountingbeleg erklärt die im Log fehlenden Wirkungs-/Settlementereignisse.

Ein abschließender Supervisorlog nach Poison wird nicht als normaler Erfolg
erzeugt; Reportingfehler erhalten ursprüngliche Gameplay-/Fehlerdaten. Die
Telemetrie wird nicht als atomarer Ersatz für SQLiteledger oder History
ausgegeben. Fehlende Logereignisse beweisen weder Nullkosten noch keine Wirkung.

## Informationsgrenzen und spätere Adoption

Whitelist und Gegenfälle erhalten ausschließlich Metadaten, keine Commands,
Argumente, Prompts, Bodies, Headers, Antwortinhalte, Fehlertexte oder private
Fold-/Evaluationsdaten. Die Instrumentierung schreibt privat; die veröffentlichte
Evidenz ist ausdrücklich bereinigt. Das ist ein Nachweis des geprüften Writers,
Imports und Exports, kein pauschales Geheimnisversprechen für beliebige Logs.

Die Komponentenabnahme benötigt keine nachträglich erfundene produktive
Vollabdeckung. Vor einer Studie bleiben jedoch eine eigene auswählbare Revision,
Config-/Reservation-/Pre-Auth-/Start-/Freezeclosure der neuen Writerquellen und
ein Ressourcenvertrag für Telemetriespeicherung und Aufwand erforderlich.
Foundation `1d7cc0a` und der eingefrorene Pilot übernehmen diese Revision nicht
automatisch. Ein produktiver Pi-v2-Writer benötigt eine neue Pi-Sourceclosure;
die historischen Pi-Belege behalten Node plus 22 ausgewählte SDK-Dateien als
ihren engeren Identitätsumfang.

Die unabhängige Nachprüfung erzeugte **null native Spielframes, Modell- oder
Providerrequests, Authimporte und Reservierungen**. Sie wiederholt keine
historische SIGKILL-Verifikation und behauptet keine Kapazitäts- oder
Laufzeitqualifikation eines neuen Studienvertrags.
