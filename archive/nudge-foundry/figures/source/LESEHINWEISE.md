# Atari: Methoden und Ergebnisse

Sechs Figuren, Stand 7. September 2026. Die PNG-Dateien haben jeweils 3.200 × 1.800 Pixel. Im PowerPoint-Figurensatz sind Diagramme, Beschriftungen, Datenmarkierungen und Charts editierbar; Spielbilder sind eingebettete Rasteraufnahmen. Vollständige Quellen und Interpretationsgrenzen stehen in den jeweiligen Foliennotizen.

## Figuren

1. **Objekte und Weltmodell.** Echte Venture-Aufnahme, öffentliche Objekte derselben Beobachtung und die im vorhandenen Warden-Code gespeicherte Hallenkarte. Zwei zusätzliche Bildpaare unterscheiden einen Startfreeze von Wandkontakt. Der Freeze ist ausdrücklich keine rekonstruierte Todesanimation.
2. **Kangaroos Entdeckungsgeschichte.** Historisches Fehlerereignis aus dem Journal, finale Schlagkonstanten, erfolgreiche Demonstrationsbilder und kumulative Entwicklungs-IQMs. Die Balken sind keine isolierten Ablationen. Das Distanzband ist eine Policykonstante, keine empirische Erfolgs-Heatmap. Für eine vollständige Heatmap fehlen archivierte Probe-Einzelwerte.
3. **Policy und Verhalten.** Tatsächliche Aktionen, Objektabstände, interner Zähler und Rewards der unveränderten router-v1-Policy. Der Codeauszug zeigt die Erholungsphase. Angeforderte Aktionen können durch Sticky Actions verändert werden. Objektabstände sind keine garantierten Kollisionsabstände.
4. **Lokale Reparatur, globaler Schaden.** Die dokumentierte Frostbite-Reparatur reduziert Ertrinkungsfälle von 20 auf 5, verschlechtert aber den Return um 2.567 Punkte pro Seed. Die Erklärung des fehlenden Fluchtwegs ist schematisch. Der historische Fehlertrace und gepaarte Einzel-Returns sind nicht vorhanden; es werden keine solchen Daten erfunden.
5. **Asterix: gepaarter Vergleich.** Alle 20 unveränderten Rohdatenpaare aus dem Held-out-Vergleich P0/P3. Das Koordinatenbeispiel links ist idealisiert. Der Gesamteffekt umfasst außerdem korrigierte vertikale Relationen und Pickup-Abdeckung, nicht nur das gezeigte Nähe-Prädikat.
6. **Leistung, Kompetenz und Robustheit.** Je 20 vorhandene Held-out-Ergebnisse für sechs eingefrorene Policies. Die sechs Achsen haben unterschiedliche Skalen; die Grafik ist keine spielübergreifende Rangliste. Montezuma zeigt starke erfolgreiche Seeds unter Sticky Actions, während die Breite der Robustheit offen bleibt. Dargestellt ist robust_route vom 1. September, kein späterer Entwicklungsstand.

## Herkunft der Spielbilder

Die Aufnahmen entstanden am 7. September 2026 auf dem bekannten Entwicklungsseed 0, mit Frameskip 4 und Sticky-Wahrscheinlichkeit 0,25. Sie illustrieren Verhalten und dienen nicht als neue Leistungsbewertung.

- Venture: Ein vorgeschriebener Demonstrationsdriver hält zunächst RIGHT und dann UP. Die Karte stammt aus dem vorhandenen Warden-Programm. Der Driver ist nicht warden-v1.
- Kangaroo: Die verwendete Datei ist byte-identisch mit dem eingefrorenen router-v1-Artefakt. SHA-256: `19ce99093bd0cdd09164c7aab09cc5310264d56d364dfc3d9713b154e185d930`.
- Keine Policy wurde verändert. Keine neuen Held-out-Panels wurden geöffnet. RGB-Aufnahmen ändern das objektbasierte Ausführungsregime nicht.

Historische Messungen stammen aus dem NUDGE-Repo, dem Claude-Repo `seaquest_counterexample_distillation` und den zugehörigen Mirror-Artefakten. Die Privileged-Diagnostik des Scaffolds bleibt von der clone-freien Ausführung der berichteten Policies getrennt.
