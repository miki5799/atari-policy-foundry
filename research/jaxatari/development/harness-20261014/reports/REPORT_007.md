# Entwicklungsbericht 007 — 15. Oktober 2026

**16 von 27 Punkten sind im jeweils erklärten Umfang verifiziert; elf bleiben
offen.** O14 erfüllt jetzt den festgelegten lokalen Abschluss. Der neue
kontrollierte Resume-Versuch besteht seine zwei begrenzten Integrationsfälle.
Beides erweitert weder die gemessene Spielleistung noch die Aussage über
unbekannte Prozessnachfahren. Der [Plan](../../../analyses/harness-open-points-20261014/DEVELOPMENT_PLAN.md)
und das [Statusregister](../status.json) behalten sämtliche intendierten Ziele.

Seit Bericht006: **0 neue Spielframes, 0 Modellinferenz, 0 Authimporte und
0 Reservierungen**. Tatsächlich ausgeführt wurden fünf erfolgreiche isolierte
Seaquest-Controllerworker sowie vier CLI-Starts mit acht geskripteten lokalen
Loopback-Requests. Ein zusätzlicher Workerstart scheiterte vor erfolgreicher
Konstruktion und bleibt erhalten. Toyabrechnung ist keine Spielframeabrechnung.
Die Nutzerentscheidung „vorerst nur lokale Tests“ und höchstens1 Mio. Lernframes
pro Learner-Run gelten weiter. Unabhängige Modelllearner und O20 bleiben
zurückgestellt.

## Seaquest: lokales Verhalten vor und nach der Reparatur

Die neue Policy `5dd6fa8` behandelt ein einzelnes quantisiertes Null-Delta nach
eindeutig beobachteter Bewegung als begrenztes Unsicherheitsintervall. Nach dem
zweiten Null-Delta, einer Schrittlücke, Mehrdeutigkeit, Lebensänderung oder Reset
erlischt die Annahme; ein Richtungswechsel ersetzt sie. Eine angenommene
Schussabdeckung darf die Bedrohung nur abschwächen, wenn sie für das gesamte
Intervall gilt. Originalpolicy und frühere Reparatur bleiben separat erhalten.

Drei normale Seatbeltworker auf `a6d3e91` erhalten beide exakt übernommenen
chronologischen öffentlichen88-Input-Präfixe. Original und bisherige Reparatur
reproduzieren ihre eigenen aufgezeichneten Aktionen. Neu und bisher unterscheiden
sich in jedem Präfix ausschließlich bei Input86; bis85 ist ihre Historie gleich.
Im vorher deklarierten Fall führt DOWNFIRE zu modelliertem y75 und Abstand9,
FIRE zu y71 und Abstand13 unter dem Intervall[-1,0]. Die Messgröße ist die
vorab beschriebene Geometrie, kein nachträglich ausgewählter Gesamtscore.

Der zunächst allgemeine Stillstandsfall war als Nachweis zu schwach: Alle Arme
gaben durchgehend Aktion15 zurück. Betrieb hielt diesen Befund fest und ergänzte
auf `50cba2a` zwei weitere tatsächliche Worker mit derselben Policy. Ein ausdrücklich
synthetischer fester Suffix nach dem realen Präfix aktiviert die neue Annahme und
zeigt ihr Erlöschen: neu[1,13,13], bisher[13,13,13]. Die früheren acht Regressionen
werden dadurch nicht als erneut ausgeführt ausgegeben.

Forschung prüfte auf `aa1b4d3` unabhängig alle15 Manifestdateien, die drei rohen
Ergebnisdateien und historischen Quellen; kein erforderlicher Fix blieb offen.
Root wiederholte den lesenden Hash-/Git-/Präfix- und Geometrieabgleich.
[Rootreview](../diagnostics/seaquest-quantized-motion/ROOT_REVIEW.json),
[Peerreview](../diagnostics/seaquest-quantized-motion/O14_QUANTIZED_MOTION_PEER_REVIEW_20261015.md).

Damit ist **O14 im endlichen lokalen Vorher/Nachher- und Regressionsumfang
erfüllt**. Teacherforcing nach einer Aktionsabweichung ist keine neue native
Folgetrajektorie; der synthetische Suffix ist keine unabhängige Bedrohungsreplikation.
Kollisionen, Schusstreffer, Überleben und Scorevorteile bleiben ungemessen.
Eine unabhängige Finalüberlegenheit war kein zusätzliches Abschlusskriterium.
Ein optionaler späterer720-Frame-Paarversuch ist lediglich skizziert und nicht
reserviert oder gestartet.

## Resume: beide begrenzten CLI-Integrationsfälle bestanden

Der neue Versuch auf `c0866fc` verwendet die tatsächliche lokale CLI0.160 mit
geskriptetem Loopback und ToyRuntime. Je Fall gibt es vier Requests, zwei
Generationen, einen CASgewinner und einen Verlierer, dieselbe Session und dasselbe
Home sowie die ursprüngliche absolute180s-Deadline. Ein verbrauchter geschützter
Fold bleibt verbraucht. Es gibt keine automatische Finalauswertung.

Der gespeicherte Reply erhält charged/observed/completed/public12 ohne erneute
Wirkung und ohne unsichere Kosten. Die Unterbrechung zwischen Wirkung und
Checkpoint erhält charged/observed/uncertain12, completed/public0. Diese zwölf
Einheiten sind Toyrechnung. Die alten stdout/stderr-Präfixe bleiben erhalten und
ausdrücklich unvollständig. Streams steigen1→2, persistente Admissionslots9→32
beziehungsweise9→27. Beide abschließenden Stops gelingen; je13 bekannte eigene
Popenroots sind beendet und abschließende Kernelrechecks leer.

Root verifizierte sechs kuratierte Records,108 historische Quellhashes und23
tatsächliche rohe Metadatenhashes. Private Requests, Commands, Sessions und
Captureinhalte wurden nicht übernommen.
[Rootreview](../diagnostics/controlled-learning-native02/ROOT_REVIEW.json),
[Ergebnis](../diagnostics/controlled-learning-native02/RESULT.md).

Der frühere Versuch bleibt **failed-partial mit unbekannter Ursache**. Die neue
Diagnose beobachtet beim letzten Stop je eine transiente UID0-Zeile mit leerem
sofortigem Kernelrecheck. Zusammen mit dem nachträglich belegten setuid-`ps`
stützt das eine Beobachter-/Rennhypothese, identifiziert aber keine damalige Zeile.
Ein BrokenPipe beim Freigeben des gehaltenen letzten lokalen Replies bleibt
eine separate Shutdownbeobachtung; seine Fallzuordnung ist unbekannt.

Zwei spätere rein lokale Gegenfälle auf `89d7ed5` korrigieren die Kennzeichnung
abgeschnittener Diagnosetiefe sowie Pollfehler bei der Bereinigung. Sie gehören
nicht rückwirkend zum CLI-Versuch. O17 bleibt für echtes Spielcheckpoint und
Natural-/Unknownlineage offen. Direkte Darwin-Kernelaufzählung ist eine separat
geplante Komponente; ihre Implementierung oder spätere CLIwirkung wird hier
nicht als geprüft ausgegeben.

## King Kong: Gegenreview vor tatsächlicher Ausführung

Der erste Alias-fähige Bytefreeze auf `a0a8c5c`/`7fb5241` bestand im ausgewählten
statischen Umfang. Der unabhängige Gegenreview fand jedoch eine konkrete Lücke:
Vorzeitige Normalisierung von `..` konnte einen durchlaufenen Zwischenlink
verbergen. Gleiches kanonisches Ziel und gleiche Bytes allein banden diesen
Zwischenlink nicht. Der Erfolg bleibt historisch; er begründet keine neue
Ausführungsfreigabe.

Die neue Quelle `5eef312` läuft rohe Pfadkomponenten vor der Normalisierung ab;
Rootdriver `8758595` übernimmt denselben Code. Die einfache bestehende Homebrew-
Linkform bleibt zulässig. Runner, Phasen, Originalpolicy und138 Foundationdateien
bleiben unverändert. Ein neuer vollständiger Freeze und der Abgleich frischer
Seedkandidaten laufen separat; die24.576-Frame-Diagnose ist an diesem
Berichtschnitt weiterhin unreserviert und ungestartet.

Root hat außerdem ein noch nicht ausgeführtes0Frame-Qualifikationstool vorbereitet.
Betrieb fand darin zwei konkrete Prüfstellen: Der Importpfad durfte nicht aus
ungeprüften Draftdaten stammen, und die benutzten Artefaktbytes mussten an ihre
Hashes einschließlich Nachprüfung gebunden werden. Die Korrektur prüft bekannte
committete Importquellen vor dem Laden, Hash und Parse derselben Manifestbytes,
die tatsächlichen Artefakte nach dem Versuch sowie Quell- und Pythonaliasidentität.
Der eigene Toolcode ist damit noch kein bestandener Seatbeltnachweis.

## Kritischer Teamreview und nächste Arbeit

Betrieb verdient Anerkennung für den konkreten Seaquest-Fall und dafür, den
vakuosen Stillstandsfall nicht schönzureden. Die ergänzte aktivierte Ablaufprobe
beantwortet die lokale Mechanikfrage; weitere Gesamtscoremessungen würden diesen
Abschluss nicht verbessern. Forschung hat Quellen und öffentliche Präfixe
unabhängig geprüft. Betrieb fand mit dem Zwischenalias einen tatsächlich
erforderlichen Freeze-Fix; Forschung setzt ihn um. Die Konsequenz ist rohe Pfadauflösung vor
kanonischem Vergleich, keine Lockerung des Identitätsvertrags.

Infrastruktur hat die zwei Resumegrenzen mit tatsächlicher CLI statt ausschließlich
gemockter Ownership belegt. Die nachträglich gefundenen Diagnosefehler zeigen,
dass Fehlerpfadmetadaten eine eigene Prüfung brauchen. Positiv ist die getrennte
Quellenzuordnung; der alte Fehler erhält keine nachträglich erfundene Ursache.
Auch Root musste sein neues Tool nach Gegenreview korrigieren.

Als Nächstes folgen der aktuelle King-Kong-Bytefreeze, zwei begrenzte0Frame-
Seatbeltworker und erst nach erfolgreichem Ledger-/Registryabgleich eine vorab
reservierte native Diagnose. Parallel wird die direkte Kernelaufzählung als
eigene lokale Komponente geprüft. Der erste Journalpilot bleibt ohne Resume;
optionale O17-Arbeit wird nicht zu seiner zusätzlichen Pflicht. Modellstudien
bleiben entsprechend der Nutzerentscheidung ungestartet.
