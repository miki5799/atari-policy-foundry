# Entwicklungsbericht 002 — 14. Oktober 2026

Die Umsetzung bleibt aktiv. Im [Statusregister](../status.json) sind alle27 Ziele
enthalten; acht sind innerhalb ihres erklärten Umfangs verifiziert. Die neue
lokale Diagnose verbrauchte16.764 native Frames, keine Learner-Lernframes und
keine echten Modellaufrufe. Fünf neue Seeds wurden vorab reserviert: drei für
die Diagnose, zwei für weiterhin unbenutzte geschützte Folds. Der Nutzer hat
1M Lernframes pro Learner-Run als Obergrenze und vorerst lokale Tests bestimmt.
Der100K-Pilot und seine getrennten Finals bleiben vorbereitet und unausgeführt.

## Ergebnisse des Teams

| Verantwortung | Versionierter Stand | Beleg und verbleibende Grenze |
|---|---|---|
| Infrastruktur | Sessionquelle `8b1db20`, bereinigte Evidenz `c75ee1f` | Echte CLI0.160 nach abgeschlossener Dokumentlektüre mit SIGKILL beendet; `exec resume` nimmt dieselbe UUID und den vollständigen Vierdokument-Tooloutput auf. Drei lokale Requests an einen synthetischen Modellrecord, kein Account oder Provider. Session-, Source-, Modell-, Effort-, Profil- und Capsule-Drift werden abgewiesen. Gemeinsame Broker-/Budget-/Fold-Recovery ist noch offen. |
| Betrieb/Pi | `16fa0bd` auf eigenem Pi-Branch | Tatsächlicher SDK1.0.2-Lebenszyklus, serielle Tools, frischer Kontext, Persistenz, Abbruch, OS-Sandbox, Brokerparität über synthetische Runtime und Policyfreeze geprüft. Neue Closure bindet neun Adapter-/Gatequellen vor Reservierung, am Start und im Child. Reale Quellenbyte-Drift wird abgewiesen. Produktive Account-/Request- und Fehlerintegration sowie unabhängiger Vergleich fehlen. |
| Forschung | `a133890` und enge Korrektur `5dafebd`; Koordination `07d1f41` und `9ca5a91` | Ausführbare Replay-, Cache- und Fähigkeitenbausteine, ohne vorinstallierte Spielkenntnis. Replay wird vor Teststarts eingefroren und benutzt in beiden Armen denselben isolierten Worker samt explizitem Python-Pin. Cache verlangt vollständige native Start-/RNG- und Policyqualifikation; unvollständige Horizonte sind ungültig. Nutzen und produktive Integration sind nicht durch Toytests belegt. |
| Betrieb/Recovery | `bd57d12` | Settlementsequenz wird zusammen mit Nativezustand, History und Receipt eingefroren. Drei ausführbare Gegenfälle trennen checkpointed, beobachtete, öffentliche und unklare Arbeit; 15 gezielte Prüfungen, null Spielframes. Fehlende Effekte werden nicht erneut ausgeführt oder als wiederhergestellt gezählt. Der gemeinsame Wiederanlauf mit CLI und Folds bleibt zu prüfen. |
| Koordination | Diagnosequelle `d3adc6b`, Reservierung `1b29fc7`, Literatur `baa53ea` | Tatsächliche Public-API-Diagnose mit eingefrorenen Identitäten und Main-Ledger; alle Fälle und Kosten erhalten. Agent57- und EfficientZero-Originaltabellen visuell geprüft. Inventar jetzt79 erhaltene Rohreturnzeilen und29 geprüfte Primärquellenwerte in sieben Quellen; unterschiedliche Fassungen und Protokolle bleiben getrennt. |

## Was die Seed-Diagnose zeigt

Kangaroo liefert für beide festgelegten Aktionsfolgen je nur eine öffentliche
Trajektorie über die drei neuen Seeds; jede Wiederholung stimmt exakt überein.
NOOP endet nach1.416 Frames, Bewegung/Fire nach1.378, jeweils mit Return0 und
natürlichem Game-over. Alle zwölf Fälle wurden ausgewertet. Öffentliche und
Broker-Abrechnung stimmen bei16.764 Frames überein; keine geschützten Foldclaims.
[Vertrag, Auswertung und Grenzen](../diagnostics/kangaroo-seed/RESULT.md) sind
erhalten. Endliche Tracegleichheit ist kein vollständiger Determinismusbeweis.
Eine Replay-Generaliserung oder ein Cache-Hit darf daraus noch nicht abgeleitet
werden. Der Befund begründet weitere Variationstests für die gewählte Studienfrage.

## Kritische Bewertung und Anerkennung

**Infrastruktur:** Der tatsächliche Hardkill/Resume geht über bloße Persistenz-
oder Pausebehauptungen hinaus. Anerkennung für den nativen Sessionnachweis und
die klare Einschränkung auf eine abgeschlossene Toolgrenze. Der Agent fand zudem
drei konkrete Root-Lücken: ungetrackter Runner trotz sauberem Status, Importfehler
nach Claim außerhalb der Fehlerpersistenz und geerbter Home in der OS-Probe.
Root korrigierte diese vor der Reservierung. Das ist wirksame gegenseitige Reviewarbeit.

**Betrieb:** Die Pi-Prüfungen treffen echte SDK-/OS-/Brokergrenzen. Root fand
jedoch, dass SDK-/Node-Pins den Adaptercode noch nicht an den konkreten Export
banden. Der Agent schloss dies mit einer engen Closure und tatsächlichen
Driftfällen. Anerkennung für die schnelle sachliche Korrektur. Ein weiterer
Root-Gegenfall zeigte falsche Completed-Zähler nach einem Crash zwischen
Budgetsettlement und Native-/Historycheckpoint. `bd57d12` behebt diese konkrete
Lücke: synthetisch beobachtete4 Frames bleiben nach Verlust des Effektcheckpoints
als unklar erhalten, completed und öffentliche History stehen auf0. Das ist ein
ehrlicherer Wiederanlaufvertrag; erhaltene unklare Kosten beweisen weiterhin kein
verlustfreies Restbudget. Den gemeinsamen Ablauf muss die Integration noch zeigen.

**Forschung:** Die Werkzeuge erhalten unabhängige Discoverygrenzen und trennen
synthetische Konformität von wissenschaftlicher Wirkung. Root verlangte engere
operative Capsule-Verzeichnisse, echte Hashprüfung und vollständige Cache-Horizonte.
Der Agent korrigierte diese und fand anschließend selbst den fehlenden expliziten
Python-Pin im historischen Policyworker. Anerkennung für diese Quellenarbeit;
anschließend zählen tatsächliche Controller-/Fähigkeitsnachweise, keine Helfertestmenge.

**Root:** Der Diagnoseclient ist Koordinatorcode, keine unabhängige Discovery.
Seine tatsächliche Abrechnung, alle zwölf Traces und die unbenutzten Schutzseeds
sind nachvollziehbar. Die Literaturprüfung zeigte zusätzlich eine wichtige
Budgetgrenze: das veröffentlichte Atari100K-Protokoll von EfficientZero zählt100K
Aktionen beziehungsweise400K native Frames. Unser100K-Frame-Pilot ist nicht
dieselbe Datenmenge. Ein universeller Höchstwert bleibt unbelegt.

## Nächster Arbeitsblock

Infrastruktur und Betrieb integrieren Session, Broker, Budget, Folds, History und
Mailbox in einer eigenen A3.2-Revision. Ein synthetischer gemeinsamer Prozessverlust
prüft committed Replay und ausdrücklich erhaltene Unsicherheit getrennt; kein
automatisches Wiederholen eines unklaren Effekts. Forschung bearbeitet die alte
Seaquest-Policy auf ihrer erklärten Reparaturbasis und dokumentiert konkrete
Runtime-/Sensorunterschiede. Lokale Controllerprüfungen erhalten eigene Verträge,
Freeze und Reservierungen vor jedem Frame.

Für weitere Methodenvergleiche folgen relevante Variation, fertige Isolation/
Startgates und ein vollständig eingefrorener gemeinsamer Studienvertrag.
Echte Provider- und unabhängige Learnernachweise bleiben gemäß Nutzerentscheidung
zurückgestellt. Vorbereitete oder zurückgestellte Ziele gelten nicht als abgeschlossen;
O11 und O16 sind als Start-/Versionsanforderungen scoped verifiziert, O20 und
die empirischen Vergleichsziele bleiben offen.
