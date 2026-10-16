# proposal02 — konkrete getrennte Aufrufreihenfolge

Vorbereitungsstand: 48 neue opaque Roots gepinnt, keine davon angelegt; vorhandene52 Starts bleiben reserved-unused. Die einmalige Read-only-Amendmentvorschau ist abgeschlossen, keine Mutation oder Studienfreigabe. Native Auth-/Home-/Sessiondateien wurden nicht gelesen.

## 1. Bereits erfolgter reiner Preview

Abgenommener Amendercommit `c073993375cf7bd1c74f5123cfdd202e59c8586b`, `amendment.py` SHA256 `ca3f936352751f89d29594d904d91624485d0253eebb0d1066f03a5453b29420`, unveränderter Allocator SHA256 `67fdae5966ae0abf6b0c3df6bbaf5c1bd093b311cfb8586fdc7719745d7dff49`. Der API-Aufruf `prepare(plan_file, plan_sha256=...)` entspricht folgendem später nachvollziehbaren CLI-Aufruf; für diesen Review nicht erneut ausführen:

```sh
'/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python' '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-sbr-reservation-20261017/research/jaxatari/studies/feedback-pilot-v1/amendment.py' \
  --plan '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-sbr-exploration-v1-20261017/proposal02/amendment-input.json' \
  --plan-sha256 'edb46b68b5214d9a01f83344145e38aeb67a2d23f9ffbb618a549ea32772f90c'
```

Ausgabe bereits archiviert in `amendment-preview.json`, SHA256 `6fa8703e1f3a262b4ad40d5819fcd6eba9b2f5db3f0fb3b499bf1c458292caab`. Erwarteter Nachherhash bei genau dieser Metadatenmutation: `d357ea256583773901da53c0d341ece2535586d17a827b515e2b75c033413324`. Kein neuer Registryeintrag, kein neuer Seed, Cursor bleibt100001870. Main/CAS-Pin ist `4ae5dd78e913ec4b99bfb781c3946930e2f60072`; bei Änderungen keine alte Freigabe weiterverwenden.

## 2. Nur nach eigener enger Metadatenfreigabe

Root erstellt dann eine echte externe Approvaldatei mit exakt diesen Feldern: `schema_version=1`, `amendment_execution_authorized=true`, `amendment_plan_sha256=edb46b68b5214d9a01f83344145e38aeb67a2d23f9ffbb618a549ea32772f90c`, `amender_sha256=ca3f936352751f89d29594d904d91624485d0253eebb0d1066f03a5453b29420`, `allocator_sha256=67fdae5966ae0abf6b0c3df6bbaf5c1bd093b311cfb8586fdc7719745d7dff49` und tatsächlicher `approval_reference`. Diese Datei und ihren Hash erzeugt das Vorschlagspaket nicht. Die beiden Shellvariablen müssen erst auf echte zuvor geprüfte Werte gesetzt werden:

```sh
'/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python' '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-sbr-reservation-20261017/research/jaxatari/studies/feedback-pilot-v1/amendment.py' \
  --plan '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-sbr-exploration-v1-20261017/proposal02/amendment-input.json' \
  --plan-sha256 'edb46b68b5214d9a01f83344145e38aeb67a2d23f9ffbb618a549ea32772f90c' --execute \
  --approval "${AMENDMENT_APPROVAL_FILE:?echte externe Metadatenfreigabe erforderlich}" \
  --approval-sha256 "${AMENDMENT_APPROVAL_SHA256:?geprüfter Dateihash erforderlich}"
```

Nur die zwölf erlaubten Reservierungsmetadaten dürfen wechseln. Originalproposal01, historische Belege, ursprüngliche155 Einträge, sämtliche52 Starts, zwölf IDs/Runroots/Rollen/Reihenfolge, Eintragszahl und Cursor müssen unverändert bleiben. Tatsächliche Intention, Registryvorher-/nachherbytes, Aggregat-/Einzelbelege auslesen und gegen den erwarteten Hash prüfen. Bei unklarem Mutationseffekt abgleichen und suspendieren, keine automatische Wiederholung. Danach Rootannahme und kanonischen Mainpointer sichern; noch keine Modelle oder Spiele.

## 3. Erst mit echten revidierten Reservierungsdateien: zwölf reine Driver-Prepares

Die Entwürfe referenzieren bereits die erwarteten endgültigen Receiptpfade unter `proposal02/reservation/`. Sie dürfen erst zugelassen werden, wenn dort echte akzeptierte Amendmentbelege stehen. Keine Belegdatei wird künstlich geschrieben, um Prepare zu überlisten. Für die erste Suche lautet der reine Aufruf dann:

```sh
'/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python' '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-feedback-core-20261016/research/jaxatari/studies/feedback-pilot-v1/search_driver.py' \
  --prepare --plan '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-sbr-exploration-v1-20261017/proposal02/search-plans/paper-sbr-v1-b1-r-20261017.draft.json'
```

Die anderen elf vollständigen Pfade und ihre erwarteten Driver-Inhaltsdigests stehen in `REVIEW_INDEX.json` in verbindlicher Reihenfolge. Diese reinen Prepare-Aufrufe lesen keine Authdateien und starten weder Modelle noch Broker/Spiele; sie wurden in dieser Vorbereitung nicht ausgeführt. Alle48 Roots müssen auch dann noch unbenutzt und die neutrale Basis kanonisch0700 sein. Keine Neuziehung oder neue Seedreservierung.

## 4. Separat erforderliche Gesamtstudienbudgetfreigabe

Erst eine eigene Freigabe des revidierten wissenschaftlichen Plans SHA256 `f6b6345e76d3d6cb89d0bf587faf3f15675ef6b924eb59ea21035ff5a384a96d` und der konkreten zwölf Search-Inhaltsdigests erlaubt Studienstarts. Sie muss die begrenzten Ressourcengarantien, unbekannte Gesamt-Tokens/Providerrequests/Geld und weitere offene Grenzen ausdrücklich einschließen. Vier Slots zählen Versuche, nicht erfolgreiche Antworten. Das bereits akzeptierte Nicht-Gameplay-Diagnosebudget oder eine Metadatenfreigabe erlaubt diese Studie nicht.

Nach einer solchen echten Freigabe wäre für die erste Suche der explizite Aufruf:

```sh
'/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python' '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/paper-feedback-core-20261016/research/jaxatari/studies/feedback-pilot-v1/search_driver.py' \
  --plan '/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-sbr-exploration-v1-20261017/proposal02/search-plans/paper-sbr-v1-b1-r-20261017.draft.json' --execute \
  --approved-plan-sha256 'b842ccae292ae750dbdda902445e071118ed907bf3f58b1b1fd8e5efa2d2451a' \
  --authorized-study-plan-sha256 'f6b6345e76d3d6cb89d0bf587faf3f15675ef6b924eb59ea21035ff5a384a96d' \
  --approval-reference "${STUDY_APPROVAL_REFERENCE:?eigene konkrete Studienbudgetfreigabe erforderlich}"
```

Dies ist kein Auftrag zum Start. Hash-/Referenzstrings sind Bindungen, keine Autorisierung. Je nächster Suche bisherigen Terminalstatus, Ressourcen-/Pin-/Werkzeugbelege und fortbestehende Freigabe prüfen; keine automatische Zwölferschleife, keine Retries, kein Resume oder Ersatz. Bei konkreten ungeklärten Problemen weitere Starts suspendieren. Vollständige native Kontextgleichheit, universelle Orphanfreiheit oder OS-Isolation werden nicht behauptet.
