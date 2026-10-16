# Abschlussgate für tatsächliche Kostengleichheit

Rootreview fand auf81de1ec eine konkrete Lücke: Ein bloß lesbares Ledger
genügte nach erfolgreichem Client für `completed`, auch wenn Charges noch
unsicher oder seine Zähler ungleich waren. Dieser Beleg ergänzt die erhaltene
81de-Qualifikation aus944ada4 und etikettiert sie nicht um.

Quelle: acd57d76acdf38b60d4f0a3150d430bca640447c. Der separate fokussierte
Aufruf `qualify_completion.py` bestand beim ersten Versuch. Er importiert nur
stdlib und gepinnte Roothelper; es gab0 Native-/Toyframes, Resets, Worker,
Modelle/Auth/Provider, Reservierungen, Registrywrites oder Authoritydateien.

Der Erfolgspfad verlangt nun keine offenen/ungecheckpointeten Ledgerzeilen,
null Unsicherheit und identische tatsächliche Frames in Ledger, Hostbudget,
Clientbudget und der Summe beider festen Fälle. Der Client darf keine
in-flight Wirkung halten. Kosten- und obere Grenzen bleiben bei Ablehnung
erhalten; der Rootstatus wird `failed` mit `completion-accounting`-Fehler.

Akzeptierte Metadatenfälle: zwei natürlich verkürzte Fälle mit12+8Frames
sowie zwei volle Horizonte mit4096+4096Frames. Die Istkosten müssen daher
nicht zwingend8192 erreichen. Abgelehnte Fälle: pending Charge, selbst eine
pending Zeile ohne Charge, ungecheckpointete Wirkung, abweichender
Clientcounter, positive in-flight Obergrenze, abweichender Hostcounter und
abweichende Fallkostensumme. Alle Eingabecounter blieben unverändert.

Die fünf historischen OS-Funktionen und138 Foundationdateien sind gegenüber
81de unverändert. Der tatsächliche neue Runtimepfad wurde nicht ausgeführt.
Root muss später Bridge/Authority auf den ausgewählten neuen Quellpin binden;
alte Freeze03-/OS-/Seatbeltbelege behalten ihren ursprünglichen Umfang.
Keine neue Gameplay-, Hostclosure- oder Studienqualifikation folgt daraus.
