# DQN-, PPO-, Human- und Random-Zuordnung

DQN57=Wang2016, PPO49=Schulman2017, Human/Random57=DeepMind/Agent57. DonkeyKong und KingKong verwenden ausdrücklich markierte Paper-Fallbacks. Fehlend bedeutet: in den recherchierten Quellen kein passender Wert; kein Nachweis weltweiter Nichtexistenz.

| Spiel | Random | Human | DQN | PPO | DQN HNS % | PPO HNS % | Hinweis |
|---|---:|---:|---:|---:|---:|---:|---|
| alien | 227.8 | 7,127.7 | 1,620 | 1,850.3 | 20.18 | 23.51 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| asterix | 210 | 8,503.3 | 4,359 | 4,532.5 | 50.03 | 52.12 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| asteroids | 719.1 | 47,388.7 | 1,364.5 | 2,097.5 | 1.38 | 2.95 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| atlantis | 12,850 | 29,028.1 | 279,987 | 2,311,815 | 1,651.23 | 14,210.35 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| bankheist | 14.2 | 753.1 | 455 | 1,280.6 | 59.66 | 171.39 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| bankheist_no_portals | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| berzerk | 123.7 | 2,630.4 | 585.6 | n.v. | 18.43 | n.v. | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| blackjack | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| bowling | 23.1 | 160.7 | 50.4 | 40.1 | 19.84 | 12.35 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| boxing | 0.1 | 12.1 | 88 | 94.6 | 732.5 | 787.5 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| breakout | 1.7 | 30.5 | 385.5 | 274.8 | 1,332.64 | 948.26 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| centipede | 2,090.9 | 12,017 | 4,657.7 | 4,386.4 | 25.86 | 23.13 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| choppercommand | 811 | 7,387.8 | 6,126 | 3,516.3 | 80.81 | 41.13 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| donkeykong | n.v. | 7,320 | 253.3 | 2,080 | n.v. | n.v. | Nur BlendRL Table3 p24; DonkeyKong modifiziert/first stage. Random fehlt; kein berechnetes HNS. |
| enduro | 0 | 860.5 | 729 | 758.3 | 84.72 | 88.12 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| fishingderby | -91.7 | -38.7 | -4.9 | 17.8 | 163.77 | 206.6 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| flagcapture | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| freeway | 0 | 29.6 | 30.8 | 32.5 | 104.05 | 109.8 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| frostbite | 65.2 | 4,334.7 | 797.4 | 314.2 | 17.15 | 5.83 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| galaxian | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| hangman | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| haunted_house | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| human_cannonball | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| kangaroo | 52 | 3,035 | 7,259 | 9,928.7 | 241.6 | 331.1 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| kingkong | n.v. | n.v. | 1,638.5 | 1,250 | n.v. | n.v. | Nur ESBM Table2 p10; JAXAtari first-level Adapter. Kein Human/Random-Paar. |
| klax | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| lasergates | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| namethisgame | 2,292.3 | 8,049 | 8,207.8 | 6,254.9 | 102.76 | 68.83 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| phoenix | 761.4 | 7,242.6 | 8,485.2 | n.v. | 119.17 | n.v. | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| pong | -20.7 | 14.6 | 19.5 | 20.7 | 113.88 | 117.28 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| riverraid | 1,338.5 | 17,118 | 7,377.6 | 8,393.6 | 38.27 | 44.71 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| seaquest | 68.4 | 42,054.7 | 5,860.6 | 1,204.5 | 13.8 | 2.71 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| sir_lancelot | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| skiing | -17,098.1 | -4,336.9 | -13,062.3 | n.v. | 31.63 | n.v. | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| slotmachine | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| spaceinvaders | 148 | 1,668.7 | 1,692.3 | 942.5 | 101.55 | 52.25 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| spacewar | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| surround | -10 | 6.5 | -5.6 | n.v. | 26.67 | n.v. | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| tennis | -23.8 | -8.3 | 12.2 | -14.8 | 232.26 | 58.06 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| tetris | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| timepilot | 3,568 | 5,229.2 | 4,870 | 4,342 | 78.38 | 46.59 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| tron | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| turmoil | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| videocheckers | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| videocube | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
| videopinball | 16,256.9 | 17,667.9 | 196,760.4 | 37,389 | 12,792.59 | 1,497.67 | DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll. |
| wordzapper | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden. |
