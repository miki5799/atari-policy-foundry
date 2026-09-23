# Technischer Vertrag

Lernzeit: {{LEARNING_START_UTC}} bis {{LEARNING_DEADLINE_UTC}}.
Budget: {{NATIVE_FRAME_BUDGET}} native Frames und {{LEARNING_SECONDS}} Sekunden.
Jeder ausgeführte Simulationsschritt zählt zum gemeinsamen Budget, einschließlich
Entwicklungsevaluationen. Zeit- und Framelimit werden automatisch durchgesetzt.

## Beobachtung und Aktionen

Beobachtung: {"objects": [...], "episode_step": n}. Objekte enthalten category,
x, y, width, height, hud, orientation und value. Inaktive Objekte fehlen.
Koordinaten und Größen sind ganzzahlige semantische Boxen; HUD-Werte haben
Boxgröße null bei (0, 0). orientation ist Grad oder null; value ist bei
HUD-Einträgen eine Ganzzahl, sonst null. Die Boxen sind nicht als exakte
Kollisionsgeometrie garantiert. Die Beobachtung beschreibt den aktuellen
öffentlichen Bildzustand und ist nicht notwendigerweise vollständig.

Aktionen: 0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT,
8 DOWNRIGHT, 9 DOWNLEFT, 10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE,
14 UPRIGHTFIRE, 15 UPLEFTFIRE, 16 DOWNRIGHTFIRE, 17 DOWNLEFTFIRE.

Eine Entscheidung führt bis zu vier native Frames aus. Pro Frame wird unabhängig
mit Wahrscheinlichkeit 0,25 die zuletzt ausgeführte Aktion wiederholt. Rewards
sind die unbeschnittene Summe der nativen Rewards. Game-over und ein gesetztes
Entscheidungslimit sind verschiedene Endbedingungen. Es gibt keinen automatischen
Reset und keine automatischen Startaktionen.

## Schnittstellenreferenz

{{BASELINE_API_REFERENCE}}

## Entwicklung und Validierung

Seeds 0–7 sind für interaktive Entwicklung und wiederholte Evaluation verfügbar.
Validierung A enthält zwei einmalig nutzbare Vierer-Folds; Validierung B enthält
zwei weitere. B ist nach mindestens einem A-Fold verfügbar. Der Dienst wählt
die Seeds eines geschützten Folds selbst. Mindestens ein Fold jeder Stufe muss
vor der regulären Finalfreigabe verwendet worden sein.

Ein ungültiger Policy-Lade-/Initialisierungstest verbraucht keinen Fold.
Nach akzeptierter Einreichung wird ein geschützter Fold einmalig verbraucht,
auch wenn die folgende Ausführung fehlschlägt. Seine Frames zählen zum Budget.
Statusabfragen zeigen Budget, Jobs und verbleibende Folds.

Evaluationsergebnisse enthalten pro Episode Return, Endstatus und Framekosten.
Abgeschnittene Episoden sind keine vollständigen Episoden. Eine eingereichte
Evaluation verwendet eine feste Kopie des eingereichten Policycodes.

## Ressourcen und Abgabe

{{BASELINE_RESOURCE_AND_ERROR_REFERENCE}}

policy.py definiert Policy(), optional reset() und act(observation) mit einem
ganzzahligen Ergebnis von 0 bis 17. Pro Episode wird eine neue Instanz erzeugt;
sofern vorhanden, wird reset() vor der ersten Entscheidung aufgerufen.
Instanzattribute bleiben zwischen Entscheidungen derselben Episode erhalten.

Die Datei darf höchstens 200 KB groß sein und nur die Python-Standardbibliothek
importieren. Im isolierten Evaluationsprozess stehen ihr ausschließlich die
übergebenen Beobachtungen und ihr eigener Instanzzustand zur Verfügung; sie
kann keine externen Dateien, Netzwerkdienste oder Entwicklungsschnittstellen
verwenden.

Bei normalem Ende deiner Arbeit oder beim Budgetlimit wird die zuletzt
gespeicherte policy.py eingefroren. Eine fehlende oder ungültige Abgabe wird als
Fehler erfasst. Zusätzliche Berichtdateien sind für die Abgabe nicht erforderlich.

## Beobachtungsvokabular des Spiels

{{SCHEMA}}
