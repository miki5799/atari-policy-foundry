# JAXAtari Scaffold v2 und v3

Stand: v3 implementiert und für die kleine native Substratprüfung reserviert.
Branch `jaxatari-scaffold-v3`, Implementierung `fa4b132`, Basis `0a4315b`.
Kein Lernlauf wird gestartet. Abschlussbericht folgt nach der reservierten Prüfung.

## Bereits enthaltene v2-Änderungen

- Begrenzte Standardausgabe, explizites verbose, vollständige kompakte Artefakte.
- Explizite Python-Auswahl und tatsächliche Learner-Sandboxprüfung vor Lernbeginn,
  einschließlich verweigerter Zugriffe auf den ausgewählten Spielquelltext.
- Isolierte Policy-Vorprüfung (Syntax, Konstruktor, Interface, reset) vor
  Frame-Reservierung; frische Worker für echte Episoden.
- Optionale dichtere Checkpoints und letzte Ereignisse im bisherigen CLI.
- Originalnachweis: `jaxatari-scaffold-v2@0a4315b`,
  `research/jaxatari/scaffolds/revision_v2_checks/RESULT.md` (22 Tests und
  fokussierte Regression; vier Kapselprofile; null native Frames).

## v3

Gleichwertige erhaltene Manuals mit ungeprüftem JAX-Geltungsbereich, ein kurzes
Briefing mit Return als Hauptziel und getrennten Fortschrittsmaßen, programmierbare
öffentliche Sitzungen, Schritte, adaptive Rollouts, dauerhafte Checkpoints,
verzweigte Historien, eigenes Policygedächtnis und optionale Sticky-Fortsetzungen.
Keine vorgegebenen Diagnosewerkzeuge, historischen Policies oder Rohzustandszugriffe.

32 Vertragstests einschließlich echter isolierter Worker bestanden. Vier frische
Exportkapseln bestehen Python-/Client-Import- und Zugriffsprüfungen.
Pong-Ausnahme: kein passendes historisches OCAtari-Manual vorhanden; bisherige
Beschreibung mit ehrlichem Herkunftshinweis. Keine erfundene Quellenparität.

Die native Prüfung ist auf insgesamt 1.024 Frames begrenzt; öffentlicher
Entwicklungsseed 0 wird ausdrücklich wiederverwendet, kein finales Panel.
