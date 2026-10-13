# Ms. Pac-Man – bestätigte Befunde und finale Auswahl

## Öffentliche Dynamik

- Reset seed 0 zeigt Player `(75,101)`, Score 0, `Lives=2`, 236 sichtbare
  Pellets und vier normale Geister (`inspect_obs.py`). `Lives` zählt damit
  Reserveleben; die Episode läuft nach dem Wechsel 1→0 weiter.
- Gepufferte Richtungen sind bestätigt (`probe_motion.py`): konstantes LEFT
  bewegt den Player meist um 4 px/Decision und liefert entlang der Startreihe
  abwechselnd 0/10 Reward. Ein früh angefordertes UP läuft zunächst weiter nach
  links und biegt erst bei `(53,101)` nach oben ab; DOWN biegt bei `(61,101)`
  ab. Acht Pixel Turn-Lookahead waren in vollständigen Episoden besser als zwölf.
- Die beobachteten Wall-Rechtecke sind als Navigationsnäherung brauchbar:
  10×10-Player-Rechteck, ungerades 2-px-Gitter, Kantenberührung erlaubt. Dies ist
  eine empirische Näherung, keine behauptete Kollisionsgeometrie.
- Geisterketten sind bestätigt. In `v26.json`, seed 6, History
  `0e1bf9b65f385e8c17d4884d4554f98e`, traten Rewards 200/400/800/1600 bei
  Decisions 348/352/358/389 auf. WhiteGhost wird vorsichtshalber als bald wieder
  gefährlich behandelt; aggressives Verfolgen bis 75 px verschlechterte den
  8-Seed-Mittelwert (`v13.json`).

## Policy-Experimente

- Früher spielender Pathfinder `v1.json`: Returns 6550/2430 auf seeds 0/1.
  Todesfenster zeigten als Limit nicht Stillstand, sondern zu spätes Umplanen in
  Geisterkorridoren (`dump_deaths.py`).
- Kurzfristige adversarielle Ghost-Reachability ist nützlich: Abschalten ergab
  Mittel 3303.75 (`v7.json`), die entsprechende aktive Konfiguration mit
  Power-Gewicht 70 Mittel 3645 (`v5.json`). Nur lineare Ghost-Fortsetzung war
  widerlegt (Mittel 2681.25, `v8.json`).
- Sichtbare PowerPellets gezielt zu gewichten ist bestätigt. Gewicht 50:
  Mittel 3231.25 (`v10.json`); 70: 3645 (`v5.json`); 80: **4013.75**
  (`v26.json`); 120 übersteuerte mit 2638.75 (`v6.json`). PowerPellets trotz
  Blink-Off dauerhaft im Gedächtnis zu halten war widerlegt (Mittel 2293.75,
  `v24.json`), vermutlich wegen Überbindung an veraltete Ziele.
- Zusätzliche Varianten waren schlechter: Food-Gefahrenfilter abschalten
  3380 (`v19.json`), stärkere Fruit-Umleitung 3025 (`v18.json`), 12-px
  Turn-Lookahead 2546.25 (`v23.json`).

## Finale Evidenz und Fortschritt

- Gewählt ist die exakt wiederhergestellte `v26`-Policy: seeds 0..7 Returns
  `[3880,3990,1670,5860,2360,3690,5270,5390]`, Mittel 4013.75; alle Episoden
  endeten nativ, keine Guard-Zensierung. Datei `v26.json` enthält die History-
  Handles.
- Separates Fortschrittsziel: seed 3 zeigt bei Decision 896 einen Wechsel auf
  eine volle neue Pelletanzeige/Startposition bei fortlaufendem Score 3000 und
  danach Strawberry-Objekte statt der ersten Cherry-Phase
  (`158fd5cd41272a61f595eabc9f0c2219`). Das ist starke öffentliche Evidenz für
  **mindestens eine erste Maze-/Level-Fortschaltung in 1/8 Episoden**. Wegen der
  ausdrücklich unvollständigen Beobachtung wird die vorher sichtbare
  Pelletanzahl 87 nicht als Gegenbeweis interpretiert.
- Kein Lauf erreichte 10.000 Punkte; das Bonusleben aus dem Manual blieb daher
  ungeprüft. Maximal bestätigter vollständiger Return ist 5860 (seed 3).
