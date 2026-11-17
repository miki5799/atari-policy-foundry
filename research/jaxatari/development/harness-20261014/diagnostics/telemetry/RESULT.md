# O18: lokaler Komponentenabschluss

Die gemeinsame Metadatensprache `foundry-event-v2` ist implementiert und lokal
qualifiziert. Laufquelle ist `bb9074e7244f0494706529cbd56c95258eba8e1d`, auf
A3.2-Speicher/Recovery `4827d46`. Dies ist kein produktiv auswählbarer
Studienvertrag und keine Foundation-/Scoringintegration.

Elf gezielte Telemetrietests und fünf bestehende Recoverygates bestehen. Der
Nachweis importiert unveränderte tatsächliche lokale CLI0.160- und Pi1.0.2-
Transportbelege und rekonstruiert 13 bereinigte Ereignisstreams. Es gab keine
neue native CLI-/SDK-Modellinteraktion, Providerrequests, Authimporte,
Simulatorresets, echten Spielframes oder Reservierungen. Die neuen HTTP-
Gegenfälle verwenden ausschließlich einen lokalen stdlib-Loopbackreceiver.

| Gegenfall / Quelle | Beobachteter Befund |
| --- | --- |
| Replycheckpoint vor Mailboxantwort, danach Reopen | Ein gespeicherter Effekt, ein Replay, keine zusätzliche Charge; 4 synthetische Toy-Einheiten |
| Settlement vor Native-/Historycheckpoint | Charge4/observed4, completed0/uncertain4; Fold bleibt verbraucht; kein Rerun |
| Einmaliger Logfehler vor Wirkung | Fataler Poisonzustand, Originalcause erhalten, Receipt bleibt executing, keine Antwort und keine weiteren Polls/Dispatches/Reservierungen/Async-Scheduling |
| Einmaliger Logfehler nach Wirkung | Charge/observed4 bleiben; expliziter Cleanup sichert bekannten Native-/Historyprefix; Reopen liefert interrupted Receipt ohne Rerun. Der unvollständige Log wird kein vollständiger Wirkungsnachweis. |
| Tatsächliche ältere CLI-SIGKILL-Belege, committed / gap | Read-only Ledger stimmt mit separatem Budgetstand überein: Charge12/observed12, completed12 bzw.0/uncertain12. Das sind Toy-Einheiten, keine Spielframes. |
| Loopback 429→413→200 und Timeout | 3 HTTP-Versuche, 2 explizite Retries, 1 Kontextprojektion; synthetische Usage13Input/5Cache/2Output. Provider-Gesamtzahl bleibt unbekannt. |
| Fehlgeschlagene Kontextprojektion | Kein Folgeversuch und kein erfundener erfolgreicher Compactionabschluss |
| Zwei tatsächlich vorhandene Pi-SDK-Traces | 2 und4 SDK-Starts; alle6 Abschlüsse ohne Request-ID bleiben unkorreliert. Ein beobachteter Abort bleibt fehlgeschlagen. |

Pi-`input` bleibt `uncached_input_tokens`; CLI-`input_tokens` hat eine andere
Semantik. Usage wird je Herkunft abgeglichen und nicht zwischen SDK, nativen
Turns und HTTP-Versuchen addiert. Synthetische SDK-Summen sind keine reale
Providerusage. Inklusive Pi-Inputwerte, Reasoningtoken und nicht beobachtete
Providerfelder bleiben unbekannt. Die historischen Pi-Belege pinnen Node und
22 SDK-Dateien; die spätere Vollinstallationclosure wird ihnen nicht rückwirkend
zugeschrieben. Native CLI-Quellzeiten fehlen, und die Prozessherkunft der alten
Pi-Monotonuhr ist unbekannt.

Der unabhängige Review fand einen tatsächlichen Fehler in der Vorrevision:
Ein einmaliger `effect_started`-Logfehler wurde als gewöhnlicher Requestfehler
abgefangen. `capture_historical_log_failure.py` reproduzierte dies gegen die
exakten Broker-/Telemetry-/Evaluationsbytes von `80ed9e2`: Completed-Errorreceipt
und danach erfolgreicher Folgerequest. Der Beleg bleibt in
`evidence/before-fatal-fix.json` erhalten; SHA256
`55f42bf08567cd23c92730384fdc010103713b12d3d323316855361fe59d0e1a`.
Die beiden gezielten Nachherfälle sind im finalen Quellpin enthalten. Bereits
laufende Arbeit darf bei Poison noch enden und wird beim Cleanup abgerechnet;
dies ist keine universelle sofortige Unterbrechungsbehauptung.

`evidence/qualification.json` ist der unveränderte Metadatenbericht des finalen
Attempts04; SHA256
`12fe2a816bd3d6b1444251e2b7e2d5b3817d65e9497f8e5973ef7482937f9232`.
`evidence/manifest.json` bindet die bereinigten Dateien; SHA256
`cd8388a54af08b9b6f0229926176db02ccc5b55c2651b8cffa9889d0187a9aaa`.
Der Secretcheck vor dem Export ergab ausschließlich `true`. Commands, Prompts,
Bodies, Antworten, Header, Auth, private Sessions und Simulatorzustand wurden
nicht exportiert. `verify_evidence.py` prüft die gespeicherten Metadatenhashes
und reproduziert die 13 Rekonstruktionen. Es qualifiziert keine originalen
externen Quellen oder Ledger neu.

Die frühe Importpfadabweichung, der fehlende Pi-Korrelationsschlüssel und der
unabhängige Vorher-Gegenfall sind in `RETAINED_FAILURES.json` benannt. Frühere
lokale Attempts bleiben unverändert erhalten. Der erste fehlgeschlagene
Rekonstruktionsbericht ist zusätzlich bereinigt mitexportiert.

O18 bleibt für produktive Adoption offen: eigene auswählbare Revision,
durchgängige Config-/Reservation-/Pre-Auth-/Start-/Freezeclosure, unabhängig
bindendes Telemetriedateibudget und Diskadmission sowie Pi-Live-v2 benötigen
eine eigene Integration. Der HTTP-Observer ist opt-in und kein qualifizierter
nativer CLI-HTTP-Hook. Fehlende Ereignisse bedeuten weder keine Wirkung noch
keine Charge. Es gibt keine vollständige Providerabdeckung, kein neues
Prozessverlust-Gesamtexperiment und keinen Kapazitätsnachweis für1M/20M.

Lokale Wiederholungsbefehle sind `python -I -B telemetry_checks/test_contract.py`
und `python -I -B telemetry_checks/verify_evidence.py`, jeweils mit dem
gepinnten Repository-Python und vollständigem Skriptpfad. `qualify.py --output`
erfordert einen frischen Zielpfad, einen sauberen committed Quellstand sowie
die ausdrücklich benannten vorhandenen lokalen Originalbelege. Es ruft keine
Modelle auf.
