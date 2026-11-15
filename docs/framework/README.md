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

Die Kapitel beschreiben den ausführbaren Stand im gleichen Quellbaum.
Unabhängige Learner erhalten ihre eigenen öffentlichen Instruktionen und Werkzeuge.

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
| Ein Backend für kontrollierte Learner-Studien einsetzen | [07 Custom Learner](07-custom-learner.md) |

Jedes Kapitel nennt die maßgeblichen Quellmodule. Der
[Crosswalk](../../research/jaxatari/coordination/framework-redesign-20261112/README.md)
ordnet frühere Läufe ein. Die bisherigen Funktionsprüfungen nutzten synthetische
Läufe und Paketinspektionen. Die Qualifikation mit echtem Learner und Simulator
ist offen. Zur Auswahl der tatsächlich ausgeführten Quelle siehe
[Portierung](05-betrieb-und-portierung.md).
