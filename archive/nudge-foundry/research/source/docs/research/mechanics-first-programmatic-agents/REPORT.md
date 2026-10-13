# Counterexample-Guided Learning of Programmatic Atari Policies with Coding Agents

**Kanonischer Forschungsbericht · Stand 7. September 2026**

**Arbeitstitel für Paper und Thesis:** *Mechanics Before Policies: Counterexample-Guided Discovery of Programmatic Atari Agents*

**Gegenstand:** agentische Entdeckung und Reparatur ausführbarer Atari-Policies; NUDGE-spezifische Fuzzy-Logic- und Clause-Learning-Arbeiten sind bewusst nicht Teil dieses Berichts.

## Dokumentstatus und Reproduktionsartefakte

Dieser Bericht konsolidiert den aktuellen Projektstand, die erhaltenen Rohpanels,
Branch-Journals, archivierten Versuchsläufe und die über mehrere Coding-Agent-Sessions
gewonnenen methodischen Erkenntnisse. Er ersetzt den früheren Kurzbericht in diesem
Pfad als kanonische wissenschaftliche Darstellung. Wo alte Zusammenfassungen und
Rohartefakte voneinander abweichen, hat das Rohartefakt Vorrang.

Zum Bericht gehören:

- das maschinenlesbare [Ergebnisregister](data/results.json) mit 57 materiellen
  Endpunkten und Ablationen;
- das reproduzierbare [Figure-Build-Skript](figures/build_figures.py);
- vier statische Abbildungen als PNG und SVG unter `figures/generated/`;
- drei ältere interaktive Architekturansichten unter `figures/`, die als
  ergänzende Designskizzen erhalten bleiben.

Die Zahlen sind nicht alle Ergebnisse eines einheitlichen, vorregistrierten
Benchmarks. Sie stammen aus einer historischen Forschungsphase mit wechselnden
Scaffolds, Beobachtungsverträgen, Coding-Agenten, Budgets und Panels. Der Bericht
trennt deshalb streng zwischen **Policy-Capability**, **empirischer Evidenz über ein
fertiges Artefakt** und **Evidenz über die Reproduzierbarkeit des Lernverfahrens**.
„Vollständig“ bedeutet hier: alle aus Rohartefakten, Branches, Archiven und dem
Projektstatus rekonstruierbaren materiellen Endpunkte und pivotalen Ablationen.
Abgebrochene Smoke Runs ohne entscheidungsrelevantes Resultat werden nicht als
Ergebnis aufgeführt; Vorbereitung allein gilt nicht als Experiment.

## Kurzfassung

Wir untersuchen eine Form agentischen Lernens, bei der ein Coding Agent nicht
Gewichte einer festen Policyklasse optimiert, sondern durch Interaktion mit der
Arcade Learning Environment (ALE) Spielmechaniken identifiziert, Hypothesen in
kontrollierten Experimenten falsifiziert, Programmcode repariert und das gewonnene
Wissen in eine zur Inferenzzeit faire Policy kompiliert. Reale Tode, Stalls,
verpasste Rewards, Capability-Regressions und Such-zu-Held-out-Einbrüche dienen als
Gegenbeispiele. Clone/Restore, diagnostischer RAM-Zugriff und benannte Checkpoints
dürfen während der Entdeckung als Messinstrumente eingesetzt werden, sind jedoch im
berichteten Policyartefakt verboten. Sticky Actions mit Wahrscheinlichkeit 0,25
bleiben in Suche und Evaluation aktiv.

Die zentrale empirische Beobachtung ist, dass große Leistungsgewinne wiederholt auf
der Entdeckung diskreter operationaler Regeln beruhten, nicht auf breiteren
Threshold-Sweeps oder einer vorgegebenen Teacher/Student-Architektur. Beispiele sind
die korrekte Spielersegmentierung in Asterix (21.400 → 415.500 auf einem
diagnostischen Seed), das Betreten des fertigen Iglus in Frostbite (IQM 240 →
2.989), das Modellieren der tödlichen Restock-Transaktion beim Auftauchen in
Seaquest (IQM 64.958 → 104.416) und die zeitliche Schlagmechanik in Kangaroo (2.800
→ 13.822). Die stärksten erhaltenen clone-freien Artefakte reichen von 98.845,5
mittlerem Return in Seaquest und 763.900 in Asterix bis zu niedrigen Ergebnissen in
Gravitar und River Raid. Die Heterogenität ist wissenschaftlich relevant: Der
Ansatz ist fähig, aber weder universell robust noch als allgemeiner Lernalgorithmus
bereits validiert.

Ein Seaquest-Lane-Planner erreichte auf einem eingefrorenen Held-out-Panel mit
`n=20` Median 96.560 und IQM 96.623; Frostbite erreichte Median 7.390 und IQM
7.347; Private Eye schloss den ersten Fall in 17/20 Held-out-Episoden und erreichte
IQM 96.562,5. Montezuma's Revenge zeigt die Gegenprobe: IQM 34.256 auf dem
wiederverwendeten Suchpanel fiel auf 9.490 Held-out-IQM, wobei 10/20 Episoden
guard-zensiert waren. Kangaroo erreichte zwar konstant 30.600 Punkte, beendete aber
Screen 2 nicht; die Policy farmte Monkey-Rewards bis zum Timerende. Score allein
misst daher weder Generalisierung noch Fähigkeitsfortschritt.

Der Stand stützt vier vorsichtige Aussagen: Coding Agents können starke und lesbare
Atari-Programme entdecken; mechanikgerichtete Gegenbeispiele sind ein produktives
Reparatursignal; privilegierte Diagnose kann in clone-freie Ausführung übersetzt
werden; und explizites Mechanikwissen ist wertvoller als das Vererben kurzfristiger
„Next Steps“. Nicht belegt sind bislang die Zuverlässigkeit aus echten Cold Starts,
ein fairer Vergleich zu Pixel-RL, die sample-effiziente Überlegenheit gegenüber
anderen Lernverfahren oder eine allgemeine automatische World-Model-Induktion.

## Abstract

We study an agentic learning process in which a coding agent improves executable
Atari policies by discovering game mechanics, falsifying hypotheses through
controlled interventions, and repairing program code in response to behavioral
counterexamples. The discovery apparatus may use emulator snapshots, diagnostic
RAM access, and named checkpoints as measurement tools, while the deployed artifact
must act online from its declared observation contract without clone/restore, RNG
state, seed information, or evaluation-time adaptation. Sticky actions remain
enabled throughout search and evaluation.

Across a heterogeneous set of Atari games, the largest observed gains followed
discrete mechanics or representation discoveries rather than generic parameter
optimization. Strong preserved endpoints include a clone-free Seaquest object
planner with held-out IQM 96,623 (`n=20`), a Frostbite controller with held-out IQM
7,347 (`n=20`), and an RGB Asterix planner with mean return 763,900 (`n=5`). The
study also exposes important failures: Montezuma's Revenge retained only 27.7% of
search IQM on a partly censored held-out panel, and a Kangaroo policy achieved
30,600 points without completing screen 2. These results support mechanics-first,
counterexample-guided program repair as a promising research direction, but do not
yet establish a reproducible general learning algorithm. We specify the protocol,
information firewall, empirical evidence, failure taxonomy, and controlled
experimental program required to turn the exploratory body of work into a thesis
and paper.

---

## 1. Forschungsgegenstand

### 1.1 Leitfrage

> Können allgemeine Coding Agents durch aktive, counterexample-gesteuerte
> Mechanikinduktion robuste und leistungsfähige programmatic policies für
> stochastische Langzeitumgebungen entdecken?

Diese Leitfrage zerfällt in fünf überprüfbare Forschungsfragen:

1. **RQ1 – Lernsignal:** Führen mechanikgerichtete Gegenbeispiele zuverlässiger zu
   end-to-end Verbesserungen als Return-only Code Search?
2. **RQ2 – Intervention:** Welchen zusätzlichen Wert haben Clone/Restore,
   Checkpoints und gezielte Probes als wissenschaftliche Messinstrumente?
3. **RQ3 – Gedächtnis:** Verbessert evidenzmarkiertes, langlebiges Mechanikwissen
   die Reproduzierbarkeit über Sessions gegenüber einem ungetrennten Journal?
4. **RQ4 – Repräsentation:** Welche Leistungsdifferenz entsteht zwischen RGB,
   visuell extrahierten Objekten und RAM-extrahierten Objektverträgen?
5. **RQ5 – Generalisierung:** Welche entdeckten Programme behalten ihre Leistung
   über unberührte Sticky-Action-Verläufe und neue Coding-Agent-Cold-Starts?

### 1.2 Kernhypothesen

- **H1 – Mechanics-first:** In mechanisch unbekannten Atari-Spielen ist die
  Induktion eines operationalen Weltmodells häufiger der Engpass als die lokale
  Optimierung einer bereits korrekten Policystruktur.
- **H2 – Counterexample quality:** Gezielte, kausal informative Gegenbeispiele
  reduzieren den Suchraum stärker als hochvariante episodische Returns.
- **H3 – Diagnostic privilege:** Privilegierte Messinstrumente können die
  Entdeckung beschleunigen, ohne die Fairness des finalen Artefakts zu verletzen,
  sofern eine auditierbare Informationsfirewall besteht.
- **H4 – Executable memory:** Ein Programm kann Mechanikwissen kompakt bewahren und
  direkt ausführen; interpretierbarer Code ist daher nicht nur Ausgabeformat,
  sondern ein Lernspeicher.
- **H5 – Limits of local repair:** Ohne saubere Held-outs, Unsicherheitsmodell und
  Abstraktionsdruck degeneriert cumulative repair zu Patch Accretion oder
  timing-spezifischer Routenmemorisation.

### 1.3 Was hier „Lernen“ bedeutet

Der Begriff ist präzise zu verwenden. Die finale Policy ist in den meisten
Versuchen ein festes Python-Programm und lernt während der Evaluation nicht weiter.
Der **Lerner** ist der übergeordnete Prozess aus Coding Agent, Experimentierwerkzeug,
Evidenzspeicher und wiederholten Codeänderungen. Lernzustand akkumuliert in:

- der aktuellen Policyimplementierung;
- expliziten Mechanikregeln und Konfidenzen;
- Gegenbeispielen, Regression Cases und Capability Frontiers;
- dem kurzlebigen Suchjournal.

Damit ist das Verfahren näher an agentischer Programmsynthese und automatisierter
Systemidentifikation als an klassischem Gradientenlernen. Die erhaltenen Policies
sind Resultate dieses Lernprozesses, aber ein einzelner starker Endpunkt beweist
noch nicht, dass der Prozess aus einem neutralen Start zuverlässig wiederholbar ist.

## 2. Formale Einordnung

### 2.1 Inneres Kontrollproblem

Ein Atari-Spiel wird als partiell beobachtbarer stochastischer Prozess

\[
\mathcal{M}=(\mathcal{S},\mathcal{A},T,\Omega,O,R,\gamma)
\]

aufgefasst. Die Policy sieht nicht den Emulatorzustand \(s_t\), sondern eine gemäß
Vertrag erlaubte Beobachtung \(o_t\) sowie ihren eigenen Zustand \(m_t\). Sie
fordert eine Aktion \(a_t\) an. Bei Sticky Actions kann die tatsächlich ausgeführte
Aktion \(\tilde a_t\) von \(a_t\) abweichen. Eine korrekte temporale Policy sollte
daher Zustandsänderungen als Evidenz über \(\tilde a_t\) behandeln, statt die
angeforderte Aktion als Tatsache zu verbuchen.

Das finale Programm implementiert

\[
(a_t,m_{t+1})=\pi_P(o_t,m_t),
\]

wobei \(P\) der vom Coding Agent erzeugte Quellcode ist.

### 2.2 Äußeres Lernproblem

In Iteration \(k\) besitzt der Coding Agent ein Programm \(P_k\), einen
Mechanikzustand \(M_k\) und Evidenz \(D_k\). Eine Evaluation erzeugt ein
Gegenbeispiel \(c_k\), etwa einen Tod, einen Stall oder eine verfehlte
Zieltransaktion. Der Agent wählt eine Intervention \(q_k\), beobachtet deren
Ergebnis \(e_k\), aktualisiert sein Mechanikmodell und synthetisiert eine Reparatur:

\[
q_k = Q(P_k,M_k,c_k), \qquad
M_{k+1}=U(M_k,e_k), \qquad
P_{k+1}=S(P_k,M_{k+1},D_k\cup e_k).
\]

Wesentlich ist, dass \(S\) nicht auf numerische Parameter beschränkt ist. Der Agent
darf Wahrnehmung, zeitlichen Zustand, Dynamikannahmen, Zielmaschine,
Aktionsrepräsentation oder die gesamte Controllerklasse verändern.

### 2.3 Beziehung zu CEGIS

Klassisches Counterexample-Guided Inductive Synthesis (CEGIS) alterniert zwischen
Kandidatensynthese und einem Verifier, der ein formales Gegenbeispiel liefert. Unser
Verfahren übernimmt diese Schleifenstruktur, weicht aber in vier Punkten ab:

1. Der Verifier ist eine stochastische Umgebung, kein vollständiger formaler
   Entscheider.
2. Ein Gegenbeispiel widerlegt meist nur eine lokale Verhaltens- oder
   Mechanikhypothese, nicht die globale Spezifikation.
3. Der Hypothesenraum umfasst Programme **und** interne Weltmodelle.
4. Akzeptanz ist empirisch und risikobasiert: zunächst ein kurzer gezielter Test,
   später Panel- und Held-out-Evidenz.

„Counterexample-guided learning“ ist daher die treffendere Bezeichnung. Die
Verwandtschaft zu CEGIS liefert die methodische Form, nicht den Anspruch formaler
Korrektheit.

## 3. Wissenschaftliche Methodik

![Methodischer Lernzyklus](figures/generated/method-loop.png)

**Abbildung 1.** Der Coding Agent lernt in einer äußeren Schleife. Privilegierte
Diagnose bleibt oberhalb der Informationsfirewall; nur explizit konsolidiertes
Mechanikwissen wird in die online ausführbare Policy kompiliert.

### 3.1 Der Counterexample-Zyklus

Jede Reparatur soll sechs Schritte durchlaufen:

1. **Beobachten:** vollständige Traces, Rohframes und Eventfolgen statt nur eines
   Return-Werts betrachten.
2. **Attributieren:** die tiefste plausible gemeinsame Ursache benennen.
3. **Hypothese formulieren:** erwartete Wirkung und Falsifikationskriterium
   festhalten.
4. **Minimal intervenieren:** den kürzesten Test ausführen, der zwischen
   konkurrierenden Erklärungen unterscheidet.
5. **Kompilieren:** die reparierte Mechanik in Zustand, Planner, Skill oder Policy
   übersetzen.
6. **End-to-end messen:** zuerst zielnahe Counter, dann Search-Panel, schließlich
   ein eingefrorenes Held-out-Panel.

Die Fehlerattribution folgt keiner starren Reihenfolge, aber einer Kausaltaxonomie:

| Fehlerklasse | Typische Evidenz | Bevorzugte Reparatur |
| --- | --- | --- |
| Beobachtung/Identität | Sprite verwechselt, Track springt | Segmentierung, Assoziation, Konfidenz |
| zeitlicher Zustand | gleiche Beobachtung, anderer Ausgang | Objektalter, Phase, Action-effect belief |
| Dynamik/Mechanik | Rollout widerspricht Vorhersage | Regel, Geometrie oder Übergangsmodell |
| Zielmodell | langes Überleben ohne Progress | Goal Machine, Capability-Metrik |
| Sicherheit | produktive Aktion dauerhaft blockiert | Erreichbarkeit statt globaler Radius |
| Skill-Ausführung | Makro driftet nach Sticky Action | closed-loop Fortschritt/Terminierung |
| Numerik | richtige Struktur, falscher Grenzwert | robuste Parameteroptimierung |

Wiederholte Szenenausnahmen gelten als Signal für eine fehlende gemeinsame
Abstraktion. Ein neuer Sonderfall ist nur dann eine gute Reparatur, wenn er eine
neue Mechanik ausdrückt oder als expliziter Regression Case begründet ist.

Eine minimale ausführbare Form der Lernschleife ist:

```text
P, M ← initial policy, initial mechanics ledger
repeat until budget exhausted:
    τ ← run P under sticky actions on the current search panel
    c ← select the highest-impact real failure or missed opportunity in τ
    h ← state a causal hypothesis, predicted effect, and falsifier for c
    e ← run the shortest decisive probe; use clone/checkpoint only if helpful
    update M with evidence, confidence, scope, and counterevidence
    P′ ← freely repair representation, dynamics, goals, skills, or parameters
    accept P′ only after the targeted counter and end-to-end behavior agree
freeze P; audit its information boundary; evaluate once on reserved held-out seeds
```

### 3.2 Informationsfirewall

Discovery und Deployment besitzen unterschiedliche Rechte:

| Informationsquelle | Discovery | finale Policy | Begründung |
| --- | :---: | :---: | --- |
| vereinbarter RGB- oder Objektstrom | ✓ | ✓ | deklarierter Beobachtungsvertrag |
| policy-eigene Reward-/Action-Historie | ✓ | ✓ | online verfügbar |
| Clone/Restore | ✓ | ✗ | kontrafaktisches Messinstrument |
| benannte Emulator-Checkpoints | ✓ | ✗ | Zugang zu tiefen Zuständen |
| diagnostischer RAM für Life-loss/Events | ✓ | ✗ | verifizierte Ground Truth |
| Seed- oder RNG-Zustand | ✗ | ✗ | verhindert seed-konditionierte Policies |
| Anpassung am Held-out-Panel | ✗ | ✗ | sonst keine Generalisierungsmessung |
| Spielanleitung | ✓ | nicht erforderlich | Konzeptinventar, keine operationale Wahrheit |

Clone/Restore darf beim Finden der Policy drei Rollen spielen: lokale
Systemidentifikation, kausale Sicherheitsdiagnose und checkpoint-basierte
Exploration. Ein Clone-Planer als Teacher ist optional. Berichtet wird immer die
Leistung des clone-freien Artefakts; privilegierte Orakelwerte werden separat
markiert.

### 3.3 Beobachtungsverträge

Die Ergebnisse werden in drei nicht austauschbare Regime getrennt:

- **RGB / visuell abgeleitet:** Pixel oder daraus durch Policycode extrahierte
  Objekte. Dies ist der härteste und am ehesten mit Pixel-RL vergleichbare Vertrag.
- **RAM-extrahierte Objekte:** OCAtari liefert Klasse, `x`, `y`, `w`, `h` und
  teilweise globale Werte. Das reduziert die Wahrnehmungsaufgabe erheblich und ist
  als eigene Studienachse zu berichten.
- **gemischt / roher RAM:** einzelne ältere Policies erhielten rohe RAM-Werte. Sie
  sind weder RGB-only noch mit dem sauberen Objektvertrag gleichzusetzen.

Ein OCAtari-Snapshot ist kein Markov-Zustand. Geschwindigkeit, Identität,
Objektalter, tatsächliche Wirkung der letzten Aktion und laufende Manöver fehlen.
Die Policy muss diese Größen aus mehreren Frames oder einem expliziten Belief State
rekonstruieren. Zugleich sind OCAtari-Boxen keine garantierten Kollisionsboxen:
Seaquest-Probes zeigten beispielsweise, dass die gemeldete Box des
`SurfaceSubmarine` die tödlichen Pixelzeilen überschätzte.

### 3.4 Sticky Actions und ausgeführte Aktionen

Für die aktuelle Hauptlinie gilt `repeat_action_probability = 0.25` in Suche und
Evaluation, typischerweise mit Frameskip 4. Damit wird fragile deterministische
Routenmemorisation sichtbar. In den verwendeten Setups variierten die Seeds
primär den Sticky-Action-RNG, während die zugrunde liegende ALE-Dynamik ansonsten
deterministisch blieb. Episoden verschiedener Seeds sind deshalb mechanisch stark
korreliert, können im Return aber hohe Varianz zeigen.

Die Folgen sind methodisch wichtig:

- lokale Reparaturen sollten nicht allein per episodischem Return akzeptiert
  werden;
- ein Aktionsmakro muss anhand sichtbaren Fortschritts geschlossen werden;
- die Policy sollte einen Posterior über die tatsächlich ausgeführte Aktion führen,
  wenn die Zustandswirkung nicht eindeutig ist;
- gleiche Todeszeitpunkte über Seeds sind oft ein Mechaniksignal, nicht
  unabhängige Stichproben.

Der historische Road-Runner-Vergleich illustriert den Effekt: dieselbe Makropolicy
erreichte deterministisch im Mittel 16.700 (`n=5`), mit Sticky Actions aber nur
5.050 (`n=10`). Das deterministische Ergebnis ist daher nicht Teil des fairen
Hauptprotokolls.

### 3.5 Messinstrumente

Die praktisch wertvollsten generischen Instrumente waren:

- **branch(setup, variants):** denselben Zustand restaurieren und mehrere Aktionen
  oder Skillvarianten vergleichen;
- **named checkpoints:** tiefe und irreversible Zustände über Sessions erreichbar
  machen, insbesondere für Montezuma und Pitfall;
- **raw-frame/object trace dump:** aufeinanderfolgende Beobachtungen unverarbeitet
  sichtbar machen;
- **verifizierter Life-loss-Detektor:** Freeze-Frames, Explosionen,
  Respawn-Invulnerabilität und persistierende Sprites überstehen;
- **collision/fatal-offset probes:** tatsächliche Geometrie statt gemeldeter Boxen
  messen;
- **schneller Evaluator:** kurze Panels in deutlich unter einer Minute halten.

Ein wichtiger negativer Befund war der Explosion-Freeze-Trap: Ein sieben Schritte
kurzer Rollout klassifizierte tödliche Aktionen fälschlich als sicher, weil die Welt
nach dem Treffer eingefroren und das Sprite noch sichtbar war. Ground-Truth-Detektoren
müssen daher selbst validiert werden.

### 3.6 Gedächtnis nach Lebensdauer

Das frühere `MEMORY.md` vermischte Fakten, Incumbents und nächste Schritte. Das
erzeugte Framing Lock-in: plausible nächste Schritte innerhalb einer falschen
Teacher/Student-Annahme wurden als Autorität vererbt. Die kanonische Trennung ist:

| Artefakt | Lebensdauer | Inhalt | Update-Regel |
| --- | --- | --- | --- |
| `MECHANICS.md` | langfristig | Regel, Evidenzquelle, Konfidenz, Scope, Gegenbeleg | konservativ und nachvollziehbar |
| `JOURNAL.md` | Stunden/Session | Incumbent, Versuche, offene Hypothese, nächster Test | darf schnell veralten |
| Ergebnisledger | dauerhaft | Commit, Policyhash, Panel, Seeds, Vertrag, Outcome | append-only / reserviert |
| Regression Cases | dauerhaft | kritische Frames, Zustände, Fähigkeiten | bei Capability-Gewinn erweitern |

Ein geerbter „Next Step“ ist ausdrücklich eine Hypothese aus einem früheren
Framing. Er muss vor Ausführung neu begründet werden.

### 3.7 Evaluation und Evidenzstufen

Die Versuche verwenden eine gestufte Evidenzhierarchie:

1. **diagnostischer Einzelzustand oder Einzelseed:** schnelle Falsifikation;
2. **Probe-Panel:** bestimmte Mechanik oder Failure Counter;
3. **Search-Panel:** adaptiv wiederverwendete Seeds für Kandidatenselektion;
4. **eingefrorenes Held-out-Panel:** einmalige Generalisierungsmessung;
5. **unabhängige Synthesereplikate:** neue Coding-Agent-Cold-Starts mit identischem
   Budget; bislang nicht systematisch vorhanden.

Pro Panel werden nach Möglichkeit Mittelwert, Median, IQM, 10%-Quantil, Range,
Katastrophenrate, Zielereignisse, natürliche Terminierungen und administrative
Zensierung berichtet. IQM wird als robuste Kenngröße verwendet, ersetzt aber keine
Unsicherheitsintervalle. Für eine finale Studie müssen hierarchische Bootstrap-
Intervalle sowohl über Synthesereplikate als auch über Environment-Seeds berechnet
werden.

Lokale Repairs sollen zusätzlich low-variance Counter verwenden, zum Beispiel
„empty-hold surface deaths“, erfolgreiche Lieferungen, Räume erreicht oder
Schatztransaktionen. In Seaquest bewegte sich der relevante Todescounter deutlich,
während der Return im Rauschen lag.

## 4. Scaffold als wissenschaftliches Betriebssystem

### 4.1 Minimaler Kern

Die leistungsfähigsten Sessions benötigten keine enge Controllergrammatik. Der
minimale Kern besteht aus:

- einem neutralen `START_PROMPT`, der Ziel, Freiheit und Evidenzdisziplin erklärt;
- `INTERFACE.md` mit exaktem Beobachtungs- und Aktionsvertrag;
- `TASK.md` mit Fairnessgrenze, Sticky-Protokoll und Evaluationsregeln;
- `GAME.md` beziehungsweise Manual als Konzeptinventar;
- einer ausführbaren Policydatei;
- `MECHANICS.md` und `JOURNAL.md` mit getrennter Lebensdauer;
- schnellen Probe-, Trace-, Checkpoint- und Evaluationstools;
- einem Panelledger und Artifact Audit.

Das Scaffold schreibt weder Teacher/Student, NUDGE, Decision Trees noch eine feste
Sketch-Grammatik vor. Policycode darf Zustandsmaschinen, Graphen, kleine Planner,
geschlossene Skills, gelerntes Mapping oder numerische Suche kombinieren.

### 4.2 Wissenschaftliche API statt Policy-API

Die wichtigste Infrastruktur dient nicht der direkten Aktionserzeugung, sondern der
Messung:

```text
find_state(predicate)
hold_player_at(x, y)
branch(setup, variants)
fatal_offsets(category)
save_checkpoint(name)
restore_checkpoint(name)
dump_trace(window, fields)
```

Diese Primitive sind generisch; ihre konkrete Implementierung kann pro Spiel
variieren. Entscheidend ist, dass der Agent Hypothesen billig und reproduzierbar
testen kann.

### 4.3 Policyarchitekturen als entdeckte Lösungen

Die erhaltenen Programme lassen sich nachträglich in wiederkehrende Bausteine
zerlegen, ohne diese vorab vorzuschreiben:

- **objektzentrierter Kurzfristplanner:** Asterix und Seaquest;
- **Goal Machine / Phasenautomat:** Frostbite und Private Eye;
- **visueller oder gelernter Ortsgraph:** Bank Heist, Venture, Montezuma;
- **reward-synchronisiertes Makro:** H.E.R.O.;
- **hazard- und skill-spezifische Zustände:** Kangaroo und Montezuma;
- **numerisch geerdeter kompakter Controller:** Pong.

Diese Vielfalt ist ein Argument gegen eine zu enge Policyklasse. Sie ist zugleich
eine Herausforderung für automatische Vergleichbarkeit und Kompression.

### 4.4 Mehrere Incumbents statt einer einzigen Score-Rangliste

Ein einzelner Incumbent begünstigt lokale Optima. Das Zielbild bewahrt parallel:

- den besten Return-Incumbent;
- den robustesten Safety-Incumbent;
- die tiefste Capability Frontier;
- strukturell diverse Explorationszweige.

Die historischen Git-Branches approximierten diese Trennung, aber ohne automatische
Genealogie oder Quality-Diversity-Auswahl. Für die kontrollierte Studie sollte jede
Policy einen Parent-Hash, ihre neu erreichte Capability und den Grund ihrer
Archivierung tragen. Dadurch kann ein sicherer, aber unproduktiver Controller
erhalten bleiben, ohne den einzigen Suchpfad zu dominieren.

## 5. Empirischer Korpus

### 5.1 Quellenhierarchie und Korrekturen

Die Konsolidierung verwendet folgende Priorität:

1. eingefrorene Policy plus rohes Summary-JSON;
2. vollständiges Branch-Journal und rohe Seedreturns;
3. archiviertes `ARCHIVE_RUN.md` oder Family-Summary;
4. kanonischer Projektstatus;
5. ältere Gesprächs- und Tabellenrekonstruktionen.

Dadurch werden vier frühere Unschärfen korrigiert:

- Seaquest besitzt inzwischen ein sauberes `n=20`-Held-out-Panel, nicht nur den
  historischen Suchwert;
- Venture RGB hatte im erhaltenen Search-Panel neunmal 600 und einmal 800, also
  Mittel 620 statt 600;
- der verifizierbare Road-Runner-Clone-Panelkern umfasst `n=9` Seeds 6–14; ein
  früher zusätzlich berichteter Seed konnte roh nicht rekonstruiert werden;
- Pitfall 9.536 ist der angezeigte Spielstand. Da Pitfall bei 2.000 startet,
  entspricht dies einem mittleren ALE-Return von 7.536.

### 5.2 Stärkste erhaltene clone-freie Endpunkte

#### RAM-extrahierte Objektverträge

| Spiel | Policy | M / Md / IQM | Panel | Qualifikation |
| --- | --- | ---: | --- | --- |
| Seaquest | Lane Planner | 98.845,5 / 96.560 / 96.623 | held-out `n=20` | frozen; 20 natürliche Enden |
| Private Eye | Case-one Skill Program | 86.855,8 / 96.706,5 / 96.562,5 | held-out `n=20` | frozen; 17/20 Fallabschlüsse |
| Kangaroo | Router | 30.600 / 30.600 / 30.600 | held-out `n=20` | frozen; kein Screen-2-Abschluss |
| Montezuma | Robust Route | 14.530 / 9.100 / 9.490 | held-out `n=20` | frozen; 10/20 guard-zensiert |
| Frostbite | LadderPolicy | 7.041 / 7.390 / 7.347 | held-out `n=20` | frozen; 18 Enden, 2 Truncations |
| Venture | Warden | 940 / 950 / 960 | held-out `n=20` | frozen; 20 natürliche Enden |
| Bank Heist | Driver | 636,45 / 630 / 618,3 | held-out `n=20` | frozen; 20 natürliche Enden |
| Solaris | Object Policy | 2.732,5 / 2.960 / — | held-out `n=8` | 2k-Decision-Cap |
| Gravitar | Object Policy | 200 / 250 / — | held-out `n=10` | geringe Progressrate |

#### RGB, visuell abgeleitete und gemischte Verträge

| Spiel | Policy | M / Md / IQM | Panel | Qualifikation |
| --- | --- | ---: | --- | --- |
| Asterix | RGB PlanningPolicy | 763.900 / 770.500 / — | held-out `n=5` | 5 volle 27k-Horizonte |
| H.E.R.O. | reward-synchronisierte Makros | 14.810 / 14.810 / — | held-out `n=5` | 5 natürliche Enden |
| Pitfall! | Vision Route | Display 9.536 / 9.566 / — | search `n=4` | ALE-Mittelreturn 7.536; kein Held-out |
| Beam Rider | RGB Component Policy | 7.365,75 / 5.174 / — | held-out `n=8` | Range 1.744–16.300 |
| River Raid | RGB Route+Engagement | 2.046 / 1.860 / — | validation `n=5` | 5 natürliche Enden |
| Space Invaders | mixed controller | 827,5 / 785 / — | held-out `n=10` | roher RAM; nicht RGB-only |
| Pong | Symbolic RGB/Object + CMA-ES | 13,5 / 13 / — | final `n=10` | Range +11 bis +17 |

Alle Werte sind Panelstatistiken fertiger Policies, nicht Mittelwerte über neue
Syntheseläufe. Die beiden Tabellen dürfen daher nicht als algorithmische
Erfolgswahrscheinlichkeit gelesen werden.

### 5.3 Human-normalized score

![Human-normalized score](figures/generated/human-normalized-score.png)

**Abbildung 2.** Human-normalized score (HNS) der stärksten erhaltenen clone-freien
Endpunkte. Farbe kodiert den Beobachtungsvertrag, Form die Evidenzgrenze, und jedes
Label zeigt `n`. Die x-Achse ist logarithmisch. Human- und Random-Baselines stammen
aus dem [DeepMind DQN Zoo](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py).
Für Pitfall wird ALE-Return statt Display-Score verwendet.

HNS wird berechnet als

\[
\operatorname{HNS}=100\frac{S_{agent}-S_{random}}{S_{human}-S_{random}}.
\]

Die Darstellung macht die Spannweite sichtbar, ist aber kein einheitlicher
Qualitätsbeweis:

- Asterix erreicht rund 9.208,5% HNS, allerdings auf `n=5` und am festen
  27k-Horizont.
- Kangaroo erreicht rund 1.024,1% HNS, obwohl die Policy Screen 2 nicht löst. Der
  Score belohnt eine lokal wiederholbare Farmingstrategie.
- Montezuma liegt nach Panelmittel bei rund 305,7% HNS, doch die Hälfte der
  Episoden ist zensiert und der Median beträgt nur 9.100.
- Seaquest, Frostbite und Private Eye liegen über der Human-Baseline innerhalb des
  RAM-extrahierten Objektvertrags; das ist kein Pixel-RL-Vergleich.
- Gravitar und River Raid markieren echte Schwächen statt nur fehlender
  Berichtshärtung.

### 5.4 Such-zu-Held-out-Retention

![Search-to-held-out retention](figures/generated/search-heldout-retention.png)

**Abbildung 3.** Verhältnis aus Held-out-IQM und Search-IQM für Policies mit
vergleichbaren Panels. Seaquest, Frostbite, beide Bank-Heist-Linien, Venture und
Kangaroo behielten den Großteil ihrer Search-Leistung. Montezuma fiel auf 27,7%.
Werte über 100% sind Samplingvariation, keine nachträgliche Verbesserung.

Diese Grafik ist für die Methodenbewertung aussagekräftiger als ein Bestscore.
Insbesondere zeigt Montezuma, dass tiefe Capability und hohe Suchreturns mit
zeitlicher Überanpassung vereinbar sind. Die Guard-Zensierung macht den absoluten
Held-out-Wert zusätzlich unsicher; sie entschuldigt aber nicht den massiven Einbruch.

### 5.5 Privilegierte und nicht vergleichbare Referenzen

| Spiel | Variante | Ergebnis | Panel | Warum separat? |
| --- | --- | ---: | --- | --- |
| Asterix | RAM + Clone/Restore oracle | 936.333 / 934.000 | held-out `n=3` | Clone in Entscheidungsschleife |
| Seaquest | RAM + Clone Safety Shield | 133.696,7 / 144.240 | held-out `n=3` | Clone in Entscheidungsschleife; Range 17.630–239.220 |
| Road Runner | Clone Lookahead | M 41.200 | verifiziert `n=9` | Clone in Entscheidungsschleife |
| Frostbite | Clone simulator | max. 5.640 | Einzel-Suchresultat | kein Panel, kein Deploymentartefakt |
| Road Runner | sticky RAM macro | M 5.050, max. 6.600 | `n=10` | fair sticky, aber anderes Objektregime |
| Road Runner | identisches Makro, deterministisch | M 16.700 | `n=5` | Sticky Actions aus; Protokollverletzung |
| Kangaroo | `expert_v4` | M 2.120; 6/20 Screen-1 | fresh `n=20` | privilegierte Felder |

Privilegierte Referenzen sind wertvoll als Capability Frontier oder
Diagnoseinstrument. Sie dürfen nicht mit clone-freien Endpunkten zu einer einzigen
Rangliste vermischt werden.

## 6. Fallstudien

### 6.1 Asterix: kompakter latenter Zustand und Repräsentationsreparatur

Asterix ist der stärkste RGB-Befund. Das Spiel ließ sich als kleiner latenter
Zustand aus acht Lanes, Spielerposition, Objekten, Ankunftszeiten und
Geschwindigkeitsregime repräsentieren. Darauf entstand ein probabilistischer
18-Schritt-Planer mit explizitem Sticky-Action-Modell. Die RGB PlanningPolicy
erreichte auf Seeds 200–204 Returns von 744.000, 742.000, 782.500, 780.500 und
770.500, also Mittel 763.900 und Median 770.500. Alle Episoden liefen bis zum
27.000-Decision-Horizont.

Der lehrreichste Repair war nicht Planeroptimierung. Die Lokalisierung des Spielers
über einen Farbmedian war falsch; Connected Components reparierten die
Objektidentität. Auf einem diagnostischen Seed stieg der Return von 21.400 auf
415.500. Das stützt die These, dass eine einzige Repräsentationskorrektur größere
Wirkung haben kann als viele lokale Policyänderungen.

Grenzen: `n=5` ist klein, alle Episoden sind horizon-truncated, und es fehlen neue
Coding-Agent-Synthesereplikate. Das Ergebnis belegt eine starke Policy, nicht die
Wiederholbarkeit der Entdeckung.

### 6.2 Seaquest: Surfacing als Transaktion statt Sauerstoffproblem

Seaquest war die produktivste mechanics-first Fallstudie. Exakte Objektkoordinaten
ermöglichten die Identifikation eines 4-Pixel-Bewegungsrasters, fester Lanes und der
Torpedoemission relativ zur Spielerposition. Der entscheidende Scorehebel war jedoch
nicht die zunächst prominent erscheinende Sauerstoffanzeige. Auftauchen ist eine
mehrschrittige Restock-Transaktion: Es kostet einen Taucher, ist mit leerem Hold
tödlich und immobilisiert das U-Boot während des Refills.

Die Repair „nicht mit leerem Hold auftauchen“ erhöhte Search-IQM von 64.958 auf
104.416. Ein anschließendes Modell sicherer Oberflächenkorridore adressierte die
Gefahr während der Immobilisierung. Der eingefrorene Lane Planner erreichte auf 20
neuen Seeds Mittel 98.845,5, Median 96.560 und IQM 96.623; alle Episoden endeten
natürlich.

Clone/Restore war hier als `safety_audit` wertvoll: Vor Todeszuständen wurden alle
Bewegungsprimitive aus demselben Snapshot verzweigt und mit der Policyvorhersage
verglichen. Das entdeckte sowohl false-safe als auch false-unsafe Regionen. Ein
generischer geglätteter Velocity-Tracker half dagegen nicht; seine Verzögerung bei
frischen Torpedotracks erhöhte den Mehrschrittfehler. Track-Assoziation blieb
nützlich, geglättete Dynamik nicht.

### 6.3 Seaquest Teacher/Student: optionales Werkzeug, keine Leitarchitektur

Eine separate `n=20`-Studie verglich Snapshot-Baseline, vorgeschriebenen temporalen
Layer, direkte diagnostische Reparatur und DAgger-Student:

| Variante | Mittel | Median | IQM | 10%-Quantil |
| --- | ---: | ---: | ---: | ---: |
| Snapshot baseline | 826,5 | 310 | 481 | 158 |
| temporal baseline | 602,5 | 140 | 214 | 96 |
| direct diagnostic repair | 932,5 | 775 | 884 | 158 |
| distilled student | 359 | 350 | 358 | 276 |

Der Student erzielte null Lieferungen und eine Katastrophenrate von 100% unter der
damaligen Metrik. Teacher/Student hatte das Counterexample-Paradigma nicht ersetzt;
es kodierte hier eine falsche Annahme über die Problemstruktur. Der spätere
Mechanics-first Lane Planner lag zwei Größenordnungen höher.

### 6.4 Frostbite: Zielmodus, Plattformdynamik und geschlossene Phasen

Frostbite demonstriert, dass Teacher/Student punktuell nützlich sein kann. Eine
frühe Clone-Teacher/Repair/Student-Linie erreichte auf Held-out konsistent 1.150 und
übertrug damit die grobe Fähigkeit, einmal ein Igloo zu betreten. Die spätere
LadderPolicy entdeckte weitere Regeln und erreichte IQM 7.347.

Der größte Einzelschritt war semantisch: Nach Fertigstellung muss das Igloo mit
`UP`, nicht mit `DOWN`, betreten werden. Search-IQM stieg von 240 auf 2.989. Eine
Support-Window-Marge plus kurze Driftvorhersage erhöhte 2.989 auf 4.572. Weitere
Repairs modellierten Bear-Passagen, den sicheren Hideout und Temperaturkosten.

Auf Held-out (`n=20`) erzielte die Policy Mittel 7.041, Median 7.390 und IQM 7.347.
Die Search-IQM-Retention betrug 99,1%. Dies ist stärkere Generalisierungsevidenz als
der einzelne historische Clone-Maximalwert 5.640.

### 6.5 Bank Heist: implizite Topologie aus Bewegung

Bank Heist stellte keine ausreichenden Wandobjekte bereit. Zwei unabhängige
Programmlinien lernten deshalb eine Karte über beobachtete Bewegungsblockaden und
verbanden sie mit Pursuit, Treibstoff- und Gefahrenlogik. Der stärkere `Driver`
erreichte Held-out Mittel 636,45, Median 630 und IQM 618,3 (`n=20`). Die separate
`Topology Pursuit`-Linie erreichte IQM 352 auf einem anderen frischen 20er-Panel.
Die historische RGB-BFS-Policy lag bei Mittel 152 (`n=5`), eine explizit geerdete
Pursuit-Variante explorativ bei Mittel 276,7 (`n=3`).

Die Reihenfolge legt nahe, dass persistente Topologie und mechanics-first Repair
nützlich waren. Sie ist jedoch keine kontrollierte Ablation: Beobachtungsvertrag,
Scaffold, Agent und Panels unterschieden sich.

### 6.6 Private Eye: lange Fallstruktur und Erfolgsereignisse

Das Case-one Skill Program erreichte auf dem eingefrorenen Held-out-Panel Mittel
86.855,8, Median 96.706,5 und IQM 96.562,5. Die starke Differenz zwischen Mittel und
Median entsteht durch drei fehlgeschlagene Fallabschlüsse, darunter ein Return von
-100; 17/20 Episoden schlossen Fall 1. Keine Episode verlor ein Leben.

Nach Einsicht in dieses Panel reparierte eine Timeout-Variante die Route und schloss
auf 80 frischen Seeds 79/80 Fälle bei IQM 96.925,5. Dieses große Panel ist wertvolle
Robustheitsevidenz, aber **kein** unangetastetes Held-out mehr: Die Reparatur wurde
nach dem ersten Held-out gewählt. Im Paper ist der eingefrorene 20er-Wert primär,
der Fresh-80-Wert post-hoc.

### 6.7 Kangaroo: Score-Gaming als wissenschaftlich nützlicher Fehler

Die Router-Policy verbesserte sich von 2.700 auf 30.600, fast ohne neue Navigation.
Sie entdeckte, dass Schläge eine Wind-up- und Recoveryphase haben, `FIRE` nicht als
Dauerfeuer wirkt und die Ausrichtung vor dem Wurf entscheidend ist. Das
Zeit-/Distanzband erhöhte 2.800 auf 13.822, korrektes Facing 13.822 auf 30.200.

Der finale Held-out-Wert war auf allen 20 Seeds exakt 30.600. Dennoch löste die
Policy Screen 2 nicht. Sie farmte Monkey-Rewards und starb timerbedingt. Eine andere
Route-Policy erreichte nur Mittel 2.250, war aber als Navigationsartefakt anders
ausgerichtet. Der Fall zeigt:

- Return und Capability müssen getrennt berichtet werden;
- niedrige Varianz kann eine stabile lokale Ausbeutung statt Robustheit bedeuten;
- Human-normalized score kann bei ausnutzbaren Rewardloops irreführen.

### 6.8 Venture: gelerntes Mapping und handlungsabhängiges Schießen

Venture lieferte kaum direkte Geometrieobjekte. Die Policy lernte deshalb eine
Level-1-Hall-Map aus Bewegungsblockaden und speicherte sie als kompaktes Bitmasken-
Layout. Zwei Mechanikrepairs waren entscheidend: Nach dem Schatz lohnt das Schießen
auf Hostiles (IQM 200 → 711), und directional `FIRE` bewegt gleichzeitig die Figur,
weshalb Facing explizit verfolgt werden muss (756 → 878). Die Held-out-IQM lag bei
960 (`n=20`), also leicht über dem Search-Panel.

Die historische RGB-Routenpolicy erreichte auf dem adaptiven Search-Panel Mittel
620 und Median 600 (`n=10`). Typed-Sketch-Grounding erreichte 700 auf nur zwei Seeds;
die Resultate tauschten sich im Wesentlichen, sodass kein robuster Gewinn belegt ist.

### 6.9 Montezuma's Revenge: Capability ohne robuste zeitliche Abstraktion

Montezuma erforderte benannte Checkpoints, da relevante Mechaniken viele präzise
Aktionen hinter dem Startzustand liegen. Die Policy lernte einen tiefen Skillgraph,
schloss Level 1 in erfolgreichen Läufen, bankte Juwelen und Amulett in Level 2,
verwendete Schlüssel und Schwert und passierte den rechten Barrier-Skull. Eine
Hazard-Clock-Diagnose erreichte 99,16% Vorhersageübereinstimmung über 115.444
Beobachtungen; die verbleibenden Abweichungen wurden als Extraktionsartefakte
attribuiert.

Trotz dieser Capability war die Route timing-gekoppelt. Auf dem wiederverwendeten
Panel lagen Median 34.300 und IQM 34.256 (`n=15`). Held-out fielen sie auf Median
9.100 und IQM 9.490 (`n=20`); zehn Episoden waren guard-zensiert. Ein breiter
Fresh-30-Diagnoselauf bestätigte Median 9.100. Montezuma ist damit die klarste
Gegeninstanz gegen die Annahme, dass ein beeindruckendes Makro bereits eine robuste
closed-loop Option ist.

### 6.10 Pitfall: hohe Route, Survival Collapse und Patch Accretion

Die Vision Route erreichte auf vier Suchseeds einen angezeigten Mittelwert 9.536
(ALE-Return 7.536), aber kein Held-out-Panel. Die Policy wuchs auf 605 Zeilen mit
54 Szenen, Timern, Koordinaten und Ausnahmen. Sie löste beobachtete Situationen,
komprimierte sie jedoch nicht zu einem übertragbaren Orts- und Mechanikmodell.

Die alternative Pulse-Survival-Policy überlebte vier volle Zeitlimits, behielt aber
den Startscore 2.000 und damit ALE-Return 0. Das ist der kanonische Survival-Collapse:
Überleben maximiert Zustandsdauer, entfernt den Agenten aber aus zielrelevanten
Zuständen.

### 6.11 Weitere Spiele

- **H.E.R.O.:** reward-synchronisierte RGB-Makros erreichten exakt 14.810 auf fünf
  Held-out-Seeds und natürliche Zielenden. Ein späterer Object Gap Planner lag bei
  Mittel 11.480 (`n=10`). Das Makro ist leistungsfähig, aber neue Timing- oder
  Raummechaniken bleiben ein Open-loop-Risiko.
- **Beam Rider:** Mittel 7.365,75, Median 5.174 und Range 1.744–16.300 (`n=8`)
  zeigen hohe Tail-Sensitivität; der Mittelwert allein überzeichnet den typischen
  Lauf.
- **River Raid:** die RGB-Policy erreichte Mittel 2.046 (`n=5`); automatisches
  Grounding lag explorativ bei 2.227 (`n=3`). Das kleine und adaptive Panel erlaubt
  keine starke Grounding-Aussage.
- **Pong:** ein kompakter symbolischer RGB/Object-Controller plus CMA-ES erreichte
  +13,5 im Mittel auf zehn finalen Sticky-Seeds. Dies ist der sauberste positive
  Befund für numerische Grounding-Suche in einer bereits passenden Struktur.
- **Gravitar:** Mittel 200 auf zehn Held-out-Seeds bleibt nahezu auf Random-Niveau.
  Das Framework identifizierte keine hinreichende Fortschrittsstruktur.
- **Solaris:** Mittel 2.732,5 auf acht Seeds ist durch eine 2.000-Decision-Grenze
  administrativ zensiert und nur eingeschränkt mit Standardreturns vergleichbar.
- **Space Invaders:** Mittel 827,5 und Median 785 (`n=10`) stammen aus einem
  gemischten RGB/RAM-Vertrag und dürfen nicht als RGB-only gelten.
- **Road Runner:** Clone Lookahead erreichte auf dem roh verifizierbaren Kernpanel
  Mittel 41.200 (`n=9`), ist aber zur Inferenz privilegiert. Der große Sticky-
  Einbruch derselben Makropolicy ist methodisch wichtiger als der Maximalwert.

## 7. Mechanikentdeckung als dominanter Leistungshebel

![Mechanics repair effects](figures/generated/mechanics-repair-effects.png)

**Abbildung 4.** Ausgewählte vor/nach-Vergleiche aus den Suchjournalen. Blau zeigt
Search-Panel-Vergleiche, violett den Asterix-Einzelseed. Die Werte sind
Prozessevidenz, keine randomisierten kausalen Effektschätzer.

Über Spiele hinweg wiederholt sich dasselbe Muster:

1. Der Agent beobachtet ein Verhalten, das unter seinem aktuellen Modell
   unverständlich ist.
2. Eine kurze Intervention isoliert eine Mechanik.
3. Eine strukturelle Regel beseitigt eine ganze Fehlerfamilie.
4. Erst danach werden numerische Grenzen sinnvoll.

Die stärksten Repairfaktoren waren:

| Spiel | entdeckte Regel | beobachtete Änderung |
| --- | --- | ---: |
| Asterix | Connected Component statt Farbmedian | 21.400 → 415.500 auf einem Seed, 19,42× |
| Frostbite | fertiges Igloo mit `UP` betreten | IQM 240 → 2.989, 12,45× |
| Kangaroo | Wind-up/Recovery und Distanzband des Schlags | 2.800 → 13.822, 4,94× |
| Venture | nach Schatzaufnahme Hostiles schießen | IQM 200 → 711, 3,56× |
| Kangaroo | vor Wurf ausrichten, Dodge priorisieren | 13.822 → 30.200, 2,18× |
| Seaquest | Auftauchen mit leerem Hold verhindern | IQM 64.958 → 104.416, 1,61× |
| Frostbite | Supportmarge und kurze Driftprognose | IQM 2.989 → 4.572, 1,53× |

Threshold-Sweeps waren nicht nutzlos, aber nur dann zuverlässig, wenn die
zugrunde liegende Struktur bereits richtig war. Die Grounding-Experimente in Bank
Heist, River Raid und Venture lieferten kleine oder unklare Gewinne; Pong war die
positive Ausnahme.

## 8. Was sich als nützlich, unnötig oder irreführend erwies

### 8.1 Genuin nützlich

- **exakte Objektkoordinaten:** ermöglichten Geometrie, Raster und relative
  Emissionsregeln;
- **temporale Objektassoziation:** Trackkontinuität ist schwierig und wiederverwendbar;
- **Clone/Restore als Messinstrument:** besonders für kausale Sicherheit und tiefe
  Zustände;
- **Manual als Konzeptinventar:** sagt, wonach man suchen sollte, ohne die
  operationale Regel vorwegzunehmen;
- **Rohtrace-Dumps:** verhinderten, dass bereits interpretierte Features die
  Diagnose verzerren;
- **zielnahe Ereigniscounter:** lieferten mehr Power für lokale Repairs als Return;
- **schnelle Measure-and-revert-Zyklen:** machten viele Hypothesen pro Stunde möglich;
- **frozen panels und Artifact Audit:** trennten Entdeckung von Evaluation;
- **persistente Checkpoints:** waren für sparse, tiefe Spiele unverzichtbar.

### 8.2 Nur optional

- **Teacher/DAgger:** kann einen bereits sinnvollen Skill übertragen, wie der frühe
  Frostbite-Zielmodus zeigt, ist aber keine universelle Hauptarchitektur;
- **generische temporale Layer:** Assoziation half; geglättete Geschwindigkeit und
  ein ungenutztes Action-effect belief belasteten Seaquest;
- **typisierte Policy-Holes und CMA-ES:** helfen bei korrekter Programmskizze, lösen
  aber keine fehlenden Mechaniken;
- **Kompressionsmanifest:** als spätere Diagnose nützlich, als frühes Optimierungsziel
  ein falscher Anreiz.

### 8.3 Aktiv irreführend

- die vorgeschriebene Frage „Wie viel Teacherleistung überlebt Distillation?“, wenn
  der Teacher selbst falsche Mechanikannahmen besitzt;
- geerbte Next Steps ohne Kennzeichnung ihres Framings;
- ein großer Safety-Radius als Ersatz für Erreichbarkeitsmodellierung;
- einzelne OCAtari-Boxen als Kollisionswahrheit;
- kurze Rollouts ohne verifizierte Death-/Respawn-Erkennung;
- Score als einziges Zielmaß;
- das Vermischen von Search-, Held-out-, Clone- und Beobachtungsregimen.

## 9. Wiederkehrende Fehlermuster

### 9.1 Survival Collapse

Seaquest, Pitfall, Bank Heist und H.E.R.O. fanden zeitweise Policies, die lange
überleben, aber kaum zielrelevante Zustände besuchen. Die Abhilfe ist nicht
„weniger Sicherheit“, sondern eine explizite Goal Machine und survival-adjusted
reward rate.

### 9.2 Patch Accretion

Pitfall ist der Extremfall. Viele lokale Ausnahmen erhöhen Search-Return, ohne die
Mechanikzahl zu komprimieren. Ein geeignetes Forschungsmaß ist

\[
C = \frac{\Delta\text{gelöste Räume/Situationen}}
         {\Delta\text{neue Regeln, Konstanten und Szenenausnahmen}}.
\]

Ein lernendes System sollte über Zeit steigendes oder stabiles \(C\) zeigen. Wenn
jede Szene eine neue Konstante benötigt, memorisiert es.

### 9.3 Open-loop Route Memorization

H.E.R.O., Venture, Pitfall und besonders Montezuma zeigten erfolgreiche Makros, die
beim ersten neuen Timing kippen. Closed-loop Skills benötigen sichtbare
Fortschritts-, Erfolgs- und Abbruchbedingungen. Montezumas 27,7%-Retention ist der
stärkste quantitative Beleg.

### 9.4 Single-frame Aliasing

RGB-Policies verwechselten Spieler mit Lampen, Explosionen, Wänden oder
Animationsspuren. Objektverträge entfernen einige Wahrnehmungsfehler, aber nicht
Identität und Dynamik. Temporale Wahrnehmung bleibt ein Kernproblem.

### 9.5 Fehlende Unsicherheitsrepräsentation

Viele Policies behandeln `x=119`, Gefahrenradius 13 oder acht Wait-Aktionen als
exakte Wahrheiten. Sticky Actions, variable Geschwindigkeit und Detektionsfehler
erzeugen jedoch Verteilungen. Nur Asterix modellierte Sticky Action und
Ankunftszeiten systematisch probabilistisch; sonst blieb Unsicherheit überwiegend
ad hoc.

### 9.6 Reactive Safety Wall

In Seaquest, Beam Rider, River Raid und Bank Heist können Gegner während eines
mehrschrittigen Manövers eintreffen. Ein immer größerer Radius blockiert schließlich
jede produktive Aktion. Seaquest zeigte den besseren Weg: zeitlich begrenzte
Erreichbarkeit und Korridorprüfung.

### 9.7 Metric–Capability Divergence

Kangaroo maximierte Score ohne Screenfortschritt; Pitfall maximierte Überlebenszeit
ohne Reward. Capability Frontiers – Räume, Fälle, Lieferungen, Schätze, Level – sind
deshalb gleichrangige Outcomes.

### 9.8 Adaptive Panel Leakage und administrative Zensierung

Private Eyes Fresh-80-Panel wurde erst nach einem Held-out-Repair erhoben und ist
post-hoc. Montezuma und Solaris besitzen guard- oder horizon-zensierte Episoden.
Solche Ergebnisse sind nicht ungültig, müssen aber anders interpretiert werden als
vollständige unangetastete Episoden.

## 10. Stand der ursprünglichen Kerndiagnose

Die ursprüngliche Diagnose bezeichnete das System als leistungsfähigen autonomen
Debugging- und Reparaturprozess, aber noch nicht als allgemeines Lernsystem. Dieser
Befund bleibt im Kern bestehen. Die folgende Matrix zeigt, was inzwischen
untersucht wurde:

| ursprünglich fehlende Komponente | aktueller Stand | Evidenz | offene Lücke |
| --- | --- | --- | --- |
| strukturiertes Episodengedächtnis | **teilweise** | Ergebnisledger, Journals, rohe Summaries | kein allgemeiner querybarer Trajectory/Event Store |
| Failure Mining | **manuell stark, automatisch schwach** | Death-/stall-counter, Safety Audit | kein generisches Clustering |
| temporales Tracking | **teilweise** | Trackassoziation nützlich | Identitätsbelief und kalibrierte Unsicherheit fehlen |
| Sticky-/Action Belief | **punktuell** | Asterix probabilistisch; sonst Effect-Heuristiken | kein einheitlicher Posterior |
| automatische Systemidentifikation | **agentisch, nicht automatisch** | Raster, Kollisionsboxen, Hazard Clock | Probes werden meist frei programmiert |
| wiederverwendbare Skills | **pro Spiel vorhanden** | Goal Machines, Router, Skillgraphen | keine automatische Optionsextraktion |
| gelernte Dynamikmodelle | **lokal symbolisch** | Lane-, Drift-, Hazardmodelle | kein allgemeines gelerntes World Model |
| visuelle Ortsgraphen | **mehrfach** | Bank, Venture, Montezuma | unterschiedliche ad-hoc Repräsentationen |
| prädiktive Multi-Object-Planung | **starker Einzelfall** | Asterix, Seaquest | nicht generisch transferiert |
| robuste Parameteroptimierung | **gemischt** | Pong positiv; drei Grounding-Fälle schwach | keine populationsbasierte gemeinsame Optimierung |
| Policy-Population / Quality Diversity | **nicht umgesetzt** | Branches bewahren Alternativen | keine echte Genealogie oder QD-Suche |
| Offline-Regression | **teilweise** | frozen panels, Capability Cases | keine breite automatische Frame-Suite |
| Kompressionsmaß | **konzeptuell** | Pitfall als Negativbeispiel | noch nicht instrumentiert |

Das Projekt hat also wesentliche Phänomene empirisch charakterisiert und einen
funktionierenden mechanics-first Arbeitsprozess gefunden. Es besitzt jedoch noch
keine maschinenlesbare, probabilistische und automatisch generalisierende
Lernarchitektur im ursprünglichen Zielbild.

## 11. Wissenschaftliche Interpretation

### 11.1 Was die Daten stützen

1. **Existenz:** Coding Agents können aus Traces und Interaktionen sehr starke
   ausführbare Atari-Policies entwickeln.
2. **Mechanikhebel:** Diskrete Mechanik- und Repräsentationsentdeckungen erklären
   mehrere der größten beobachteten Sprünge.
3. **Privilegientrennung:** Starke clone-freie Artefakte können aus einem
   privilegierten Discovery-Prozess hervorgehen.
4. **Breite:** Das Prinzip funktionierte in reaktiven, navigationalen,
   ressourcenbasierten und sparse-reward Spielen, wenn auch sehr ungleich.
5. **Counterexamples:** Tode, Stalls, missed rewards und Retention Gaps waren
   praktisch informativer als Score allein.

### 11.2 Was die Daten nicht stützen

1. **Keine Algorithmus-Erfolgsrate:** Fast alle Zahlen stammen aus einem
   erfolgreichen kumulativen Syntheseverlauf, nicht aus mehreren neutralen
   Replikaten.
2. **Kein einheitlicher Beobachtungsvertrag:** Objekt- und RGB-Ergebnisse dürfen
   nicht aggregiert als derselbe Benchmark gelten.
3. **Kein fairer Sample-efficiency-Vergleich:** Token, Agentzeit, menschliche
   Interventionen und Environment-Schritte wurden historisch nicht vollständig
   geloggt.
4. **Keine SOTA-Behauptung:** Referenzagenten, ALE-Versionen, Horizons und
   Life-/Termination-Semantik sind nicht durchgängig harmonisiert.
5. **Keine vollständige Interpretierbarkeit:** Lesbarer Code kann 600 Zeilen
   Sonderfälle enthalten. Verständlichkeit muss empirisch oder strukturell
   bewertet werden.
6. **Keine echte Cold-start-Studie:** Mehrere Runs wurden zwar „frisch“ gestartet,
   aber Prompts, Scaffolds, menschliche Hinweise und frühere Mechanikkenntnis waren
   nicht kontrolliert. Der aktuelle Projektstatus bezeichnet Seaquest ausdrücklich
   als warmes Capability-Ergebnis.

### 11.3 Warum der negative Montezuma-Befund wertvoll ist

Montezuma verhindert eine zu optimistische Schlussfolgerung. Der Agent entdeckte
tiefe Skills und ein sehr genaues Hazardmodell, aber keine ausreichend robuste
Repräsentation der zeitlichen Phase. Die Suchleistung sah „gelöst“ aus, während der
Held-out-Einbruch dramatisch war. Ein Paper, das diesen Fehler offen analysiert,
liefert mehr wissenschaftlichen Wert als eine reine Bestscore-Sammlung.

## 12. Threats to Validity

### 12.1 Interne Validität

- Agenten, Prompts, Reasoning-Effort und Budgets wechselten; spätere Läufe nutzten
  unter anderem `gpt-5.6-sol` mit hohem Reasoning-Effort sowie Claude-Sessions.
- Menschen wählten Umgebungen, gaben Feedback und beeinflussten Startprompts.
- Viele Search-Seeds wurden adaptiv wiederverwendet.
- Einige Vergleiche änderten gleichzeitig Scaffold, Beobachtung und Policyklasse.
- Lokale vor/nach-Repairs wurden nicht randomisiert; Regression to the mean ist
  möglich.

### 12.2 Konstruktvalidität

- Return kann Survival, Farming oder unvollständige Capabilities belohnen.
- HNS übernimmt historische Human-/Random-Baselines und gleicht unterschiedliche
  Horizons oder Zensierungen nicht aus.
- Codezeilen sind kein valides Interpretierbarkeitsmaß.
- „Mechanikregel“ ist noch nicht formal typisiert; zwei Beobachter könnten Regeln
  unterschiedlich zählen.

### 12.3 Externe Validität

- Atari ist schnell, diskret und wiederholbar; Übertragbarkeit auf Robotik oder
  offene Softwareumgebungen ist ungeklärt.
- RAM-extrahierte Objektverträge umgehen einen großen Teil der Perzeption.
- Manuals liefern Vorwissen über vorhandene Konzepte.
- Der Ansatz wurde auf einer selektierten Menge von Spielen und erfolgreichen
  Branches entwickelt.

### 12.4 Statistische Validität

- Historische Panels reichen von `n=1` bis `n=80`; mehrere zentrale RGB-Werte haben
  nur `n=4–8`.
- Environment-Seeds sind keine unabhängigen Synthesereplikate.
- Konfidenzintervalle fehlen in den erhaltenen Reports.
- Guard- und Horizon-Zensierung wird nicht durch Survival-Analyse modelliert.
- Selektionsbias durch die Aufbewahrung guter Branches ist wahrscheinlich.

## 13. Forschungsprogramm für Thesis und Paper

### 13.1 Primäre experimentelle Einheit

Die experimentelle Einheit muss ein **vollständiger Coding-Agent-Syntheselauf**
sein, nicht ein Atari-Seed. Jeder Lauf beginnt mit identischem neutralem Scaffold,
neuem Kontext und ohne frühere spielbezogene Mechanikkenntnis. Pro Bedingung und
Spiel sollten mindestens drei, besser fünf Synthesereplikate ausgeführt werden.

Zu fixieren sind:

- Coding-Agent-Modell, Reasoning-Effort und Toolrechte;
- Wall-clock-, Token- und Environment-Interaktionsbudget;
- Manual und Beobachtungsvertrag;
- Startprompt und initiale Policy;
- Search-, Probe- und endgültiges Held-out-Panel;
- erlaubte menschliche Eingriffe;
- Softwareversionen, ROM, ALE, OCAtari und Frameskip.

### 13.2 Empfohlene Hauptstudie

Ein realistisches Paperdesign verwendet sechs Spiele:

- **Asterix:** kompaktes objektzentriertes Planning und starke RGB-Referenz;
- **Seaquest:** reaktive Sicherheit, Ressourcen und bekannte Mechanikhebel;
- **Frostbite:** Phasen, moving platforms und closed-loop Ziele;
- **Bank Heist:** Mapping ohne explizite Wände;
- **Pitfall:** Kompression und Survival Collapse;
- **Montezuma:** sparse reward, Checkpoints und zeitliche Generalisierung.

Private Eye, Kangaroo und Venture eignen sich als zusätzliche Capability- und
Metric-Divergence-Fallstudien.

### 13.3 Zentrale Ablationen

| Bedingung | Unterschiede | beantwortete Frage |
| --- | --- | --- |
| Return-only code search | Trace + Score, kein Mechanikdeliverable | Baseline für H1 |
| Mechanics-first | Hypothese, Probe, `MECHANICS.md` verpflichtend | Wert des Framings |
| no privileged probes | kein Clone/RAM-Diagnose | Wert aktiver Intervention |
| no persistent mechanics | nur Session-Journal | Wert langlebigen Wissens |
| RGB vs RAM objects | identische Lernschleife | Repräsentationskosten |
| independent vs cumulative | kein vs geerbtes Mechanikwissen | Discovery vs Weiterentwicklung |
| optional teacher | Teacher/DAgger verfügbar, nicht erzwungen | wann Transfer hilft |

Die Bedingungen sollten minimale Verfahrensrestriktionen enthalten. Der Coding
Agent darf innerhalb der Informationsgrenze frei entscheiden, welche
Policyarchitektur er baut.

### 13.4 Primäre Outcomes

- finaler Held-out-IQM und Bootstrap-Intervall;
- Erfolgswahrscheinlichkeit eines Syntheselaufs, definierte Capability zu erreichen;
- Zeit, Tokens und Interaktionen bis zur Capability;
- unteres Quantil und Katastrophenrate;
- Zahl gelöster Räume, Fälle, Lieferungen oder Levels;
- Search-to-held-out-Retention;
- Zahl bestätigter, falsifizierter und später revidierter Mechanikregeln;
- Kompression: neue Konzepte relativ zu neu gelösten Situationen;
- Artifact-Audit-Passrate.

Über Spiele sollten robuste normalisierte Aggregate, Performance Profiles und
Stratified Bootstrap nach den Empfehlungen von Agarwal et al. berichtet werden.

### 13.5 Datenerhebung pro Iteration

Jede akzeptierte oder verworfene Änderung sollte als strukturierte Episode
gespeichert werden:

```json
{
  "parent_policy": "sha256:...",
  "counterexample": {"type": "death", "checkpoint": "surface-entry"},
  "hypothesis": "surfacing with empty hold causes life loss",
  "prediction": "guard removes empty-hold surface deaths",
  "falsification": "any verified empty-hold survival under matched setup",
  "probe": {"tool": "branch", "variants": 9},
  "evidence": {"status": "supported", "confidence": 0.95},
  "edit": {"files": ["policy.py"], "class": "goal/safety"},
  "local_metric": {"name": "empty_hold_surface_deaths", "before": 26, "after": 6},
  "panel": {"role": "search", "seeds": "reserved-id", "iqm": 104416}
}
```

Dieser Store ermöglicht Failure Clustering, Regressionssuche und eine spätere
quantitative Analyse des tatsächlichen Lernprozesses.

### 13.6 Paperbeiträge, die nach Härtung tragfähig wären

1. eine offene Methodik für counterexample-guided mechanics discovery durch Coding
   Agents;
2. eine Informationsfirewall zwischen privilegierter Diagnose und clone-freier
   Inferenz;
3. ein generischer wissenschaftlicher Probe-/Checkpoint-Scaffold;
4. ein Datensatz aus Mechanikhypothesen, Interventionen, Codepatches und Outcomes;
5. eine Multi-Game-Studie mit unabhängigen Synthesereplikaten;
6. eine qualitative Taxonomie erfolgreicher und fehlgeschlagener Repairs.

## 14. Vollständiges Ergebnisinventar

Die folgende Übersicht enthält alle materiellen Endpunkte und pivotalen Ablationen,
die im Projektstand rekonstruiert wurden. Das [JSON-Register](data/results.json) ist
für exakte Felder und Quellen normativ.

### 14.1 Aktuelle object-centric Foundry-Linie

| Spiel / Variante | Panel | n | M / Md / IQM | Status |
| --- | --- | ---: | ---: | --- |
| Seaquest Lane held-out | frozen held-out | 20 | 98.845,5 / 96.560 / 96.623 | primär |
| Seaquest Lane search | probe+search | 15 | 106.837,3 / 89.750 / 101.128,9 | adaptiv |
| Frostbite Ladder held-out | frozen held-out | 20 | 7.041 / 7.390 / 7.347 | primär |
| Frostbite Ladder search | probe+search | 15 | 8.120 / 7.550 / 7.415,6 | adaptiv |
| Bank Driver held-out | frozen held-out | 20 | 636,45 / 630 / 618,3 | primär |
| Bank Driver search | probe+search | 15 | — / 650 / 687 | adaptiv |
| Bank Topology held-out | frozen held-out | 20 | 338 / 355 / 352 | alternative Linie |
| Bank Topology search | search | 15 | 438,9 / 390 / 414,4 | adaptiv |
| Venture Warden held-out | frozen held-out | 20 | 940 / 950 / 960 | primär |
| Venture Warden search | probe+search | 15 | — / 800 / 878 | adaptiv |
| Private Eye Case-one | frozen held-out | 20 | 86.855,8 / 96.706,5 / 96.562,5 | primär; 17/20 |
| Private Eye timeout repair | fresh post-hoc | 80 | 96.201 / 96.946,5 / 96.925,5 | 79/80; nicht held-out |
| Kangaroo Router | frozen held-out | 20 | 30.600 / 30.600 / 30.600 | Score-Farming |
| Kangaroo Router search | probe+search | 15 | — / 30.600 / 30.600 | adaptiv; Capability unvollständig |
| Kangaroo Public Route | frozen held-out | 20 | 2.250 / 2.500 / 2.290 | alternative Linie |
| Montezuma Robust Route | frozen held-out | 20 | 14.530 / 9.100 / 9.490 | 10/20 zensiert |
| Montezuma reusable search | search | 15 | — / 34.300 / 34.256 | überangepasst |
| Gravitar Object | held-out | 10 | 200 / 250 / — | schwach |
| Gravitar Object search | search | 5 | 350 / — / — | adaptiv |
| Solaris Object | held-out | 8 | 2.732,5 / 2.960 / — | 2k-Cap |
| Solaris Object search | search | 8 | 3.045 / — / — | adaptiv |

### 14.2 RGB-, mixed- und historische Deploymentlinien

| Spiel / Variante | Panel | n | M / Md / IQM | Status |
| --- | --- | ---: | ---: | --- |
| Asterix RGB PlanningPolicy | held-out | 5 | 763.900 / 770.500 / — | primär RGB |
| Asterix Receding-Chase-5 | known search | 12 | 187.408 / 148.000 / — | object search |
| Seaquest RGB Motion | fresh exploratory | 4 | 1.560 / 1.610 / — | volle Horizonte |
| Seaquest RGB v21 | held-out | 10 | 662 / 670 / — | 2 frühe Game Overs |
| Frostbite legacy RGB/RAM | search | 5 | 2.426 / 2.380 / — | mixed |
| Bank RGB BFS | validation | 5 | 152 / 130 / — | RGB |
| Venture RGB Route | search | 10 | 620 / 600 / — | kein fresh held-out |
| H.E.R.O. reward macro | held-out | 5 | 14.810 / 14.810 / — | RGB/history |
| H.E.R.O. Object Gap | held-out | 10 | 11.480 / 11.460 / — | object |
| Pitfall Vision Route | search | 4 | Display 9.536 / 9.566 / — | ALE-M 7.536 |
| Pitfall Pulse Survival | search | 4 | ALE 0 / 0 / — | volle Zeitlimits |
| Beam Rider RGB | held-out | 8 | 7.365,75 / 5.174 / — | hohe Varianz |
| River Raid RGB | validation | 5 | 2.046 / 1.860 / — | RGB |
| Pong Symbolic+CMA | final test | 10 | 13,5 / 13 / — | positiv geerdet |
| Space Invaders mixed | held-out | 10 | 827,5 / 785 / — | roher RAM |
| Montezuma First-skull | held-out | 5 | 2.500 / 2.500 / — | frühe Linie |

### 14.3 Teacher-, Grounding- und privilegierte Ablationen

| Spiel / Variante | Panel | n | M / Md / IQM | Interpretation |
| --- | --- | ---: | ---: | --- |
| Seaquest snapshot baseline | held-out | 20 | 826,5 / 310 / 481 | baseline |
| Seaquest temporal baseline | held-out | 20 | 602,5 / 140 / 214 | generischer Layer schlechter |
| Seaquest direct repair | held-out | 20 | 932,5 / 775 / 884 | bester Arm der Studie |
| Seaquest DAgger student | held-out | 20 | 359 / 350 / 358 | keine Lieferungen |
| Frostbite snapshot baseline | held-out | 20 | 160 / 160 / 160 | Ausgangspunkt |
| Frostbite temporal baseline | held-out | 20 | 180 / 180 / 180 | kleiner Baselinegewinn |
| Frostbite clone teacher | held-out | 20 | 1.150 / 1.150 / 1.150 | privilegierter Teacher |
| Frostbite repair/student skill | held-out | 20 | 1.150 / 1.150 / 1.150 | clone-frei; grober Goal-Skill übertragen |
| Bank grounded pursuit | exploratory | 3 | 276,7 / 290 / — | kleine Evidenz |
| River grounded parameters | exploratory | 3 | 2.227 / 2.270 / — | kleine Evidenz |
| Venture typed sketch | exploratory | 2 | 700 / 700 / — | kein robuster Gewinn |
| Asterix RAM+Clone oracle | held-out | 3 | 936.333 / 934.000 / — | privilegierte Inferenz |
| Seaquest RAM+Clone shield | held-out | 3 | 133.696,7 / 144.240 / — | privilegierte Inferenz |
| Road Runner Clone Lookahead | verified historical | 9 | 41.200 / — / — | privilegierte Inferenz |
| Road Runner sticky macro | historical | 10 | 5.050 / — / — | fair sticky |
| Road Runner deterministic macro | historical | 5 | 16.700 / — / — | Sticky aus |
| Frostbite clone simulator | search maximum | 1 | max. 5.640 | keine Validierung |
| Kangaroo `expert_v4` | bounded fresh | 20 | M 2.120 | privilegiert; 6/20 Screen-1 |
| Asterix DQN 50M reference | reference | 20 | 14.060 / 13.600 / — | historische Vergleichszahl |
| Asterix M-DQN reference | reference | 20 | 12.910 / 9.400 / — | historische Vergleichszahl |

## 15. Provenienz und kanonische Quellen

### 15.1 Foundry-Koordination

Der koordinierende Projektstatus liegt im Mirror-Repository auf `main` bei Commit
`9da2237`. Die für diesen Bericht wichtigsten Branches sind:

| Zweck | Branch |
| --- | --- |
| koordinierender Ledger | `main` |
| validierter Seaquest Planner | `validate/seaquest-planner-2026-09-07` |
| gemeinsame Foundry-Quelle | `source/seaquest-framework/main` |
| Frostbite Result | `source/seaquest-framework/result/frostbite/2026-08-30` |
| Bank Result | `source/seaquest-framework/result/bankheist/2026-08-31` |
| Kangaroo Result | `source/seaquest-framework/result/kangaroo/2026-08-31` |
| Venture Result | `source/seaquest-framework/result/venture/2026-08-31` |
| Mirror Bank | `run/bankheist/2026-08-30` |
| Montezuma | `run/montezumarevenge/2026-08-30` |
| Mirror Kangaroo | `run/kangaroo/2026-08-30` |
| Private Eye | `run/privateeye/2026-08-30` |
| Asterix RGB | `source/asterix/pixels-only-discovery` |
| Asterix privileged | `source/asterix/privileged-oracle` |

### 15.2 Archivquellen

Der lokale Archive Index `_atari_archive_2026-09-07/README.md` und dessen
`RUNS.json` katalogisieren 25 erhaltene Referenzen. Besonders relevant sind:

- `discovery/SUMMARY.md` für sechs RGB-Spiele und zwei Seaquest-RGB-Linien;
- `historical-runs/SUMMARY.md` für Road Runner und Distillationsarme;
- `object-suite/SUMMARY.md` für Gravitar und Solaris;
- die separaten High-effort Seaquest- und Frostbite-Distillationsreports.

Das Archiv ist eine lokale Sicherung, kein off-site Backup. Einige historische
Resultate existieren nur als Summary; insbesondere wurde das ursprüngliche
Seaquest-`out/final_report.json` eines älteren Arms nicht gefunden. Diese Lücke ist
im Ergebnisregister markiert.

## 16. Bezug zur Literatur

Die Arbeit liegt an der Schnittstelle mehrerer Forschungsrichtungen:

- ALE stellt Atari als Testbett für allgemeine Agenten bereit; Machado et al.
  begründen Sticky Actions und einheitlichere Evaluationsprotokolle [1, 2].
- OCAtari liefert ressourceneffiziente objektzentrierte Zustände und macht den hier
  verwendeten Objektvertrag möglich [3].
- CEGIS liefert die formale Kandidat–Verifier-Schleife, die hier in eine empirische
  Lernschleife erweitert wird [4].
- Programmatically Interpretable RL und Programmsynthese aus Rewards untersuchen
  explizite Policyrepräsentationen, häufig mit engerer Sprache oder Teacher [5–7].
- Generative Code Optimization zeigt, dass LLMs Atari-Policies als Pythoncode aus
  Traces verbessern können; unser Schwerpunkt liegt spezifischer auf aktiver
  Mechanikinduktion und Informationsfirewall [8].
- Go-Explore motiviert persistente Zustandsarchive und das Zurückkehren zu tiefen
  Zuständen, besonders für Montezuma und Pitfall [9].
- RLiable motiviert IQM, Unsicherheitsintervalle und Performance Profiles bei
  wenigen Läufen [10].
- DAgger ist eine relevante optionale Distillationsmethode, aber unsere Seaquest-
  Ergebnisse zeigen, dass Imitation einen falschen Teacher nicht repariert [11].
- Das DeepMind-DQN-Zoo-Register liefert die in Abbildung 2 verwendeten historischen
  Human- und Random-Baselines [12].

## 17. Schlussfolgerung

Die bisherige Arbeit zeigt keine fertige allgemeine Atari-Lernmaschine. Sie zeigt
etwas Spezifischeres und wissenschaftlich interessantes: Ein Coding Agent kann als
Experimentalwissenschaftler agieren, reale Verhaltensfehler in Mechanikhypothesen
übersetzen, kontrollierte Gegenversuche bauen und das Ergebnis in ausführbaren
Policycode kompilieren. Dieser Prozess erzeugte mehrere außergewöhnlich starke
Policies und zugleich klar diagnostizierbare Fehlschläge.

Der wichtigste Designgrundsatz ist **Mechanics before policies**. Der Scaffold soll
nicht eine bestimmte Lösungsklasse erzwingen, sondern sauberen Informationszugang,
schnelle Interventionen, langlebiges evidenzmarkiertes Wissen und eine harte Grenze
zur finalen Inferenz bereitstellen. Counterexample-guided repair bleibt die
übergeordnete Schleife; Teacher, DAgger, Planner, Parameteroptimierung und gelernte
Modelle sind Werkzeuge innerhalb dieser Schleife.

Für Thesis und Paper ist der nächste wissenschaftliche Schritt nicht ein weiterer
Bestscore, sondern eine kontrollierte Replikationsstudie über unabhängige
Coding-Agent-Läufe. Sie muss die Erfolgswahrscheinlichkeit der Entdeckung messen,
nicht nur die Robustheit eines einmal gefundenen Programms. Der vorhandene Korpus,
die negativen Fälle und das nun explizite Protokoll liefern dafür eine belastbare
Basis.

## Literatur

1. Bellemare, M. G., Naddaf, Y., Veness, J. & Bowling, M. (2013).
   [The Arcade Learning Environment: An Evaluation Platform for General Agents](https://arxiv.org/abs/1207.4708).
   *Journal of Artificial Intelligence Research*, 47, 253–279.
2. Machado, M. C. et al. (2018).
   [Revisiting the Arcade Learning Environment: Evaluation Protocols and Open Problems for General Agents](https://arxiv.org/abs/1709.06009).
   *Journal of Artificial Intelligence Research*, 61.
3. Delfosse, Q., Blüml, J., Gregori, B., Sztwiertnia, S. & Kersting, K. (2023/2024).
   [OCAtari: Object-Centric Atari 2600 Reinforcement Learning Environments](https://arxiv.org/abs/2306.08649).
4. Solar-Lezama, A. (2008).
   [Program Synthesis by Sketching](https://digicoll.lib.berkeley.edu/record/134841?v=pdf).
   PhD thesis, University of California, Berkeley.
5. Verma, A., Murali, V., Singh, R., Kohli, P. & Chaudhuri, S. (2018).
   [Programmatically Interpretable Reinforcement Learning](https://proceedings.mlr.press/v80/verma18a.html).
   *ICML*.
6. Trivedi, D., Zhang, J., Sun, S.-H. & Lim, J. J. (2021).
   [Learning to Synthesize Programs as Interpretable and Generalizable Policies](https://proceedings.neurips.cc/paper/2021/hash/d37124c4c79f357cb02c655671a432fa-Abstract.html).
   *NeurIPS*.
7. Landajuela, M. et al. (2021).
   [Discovering Symbolic Policies with Deep Reinforcement Learning](https://proceedings.mlr.press/v139/landajuela21a.html).
   *ICML*.
8. Kuang, Z., Rong, R., Yuan, Y. & Nie, A. (2025).
   [Learning Game-Playing Agents with Generative Code Optimization](https://arxiv.org/abs/2508.19506).
9. Ecoffet, A. et al. (2021).
   [First return, then explore](https://www.nature.com/articles/s41586-020-03157-9).
   *Nature*, 590, 580–586.
10. Agarwal, R., Schwarzer, M., Castro, P. S., Courville, A. & Bellemare, M. G.
    (2021). [Deep Reinforcement Learning at the Edge of the Statistical Precipice](https://proceedings.neurips.cc/paper/2021/hash/f514cec81cb148559cf475e7426eed5e-Abstract.html).
    *NeurIPS*.
11. Ross, S., Gordon, G. & Bagnell, D. (2011).
    [A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning](https://proceedings.mlr.press/v15/ross11a.html).
    *AISTATS*.
12. Google DeepMind (Dopamine/DQN Zoo).
    [Atari human and random score table](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py).
