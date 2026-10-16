# Erratum zur zeitlichen Einordnung der Abweichungsindizes

Datum: 16. Oktober 2026. Bezug: `RESULT.md` aus Commit
`e7f660480f41b029beebb15890fe1cd937aa8bef`, Abschnitt „Tatsächliche Aktivierung
und öffentliche Reichweite“.

Die Formulierung „bei den vorab bestimmten Inputindices2988 bzw1612“ ist
falsch. Vorab festgelegt waren in `c9de586a28fe6ce5f8041334bd539e4422ffdf31`
die Definition und Berechnung der ersten Aktions-/Publicabweichung. Die
Ergebnisindizes selbst wurden erst aus den aktuellen Traces gemessen.

Richtig ist: Die erste gemessene Aktionsabweichung liegt auf Start100001796
bei Inputindex2988 und auf Start100001797 bei Inputindex1612, jeweils bei
**nullbasierter** Zählung. Die ersten unterschiedlichen öffentlichen
Beobachtungen liegen bei den ebenfalls gemessenen, nullbasierten
Beobachtungsindices2989 bzw1613. Diese Werte sind keine vorab ausgewählten
Ereignispositionen.

Der ursprüngliche Satz bleibt als historischer Ergebnistext unverändert
erhalten. Dieses separate Erratum korrigiert ausschließlich seine
Interpretation als Vorabfestlegung. Es ändert keine Zahlen, Tabellen, Rawdaten,
Analyzeroutputs oder Auswertungskriterien. Es wurde dafür kein Analyzer-,
Daten-, Policy-, Runtime- oder Spiellauf ausgeführt.
