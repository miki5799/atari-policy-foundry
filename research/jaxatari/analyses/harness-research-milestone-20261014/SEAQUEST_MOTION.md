# Seaquest: vertikale Bewegung im neueren Policykandidaten

Quelle: eingefrorene A3.2-Sol6.1-Policy `jaxatari-seaquest-a32-sol61-xhigh-20261005-01`. Keine neue Policy und keine Spielframes.

Die neuere Policy schätzt in `track` vertikale Objektgeschwindigkeit und nutzt sie in der begrenzten Hai-y-Projektion. Synthetische Aufwärts-/Abwärts-/Stillstandspaare und kleine extrahierte öffentliche Entwicklungspaare prüfen genau diesen Mechanismus.

| Fall | Öffentlich beobachtetes dy | Geschätztes vy |
|---|---:|---:|
| synthetic_upward | -2 | -1.200 |
| synthetic_downward | 2 | 1.200 |
| synthetic_stationary | 0 | 0.000 |
| retained_public_pair · row243 | -1 | -0.600 |
| retained_public_pair · row245 | -1 | -0.600 |
| retained_public_pair · row247 | -1 | -0.600 |
| retained_public_pair · row259 | 1 | 0.600 |
| retained_public_pair · row261 | 1 | 0.600 |
| retained_public_pair · row263 | 1 | 0.600 |

Dies belegt einen Mechanismuskandidaten, keinen lokalen Gameplayfix. Die gespeicherte History wird nicht als Finalpolicy-Trajektorie ausgegeben; einzelne öffentliche Paare beweisen keine native Objektidentität. Erfasst sind isolierte Estimatorschritte, keine Kollisionsvermeidung, Controllerleistung oder ALE-Parität.

Nächster fachlicher Schritt: vorhandene geeignet zugeordnete Traces auf relevante Gefahrenlagen prüfen; danach gegebenenfalls einen gezielten eigenen Diagnose-/Reparaturvertrag. Die ursprüngliche v4.1.2-Grenze bleibt historisch korrekt, und höhere neue Gesamtscores beantworten sie nicht.

Offline reproduzierbar: `python3 seaquest_motion_audit.py`. Kleine öffentliche Inputpaare und ihre Provenienz stehen in `seaquest_motion_inputs.json`; Ergebnisse und Grenzen in `seaquest_motion_analysis.json`.
