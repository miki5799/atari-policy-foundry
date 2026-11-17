# Enger Nachreview des initialen CAS-Fehlerpfads

Akzeptiert im erklärten lokalen Metadatenumfang: Quelle `e0301d1328f5f87ec9ee33b39a8a82fe53483d61`, Evidenz `ee0c6c8aea4734c60b6b28754ebf55cae7243550`. Kein weiterer notwendiger Fix gefunden. Der zuvor in `6d811309` dokumentierte Rand ist geschlossen.

Vor dem ersten CAS wird `claim_attempted=true` gesetzt. Fehlt dessen bestätigte Rückkehr, bleiben `reservation_consumed=null` und `claim_state=unknown-after-initial-cas-error`. Der primäre OSError und das Intent bleiben erhalten; Status failed, kein Executionreceipt, kein Terminal-CAS/Receipt und kein automatischer Retry. Die Kosten bleiben unbekannt im Intervall0..8192 mit null Istzählern. Das ist keine Feststellung tatsächlicher Nullwirkung oder unbenutzter Seeds.

Der einzelne neue Gegenfall mutiert einen synthetischen Eintrag und wirft danach; echte lokale ROOT_RESULT-Bytes behalten den Fehler und den unbekannten Claimzustand. Es gab genau einen gezielten Fall auf e030. Die acht früher erfolgreichen Methoden gehören zu fe0; dessen Hostmethod hatte zwei Fixturefehler. **Attempt01 `facts.host` ist ausdrücklich kein Erfolgsbeleg**, weil die subTest-Fehler die spätere unbedingte Zuweisung nicht verhinderten. Nur der korrigierte Hostfall mit zwei Varianten lief auf267 nach. Keine neue Gesamtsuite wird daraus abgeleitet.

Unabhängig gehasht: beide Manifeste mit11+6 Dateien, ihre committed Bytes und alle vier Quellhashes der drei Qualificationrecords. Gegen267 ändert sich ausschließlich die execute-Funktionsstruktur des Drivers; inputs/outer bleiben bytegleich. Der bereits geprüfte übrige Fehlervertrag bleibt erhalten: ROOT_RESULT ist unveränderter Vorabschluss; ein erfolgreicher completed-Return benötigt das passend persistierte ROOT_TERMINAL_RECEIPT nach bestätigtem Terminal-CAS.

Dieser Review führt keine Tests, Runtimeimporte, Worker, SDK-/CLI-/Spielausführung, Auth-/Modellzugriffe oder Registryänderungen aus. Er beweist weder reale fsync-Dauerhaftigkeit noch den noch ausstehenden gepaarten Policyvergleich. Die konkrete Rootfreeze-/Ledger-/Authorityprüfung ist separat.
