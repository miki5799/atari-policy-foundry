# King Kong: relevante Variation unter eingefrorenem Replay

Die einmalige native Sechsphasen-Diagnose ist vollständig. Die unabhängige
Metadatennachrechnung bestätigt **reproduzierbare Referenztraces und relevante
öffentliche Bombenvariation auf A/B** innerhalb des erklärten Horizonts. Das
liefert einen positiven O07-Befund für diesen Vertrag. Es misst noch keinen
Nutzen beobachtungsabhängiger Steuerung.

## Messung und Kosten

Root führte den Lauf auf Client `5eef312` / Rootdriver `8758595` aus. Die
unveränderte, vorab ausgewählte chronologisch erste A3.2-Rep1-Policy hat SHA256
`cea5150c7bb9d703e93fd4ef379796464296ba913a516b63063e30c163c612be`.
Keine beste Replikation wurde nach Score ausgewählt; die bisherigen vollständigen
Learnerkohorten bleiben unverändert.

| Phase | Start | Entscheidungen | Native Frames | Bounded raw return | Ende |
| --- | ---: | ---: | ---: | ---: | --- |
| Originalpolicy R |100001798|1.024|4.096|475|Horizont|
| Originalpolicy R nach Reset |100001798|1.024|4.096|475|Horizont|
| Eingefrorenes Replay R |100001798|1.024|4.096|475|Horizont|
| Replay A |100001799|1.024|4.096|0|Horizont|
| Wiederholung Replay A |100001799|1.024|4.096|0|Horizont|
| Replay B |100001800|1.024|4.096|50|Horizont|

Alle sechs Enden sind `terminated=false`, `truncated=true`,
`termination_reason=decision_guard` am exakt vollständigen Horizont. Es sind
gültige Returns bis 4.096 nativen Frames, keine natürlichen Episodenreturns und
keine Finals. Kein Fall fehlt; Cleanup-/Journalfehler sind leer.

Die nachgerechnete Summe beträgt **24.576 native Frames** und 6.144 Entscheidungen.
Roots separat aufbewahrtes `ROOT_RESULT.json` nennt dieselben charged/observed/
completed Frames, 6.144 Ledgerreservierungszeilen, 0 unsichere Frames, erfolgreiche
Closure-/Postidentityprüfung und 124,972 Sekunden äußere Laufzeit. Der Analyzer
gleicht 12.313 öffentliche Journalrecords mit Inputs, Aktionen, Responses,
Kosten und den sechs Fallzusammenfassungen ab. Die private Datenbank und der
kanonische Terminaleintrag werden weiterhin durch Root geprüft; der Analyzer
ersetzt diese Autorität nicht. Schutzstarts `100001801/802` kommen in keinem
Fall vor. Es gab keinen neuen Learner, Modell-/Providerrequest oder Authimport.

## Reproduktion und erste Unterschiede

Die drei R-Traces sind einschließlich Aktionen, Rewards, Endklassen, Kosten und
kanonischen öffentlichen Beobachtungen exakt gleich, SHA256
`a694446f78d10779ca473e70fad5d7fd3f8af525271ea14ff32b2e230eb9e32b`.
Die A-Wiederholung ist ebenso exakt, SHA256
`d4d6fcd1df1ea9d66f80fbffc90ead37297e482793f2e5efcbda1bbc0652dee8`.
Auch die ursprüngliche öffentliche Objektreihenfolge stimmt in diesen
Wiederholungen überein. B ist nur einmal ausgeführt, SHA256
`53a9ea2b99a9c94a9809bd5c24a2d4e26fc4800a829334b070c5aec429db20fd`.

Die Referenzfolge wurde vor allen Replayarmen dauerhaft gespeichert. Alle
Replayarme führen tatsächlich dieselben 1.024 Aktionen aus; verglichen werden
jeweils 1.025 öffentliche Beobachtungen. Weil die Referenz den ganzen Horizont
erreicht, wird hier kein Padding verbraucht. Das festgelegte NOOP-Padding wird
nicht als in diesem nativen Lauf aktiv geprüfter Mechanismus ausgegeben.

| Nachgerechneter Befund | R gegen A | R gegen B |
| --- | ---: | ---: |
| Erste öffentliche Abweichung |Beobachtung90: nur Princess|Beobachtung90: nur Princess|
| Erste Bomb/MagicBomb-Boxabweichung |152|152|
| Erster vorab relevanter Bombenunterschied samt gemeinsamem Nachzustand |336|352|
| Gemeinsame nächste ausgeführte Aktion |NOOP0|NOOP0|
| Variante mit eigenem Wiederholungsfall |ja|nein|

Beobachtung0 ist der Reset; Beobachtung336 folgt hier auf 1.344 native Frames,
352 auf 1.408. In beiden ersten relevanten Varianten liegt eine Bombbox
`(76,174,8,14)` gegenüber Player `(80,212,5,16)`: Rechteckabstand `dx=0, dy=24`.
Die jeweilige R-Beobachtung hat keine Bombe in diesem Nahbereich. Eine weitere
öffentliche Beobachtung nach identischer Aktion liegt vor. Damit ist der
vorab bestimmte inklusive Grenzwert `dx<=40, dy<=24` erfüllt; es wurde keine
Schwelle nachträglich verschoben. Die gleiche erste Nahgeometrie an zwei
verschiedenen Zeitpunkten wird nicht als zwei unabhängige Bedrohungsstichproben
gezählt. Der Indikator belegt Exposition, keine Kollision oder notwendige Reaktion.

Die Returnunterschiede 475/0/50 zeigen unterschiedliche Folgen derselben
Aktionsfolge unter den erklärten Starts. Ein Closed-loop-Vorteil folgt daraus
nicht: Die Originalpolicy wurde auf A/B noch nicht ausgeführt.

## Konsequenzen für den Entwicklungsplan

`PLAN_IMPACT.json` prüft alle 27 Punkte gegen den gelesenen Originalplan und
Roots Statussnapshot; es ändert keine kanonischen Statusdaten. Die neue Evidenz
betrifft vor allem:

- **O07:** Abschluss im erklärten untersuchten Spielumfang ist nach
  Rootabnahme belegbar. King Kong variiert relevant; der vorhandene begrenzte
  Kangaroo-Identitätsbefund und die Seaquest-Evidenz ihrer alten Familie bleiben
  mit ihren ursprünglichen Grenzen erhalten. Keine Aussage über alle Spiele,
  späteren Phasen oder globale Deterministik.
- **O27:** Die konkrete Entscheidungsmatrix wählt **King Kong als Kernspiel**
  für den internen Journal-/Komponentenpilot und eine getrennte O08-Frage.
  **Pong ist die ausgewählte Erweiterung** für kontrollierte reaktive Starts.
  Donkey Kong bleibt optional für Learnerstreuung auch bei deterministischen
  Starts. Weitere Spiele erhalten konkrete Zurückstellungs-/Revisionsgründe.
  Damit ist die Planungsentscheidung bei Übernahme der Matrix erfüllbar; eine
  globale Benchmark oder zusätzliche vorsorgliche Runs sind dafür nicht nötig.
- **O24:** Bleibt offen für die ausgewählte zusätzliche Pong-Anbindung samt
  Export-/Aktions-/Sensorqualifikation. Dieser King-Kong-Lauf ersetzt sie und
  einen später separat beauftragten Lernlauf nicht.
- **O08:** Bleibt offen. Der nächste kleinste passende lokale Vergleich wären
  höchstens 8.192 zusätzliche native Frames für die unveränderte Originalpolicy
  auf den bereits als Entwicklung diagnostizierten A/B, gepaart zu den
  eingefrorenen Replayfällen. Der alte Entwurf sieht diesen Schritt vor; er
  benötigt einen eigenen Freeze-/Budget-/Rootvertrag und ausdrücklich
  deklarierte Startwiederverwendung. A/B werden keine unberührten Finals.

Alle übrigen Abschlussurteile bleiben durch diesen Lauf unverändert. Vor allem
O01/O02/O13/O15/O17/O20 werden weder durch Replays noch durch normale Terminal-
Closure geschlossen. O20 und unabhängige Modelllearner bleiben nutzerseitig
zurückgestellt. Keine automatische Verlängerung, Wiederholung, Seed- oder
Policyänderung wird ausgelöst.

## Auswertungshistorie und reproduzierbare Evidenz

Quelle `cef8000` bestand ihre synthetischen Metadatenfälle. Ihr erster
Read-only-Aufruf auf die echten Rohdaten scheiterte dennoch an einem
Analyzerfehler: `common_executed_actions` ist ein neues Auswertungsfeld, das
der alte Producer nicht speichert. Der Fehler ist in
`evidence/analysis-01-analyzer-error.json` erhalten, nicht als ungültiges
Gameplay interpretiert.

Die enge Quelle `95fd2d9` vergleicht explizit die ursprünglichen sieben
Producerfelder und berechnet Zusatzfelder separat. Der synthetische Fall
verwendet nun genau dieses alte Format; Grenzabstände, Princess-only-/letzte
Beobachtung, falscher Tracehash, ungleiche ausgeführte Aktionen und ein
verlorener Reply mit erhaltenen 4 möglichen Frames sind geprüft. Ein einziger
korrigierter Read-only-Aufruf auf **dieselben unveränderten Rawbytes** bestand.
Das ist keine zweite Gameplayausführung. Beide Quellen, Qualifikationen und
Auswertungsergebnisse bleiben getrennt zugeordnet.

`analysis.json`, `RAW_MANIFEST.json`, `SOURCE_COMPARISON.json` und die originalen
verlustfrei komprimierten öffentlichen Rohdaten erlauben die Nachprüfung ohne
Runtime. Result und Journal umfassen unkomprimiert 46.108.709 bzw. 70.669.525
Bytes; ihre gzip-Dateien zusammen knapp1,2MB. `verify_evidence.py` prüft nur
gespeicherte Bytes/Hashes und wiederholt weder die Analyse noch Spielaktionen.
Dieser Researchblock selbst verbrauchte **0 native/Toyframes, 0 Resets,
0 Worker, 0 Reservierungen und 0 Auth-/Providerzugriffe**.
