# Das Forschungsframework

```mermaid
flowchart LR
    R[Rezept] --> V[Aufgelöster Vertrag]
    V --> C[Learner-Capsule]
    C --> B[Broker und Ausführung]
    B --> F[Eingefrorene Policy]
    F --> E[Separate Evaluation]
    B --> D[Lernevidenz]
    E --> Q[Bewertungsevidenz]
```

Das Framework führt Experimente durch, in denen ein Learner eine Python-Policy
für ein Atari-Spiel entwickelt. Der Forscher bestimmt die Bedingungen; der
Learner erhält eine abgegrenzte Arbeitsumgebung und öffentliche Werkzeuge.
Nach der Abgabe kann die eingefrorene Policy unabhängig bewertet werden.

**Geltungsbereich:** ausführbarer Implementierungsstand `a490e98b`, Branch
`work/redesign-core-20261111`. Diese Dokumentation wurde neu aus dem Code
abgeleitet. Sie beschreibt vorhandenes Verhalten, keine zukünftige Architektur
und keine historischen Scaffold-Versionen. Sie ist Koordinatorwissen und gehört
nicht in eine unabhängige Learner-Capsule.

## In fünf Minuten verstehen

1. **Ein Rezept beschreibt die Forschungsbedingung.** Spiel, Werkzeuge,
   Feedback, Instruktionen, Starts, Budget und Bewertung sind explizite Felder.
2. **Ein Compiler löst daraus einen Vertrag auf.** Dieser steuert sowohl die
   exportierten Bedingungen als auch die zugelassenen Operationen.
3. **Der Learner schreibt und untersucht Policies.** Je nach Angebot kann er
   nur Policytests starten oder selbst mit einer Umgebung experimentieren.
4. **Der Broker kontrolliert Ausführung und Verbrauch.** Er vermittelt zwischen
   dem öffentlichen Client und Simulator, Historien und Testjobs.
5. **Die Abgabe friert eine konkrete Quelle ein.** Eine separate Evaluation
   bewertet diese Quelle unter ausdrücklich gewählten Bedingungen.

Beispiel: Für die Frage „Hilft modellorientiertes Arbeiten?“ kann man dieselben
Werkzeuge, Starts und Budgets verwenden und `instructions` ändern. Für die Frage
„Hilft detailliertes Feedback?“ bietet `policy-tests` die Rückgaben `blind`,
`scalar` und `trajectory`. Das Framework beschreibt und kontrolliert diese
Bedingungen; eine belastbare Vergleichsstudie muss der Forscher weiterhin planen.

## Lesepfade

| Ziel | Einstieg |
|---|---|
| Forschungsbedingungen verstehen | [01 Forschungsmodell](01-forschungsmodell.md) |
| Ein Experiment formulieren | [02 Rezepte](02-rezepte.md) → [Beispiele](beispiele/) |
| Den Learner-Arbeitsablauf nachvollziehen | [03 Werkzeuge](03-learner-werkzeuge.md) |
| Resultate richtig interpretieren | [04 Ausführung und Evidenz](04-ausfuehrung-und-evidenz.md) |
| Ein erstes Experiment portieren | [05 Betrieb und Portierung](05-betrieb-und-portierung.md) |
| Den Code erweitern oder prüfen | [06 Codekarte](06-codekarte.md) |

[Redaktionsplan und Grafikkonzept](00-REDAKTIONSPLAN.md) erklären den Aufbau.
Jedes Kapitel nennt die maßgeblichen Quellmodule. Die Dokumentation lässt sich
im Repository lesen; Mermaid-Diagramme benötigen einen entsprechenden Renderer.

## Was diese Dokumentation nicht behauptet

Ein im Compiler gültiges Rezept ist noch kein erfolgreich gestartetes Experiment.
Ein synthetisch ausführbarer Pfad belegt noch keine zuverlässige Zusammenarbeit
mit einem echten Learner und Simulator. Der normale Starter wählt standardmäßig
lokales `main`; dieser Kandidat muss ausdrücklich ausgewählt werden. Die
[Portierungsanleitung](05-betrieb-und-portierung.md) behandelt genau diese Grenze.
