# Lokaler kontrollierter Vergleich des Seaquest-Rückkehrplaners

Genau ein freigegebener, rein lesender Analyzeraufruf auf sauberem
`149be8b73e9af85d728e0c7efbab34db264e60b1` endete mit exit0. Die tatsächlichen
Analyzerbytes sind unverändert gegenüber dem synthetisch qualifizierten
`57c3455cefadb4fa21dd11eb2edd6d4df7c874b3`. Alle vier vorab festgelegten Fälle
und beide Paare sind vollständig auswertbar; keine Publictrace- oder
Kostenabweichung wurde gefunden. Der Analyzer hat keine neuen Spielframes,
Policies, Runtime-/Observerimporte, Modell-/Authzugriffe oder Registryänderungen
ausgeführt. Roots zuvor erfolgte Nativeausführung ist eine getrennte Wirkung.

| Gesehener Entwicklungsstart | Original | Koordinator-Bypass | Original minus Bypass | Ende Original / Bypass |
|---:|---:|---:|---:|---|
| 100001796 | 20.060 | 26.060 | −6.000 | Horizon / Horizon |
| 100001797 | 26.010 | 11.450 | +14.560 | Horizon / natürliches Gameover |

Der vorab festgelegte Paardeltamittelwert über **2/2 geplante Paare** beträgt
**+4.280**. Es fehlen keine der vier Bedingungen. Das natürliche Ende bei
Bypass/797 trat nach15.273 Frames/3.819 Decisions ein; die drei anderen Fälle
erreichen jeweils exakt16.384 Frames/4.096 Decisions. Ein vollständiges
natürliches Ende und der gemeinsame vollständige Horizon sind beide zulässig.
Es wurde weder eine natürliche Teilmenge ausgewählt noch ein Präfix als voller
Return verwendet. Die Gegensätze zwischen den beiden Paardifferenzen bleiben
sichtbar; zwei bekannte Starts ergeben keinen allgemeinen Überlegenheits- oder
Generalisierungsnachweis und keine unabhängige Learnerreplikation.

## Tatsächliche Aktivierung und öffentliche Reichweite

Beide Paare beginnen mit gleichen öffentlichen Beobachtungen. Die erste
Aktionsabweichung liegt bei den vorab bestimmten Inputindices2988 bzw1612,
jeweils auf bis dahin gleichem öffentlichen Präfix; die erste unterschiedliche
Publicbeobachtung folgt bei2989 bzw1613. Die Aktionspaare lauten Original/Bypass
11/1 und15/10. In beiden Fällen liegt dort ein rekonstruierter Sechs-Diver-
Rückkehrauftrag mit sichtbarer Patrol vor. Das ist beobachtete Änderung durch
den erklärten Policyfaktor, keine private Methodencalltelemetrie.

| Eigene Trajektorie | rekonstruierte Aktivierungen | Refillsuccess | Livesverlust | Expiry | rechts zensiert |
|---|---:|---:|---:|---:|---:|
| Original/796 | 8 | 6 | 1 | 1 | 0 |
| Bypass/796 | 9 | 5 | 2 | 1 | 1 |
| Bypass/797 | 7 | 4 | 3 | 0 | 0 |
| Original/797 | 9 | 7 | 2 | 0 | 0 |

Alle33 rekonstruierten Fenster, ihre Zeilen-/Inputindices, Quellenzeilenhashes,
Trigger, Warnsignale und sichtbaren/abwesenden Refill-Samples stehen in den
unveränderten Ausgaben. Diese Ereignisse sind innerhalb derselben Trajektorie
verschachtelt; sie sind keine33 unabhängigen Replikationen. Die frühere
17-Ereignis-Oracle war Auswahl-/Vorbereitungsevidenz; die hier berichteten
Fenster wurden aus den neuen jeweiligen Trajektorien rekonstruiert.

Die ersten abweichenden Fenster enden in beiden Bedingungen mit Refillsuccess:
bei796 nach72/79 Transitionen mit minimalem sichtbaren Patrolgap24/24; bei797
nach87/87 mit83/107. Nach der ersten Abweichung sind dies eigene Folgezustände,
keine gleichen gepaarten Gegenfaktualzustände. Die vollständige Fenstertabelle
erhält auch Loss, Expiry, Zensur und N/A bei fehlender sichtbarer Patrol.
Gapwerte allein erklären die späteren Returnunterschiede nicht kausal.

## Bestätigte Betriebskosten und Abschlussdimensionen

Aus den vier Rawreceipts und vollständig alternierenden Progressrecords wurden
**64.425 charged = observed = completed native Frames**, **16.107 Decisions**
und **0 ausstehende/unsichere Frames** nachgerechnet. Die vorab erklärte
65.536-Framegrenze ist eine Obergrenze. Die letzte natürliche Teilentscheidung
von Bypass/797 enthält einen Frame; es gibt keinen Replayzuschlag oder eine
doppelte Root-/Leafaddition.

Die tatsächliche Controller-Serienzeit aus dem gebundenen `ROOT_TERMINAL.json`
ist160,093748916s; die vier engeren Outerfalldauern summieren sich auf
40,503479333s. Diese Zeitbezüge enthalten unterschiedliche Setup-/Prüfbereiche.
Eine separat von Root berichtete äußere Tool-Wallzeit ist kein Ersatz für den
hier gebundenen Serienwert. Keine der Zeiten ist ein kausaler Skill-CPU-Vergleich.

Die Leafresults bewahren `technical_status=awaiting_root_commit` und
`reporting_status=pending_write_ack`: das sind gespeicherte Vor-ACK-Dimensionen,
keine nachträglich umgeschriebenen Endstatus. Die getrennt gebundenen ACK- und
Rootrecords melden vier bestätigte Abschlüsse ohne Exit-/Closure-/Kostenfehler.
Der Analyzer prüft deren Bytes, Werte und erklärte Ableitungsregeln; die echte
Authority-, Kernelprozess-, Sourcefreeze- und kanonische Terminalabnahme bleibt
bei Root/Operations. Diese Analyse erteilt keine Ausführungsautorität und setzt
O13 nicht selbst auf abgeschlossen.

## Erhaltene Belege und Aussagegrenze

`outputs/` enthält alle vier ursprünglichen Analyzeroutputs bytegleich.
`INVOCATION.json` und `TOOL_COMBINED_OUTPUT.txt` erhalten den einmaligen Aufruf
und seinen beobachteten kombinierten Toolabschluss; getrennte stdout-/stderr-
Aufzeichnungen oder eine genaue Analyzerlaufzeit werden nicht erfunden.
`ANALYSIS_PLAN.md` ist die unveränderte vor Daten gepinnte Anweisung `c9de586`.
Sourcevergleich, Rawinventar und Archivrundlauf sind getrennt dokumentiert.

Das Archiv erhält genau30 explizit gelesene Inputs mit12.667.266 Originalbytes,
komprimiert auf2.645.588Bytes: Publictraces, Result-/Progress-/ACK-/Rootsummary-
records sowie Binding-/Reservation-/Dateihashmetadaten. Die34 Rollenbindungen
enthalten vier erneute Referenzen auf dieselben Resultdateien. Es gibt keine
Verzeichnissuche, Pickle-/Spielzustandsdateien, Authdaten oder Modelltraces im
Archiv. Historische `execution_authorized`-/Reservierungsfelder bleiben als
damalige Metadaten erhalten und sind keine neue Authority.

Normative Identität des ursprünglichen Learnerbausteins bleibt die vollständige
Policy `e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3`;
der Koordinator-Bypass `48c1d5b2c30fe1431105e848be5fb924b3d7bca997959b92a6f06c394b2462a8`
ändert ausschließlich den `return_position`-Methodenrumpf. Die stärkste
zulässige Aussage ist damit eine ausgeführte lokale kontrollierte Nutzung
dieses historischen Learnerbausteins gegenüber der vorab erklärten Ablation,
mit gemischten Paareffekten, öffentlicher Reichweite und vollständigen
Betriebskosten auf genau zwei bereits verbrauchten Entwicklungsstarts.
