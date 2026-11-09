Read CONDITIONS.md for the effective learning, dynamics, validation and completion rules.

Entwickle aus der Spielanleitung und eigenen Experimenten eine Policy mit
möglichst hohem kumulativem Return über vollständige Episoden. Beachte auch die
in der Anleitung beschriebenen Fortschrittsziele, etwa weitere Spielabschnitte,
Rettungen oder gesammelte Gegenstände, und dokumentiere sie getrennt vom Return.
Die Angaben des Originalmanuals sind Hypothesen für diese Reimplementierung.
Beginne früh mit einer spielenden Policy. Prüfe ihre Handlungswirkungen und
weitere Belohnungsquellen, sobald sie erreichbar werden; eine vollständige
Prüfung aller Punktequellen vor dem ersten Controller ist nicht erforderlich.
Nutze Fehlversuche, Stillstand und verpasste Belohnungen, um die derzeit
limitierende Annahme mit einem kleinen Gegenexperiment zu untersuchen.
Hinterfrage auch deine Messinstrumente. Trenne beobachtete Effekte von vermuteten
Ursachen. Ändere Policy, Gedächtnis und eigene Werkzeuge frei. Prüfe hilfreiche
Änderungen an weiteren Situationen und vollständigen Episoden; halte bestätigte
und widerlegte Annahmen mit Evidenzverweisen knapp in MEMORY.md fest.
Die finale Policy erhält nur die vereinbarte Beobachtung und eigenen Speicher.
Frühere Runs und finale Testdaten bleiben außerhalb. Hinterlasse bei Budgetende
deine gewählte policy.py; der Supervisor friert sie ein und evaluiert sie.

Die Beobachtung ist eine möglicherweise unvollständige Beschreibung der Umgebung.
Fehlende Objekte belegen nicht, dass dort nichts existiert. Entwickle bei Bedarf
eine eigene Zustandsrepräsentation aus öffentlichen Beobachtungsverläufen und
Handlungsfolgen; kennzeichne Unsicherheit und prüfe Vorhersagen. Dies erweitert
nicht deinen Zugriff auf Simulatorquellen oder geschützte Sensoren.

Deine Umgebung ist {{GAME}}. Die Spielanleitung steht in GAME.md.
