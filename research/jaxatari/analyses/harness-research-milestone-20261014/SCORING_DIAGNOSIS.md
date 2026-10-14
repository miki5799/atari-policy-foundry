# Montezuma-Bewertung: synthetische Mechanismusdiagnose

Quelle: `a11b776c5bd76e3682b0d33b14ca80d1fcd55ad8`, `research/jaxatari/scaffolds/common/supervisor.py`, isolierte Zuweisungen ab Zeile 362. Keine Gameplayausführung.

| Fall | Natural-only Mean | Alle gültigen begrenzten Returns |
|---|---:|---:|
| early_natural_end | 100.0 | 100.0 |
| continued_higher_bounded_return | None | 500.0 |
| mixed_panel_progress_disappears | 100.0 | 550.0 |
| all_natural_control | 550.0 | 550.0 |
| operational_failure_is_missing | None | None |

Der Originalfilter nimmt nur `completed` + `game_over` auf. Ein fortgesetzter Lauf mit höherem beobachtetem Horizonreturn erhält im künstlichen Fall keinen Natural-only-Wert; nach frühem natürlichem Ende entsteht ein Wert. Bei gemischten Panels verschwindet der begrenzte Fortschritt aus dem Nenner.

Dies belegt einen Eligibility-/Selektionsmechanismus. Es belegt keine Absicht eines historischen Learners und keine kausale Erklärung konkreter Spielaktionen. Eine reale Reparatur braucht erklärtes Bewertungsziel und passende Traces.

Für neue Verträge sind natürliche Vollreturns und alle wissenschaftlich gültigen begrenzten Returns getrennte Estimanden mit eigenen Nennern. Operative Fehler werden nicht automatisch als gültige Horizonbeobachtungen aufgenommen. Überlebensbonus oder Sterbeverbot folgen daraus nicht.

Historische Scores und Episoden bleiben unverändert. Wiederholung: `python3 scoring_diagnosis.py`. Die komplette Case-Evidenz und Aussagegrenzen stehen in `scoring_diagnosis.json`.
