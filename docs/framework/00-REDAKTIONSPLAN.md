# Aufbau dieser Dokumentation

Diese Dokumentation beschreibt ausschließlich den ausführbaren Quellstand
`a490e98b` auf `work/redesign-core-20261111`. Bestehende Projektdokumentation,
frühere Pläne und historische Berichte sind keine inhaltlichen Quellen.
Die Dateien werden top-down erstellt: Struktur, Diagramme, dann Beschreibung.

## 1. Dokumentstruktur

| Datei | Leserfrage | Verknüpfung |
|---|---|---|
| README.md | Was ist das System, und wo beginne ich? | Einstieg und Lesepfade zu allen Kapiteln |
| 01-forschungsmodell.md | Welche Forschungsbedingungen kann ich ausdrücken? | Begriffe vor der Konfigurationsreferenz |
| 02-rezepte.md | Wie formuliere ich ein vollständiges Experiment? | Konfiguration, Kombinationen, ausführbare Beispieldateien |
| 03-learner-werkzeuge.md | Was sieht und tut der Learner tatsächlich? | Clients, Werkzeuge, Policies, Rückgaben |
| 04-ausfuehrung-und-evidenz.md | Wie werden Ablauf, Budgets und Ergebnisse kontrolliert? | Starts, Jobs, Freeze, Bewertung, Speicherung |
| 05-betrieb-und-portierung.md | Wie benutze und übernehme ich diesen Stand? | Paketwahl, Befehle, Grenzen, konkrete Portierungsfolge |
| 06-codekarte.md | Wo ändere ich welchen Teil? | Quellcode-Landkarte, Grenzen des Nachweises |
| beispiele/*.json | Wie sieht eine konkrete Eingabe aus? | Vom Compiler prüfbare Rezepte und Evaluationskonfiguration |

Die Kapitel sind eine einzige zusammenhängende Dokumentation: Forschungsfrage →
Rezept → Learnerhandlung → Evidenz → Betrieb. Die Codekarte ist eine zweite,
gezielte Einstiegsmöglichkeit für Entwickler. Defaults und Kombinationsregeln
werden zentral in Kapitel 02 beschrieben; andere Kapitel erläutern ihre Wirkung.

## 2. Grafikkonzept

| Ort | Mermaid-Diagramm | Zweck |
|---|---|---|
| README | Ablauf vom Rezept bis zum Ergebnis | Gesamtbild in wenigen Sekunden |
| 01 | Forschungsentscheidungen, die in einen Vertrag münden | Unterschied zwischen Werkzeug, Information und Anleitung |
| 03 | Sequenz eines asynchronen Policytests | Client, Broker und Job verständlich trennen |
| 04 | Episode mit Aktivierung, NOOPs und Policyphase | Budget versus Bewertungshorizont sichtbar machen |
| 04 | Lernquelle → Freeze → separate Evaluation | Quellenidentität und unabhängige Starts erklären |
| 05 | Paketwahl vor Inspect/Export/Start | Verhindern, dass Worktree und tatsächlich ausgeführter Code verwechselt werden |

Alle Diagramme werden zunächst als Mermaid angelegt. Keine dekorativen Grafiken.
Spätere optionale Ideen: annotierter realer Run-Verzeichnisbaum; Screenshot einer
exportierten Capsule; gemessener Zeit-/Frameverlauf eines qualifizierten Laufs.
Diese wären erst mit echten, passend freigegebenen Artefakten sinnvoll.

## 3. Ausarbeitung und Prüfung

Jede Beschreibung wird aus dem aktuellen Compiler, den Clients und den tatsächlich
aufgerufenen Implementierungen abgeleitet. Quelllinks ermöglichen Rückprüfung.
Beispiele werden direkt mit dem Compiler dieses Quellstands geprüft, ohne einen
Run zu reservieren. Lokale Links und die Übereinstimmung der beschriebenen
Operationsnamen werden geprüft. Diagramme erklären vorhandenes Verhalten; sie
sind keine Spezifikation künftig gewünschter Fähigkeiten.

## Abschluss dieser Ausarbeitung

Struktur und Grafikkonzept wurden zuerst angelegt, danach die Mermaid-Gerüste
und anschließend die Kapitel ausgearbeitet. Quellstand bleibt `a490e98b`; es
wurde kein Laufzeitcode verändert. Die Dokumentation enthält sechs
Mermaid-Diagramme, sechs Fachkapitel und acht JSON-Beispiele.

Prüfung am 12. November 2026: alle sieben Lernrezepte direkt kompiliert und
Capsule-Inhalte gerendert; die separate Evaluationskonfiguration validiert.
Relative Dokument- und Quelllinks sowie Codeblock-Abschlüsse geprüft.
Mermaid ist als Quelltext enthalten; keine grafische Renderabnahme behauptet.
Keine Pakete installiert, Starts reserviert, Spiele oder Learner ausgeführt.
