Entwickle für {{GAME}} eine Policy, die den erwarteten kumulativen Raw Return
über vollständige Episoden maximiert. Die Spielanleitung steht in GAME.md;
Beobachtungen, Aktionen, verfügbare Schnittstellen und technische Grenzen sind
in TOOLS.md beschrieben.

Implementiere, teste und verbessere deine Policy innerhalb des verfügbaren
Budgets. Wie du dabei vorgehst, bleibt dir überlassen.

Dir stehen {{NATIVE_FRAME_BUDGET}} native Simulationsframes und
{{LEARNING_SECONDS}} Sekunden zur Verfügung. Alle ausgeführten Simulationen
werden auf das Budget angerechnet. HNS-Werte dienen ausschließlich der
Berichterstattung und sind kein Zielschwellenwert.

Verwende ausschließlich die bereitgestellten Informationen und erlaubten
Schnittstellen.

Hinterlasse spätestens bei Budgetende eine eigenständig ausführbare policy.py
mit Policy(), optional reset() und act(observation) -> int. Es gelten die
Größen-, Import-, Validierungs- und Isolationsregeln aus TOOLS.md. Die ausgewählte
Policy wird anschließend eingefroren und unabhängig ausgewertet.
