# Entwicklungsbericht 013 — Gezielte Wiederverwendung einer erlernten Fähigkeit

Stand: 16. Oktober 2026. **24 von 27 Zielen sind im erklärten Umfang erfüllt;
O01, O02 und O20 bleiben offen.** Der lokale O13-Vergleich ist ausgeführt und ausgewertet.
Die abschließende Rootabnahme verbindet die primäre Analyse, den unabhängigen
Rohdatenreview und den Abgleich mit dem ursprünglichen Abschlusskriterium in
`diagnostics/O13_ACCEPTANCE.json`. Die Nutzerentscheidung **„vorerst nur lokale
Tests“** gilt weiter. Modellanfragen, Authimporte, neue unabhängige Learner und
Finalepisoden sind in diesem Arbeitsschritt null.

## Vier vorab festgelegte Fälle statt nachträglicher Auswahl

Die konkrete Frage aus Bericht012 ist jetzt beantwortet: Wie wirkt sich die
historisch vom Learner geschriebene Seaquest-Fähigkeit `return_position` im
bestehenden Ablauf aus? Die originale Policy bleibt eingefroren. Der Bypass
ersetzt ausschließlich diesen Methodenrumpf durch `return x`; alle anderen
Bytes bleiben gleich. Die alte v4.1.2-Runtimefamilie bleibt von A2, A3.2, der
späteren Hai-Reparatur, Pi und Wiederaufnahme getrennt. Der Versuch benutzt
keine neu gestarteten Discovery-Agenten.

Der vorab adoptierte Analyseplan `c9de586` verlangt vier feste Slots und zwei
Paare. Der primäre Paardeltamittelwert ist nur bei zwei vollständigen Paaren
definiert. Fehlende Fälle, unvollständige Prefixe und technische Fehler hätten
sichtbar bleiben müssen; Ersatzstarts, Wiederholungen oder ein Mittelwert nur
aus verfügbaren beziehungsweise natürlich beendeten Fällen waren ausgeschlossen.
Beide Starts sind bereits bekannte Entwicklungsstarts. Der begrenzte Vergleich
trägt deshalb keine Aussage über frische Validierung oder Learnerstreuung.

| Entwicklungsstart | Originalreturn | Bypassreturn | Original − Bypass |
| --- | ---: | ---: | ---: |
| 100001796 | 20.060 | 26.060 | −6.000 |
| 100001797 | 26.010 | 11.450 | +14.560 |
| Mittel der beiden vollständigen Paare | 23.035 | 18.755 | +4.280 |

Die Ergebnisse sind gemischt: Das Original liegt auf einem Start zurück und
auf dem anderen vorn. Der positive Mittelwert dieser zwei bekannten Starts
belegt keine allgemeine Überlegenheit, Unsicherheit über unabhängige Learner
oder Übertragbarkeit auf andere Spiele. Nullnutzen, ein Nachteil oder fehlende
Aktivierung waren ebenfalls zulässige Ergebnisse. Ein erzwungener positiver
Effekt gehört nicht zum O13-Abschlusskriterium.

## Reichweite und öffentliche Sequenzen

Der unabhängige Analyzer rekonstruiert aus öffentlichen eigenen Trajektorien
33 Aktivierungsfenster: acht beziehungsweise neun im ersten Paar und sieben
beziehungsweise neun im zweiten Paar. Die Originalarme enthalten zusammen
13 sichtbare erfolgreiche Rückkehr-/Refillsequenzen, drei Lebensverluste und
einen Fensterablauf. Die Bypassarme enthalten neun Erfolge, fünf Verluste,
einen Ablauf und ein an der Entscheidungsgrenze rechtszensiertes Fenster.
Das sind rekonstruierte Auslöser und Sequenzen, keine gemessenen privaten
Methodenaufrufe und keine 33 unabhängigen Versuchseinheiten.

Die jeweils ersten Aktionsabweichungen liegen an Übergangsindex 2988 und 1612; die
ersten öffentlichen Zustandsabweichungen folgen an Beobachtungsindex 2989 und 1613
(jeweils nullbasiert).
Der gemeinsame öffentliche Prefix macht die erste Verhaltensabweichung im
kontrollierten Quellenvergleich nachvollziehbar. Nach dieser Abweichung
beschreibt jeder Arm seine eigene Spielsituation. Spätere Erfolgszahlen,
Patrouillenabstände und Fensterlängen sind keine isolierten kontrafaktischen
Effekte desselben Zustands. Fehlender Player, unsichtbare Patrouille und
zensierte Fenster bleiben ausdrücklich fehlend beziehungsweise zensiert.

Die vollständigen Tabellen, Einzelereignisse und gehashten Inputs stehen in
der kuratierten O13-Nativeanalyse. Der vorab festgelegte 256-Übergänge-Vertrag,
Lebensverlustvorrang und die Definition des öffentlichen Abstands bleiben
unverändert. Für die tatsächlich ausgewerteten Traces meldet der Analyzer
keinen Parse-, Endpunkt- oder Kostenwiderspruch.

## Tatsächlicher Aufwand und bestätigte Abschlüsse

| Fall in Ausführungsreihenfolge | Entscheidungen | bestätigte Frames | Ende |
| --- | ---: | ---: | --- |
| Original / 100001796 | 4.096 | 16.384 | Entscheidungsgrenze |
| Bypass / 100001796 | 4.096 | 16.384 | Entscheidungsgrenze |
| Bypass / 100001797 | 3.819 | 15.273 | natürliches Game-over |
| Original / 100001797 | 4.096 | 16.384 | Entscheidungsgrenze |
| Gesamt | 16.107 | 64.425 | vier vollständige begrenzte Fälle |

**Charged, observed und completed betragen jeweils 64.425 Frames; unsichere
Frames sind 0.** Im natürlichen Ende wird das tatsächliche letzte Teilrepeat
gezählt, nicht pauschal vier Frames pro Entscheidung. Der vorab reservierte
Höchstwert 65.536 wurde eingehalten. Es gab genau eine Serie ohne Retry,
Wiederaufnahme, Ersatzstart oder Verlängerung. Neue Seeds und Schutzpanels
wurden nicht angelegt; die Registry bleibt bei 149 Records/next_seed100001806.

Die vier nativen äußeren Falldauern summieren sich auf 40,503 Sekunden. Der
Controller misst 160,094 Sekunden für die Serie einschließlich ihrer Gates;
der separate Rootaufruf dauert 160,287 Sekunden. Diese unterschiedlichen
Zeitbezüge bleiben erhalten. Sie messen den tatsächlichen Diagnoseablauf,
keinen isolierten CPU-Effekt der Fähigkeit. Diagnoseframes sind keine neuen
Learner-Lernframes. Die Nutzergrenze bleibt 1M Lernframes je Learner-Run.

Vor der Ausführung standen die kanonische Reservierung auf lokalem Main
`4635a458`, der tatsächliche Registryclaim, Collector `47dfea9`, der saubere
Adapter-/Controllercheckout `051b250` und der Freeze `5ade9456` fest. Der Freeze
bindet 18.044 ausgewählte Datei-, Paket-, Daten-, Alias- und Laufzeitpfade.
Vier bestätigte tatsächliche Adapterexits, bekannte leere Prozessgruppen,
Leaf-Schreibquittierungen und nachgelagerte Quellen-/Loadingprüfungen mussten
jeweils vor dem nächsten tatsächlichen Rootcommit zurückkehren. Der tatsächliche
Controllerexit ist 0, alle vier Rootcommits liegen vor. Eine lediglich positiv
aussehende Datei hätte den nächsten Fall nicht freigeben dürfen.

## Qualifikation und kritische Teambeurteilung

Infrastruktur hat den bestehenden qualifizierten Prozessgruppen-/Workerpfad
wiederverwendet und den neuen Ablauf zunächst mit fünf Adaptergruppen und fünf
Controllergruppen geprüft. Research hat den Analyzer auf dem gepinnten Stand
`57c3455` einmal mit drei synthetischen Gruppen geprüft und anschließend einmal
die tatsächlichen Daten ausgewertet. Diese getrennten Prüfungen werden nicht
als neuer gemeinsamer Gesamtdurchlauf auf der ganzen Runtime dargestellt. Die
älteren Collectorprüfungen aus Bericht012 behalten ihre ursprünglichen Pins.
Der alte echte 120s-Stalltest wurde nicht wiederholt.

Die Reviews haben konkrete Verbesserungen erbracht: Ein Feldname für die
Serienzeit wurde an den Verbraucher angepasst; signierte HUD-Werte bleiben
signiert; widersprechende öffentliche Übergänge können einen behaupteten
Abschluss widerlegen; ein leerer, gehashter Stdout erfindet keine Quittierung.
Operations hat alle 32.214 Fortschrittszeilen und 16.111 öffentlichen
Beobachtungszeilen einschließlich vier Initialzuständen unabhängig von der
primären Analyse geprüft. Das bestätigt auch den letzten einzelnen Frame
des natürlich beendeten Falls und alle vier Abschlussketten. Infrastruktur gleicht den Abschluss mit dem
ursprünglichen O13-Kriterium ab und fordert keinen nachträglich erfundenen
Framework- oder Vorteilbeweis.

Die konstruktive Kritik betrifft die Vorbereitung ebenso: Gelesene,
geparste, kompilierte und attestierte Bytes sollten von Beginn an aus demselben
gebundenen Buffer stammen. Der erste Loadingkandidat bleibt wegen dieser
Buildergrenze als nichtfinaler Cut erhalten. Im zweiten wurde der tatsächlich
kompilierte Buffer gebunden; Root prüfte Quellinventar und Baseline zusätzlich
mit genau gebundenen Metadaten. Ein späterer Berichtsfehler im Launchwrapper
darf zudem keine ursprüngliche Start-/Waitexception überschreiben; dieser
Pfad wurde vor dem einzigen tatsächlichen Start korrigiert. Das schließt
keine universelle Dateisystem-, Hostcrash-, Disk- oder beliebige
Nachfahren-Garantie ein. Der Freeze deckt die erklärte endliche Ladeclosure
und den bekannten vertrauenswürdigen Prozessgruppenaufbau ab.

Vorab festgelegt waren die Definitionen und Auswertungsregeln, während die
Abweichungsindizes aus den aktuellen Traces gemessen wurden. Ein ungenauer
Satz im ersten Analysebericht wird in einem datierten Erratum präzisiert;
Rohdaten, Berechnungen und ursprünglicher Bericht bleiben erhalten.

## Stand des Entwicklungsplans

O13 kann mit der dokumentierten konkreten Wiederverwendung und ihrem endlichen
Reichweiten-, Kosten- und Nutzenvergleich abgeschlossen werden. Daraus werden
keine neue allgemeine Skillarchitektur, längere beliebige Aufgabenfolgen oder
unabhängige Lernergebnisse abgeleitet. Der aktualisierte Zähler und die
Rootentscheidung stehen im Status und Abnahmebeleg; historische Berichte
werden nicht umgeschrieben.

| Verbleibendes Ziel | Nächster notwendiger Schritt |
| --- | --- |
| O20 | Nach einer späteren Änderung der Nutzerfreigabe echten Modellfolgekontext nach Dokumentzugriff prüfen. Die lokale Kontextprüfung ersetzt diese Evidenz nicht. |
| O01 | Danach die vorab zu reservierenden frischen Learner des kleinen Piloten ausführen und alle zugewiesenen Versuche einschließlich Fehlläufen gemeinsam auswerten. |
| O02 | In diesen unabhängigen Läufen die isolierte Journalintervention und tatsächliche Nutzung unter denselben Vergleichsbedingungen messen. |

Die aktuelle Entscheidung erlaubt ausschließlich lokale Tests. Für den späteren
Piloten bleiben 100K Lernframes pro Learner, drei Learner je Arm und höchstens 1M
Lernframes pro Learner-Run die dokumentierte Planung beziehungsweise Obergrenze.
Finalkosten und Panels benötigen weiterhin ihren eigenen Vertrag. Der vollständige
27-Punkte-Plan bleibt aktiv; zurückgestellte Modellstudien gelten nicht als erledigt.
