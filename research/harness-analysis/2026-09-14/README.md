# Aktuelle Harness-Instruktionen und Werkzeugverträge

Stand 14. September 2026. Neueste stabile Releases beim Abruf: Codex 0.154.0,
OpenCode 1.18.31, Pi 0.85.1. Reine Quellenanalyse, keine Modellaufrufe,
Spiel-/Evaluationsframes oder Änderungen an Learnern. Client/Server-Details,
Tool-Routing und Kompaktierung sind hier absichtlich ausgenommen.

## Modellinstruktionen in Codex

Der gebündelte Katalog ist die Vergleichsbasis, kein Mitschnitt der effektiven
Backendanfrage. Konfiguration, Katalogaktualisierung, zusätzliche Instruktionen,
Skill-/Toolinventar und Modus können die tatsächliche Eingabe verändern.

- GPT-5.5: 19.754 Zeichen im Instruktionstemplate, inklusive Persönlichkeitsplatzhalter.
  Stärker ausgearbeitete Engineering-, Editier- und Frontend-Regeln.
- Sol und Luna: exakt identisches Template, je 17.730 Zeichen. Kommunikations-,
  Autonomie-, Werkzeug-, Datei- und ausführliche Skillregeln. Eine Erklärung
  verschiedener Ergebnisse durch unterschiedliche Grundprompts ist hier falsch.
- Astra: 21.261 Zeichen, explizite Fortsetzung autorisierter Arbeit, Vermeidung
  wiederholter Berechtigungsfragen, geänderte Kommunikation und Skillwahl.
- Luna hat darüber hinaus einen eigenen Auto-Review-Katalogblock. Astra hat
  zusätzliche Blöcke für Persistenz, Zusammenarbeit, Multi-Agent und Reviews.
  Sol/Luna identischer Grundtext bedeutet daher nicht identische Gesamteingabe;
  solche Blöcke gelten abhängig von Modus und Rolle, nicht alle immer im Hauptprompt.
- Katalogdefaults: GPT-5.5/Luna medium, Sol/Astra low. Sol/Luna/Astra
  code_mode_only; GPT-5.5 null bedeutet Rückfall auf weitere Konfiguration.
  Multi-Agent-Version: Luna v1, Sol/Astra v2; GPT-5.5 keine Katalogvorgabe.
- include_skills_usage_instructions=false ist kein Abschalten der Skills.

## Grundanweisungen und Skills

Codex erlaubt Ersatz der Basisinstruktionen und zusätzliche Developer-/Projektregeln.
Diese Einstellungen entfernen nicht automatisch alle anderen Kontextschichten.
OpenCode wählt modellabhängige Prompts: GPT-5.5/Sol/Luna fallen unter gpt.txt;
GPT-6 unter gpt-astra.txt. agent.prompt ersetzt den Grundprompt; weitere
Umgebungs-/Projekt-/Skillanteile bleiben. Plugins können System und Tools verändern.
Pi hat einen kurzen werkzeugabhängigen Grundprompt. SYSTEM.md/SDK customPrompt
ersetzen ihn, aber Projektkontext und entdeckte Skills können weiter angehängt werden.

OpenCode liefert customize-opencode als eingebauten Skill. Weitere Skills werden
von Dateisystem, Paketen oder konfigurierten Quellen entdeckt. Name/Beschreibung
werden vorab gezeigt; skill lädt die vollständige Anleitung bei Bedarf.
Pi hat im untersuchten Standardlader keinen vergleichbaren fest registrierten
Fachskillbestand. User-/Projekt-/Paket-Skills werden entdeckt und mit Name,
Beschreibung, Pfad angezeigt. read oder bash lädt den Inhalt; --no-skills bzw.
explizite ResourceLoader-Konfiguration kontrollieren Discovery.

## Werkzeuge als Instruktionen

Codex: exec_command/write_stdin, apply_patch, view_image und je nach Modell/Modus
Planung, Fragen, Web, Subagenten, Code Mode sowie dynamische/MCP-Werkzeuge.
Die deklarierte Oberfläche ist nicht in jeder Sitzung gleich.
OpenCode: read, glob, grep, Shell, edit/write oder für die betrachteten GPT-Modelle
apply_patch, task, todowrite, question, skill, Web und LSP abhängig von Setup.
Seine Werkzeugtexte enthalten auch Vorgehensregeln (z.B. Lesen vor Editieren,
Planung, Delegation). tool.definition kann Beschreibungen/Schemas verändern.
Pi: standardmäßig read, bash, edit, write; optionale grep/find/ls/PowerShell.
Kein standardmäßiger Subagent-, Plan- oder MCP-Mechanismus in der Coding-CLI.
Eigene Extensions können diese Fähigkeiten hinzufügen. Tooltexte konzentrieren
sich auf Eingaben, gezieltes Editieren, Ausgabegrenzen und Dateiverhalten.

Code Mode: Modell erzeugt JavaScript, das mehrere Werkzeuge orchestriert und
Ergebnisse selektiv ausgibt. Keine zusätzliche Modellinstanz und nicht gleich
Shell oder wissenschaftlicher Algorithmus. Dynamische Tools: eigene registrierte
Funktionen mit Name, Beschreibung und Schema; beide Konzepte kombinierbar.

## Parallelität und Abbruch

Codex serialisiert nicht-parallel deklarierte Aufrufe über eine Ausführungssperre;
parallel deklarierte teilen sich den parallelen Zugang. Code Mode kann Calls
zusammenstellen. OpenCodes normaler Pfad delegiert Werkzeugausführung an AI SDK;
externe Tools müssen mit mehreren gleichzeitig aktiven Aufrufen umgehen können.
Pi-Agentenkern default parallel; global toolExecution=sequential oder ein als
sequential markiertes Werkzeug stellt den gesamten betreffenden Batch auf seriell.

Ein abgebrochener Modell-/Toolaufruf bedeutet keinen Rollback externer Effekte.
Pi reicht AbortSignal an Tools weiter; sein lokales bash beendet den Prozessbaum.
Codex behandelt Abbruch und bereits erreichten Werkzeugabschluss getrennt.
OpenCode führt Abort-Signale und persistierte interrupted-Toolzustände.
Keines davon garantiert atomare Wiederaufnahme unserer Experimenttransaktionen.

Für unsere Werkzeuge: immutable Kandidatenhashes, eigene Experiment-IDs,
atomare Frame-Reservierung, getrennte Statusabfrage/Abbruchanforderung und
abschließende Buchung bereits verbrauchter Frames. Gleicher Weltzustand bleibt
seriell; unabhängige Instanzen können nach Reservierung parallel laufen.
Dies sind Designempfehlungen, in diesem Schritt nicht implementiert.

Hashes, Katalogfelder und Quellpfade: [source-audit.json](source-audit.json).
