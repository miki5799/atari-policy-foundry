# King Kong: lokale 0-Framevorbereitung

Quellpin `6883c1c491a30c7eeb34bbb5a7503b704cc1d4bc` wurde nach dem Commit separat
qualifiziert. Die feste Sechsphasenorchestrierung funktioniert mit der erhaltenen
chronologisch ersten Rep1policy, echten isolierten Original-/Replayworkern und
dem tatsächlichen öffentlichen Export-, Mailbox-, Broker- und Experimentspfad.
Nur dessen Runtime wurde ausdrücklich durch `PublicToyRuntime` ersetzt.
138 Foundationdateien unter Scaffolds/PolicyProcess/PolicyWorker sind bytegleich
zu `1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc`; die Liste steht im Manifest.

Attempt03 startete sieben echte Seatbeltworker: sechs für den Ablauf und einen
zusätzlichen Replayworker für NOOP-Padding/Reset. Die sechs Toyfälle nutzten je
drei Entscheidungen und insgesamt 72 synthetische Einheiten. Brokerledger und
Client stimmen mit charged/completed/observed=72 und uncertainty=0 überein.
Es gab **0 tatsächliche Spielframes, 0 Native-Resets, 0 Modell-/Providerrequests,
keinen Authimport und keine echten Reservierungen**. Die synthetischen
Budgetfelder behalten ihre produktiven Feldnamen; ihre Werte sind keine
Simulatorframes.

Belegt sind dauerhafte Replaypersistenz vor den Varianten, getrennte und geprüfte
Vorher-/Nachherbeobachtungen, Stop vor Varianten bei R-Resetbruch, Stop nach
fehlender Antwort mit bekanntem Präfix und unsicherem Oberlimit sowie Stop nach
Replaypersistenzfehler. Öffentliche Zusatz-/Privatfelder werden abgelehnt;
veränderte Dependencybytes ändern den Digest. Metadatengates prüfen negative,
boolesche und fehlerhafte Hash-/Horizonwerte. Der Standardaufruf importiert keine
Simulatorimplementation. Tatsächliche A/B-Spielvariation wurde nicht untersucht.

## Erhaltene Fehler und Beweisgrenzen

- Attempt01 (`f9623eb`) scheiterte bereits am ersten Workerstart innerhalb der
  äußeren Toolsandbox. Fall und Qualifikationsfehler sind erhalten; keine
  Toyentscheidung und kein tatsächlicher Frame wurden ausgeführt.
- Attempt02 (`f9623eb`) bestand mit geeignetem äußerem Ausführungskontext und
  tatsächlichen Workern, benutzte jedoch eine direkte Toyschnittstelle. Danach
  zeigte die Prüfung des tatsächlichen Experimentsserializers einen eigenen
  Integrationsfehler: `observation` bezeichnet den Input, `next_observation` den
  Nachzustand. Dieser Befund wurde vor Spielframes in `6883c1c` korrigiert.
  Attempt02 ist deshalb ausschließlich ein früher Worker-/Toybeleg; seine
  damaligen Erfolgsfelder werden nicht als Transportnachweis verwendet.
- Attempt03 (`6883c1c`) prüft den korrigierten echten öffentlichen Transport mit
  synthetischer Runtime. Die öffentlichen Aktions-/Inputechos werden kontrolliert.
  Seine ursprüngliche `QUALIFICATION.json` hat SHA256
  `685cdfc9e25bb9df794fa2fcdfc0634a5c98a87effc1938359e625db5d63a957`.

Das portable [Manifest](evidence/manifest.json) enthält 19 unverändert kopierte
synthetische Resultat-/Journal-/Replay-/Accountingdateien, Quellhashes und die
Foundationvergleiche. SQLite-/Mailboxdateien, lokale Exportconfig und die
historische Policyquelle werden nicht exportiert. Die Qualifikationsdateien
bewahren ihre ursprüngliche vollständige Hashinventur; nicht alle dort genannten
lokalen Dateien gehören zum portablen Ausschnitt. `verify_evidence.py` prüft die
19 kopierten Bytes und die zugehörigen ursprünglichen Hashangaben, ohne Runtime,
Policy oder Simulator zu importieren.

## Reproduktion und nächste Gates

Die getrennte Qualifikation wurde mit dem gepinnten lokalen Python ausgeführt:

```sh
env PYTHONDONTWRITEBYTECODE=1 /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python -B research/jaxatari/diagnostics/kingkong_variation/qualify.py --output .local/jaxatari/diagnostics/kingkong-variation-zero-frame-20261015-03 --policy /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/runs/jaxatari-kingkong-a32-sol61-xhigh-20261006-01/private/frozen/policy.py --python /Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/venv/bin/python
```

Der verwendete reale Python3.12.14-Binarypfad und SHA256 sowie Policyhash stehen
in der Qualifikation. Der äußere Toolsandboxkontext erlaubte beim erfolgreichen
Versuch den tatsächlichen Seatbeltworkerstart. Ein neuer Versuch braucht einen
neuen Ausgabeordner; kein Ergebnis wird überschrieben.

Vor echten Frames muss Root insbesondere den sauberen Diagnosequellpin, die
unveränderte Policy, Capsule/Manifest, Worker/Python, tatsächliche Runtime- und
Ladeabhängigkeiten sowie Hostgrenzen einfrieren, die tatsächliche Ladeabdeckung
und äußere Broker-/Prozesssicherung qualifizieren und R/A/B frisch auf Main und
in der Registry reservieren. Clientjournal/Unsicherheitsoberlimit ersetzen keine
autoritative Brokerabrechnung. Die Rootreceipt-/Ledgergates sind bislang nur
synthetisch qualifiziert. Der maximale spätere Diagnosevertrag beträgt 24.576
native Frames; dieses Budget wurde weder reserviert noch ausgeführt. Kein
O17/O18-Port, kein Pongstart, kein Learner-/Nutzen-/Generalisierungsnachweis.
