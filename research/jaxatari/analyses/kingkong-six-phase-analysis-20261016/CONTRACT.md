# Lokale Auswertungsvorbereitung: King Kong

Das neue Werkzeug `tools/analyze_kingkong_public_variation.py` liest nur bereits
gespeicherte JSON-/JSONL-Daten. Es importiert keine Runtime, Policy oder
Projektmodule, erzeugt keine Worker und besitzt keinen Poll-/Ausführungsweg.
Vor der getrennten synthetischen Metadatenqualifikation wird dieser Quellstand
committed. Tatsächliche Gameplayausführung, Registry und Settlement bleiben bei
Root.

Der erste retained-Raw-Aufruf auf Quelle `cef8000` scheiterte im Analyzer an
`KeyError: common_executed_actions`: Ein neu berechnetes Analysefeld wurde
irrtümlich auch im unveränderten alten Producerformat verlangt. Dieser
Aufruf bleibt separat erhalten. Die enge Folgerevision vergleicht ausdrücklich
die sieben ursprünglichen Producerfelder samt ursprünglicher Einschränkung;
neue Analysefelder werden selbst berechnet. Der synthetische Producerfall
enthält jetzt genau dieses ursprüngliche Format. Keine Rohdaten werden geändert.

Ausgewertet wird ausschließlich die vorab gebundene Diagnose auf Root8758595 /
Client5eef312, BindingSHA c08c96bbdf91d90e79e7fa896bce41723c49a5a8de068707d22a9bb425c327e3.
Alle sechs vorgesehenen Fälle und Fehler bleiben sichtbar. Das Werkzeug
rekonstruiert Kosten, Rohreturn, Endklasse, verkettete öffentliche Beobachtungen,
kanonische Tracehashes, R-Policy/Reset/Replay-Gleichheit und A-Wiederholung.
Zusätzlich bindet es das vor den Replayarmen persistierte Referenzreplay,
NOOP-Padding, tatsächlich ausgeführte gemeinsame Aktionen und das Kostenjournal.

Der vorab festgelegte Indikator verwendet Bomb/MagicBomb-Boxen: Abstand zwischen
den Spieler- und Hazardrechtecken `dx <= 40` und `dy <= 24`, unterschiedliche
Bombenboxen zwischen R und Variante sowie mindestens eine gemeinsame
Folgebeobachtung unter gleicher ausgeführter Aktion. Das Werkzeug berechnet
erste öffentliche, erste Bomben- und erste relevante Unterschiede selbst und
gleicht die gespeicherten Behauptungen ab. Es führt den eingefrorenen
Replayquelltext niemals aus. A ist wiederholt; B ist ein einzelner Diagnosefall.

Die kleine Qualifikation erzeugt ausschließlich synthetische Datenstrukturen,
keine Toy-Environmentaktionen oder Frames:

1. Sechs vollständige natürliche Metadatenfälle mit identischem R-Dreifachtrace,
   wiederholtem A und festem Replay; A hat einen relevanten Grenzfall bei
   `dx=40, dy=24`, B zunächst ausschließlich Princessvariation und eine Bombe
   erst ohne gemeinsamen Nachzustand. Nur A ist relevant.
2. `dx=41` und ein ausschließlich letzter gemeinsamer Bombenunterschied zählen
   nicht als relevant. Ein falscher Tracehash und eine abweichende ausgeführte
   Replayaktion werden abgelehnt.
3. Ein Fehlerpräfix mit verlorenem Step-Reply behält 4 mögliche inflight Frames,
   0 bestätigte Frames, einen Null-Primärreturn und keine O07/O08-Schlussfolgerung.

Bei späterem tatsächlichem Ergebnis folgt eine getrennte, gehashte Auswertung.
Beispiel (erst nach Root-Fertigmeldung, neuer noch abwesender Ausgabeort):

```sh
python3 tools/analyze_kingkong_public_variation.py \
  --result /ABSOLUTE/execution/client/result.json \
  --binding /ABSOLUTE/frozen-inputs-01/binding.json \
  --output /ABSOLUTE/new-analysis.json
```

O07 erhält einen begrenzten Befund: wirksame öffentliche Variation,
irrelevante Variation oder Identität im tatsächlich erreichten Horizont.
Negative Variation ist ein gültiges Ergebnis und löst keine automatische
Verlängerung aus. O24 erhält nur Evidenz zur gewählten King-Kong-Bindung; Pong,
Asterix und spätere Lernruns bleiben eigene Meilensteine. O27 aktualisiert die
Spielauswahl nach diesem Befund und den übrigen Fidelity-/Kostenkriterien.
O08 bleibt offen: Diese sechs Phasen enthalten keine geschlossene Policy auf
A/B und messen folglich keinen Anpassungsnutzen. Keine Learnerreplikation,
Leistungsrangliste, Kollisions-/Notwendigkeitsbehauptung oder globaler
Determinismus folgt aus dieser Diagnose.
