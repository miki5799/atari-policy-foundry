# O13: unabhängige historische Fenstererwartungen

Auf gepinnter Quelle `2afa9c7` wurde genau ein Standardbibliotheksreadback der
beiden ursprünglichen komprimierten Publictraces ausgeführt. CPython3.14.7 liest
JSON und komprimierte Bytes; Originalpolicy, neuer Observer und Runtime werden
nicht importiert. Die17 Aktivierungsindices stammen fest aus dem vorherigen
Vorschlag, nicht aus der neuen Implementierung. Normative Vorschlagsdateien
bleiben unverändert.

[TABLE.md](TABLE.md) tabelliert alle17 Eingänge mit JSONL-Zeilen, Triggern,
Patrolpräsenz, tatsächlicher Fensterlänge, Outcome, Refillzahl und Abstand.
[ORACLE.json](ORACLE.json) enthält zusätzlich exakte Quelltrace-/Zeilenhashes,
Afterindices, erste Lebensverlust-/Erfolgsindices, fehlende Player,
Patrolabwesenheit und alle sichtbaren Refill-Gappaare. Beide ersten4096
Transitionen umfassen je16384 historische native Frames. Kein neuer Frame
wurde erzeugt oder reserviert.

| Originalfall | Aktivierungen | öffentlicher Refill-Erfolg | Lives-Abnahme | 256er-Ablauf | Casecensor |
|---|---:|---:|---:|---:|---:|
| case-0-original /796 | 8 | 6 | 1 | 1 | 0 |
| case-3-original /797 | 9 | 7 | 2 | 0 | 0 |

Wenige konkrete Goldenfälle vermeiden eine nur aggregierte Gegenprüfung:

- /796 Input953: maximal256 Transitionen, letzter Input1208, kein Erfolg oder
  Lives-Verlust im Fenster. Spätere Zustände werden nicht zur Ergänzung gelesen.
- /796 Input1418: Lives-Abnahme in Transition1613 nach196 Transitionen.
  /797 Input465 endet bereits mit Lives-Abnahme in Transition551 nach87.
- /797 Input2132 hat beide Trigger wahr und zählt als eine Aktivierung;
  Erfolg in Transition2196 nach65 Transitionen.
- /796 Input2543 hat anfangs Patrol, aber keine sichtbare Patrol in allen63
  Oberflächensamples: minGap bleibt N/A. Umgekehrt ist /797 Input3895 anfangs
  patrolfrei, hat später aber sichtbare Oberflächenpaare mit Minimum77.

52 komprimierte öffentliche Goldenzeilen erhalten für jede Aktivierung den
Eingang und Outcome sowie gegebenenfalls erstes Oberflächensample und erstes
Minimumsample. Sie sind Ausschnitte alter Publictraces, keine privaten Zustände.
Die Originalzeilenhashes binden die tatsächlichen JSONL-Zeilen einschließlich LF;
die Auswahl wird zusätzlich als JSON mit Herkunftsindex verpackt.

Kein tatsächliches Fenster enthält einen fehlenden Player, Bonus-Leben oder
Casecensor. [BOUNDARY_EXPECTATIONS.json](BOUNDARY_EXPECTATIONS.json) hält dafür
neun manuell aus Quelle und Design formulierte Randfälle fest; sie wurden hier
nicht als Observer-/Policytests ausgeführt. Dazu gehören Player-Frühreturn vor
HUD/Lives-Update, Bonusreset ohne Lebensverlust, Erfolg am256. Afterzustand,
Loss vor gleichzeitig scheinbarem Erfolg, Patrol-N/A und rechts begrenztes
Casefenster. Diese Fälle sind Erwartungen für die spätere gezielte Prüfung,
keine empirisch abgedeckten Randbedingungen dieses alten Datenpräfixes.

Die vereinbarte Secondarydefinition steht in README.md. Sie verwendet nur
öffentliche BBoxen und Oberflächensamples, ohne zusätzliche Oxygen-/Surface-
Bedingung. Wiederholte Aktivierungen sind keine unabhängigen Replikationen.
Der direkte Fensterscan beweist nicht die Vollständigkeit einer Stateful-
Aktivierungserkennung; er liefert feste unabhängige Erwartungen an vorher
gewählten Eingängen. Es gibt keinen Bypasslauf, neuen Nutzenbefund, neue private
Calltelemetrie, Seed-/Horizontnachwahl oder O13-Abschluss.
