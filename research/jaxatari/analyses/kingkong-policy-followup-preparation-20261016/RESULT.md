# O08: Zwei feste Originalpolicyfälle vorbereitet, noch nicht ausgeführt

Source `d915ee40b818464eb2d079c24ca39780c89d0b16`, eigener Branch
`work/kingkong-policy-followup-20261016`, additive Basis
`87585956a85fe5298f0a2e0dcf86259b05bda6a0`. Vertrag, Client und Root-Handoff
stehen unter `research/jaxatari/diagnostics/kingkong_followup/`.

Genau zwei Fälle sind vorbereitet: die unveränderte chronologisch erste
Rep1-Policy, geschlossen auf den **bereits diagnostizierten Entwicklungsstarts**
A100001799 und B100001800. Je1.024 Entscheidungen und4.096 native Frames,
zusammen maximal8.192. Vorhandene Guards801/802 bleiben ausschließlich inerte,
bereits reservierte unbenutzte Konfiguration. Der Client lädt den unveränderten
externen `5eef3127f96284290db908b9bace1c65a1573987`-Collector; Policy,
PolicyProcess, öffentlicher Input, Horizon und Runtime werden nicht verändert.

Vergleich ist jeweils das bereits abgeschlossene eingefrorene Replay desselben
Starts: A gegen `replay-A` (0), B gegen `replay-B` (50). Die ursprüngliche
Policy und das Referenzreplay waren vor der Sechsphasendiagnose gewählt.
Die Entwicklungsauswahl A/B wird offen deklariert. Gleiche oder schlechtere
Returns sind ebenso gültige Ergebnisse wie höhere; es gibt keine geforderte
Verbesserung, automatische Reparatur, neue Seeds oder Horizonterweiterung.

## Tatsächliche lokale Qualifikation

Ein separater Aufruf nach sauberem Sourcecommit bestand auf dem genannten Pin:

```
python3 -B research/jaxatari/diagnostics/kingkong_followup/qualify_metadata.py \
  --source-root /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/sources/5eef3127f96284290db908b9bace1c65a1573987 \
  --root-base /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/kingkong-root-driver-20261015 \
  --output /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/kingkong-policy-followup-20261016/.local/kingkong-followup-metadata-20261016-01
```

Der tatsächliche stdlib-Loader prüfte die sauberen875-/5eef-Quellen und lud
deren unveränderte Module. `collect_case` wurde ausschließlich in seiner
Signatur geprüft, **nicht aufgerufen**. Die neue Ablaufsteuerung erhielt reine
Metadaten-Collectorfixtures. Diese bestätigten feste Reihenfolge, identische
Quellübergabe, zulässige Returngleichheit und erhaltenden Abbruch nach Fehler A
ohne B/Retry. Geänderte Policy-/Start-/Budgetfelder, implizite Startwiederverwendung
und geänderte Eingabebytes wurden abgelehnt. Ein Importgate verbot
Runtime-/Native-/Workerimporte; Environment-/Workerfactories hätten beim Aufruf
sofort einen Fehler ausgelöst.

`SOURCE_COMPARISON.json` belegt ausschließlich fünf additive Sourcepfade und
138 identische Foundation-Gitblobrecords. Der alte Sechsphasenvertrag bleibt
unverändert. Die portablen Journale sind ausdrücklich Metadaten, keine
simulierten oder tatsächlichen Gameplaytraces.

**Tatsächlich0 native Frames,0 Toyframes,0 Resets,0 Worker,0 Modelle/Auth und
0 neue Reservierungen/Authority.** Es gab keinen fehlgeschlagenen Testlauf.

## Nächster konkreter Rootschritt und Aussagegrenze

Root prüft den Sourcepin und erstellt separat den kleinen äußeren Adapter:
feste zwei Phasen,8.192 Budget, eigener konsumierbarer Executionclaim, explizite
diagnostische Wiederverwendung im committed kanonischen Ledger, ansonsten
bisherige Prozess-, Closure- und Teilwirkungsabrechnung. Der alte875-Driver
akzeptiert dieses neue Zweifallbinding unverändert nicht. `ROOT_HANDOFF.json`
führt diese Deltas vollständig auf; dieses Paket konstruiert keine Authority.

Erst die spätere Rootausführung und unabhängige Trace-/Returnauswertung können
den engen O08-Befund liefern. Historische Seatbelt-/120s-OS-/Runtime- und
Sechsphasennachweise bleiben ihren Originalquellen zugeordnet. Hier wird
keine neue Sandbox-/Host-/Ladeclosurebehauptung und keine Policy-, Learner-,
Methoden-, Unseen- oder Finalüberlegenheit gemacht.
