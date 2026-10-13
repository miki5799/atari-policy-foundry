# Learning report

Die finale Policy konstruiert ausschließlich aus den öffentlichen Wall-Boxen
ein feines Navigationsgitter. Multi-Source-Dijkstra führt zu Pellets, sichtbaren
PowerPellets und zeitweise Fruit/BlueGhost-Zielen. Normale Geister erzeugen
distanzabhängige Routenkosten; ihre beobachtete Bewegungsrichtung speist außerdem
eine 18-Schritt-Reachability-Prüfung, die mögliche kurzfristige Interceptions
verwirft. Richtungswechsel werden bis zu acht Pixel vor der nächsten Abzweigung
angefordert, passend zum experimentell beobachteten Turn-Buffer.

Die ausgewählte Variante ist `v26`: PowerPellet-Priorität 80, BlueGhost-Verfolgung
nur unter 45 px, WhiteGhost als auslaufende Gefahr, 23-px-Filter für gewöhnliche
Food-Ziele neben Geistern und Korridor-Momentum gegen nutzlose Umkehrungen. Auf
allen acht Development-Seeds erzielte sie 4013.75 mittleren vollständigen Return
(Minimum 1670, Maximum 5860). Seed 3 lieferte zusätzlich Evidenz für den Übergang
in die Strawberry-/zweite Boardphase. Weitere Details und widerlegte Varianten
stehen in `MEMORY.md`.
