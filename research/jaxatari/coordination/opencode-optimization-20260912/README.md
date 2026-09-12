# OpenCode-Optimierung: zwei Kontextvarianten und drei Modelle

Vier Learner der ersten Welle starteten am 12. September 2026 um 23:52 MESZ:
Sol/full, Sol/compact, Terra/compact und Luna/compact. Je xhigh, zwei Stunden,
eine Million Lernframes. Alle acht Kapseln sind vorab eingefroren und bis auf
später eingefügte Startzeiten identisch, mit leerer Memory und ohne Startpolicy.

Die vier Wiederholungen sind für frühestens 13. September, 02:52 MESZ eingeplant.
Eine aktive Thread-Automation prüft alle 30 Minuten und startet Welle2 erst nach
vollständigem Ende von Welle1. Höchstens acht Runs, keine Ersatzläufe oder
Anpassungen der zweiten Welle anhand erster Ergebnisse.

[Vorabvertrag](contract.json), [Frischeprüfung](freshness.json),
[Start und Zeitplan](launches-wave1.json), [Startaudit](startup-audit.json).
Innerhalb jeder Welle werden vier Policies auf demselben vorab gemeinsam
reservierten 20-Seed-Panel verglichen; zwei disjunkte Panels zwischen Wellen.
Es gibt zwei unabhängige Learner pro Bedingung, nicht 40 unabhängige Learner.

Die neue Implementierung liegt ausschließlich auf
`opencode-scaffold-optimization-20260912`: Quelle b420e2b, Export-/Runtimefreeze
a45498c. Die bisherigen drei Implementierungen bleiben unverändert.
[Implementierung und Diagnosebericht](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees/opencode-scaffold-optimization-20260912/research/jaxatari/optimization-20260912/README.md).

Bereits technisch gemessen: In fünf synthetischen, verworfenen OAuth-Sitzungen
mit insgesamt 25 Requests gab es bei dynamischem Systemprompt null Cachetreffer;
mit stabilem Systemprompt und Kontext an gespeicherten Tool-Ergebnissen dagegen
Treffer bei Sol, Terra und Luna. Sol: ungecachter Input 29826 (alt), 15948
(stabil/full), 11917 (stabil/compact). Diese kurzen Diagnosen messen weder
Spielqualität noch allgemeine Kostenvorteile. 70 Python-Vertragstests inklusive
fünf echter OS-Tests, 14 Brückentests, drei JS-Suiten und die realen
Transport-/Modellprüfungen bestanden. Keine diagnostischen Spielframes.

Diese Dokumente sind Koordinatorwissen und dürfen nicht in Lernkapseln gelangen.
Nach beiden Wellen werden Spielqualität, Annahmestatus, Fehler/Zensierungen,
Frames/Zeit, Token-/Cacheaufwand und Toolnutzung getrennt bewertet. Die geplante
Wiederholungszahl bleibt explorativ. Noch keine finalen Ergebnisse dieser Studie.
