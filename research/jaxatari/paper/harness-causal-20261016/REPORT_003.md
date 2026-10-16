# Forschungsbericht 003 — Komponentenvergleich und echter Generierungsabschluss

17. Oktober 2026. **Ein echter nativer Generierungs-/Artefaktpfad ist im eng begrenzten Diagnosetest belegt; der wissenschaftliche Vergleich steht weiterhin aus.** Die ausdrückliche Nutzerfreigabe wurde für genau die vorbereitete Nicht-Gameplay-Diagnose verwendet. Keine Wiederholung, Spiele, Frames, Panels oder Reservierungen.

## Wissenschaftlicher Stand

Der neue Vorschlag verwendet dieselben zwölf Suchläufe zielgenauer: **vier randomisierte S/B/R-Blöcke**, je vier Versuchsplätze, gemeinsame A/V/F-Panels innerhalb des Blocks. Primär explorativ R−B für das definierte eigene A-Informationspaket; R−S für das Gesamtpaket und B−S für blinde serielle Codekontinuität. Maximal 1,2M Vorfinal- plus 19,2M Finalframes = **20,4M**. Optionales Z umfasst nun vier S-Erstkandidaten, maximal 6,4M zusätzliche Frames, insgesamt 26,8M; gesondert zu entscheiden.

Vier statt sechs gepaarte Beobachtungen je Kontrast vermindern Präzision. Kein Bestätigungs-/Power- oder Tokenfairnessclaim. 5K ist Bestandteil der frühen Suchmethode, kein validierter optimaler Selektor. Positive Scores sind keine Fortsetzungsvoraussetzung; negative oder unsichere Ergebnisse begrenzen zunächst dieses Regime. Gedächtnis bleibt getrennt, die empirische Brücke zum autonomen Harness offen. Die historischen S/R-Entwürfe bleiben unverändert; die S/B/R-Alternative ist keine Ausführungsfreigabe.

## Angenommene Einzeldiagnose

Root hat Originalreceipt, native Capture, Finalantwort und den versiegelten Ergebnisbericht gelesen und **`bounded_diagnosis_completed`** akzeptiert. Genau ein nativer Generierungslauf: natürlicher Exit 0 nach 4,6623 s, ein gestarteter/abgeschlossener Turn, vollständiger Drain, 1.042 stdout- und null stderr-Bytes. Kein beobachtetes Toolitem, kein Stop erforderlich. Striktes JSON lieferte unverändert 40 UTF-8-Bytes Pythonquelle; Syntax und vorgegebene ASTform passen. Die Quelle wurde weder importiert noch ausgeführt.

Native Usage dieses Turns: **6.411 Input, 67 Output, davon 38 Reasoning; Cache-read/-write jeweils 0**. Reasoning nicht zum Output addieren. `total_tokens` nicht geliefert; vollständige Providerrequests, versteckte Retries, Providerusage und Geldkosten unbekannt. Ein echter nativer Lauf bedeutet nicht genau einen HTTPrequest. Die frühere Nullzählung gehört ausschließlich zu den vier synthetischen CLI-Starts mit sechs Loopback-POSTs.

Belegquelle: separater Commit `832ec5ed4d76f1e13b729fbed7f8a8ec0b8b3b73`, Laufstand `d9281b7dc98ac2a7ee5f569380eb027427445eca`, unveränderter Diagnosecode aus `66ff7548d72b1408f5ef4d2c82ae207685cff9fb`. Planinhaltshash `2d27b4c1c04ef92ba97b8993fc598924a52f785870369a259b4c50bb272f0fe9`. [Manifest](diagnostics/native-generation-20261017/MANIFEST.json) und [Ergebnisbericht](diagnostics/native-generation-20261017/RESULT.md) sichern exakt neun nicht geheime Dateien plus Manifest; keine Home-/Auth-/Sessionrekursion.

## Reichweite

Der enge Abschluss beweist weder Orphanfreiheit noch vollständige Werkzeug-/Informationsisolation, echte Stop-/Overflowpfade oder harte Token-/Geldcaps. Positive Dateitoolkontrolle bleibt offen. `study_evaluator` wird auf dem separaten Implementierungsbranch bearbeitet; daraus wird hier keine neue Abnahme abgeleitet. Die bestehende begrenzte A/V-Mappingabnahme ist kein Brokeradmission-/Charge-/Phasen-/Isolationsnachweis. Kein Runtimecode wird in main integriert. Die bereits dokumentierte Nutzerautorität für ähnlich kleine begrenzte Nicht-Gameplay-Diagnosen gilt weiter; sie autorisiert keine unbegrenzte Ausführung oder Studien-/Gameplayserie.
