# Unabhängige Publictrace-Grundlage für O13

Dieses kleine Standardbibliothekswerkzeug liest nur die beiden bereits gewählten
Originaltraces. Die 17 Inputindices sind vorab aus dem Vorschlag fest übernommen.
Es führt weder Originalpolicy noch den neuen Observer aus und rekonstruiert
keine private Calltelemetrie. Direkte Scans der jeweils folgenden öffentlichen
Zustände liefern erwartete Trigger-, Lebens-, Refill- und Fensterwerte.

Operations und Research haben vor Quellpin dieselbe Secondarydefinition
festgelegt: innerhalb höchstens256 tatsächlich ausgeführter Transitionen ab
Aktivierungsinput alle resultierenden Afterbeobachtungen mit sichtbarem Player
und y<=46, bis einschließlich erstem Successsample, sonst bis Loss, Fensterablauf
oder Casegrenze. Keine zusätzliche Oxygen- oder Surface-Bedingung für diesen
rein öffentlichen deskriptiven Abstand. Erfolg verlangt y<=46, Oxygen>=63 und
Divers=0 vor einem Lebensverlust. Jede Before/After-Livesabnahme zählt, auch nach
einem Bonus; eine Zunahme allein ist kein Verlust. Gleichzeitiger Loss hat
Vorrang. Fehlender Player ist ein erhaltenes Unklarheitssignal, kein erfundener
Tod, Erfolg oder Gapwert.

Der horizontale Abstand nutzt die tatsächlichen öffentlichen BBoxen:
`max(0, patrol.x-(player.x+player.width), player.x-(patrol.x+patrol.width))`.
Minimum nur über sichtbare Player/SurfaceSubmarine-Paare; ohne solche Paare
N/A. Patrolabwesenheit wird pro Oberflächensample getrennt erhalten. Das ist ein
deskriptiver Abstand, kein kausaler Nutzen- oder Sicherheitsbeweis.

Die Aktivierung selbst stammt aus der vorher veröffentlichten Sourceableitung.
Dieses Oracle setzt ihre festen Indices voraus; es ist kein zweiter kompletter
Observer. Fehlender Player vor einer vermeintlichen Aktivierung, Cache-/Surface-
Reset und wiederholte Aufrufe sind deshalb zusätzlich deklarative Randfälle,
nicht durch diesen direkten Fensterscan neu qualifizierte Stateful-Regeln.

Inputindices sind nullbasiert. Transition d erzeugt Afterindex d+1; Fenster
d..d+255 enthält höchstens256 Afterbeobachtungen. Die ersten4096 Inputs bedeuten
4096 vorhandene Transitionen einschließlich ihres Afterzustands4096. Ablesen
späterer vorhandener Trajectorystücke zur Fensterverlängerung ist ausgeschlossen.
JSONL-Zeile d+2 ist einsbasiert, weil Zeile1 den Initialzustand enthält.

Dies bleibt eine alte Vorbereitungsdatenbasis: kein Bypassvergleich, keine neue
Nutzenmessung, keine unabhängigen Eventreplikationen und keine Seed-/Horizont-
Nachwahl. Normative Vorschlagsdateien werden nicht geändert. Quellpin und
tatsächlich verwendeter Metadateninterpreter werden separat festgehalten.
