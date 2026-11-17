# Kangaroo: lokale Seed-Diagnose

Auf A3.2-Pilotquelle `ee7fe749692107f20bfc4d3956f57666a991fa70` erzeugen die
drei frischen Exploration-Seeds unter beiden vorab erklärten Aktionsfolgen
identische öffentliche Traces. Alle Wiederholungen sind reproduzierbar.
Dieser Befund gilt für die zwölf ausgeführten Fälle und beweist keinen globalen
Determinismus oder die Zulässigkeit eines Episode-Caches.

| Aktionsfolge | Fälle | Frames je Fall | Entscheidungen | Ende | Return |
|---|---:|---:|---:|---|---:|
| NOOP | 6 | 1.416 | 354 | game_over | 0 |
| Feste Bewegung/Fire | 6 | 1.378 | 345 | game_over | 0 |

Tatsächlich verbraucht und vom Broker verrechnet wurden **16.764 native Frames**
bei einer erklärten Grenze von24.576. Die600s-Sicherungsgrenze war nicht bindend.
Der öffentliche Runner und Broker stimmen im Frameaufwand überein. Beide
geschützten Folds haben null Claims; Seeds100001794 und100001795 bleiben
reserviert und unbenutzt. Die Exploration-Seeds sind100001791 bis100001793.
Es gab keine Modellinferenz, Authentifizierungsübernahme oder Finalauswertung.

Vor dem ersten Frame wurden Source, Runtime/Assets/Interpreter, Broker,
Diagnosecode, sechs Capsule-Dateien und Ressourcen gebunden. Main-Reservierung
`1b29fc7` und die gemeinsame Registry lagen vor Ausführung vor. Die echte lokale
CLI-Sandboxprobe nutzte einen frischen privaten Home ohne Anmeldung und verweigerte
Simulator-/Broker-/Privatdatenzugriff. Der Diagnoseclient selbst ist ausdrücklich
vertrauenswürdiger Koordinatorcode über die öffentliche API; er ist kein
unabhängiger Learner und beansprucht keine eigene Sandboxisolation. Die ausgewählte
Runtimeidentität wurde nach Ausführung erneut überprüft.

[summary.json](summary.json) enthält alle Fälle und Vergleiche.
`result.json.gz` ist die verlustlos archivierte vollständige Ausgabe mit den
einzelnen öffentlichen Rowhashes. Ihre unkomprimierten Bytes und alle daraus
abgeleiteten Tracehashes wurden überprüft. Private History, Progressjournal und
vollständige Runtime-Dateiliste bleiben unter dem in der Registry bezeichneten
lokalen Diagnoseverzeichnis erhalten.

Für O07 ist damit der begrenzte Kangaroo-Befund belegt. Weitere Studien benötigen
eine tatsächlich qualifizierte Startvariation im jeweiligen Spielvertrag.
Mehrere gleichartige Seedlabels liefern hier keinen zusätzlichen unabhängigen
Trajektoriennachweis. O08 und O09 bleiben in ihrem weitergehenden Umfang offen.
