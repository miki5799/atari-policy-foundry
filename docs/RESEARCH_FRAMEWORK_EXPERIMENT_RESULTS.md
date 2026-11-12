# Ausführbare Experimente und Ergebnissemantik

Diese Scheibe baut auf dem gemeinsamen Experimentvertrag in `79ba2c4a` auf.
Die exportierten Python-Helfer verwenden den vorhandenen Broker für Sessions,
Restore, History und Policytests. Sie führen ihre Messcallbacks in der
Learnerkapsel aus. Das Werkzeugangebot bestimmt, welche Operationen der Broker
zulässt. Die Forschungsanleitung bestimmt separat, welche Arbeitsweise der
Learner verfolgen soll.

- Prognose-, Instrumenten-, Reparatur- und Hypothesenhelfer verwenden dieselbe
  Auswertung gemessener Verläufe. Ein Messcallback erhält Anfangsbeobachtung,
  beobachtete Schritte, ausgeführte native Frames und Endgrund. Unbestimmte
  Zielwerte bleiben unbekannt. Ein Messfehler bleibt neben den erfolgreich
  ausgeführten Schritten und verfügbaren Messungen sichtbar. Bei einem
  fehlgeschlagenen Aktionsblock kann der Helfer den gesicherten Präfix aus der
  öffentlichen History nachlesen.
- Lokale Tests prüfen Verletzung vor Erfolg und erlauben einen ausdrücklich
  gewählten Anschlusszeitraum. Bleibt der Test offen, lautet sein Urteil
  unbekannt. Aktionsfolgen und ausführbare Hypothesen verwenden dieselben
  Intervall- und Rangregeln. Die aus einem Prognoseintervall abgeleitete Auswahl
  und die ausdrücklich bereitgestellte Entscheidungsfunktion haben getrennte
  Befunde. Regret setzt gemessene Werte für alle betrachteten Alternativen voraus.
- `Report`, `page` und `history_page` verwenden dieselbe öffentliche Oberfläche.
  Die Kurzansicht nennt Detailfelder; vollständige Reports lassen sich als JSON
  speichern. Ereignisfenster bleiben ein Instrumentenwerkzeug. Der Paarvergleich
  prüft den Startroster samt tatsächlich verwendeten Umgebungsseeds,
  Startdynamik, Returnmetrik und Horizont. Doppelte und fremde Starts werden
  abgewiesen. Fehlende oder ungültige Episoden ergeben keinen Paardelta.
  Blind und Scalar erhalten weiterhin ihre projizierten Ergebnisse.
- Der Modellauftrag enthält den Sparsamkeitshinweis. Reparatur, Hypothesen und
  das optionale Notizjournal geben ihren eigenen Arbeitsauftrag. Ein
  strukturiertes Journal erweitert den Werkzeugzugang und die gemeinsame
  Policyabgabe bleibt unabhängig von seinen Einträgen.

Die unmittelbar geänderten Python-Produktionsmodule wachsen von 1.637 auf
1.792 Zeilen einschließlich des gemeinsamen Reportmoduls. Doppelte
History-Paginierung und Intervall-/Rangberechnung entfallen. Zusätzlicher
Funktionsumfang umfasst die Weitergabe und Rückgewinnung von Teilverläufen,
sichtbare Messfehler und geprüfte Paaridentität.

Vier gezielte Unittest-Fälle liefen mit synthetischem Simulator und Policy.
`test_hypotheses_port.py` nutzt exportierte klassische, Instrumenten- und
Hypothesenclients über den echten Broker. Abgedeckt sind Restore, Teilverlauf
nach einem Aktionsfehler, natürliche Enden, Messfehler, Paaridentität,
Verletzungsvorrang, optionale Anschlussfrist, Ereignisse, Reparatur-Replay,
Quellbezug und abweichende Wiederholung. `test_experiment_contract.py` prüft
Exports sowie Free und Scalar im registrierten Ablauf mit temporärer Registry,
Policy-Freeze und getrennter Bewertung. Die Scalar-Antwort enthält keine
Paaridentität. `git diff --check` war erfolgreich.

Die Paaridentität beschreibt den aktuellen festen Startvertrag. Frische
Lernstarts, neue NOOP-/Aktivierungssemantik und laufzeitübergreifende
Vergleichsstudien bleiben offen. Hier wurden keine Modelle, Atari-Spiele oder
echten Seedreservierungen verwendet.
