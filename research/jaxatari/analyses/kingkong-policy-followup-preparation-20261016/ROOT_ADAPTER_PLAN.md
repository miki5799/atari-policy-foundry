# Enger Rootadapterplan für die zwei O08-Anschlussfälle

Plan vor Rootsourceumsetzung, keine Authority, Reservation oder Ausführung.
Aktueller Clientpin `276f06f2912f2b75162b366d07a514ad3391222d`;
Runtime/Collector bleiben extern5eef, ursprüngliche Rootbasis875.
Die Vorbereitung und Metadatenbelege d915/073 bleiben historische Vorbefunde.

## Feste Frage und Umfang

Nur `original-policy-A` auf100001799, dann `original-policy-B` auf100001800.
Unveränderte vorab gewählte Rep1-Policy gegen das abgeschlossene eingefrorene
Replay desselben diagnostizierten Entwicklungsstarts. Je4.096 native Frames,
zusammen höchstens8.192; natürliche Enden verkürzen, kein Padding/Retry.
Feste120s-Fall-/600s-Seriengrenzen. Guards801/802 bleiben ausschließlich alte
inert konfigurierte reservierte Metadaten; keine neuen Seeds/Guards/Finals.
Gleiche oder schlechtere Policyreturns sind gültig. Keine Policyänderung,
Selektion, Horizonterweiterung, neue unabhängige Starts oder Learnerbehauptung.

## Konkrete Quelldeltas

875 besitzt keine separate `host.py`: `host()` liegt in `driver.py`.
Eine neue isolierte Rootrevision wird additiv erstellt;875,5eef und die138
Foundationdateien bleiben unverändert. Der neue Rootpfad benötigt nur diese
Spezialisierungen, keine allgemeine Harnessintegration:

| Bisheriger875-Ort | Erforderliche Spezialisierung |
| --- | --- |
|`inputs.py`|Eigener Zweifallvertrag/8192-Ceiling und neue Sourceclosure; vorhandene reine Source-/Policy-/Python-/Manifest-/Aliasprüfungen aus der exakt gepinnten875-Basis weiterverwenden, deren globale Konstanten nicht umsetzen.|
|`driver.py:verify_authority()`|Neuen Client-/Rootadapterpin und Byteclosure getrennt binden; neuen Binding-/Reservationvertrag mit expliziter diagnostischer Wiederverwendung prüfen. Sechsphasen-Validator und R/A/B-Seedannahme nicht auf neues Binding anwenden. Config8192 und`storage.profile(8192)` verlangen, aktuelle Foundationfamilie ohne O17/O18/Pi-/Capabilityport beibehalten.|
|`driver.py:host()`|Broker8192, gleicher600s-Deadlinevertrag; festen neuen `kingkong_followup/client.py` statt altem `runner.py` starten. Zusätzlich `--root-base`, `--draft-freeze`, `--macho-manifest` sowie vier alte Referenzartefakte übergeben; beide Arme normaler PolicyProcess.|
|`outer.py:CaseClock`|Nur zwei fest benannte Fälle statt `index>=6` und alter PHASES.120/600, Popen-/PGID-/Kernelidentitätsprüfung, Startupcleanup und bekannte Prozessgruppenabrechnung bleiben bytegleich, soweit keine Parametrierung für diese Namen nötig ist.|
|`driver.py:execute()`|Neuen Clientpreflight mit dessen einmal gelesenen Binding-/Reservationbuffers verwenden. Executionreceipt enthält explizite Referenzresult-SHA und `intentional_start_reuse=true`. Genau einmal claimen, kein Restart/Resume.|
|`driver.py:account()` und terminale Behandlung|8192 statt24576 als reservierte Obergrenze; dieselbe konservative charged/observed/completed/uncertain-Auswertung erst nach bekannter Closure. Fehler, Cleanupfehler und fehlende Resultate erhalten, keine Nullkostenannahme.|

Die bisherigen Freeze03-Dateien bleiben875/5eef zugeordnet. Eine neue kleine
**Sourcebridge** bindet ihren exakten Draft-/Artefakthash plus neuen Rootcode,
neuen Clientcode und alle statischen Inputs. Der neue Driver behauptet keinen
alten875-Driverdateisatz als eigenen. Die aktuelle Manifestprüfung vor/nach Lauf
bleibt erforderlich; daraus folgt kein neuer vollständiger Mach-O-/Hostbeweis.
Kein weiterer vollständiger Scan oder120s-OS-Rerun wird mit diesem Plan beauftragt.

## Verbindliche azyklische Reihenfolge

1. Neue Rootsource committen. Statische Sourcebridge, frische Sechsdateiencapsule,
   Config und Manifest vorbereiten. Sourcebridge enthält keinen späteren
   Authority-, Claim-, Result-, Registry- oder Mainledgerhash.
2. Eigene statische `reservation.json` einfrieren: neue Diagnostic-ID, A/B als
   bewusst wiederverwendete Entwicklung, altes Guard-Ownership nur als Referenz,
  8192, Quellen/Freeze/Referenzresult. **Kein Binding-, Main-, Registry-, Intent-,
   Authority- oder finaler Receipthash** in dieser Reservation.
3. `binding.json` einfrieren. Es bindet die Reservation-SHA, Capsulemanifest-SHA,
   neuen Clientcode, Root875/Client5eef, Policy/Runtime/Freeze und alte Ergebnisse.
   Es enthält ausdrücklich **keinen Mainledger-, Registry-, Authority-, Intent-
   oder Executionreceipthash**. Pfade sind nur fest deklarierte Adressen.
4. Unter dem bestehenden Registrylock einen **eigenen unbenutzten Executionclaim**
   mit intentional reuse eintragen; vorhandene A/B-Verbrauchsbelege bleiben
   unverändert. Keine erneute Seed-/Guardallokation und kein Nextseedwachstum.
   Der Registryeintrag darf Binding-/Reservation-/Source-/Freeze-SHAs binden,
   da die vorigen Dateien keinen Registryhash enthalten. Danach Mainentry
   committen: reserved-unused, ID, Wiederverwendung, Quellen, Reservation,
   Freeze und für den bestehenden Client zusätzlich `binding_sha256`.
   Main enthält keinen späteren Authority-/Executionreceipthash.
5. Separate überprüfte Rootauthority erstellen: exakte statische Inputs,
   Sourcebridge, Binding-/Reservation-/Config-/Capsulemanifest-SHAs, kanonischer
   Maincommit und Ledger-SHA, aktuelle unbenutzte Registryreservierung. Diese
   Authority wird von keiner früher eingefrorenen Datei zurückgehasht.
6. Vor Wirkung: Source-/Input-/Ledger-/Registrygates, dauerhaftes Rootintent,
   Registry-CAS auf consumed-before-attempt mit **Intent-SHA**, dann finaler
   `execution-receipt.json` mit Authority-/Binding-/Reservation-/Intent- und
   post-Claim-Registry-SHA plus Maincommit. Die Registry bindet nicht die SHA
   dieses finalen Receipts. Rawbuffers werden vor Parse gehasht bzw. aus genau
   den gehashten Bytes geparst und beim Wirkungsübergang erneut verglichen.
7. Vollständiger Clientpreflight auf denselben Buffers; erst dann genau ein
   Root-/Hoststart. Die zwei Phasen und beide Policyquellen sind unveränderlich.
   Frozen Main bleibt während dieses Laufs auf dem deklarierten Commit.
8. Nach Lauf/Fehler zuerst Rootresult und konservative Kosten persistieren,
   danach Terminal-CAS mit Rootresult-SHA; Mainterminal erst im eigenen späteren
   Koordinationscommit. Keine eingefrorenen Inputs nachträglich anpassen.

Die gerichtete Hashkette lautet damit:
`Sourcebridge/Capsule/Config → Reservation → Binding → Registryreservierung/Main
→ Authority → Intent → konsumierte Registry → Executionreceipt → Result
→ Terminalregistry → Mainterminal`.
Zusätzliche Rückverweise auf spätere Hashes sind ausgeschlossen. Der gegenwärtige
Client verlangt `Mainentry.binding_sha256`; das ist in dieser Reihenfolge
zyklusfrei und erfordert keinen Common-/Foldport.

## Kleinster lokaler Abnahmeschnitt vor Rootreservation

Sourcevergleich: nur additive Rootadapterdateien, unveränderte138Foundation-
Gitblobs,5eef-Collector/Policy/Worker/Python/Serializer und alte875-Basis.
Eine reine Metadatenprobe prüft neue CaseClocknamen/-zahl und8192-Konfiguration,
erhält einen falschen alten Sechsphasen-/24576-Vertrag als Ablehnung und bindet
Parse-/Hashbytes. Kein Spiel-/Toyframe, Worker, CLI/Auth, echte Registrymutation
oder Authorityanlage gehört zur Sourcevorbereitung. Root prüft den sauberen
Pin und entscheidet über spätere Reservation/Authority/Ausführung getrennt.
