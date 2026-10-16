# proposal02 — Metadatenrevision vor Studienstart

Stand: prüfbarer Vorschlag; keine Amendmentausführung oder Studienausführung. Die ursprünglichen zwölf Suchen sind bereits mit insgesamt 52 verschiedenen Starts reserviert und unbenutzt. proposal01 und seine tatsächlichen Reservierungsbelege bleiben unverändert erhalten. proposal02 fordert keine neuen Starts und verschiebt keinen Seedcursor.

## Konkrete Änderung

Der originale native Request enthält den Capsulepfad als `cwd` und `workspace_roots` (`main:research/jaxatari/paper/harness-causal-20261016/diagnostics/tool-boundary-export/builtin_off_candidate/requests.json:202`). Der alte geplante Pfad unter dem privaten Suchroot verriet dadurch Arm und Slot. Drivercommit `cb583b682239cee5f4c69c2fbc220aa628a99a1f` verlangt stattdessen vier vorab gepinnte opaque Generierungsroots pro Suche.

Genau 48 unabhängige `uuid.uuid4().hex`-Namen wurden einmal gezogen, in der unveränderten seriellen Suchreihenfolge je vier zugeordnet und in `generation-roots.json` archiviert. Alle 48 sind global verschieden und bleiben unangelegt. Die feste Basis `/private/tmp/native-contexts` wurde als explizit erlaubte Vorbereitung einmal kanonisch mit Modus0700 erstellt. Keine Symlinks und keine Namen mit Arm-/Block-/Slotlabels; während einer Suche werden keine neuen Namen gezogen. Der private debit-Beleg bindet Slot N an den konkret gepinnten Root N. Capsule, Home, Temp und sämtliche native Generierungsartefakte liegen darunter.

Identisch sind die Userpayloads aller Arme in Slot 1. Vollständige native Modellkontexte werden wegen neutraler cwd-/Datumsmetadaten nicht als byteidentisch bezeichnet. Der konkrete Fix beweist keine vollständige OS-Informationsisolation; die bekannte positive Dateitoolkontrolle bleibt offen.

## Unverändert

Vier Blöcke S/B/R, primär explorativ R−B; Reihenfolge B1 R/S/B, B2 R/S/B, B3 B/S/R, B4 S/R/B. Dieselben zwölf IDs und Suchziele, dieselben A2/V3/F8-Rollen und 52 reservierten Starts 100001818–100001869. K4 Versuchsplätze je Suche; keine erfolgreichen Antworten als Zähleinheit, kein Retry/Resume/Repair/Ersatz. Dieselben gemeinsame Briefbytes SHA256 `710e2e9375062439aa58406b7215faf219030f7fcec4a500bffbfd091a590b25`, Runtimebasis898ed und tatsächliche Runtimeidentität SHA256 `eb697a0caec70e3bc85bed2c7b54d864cd82d7b6c625bbfe529220f1827d95c7`, keine erneute Qualifizierung. Profile und sämtliche Ressourcengrenzen wurden aus proposal01 unverändert übernommen: höchstens48 Generierungen, 1,2M A/V-Charges und96 deklarierte F-Episoden/19,2M Frames, insgesamt20,4M deklarierte Frames. Kein implementiertes Gesamtcap für Tokens, Providerrequests oder Geld. 300s Generierungsstoppbeginn, 7200s Vorfinal, 600s Panel/F und äußeres F8-Fenster5040s; 30s jeF ist Planungsreserve ohne eigene harte Cleanupfrist.

Die eingeschränkten Vierblockergebnisse dienen Machbarkeit und großer Effektsichtung. Ausfälle/Policyyield und bedingte vollständige F-Rückgaben bleiben getrennt; keine Nullimputation, erfundene Power oder ergebnisabhängige Fortsetzungsregel. Die Brücke zum autonomen Harness bleibt ein weiterer Forschungsabschnitt.

## Hashkette und bestehende Vorherbelege

1. `predecessor-evidence.json` bindet42 Dateien des unveränderten proposal01, einschließlich der echten ursprünglichen Allocation-/Einzelbelege. Die echte Registry hat167 Einträge und Cursor100001870, SHA256 `1b9d1681f55eda65a9a321186a80c3d9f1e76ef884f88011a8caf85a66456b88`.
2. `generation-roots.json`: SHA256 `771a6ce9895ef0daa6dfb4a23843b9d3ec6d060394cb3250bfa1022bc473dc8b`.
3. `scientific-plan.json`: SHA256 `f6b6345e76d3d6cb89d0bf587faf3f15675ef6b924eb59ea21035ff5a384a96d`. Er bindet neue Sourcepins/Roots und bekannte Vorherbelege, keine späteren Amendment-/Receipt-/Searchplanhashes.
4. `amendment-input.json`: SHA256 `edb46b68b5214d9a01f83344145e38aeb67a2d23f9ffbb618a549ea32772f90c`. Bindet frischen Mainpointer `4ae5dd78e913ec4b99bfb781c3946930e2f60072`, neue Scientificdatei, Corecb583, tatsächliche ursprüngliche Allocation und echte Registry-/Lockidentität. Die ursprünglichen Blöcke und Reihenfolge sind exakt kopiert.
5. Die künftigen Einzelbelege haben weiterhin exakt sieben Felder; nur `study_plan_sha256` wechselt, `reservation_id`, Status, Schema, Search-ID und Startlisten bleiben gleich. Erwartete neue Belegbytes wurden ausschließlich im Speicher berechnet, nicht als `reserved`-Dateien geschrieben. Der einmalige echte Read-only-Preview des abgenommenen Amenders hat sämtliche zwölf vorhergesagten Belegdateihashes/-pfade und den unveränderten Ursprung bestätigt.
6. Zwölf Searchentwürfe binden diese erwarteten Belegbytes, Scientificdatei, neue Sourcepins und je vier Roots. `plan_sha256` ist der kanonische Driver-Inhaltsdigest ohne eigenes Feld; eingerückte Dateibytes haben zusätzlich einen getrennten Dateihash. Alle endgültigen Pfade und Hashes stehen in `REVIEW_INDEX.json`; `draft-bindings.json` hält den vorherigen reinen Vorhersagestand fest.

## Zwölf Entwürfe in unveränderter Reihenfolge

| Nr. | Block | Arm | Search-ID | Driver-Inhaltsdigest |
|---|---|---|---|---|
| 1 | B1 | R | `paper-sbr-v1-b1-r-20261017` | `b842ccae292ae750dbdda902445e071118ed907bf3f58b1b1fd8e5efa2d2451a` |
| 2 | B1 | S | `paper-sbr-v1-b1-s-20261017` | `6283adb6d6ef53f13788a8b4afff4d05c40793059b9003cb557f292a10be9096` |
| 3 | B1 | B | `paper-sbr-v1-b1-b-20261017` | `2a6602c1029b5a7002004f106347beab75f640272a7398832f5b02b709701ec8` |
| 4 | B2 | R | `paper-sbr-v1-b2-r-20261017` | `b4194f6456c5f866ec2a860e4afa5df10c6677a21b75dc888777e114bb8594ee` |
| 5 | B2 | S | `paper-sbr-v1-b2-s-20261017` | `1aed13f64636079d3aac0618cdc2239ad2da2b3e146a8da63f6ea6aebac7e373` |
| 6 | B2 | B | `paper-sbr-v1-b2-b-20261017` | `74ef30dd7949fec1cac86f5bbff4e7b7e3528965568825c6bc5d014cca15aef1` |
| 7 | B3 | B | `paper-sbr-v1-b3-b-20261017` | `1c0bf04c78297190fe75fe0ae822f6b0d4d79603d53a685554dc5d012a4b35bc` |
| 8 | B3 | S | `paper-sbr-v1-b3-s-20261017` | `53f69d2b42bf3c95d92a131afa58f8c3980b32ff0273872bf01bcee0be59cfec` |
| 9 | B3 | R | `paper-sbr-v1-b3-r-20261017` | `be07fd0efc2396344107cc89b7de5b36cb70e10f36a424059a4ca87b9ab3e409` |
| 10 | B4 | S | `paper-sbr-v1-b4-s-20261017` | `094fa43ebba406fdccbc9d787ba7cfdae6fddcfdc9d355a2ea8e1febe5f67047` |
| 11 | B4 | R | `paper-sbr-v1-b4-r-20261017` | `6421eaa45e42c2aef70dc3d8ff5e9f21a51016f2710bf00d4d828108479863b8` |
| 12 | B4 | B | `paper-sbr-v1-b4-b-20261017` | `49261da6b05a15876c21c6c658fc1a20177fb90f85e38a221cad5cf825f09e36` |

## Verbleibende konkrete Schritte

Der fertig reviewte Amender `c073993375cf7bd1c74f5123cfdd202e59c8586b` wurde genau einmal mit `amendment-input.json` read-only vorbereitet. `amendment-preview.json` hat SHA256 `6fa8703e1f3a262b4ad40d5819fcd6eba9b2f5db3f0fb3b499bf1c458292caab`; erwarteter Registry-Nachherhash `d357ea256583773901da53c0d341ece2535586d17a827b515e2b75c033413324`, weiterhin167 Einträge und Cursor100001870. Die tatsächliche Registry ist unverändert geblieben. Erst nach Rootprüfung dieser konkreten Vorschau und eigener enger Metadatenfreigabe darf er die vorhandenen zwölf Reservierungsmetadaten ändern und neue echte Einzelbelege unter proposal02 schreiben; Eintragszahl, Cursor, Starts, Originalbelege und frühere155 Zeilen bleiben dabei erhalten. Ein Fehler mit unklarem Mutationseffekt erfordert Belegabgleich, keine automatische Wiederholung.

Erst mit diesen echten Belegen können zwölf reine `search_driver.prepare`-Aufrufe erfolgen. Jetzt wurden weder diese Aufrufe noch echte Modell-/Spielstarts, zusätzliche Tests/Diagnosen, Authzugriffe oder Registrymutationen durchgeführt. Die tatsächliche Gesamtstudienbudgetfreigabe bleibt separat erforderlich. Strings/Felder zur Freigabe in einem Vorschlag ersetzen keine Entscheidung.
