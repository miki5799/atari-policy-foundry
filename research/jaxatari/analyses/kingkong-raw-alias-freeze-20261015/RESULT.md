# Neuer einmaliger Bytefreeze nach Rawlinkkorrektur

Der von Root nach Quellenreview separat freigegebene einmalige Freeze03 auf
Root `87585956a85fe5298f0a2e0dcf86259b05bda6a0` und Client
`5eef3127f96284290db908b9bace1c65a1573987` ist mit Exit0 abgeschlossen.
Der Zustand bleibt `draft-unreserved`. Es wurde keine Ausführungsautorität
erstellt, kein Capsuleexport vorgenommen und keine echte Reservierung erzeugt.

Die enge vorgeschaltete Rawkomponentenqualifikation liegt im getrennten
Commit `34d50821a7f48b38c26206136a1a48102a5b0b03`, Analyse
`kingkong-raw-alias-components-20261015`. Sie belegt den tatsächlichen alten
`../hop/../target`-Fehlfall, die neue Ablehnung und die Akzeptanz des normalen
Homebrewlinks. Sie ist kein Ersatz für den hier zusätzlich erfolgten Scan.

## Exakte Quellen, Eingaben und Ausgabe

Der neue Client wurde vor dem Freeze als eigener sauberer Detachedcheckout
unter `.local/jaxatari/sources/5eef3127f96284290db908b9bace1c65a1573987`
abgelegt. Root und Client waren vor Beginn sauber und wurden nachher erneut
auf dieselben Commits und leeren Gitstatus geprüft. Alle gebundenen Root-
Pythondateien stimmen nachher mit den Gitbytes von `8758595` überein.

Unveränderte Eingaben sind die chronologisch erste King-Kong-Rep1policy,
expliziter Python3.12.14, vorhandene JAXAtariinstallation und genau der vorher
deklarierte Homebrew-Verzeichnisalias. Der Ausgabeordner war zuvor abwesend:

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/kingkong-root-driver-20261015/.local/kingkong-root-byte-freeze-20261015-03`

Der DraftSHA ist
`12d4f5be9b98dde7222f04d08417b0cec943cf32a16ea1b38e0185525baeb9bc`.

| Tatsächliches Artefakt | Original-SHA256 |
| --- | --- |
| runtime-manifest.json | `be450dd008104168087cba470843ef6110a3d2fe8c1e9b88891cd61761707112` |
| loading-manifest.json | `e61a87a5a9efb07f793d85033342039e4d88768d962367d57a90cdbba1399eac` |
| loading-scan-input.json | `ffc5afd1a1821cbac69b7b5e17ee9f197eb320a661cee1607577baca3680653b` |
| static-macho.json | `bf87f7a5f80ab196afbdb90d972006a0c83b7a5de31aa052459d6c3f5f4187f7` |

Die großen zwei JSONdateien sind portabel verlustfrei komprimiert. Das
Manifest bindet sowohl gespeicherte als auch dekomprimierte Originalbytes.
`POSTCHECK.json` hält die tatsächliche anschließende Quellen-/Hashprüfung fest.
`verify_evidence.py` liest nur diese Belege und historische Gitobjekte; er
wiederholt weder Baumscan noch Dateifixtures noch OSprobe.

## Tatsächlich gebundene Reichweite

Die vollständigen ausgewählten Bäume enthalten 385 Upstream-, 3881 Sprite-,
10596 Venv-Sitepackage- und 2694 Pythonstdlib-Dateizeilen. Der deklarierte
Stdlibalias lautet weiterhin `../../../../../../lib/python3.12/site-packages`.
Er löst nach
`/opt/homebrew/Cellar/python@3.12/3.12.14/lib/python3.12/site-packages`
auf; seine Link-/Zielidentitäten und der vollständige Zielbaum mit 498 Zeilen
und SHA256 `7ade6df30e6bc15cebf9cad3e941e47f3b266b7a37cab3466b1f60b1a76dd933`
sind erneut gebunden. Die Installation wurde nicht verändert.

Der Scaninput bindet 18053 Dateipfade. Der tatsächliche statische arm64-Scan
umfasst 404 Mach-O-Startdateien und 409 untersuchte Images, sieben externe
Nichtsystemdateien und sieben tatsächliche externe Ladealiaspfade. Alle Listen
für Snapshotabweichung, unaufgelöste Abhängigkeit, Rpath- und Tool-/Parserfehler
sind leer. 860 Systemabhängigkeitskanten bleiben ausdrücklich ausgeschlossen.
Runtime-/Loadingmanifeste und tatsächliche externe Ladealiasbytes wurden im
Freeze nach dem Scan erneut geprüft. Alle vier Artefakthashes wurden anschließend
nochmals mit dem Draft verglichen.

Alle 138 Foundationdateien und die drei gemeinsamen Client-/Rootdateien bleiben
wie im getrennten Quellenvergleich belegt. Die originale Policy wurde nicht
verändert oder ausgeführt. Sechs Phasen, Actions, öffentliche Eingaben, Replay-
Persistenz, NOOP-Padding, Budgets und äußere OS-/Kostenlogik sind unverändert.

## Grenzen und offene Ausführungsgates

Dies ist ein Byte-/statischer Ladebefund. Es gab keine Runtime- oder JAXimporte,
nativen Resets, Spiel- oder Toyframes, Seatbeltworker-, CLI-, Provider-, Modell-
oder Authausführung. System-/dyld-Cachebytes, berechnetes dlopen, tatsächlich
beobachtete dynamische Imports und ein ganzer Hostsnapshot sind nicht bewiesen.
Dateisystemprüfungen sind kein atomarer Schutz gegen beliebige zeitgleiche
externe Mutationen.

Die Erfolge und Fehler der Quellen `6883c1c`, `7fb5241` und `a0a8c5c` bleiben
historisch. Frühere Toy-/OS-/120s-Proben behalten ihre ursprüngliche Quellen-
zuordnung; dieser Freeze führt sie nicht erneut aus und etikettiert sie nicht
um. Keine erneute Messung wurde als automatischer Retry gestartet.

Vor einer tatsächlichen Diagnose fehlen weiterhin Roots Abnahme dieses neuen
Drafts, eine ausreichend begrenzte Runtime-/Isolationsqualifikation, der exakte
frische öffentliche Export und Bindingvertrag, kanonischer Ledgerabgleich,
echte Reservierung und gesonderte Rootauthority. Keine Startvariation, Replay-
Generalisierung, Cachegültigkeit oder Leistungsverbesserung wurde gemessen.
