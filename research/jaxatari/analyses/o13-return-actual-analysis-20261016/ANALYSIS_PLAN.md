# Vorab festgelegte Auswertung: Seaquest-Rückkehrplaner

Status: Analyseanweisung v1, vor einer neuen kontrollierten Ausführung. Kein
Analyzerlauf, Runtimeimport, Native-Datenreadback oder Ausführungsauftrag.
Collectorquelle47dfea900c668865ccde4c707f4f4a5cf0b669a6/Evidencebf415e7 und
Nachreview3124750 sind die vorbereitete Komponentenbasis. Der spätere Root-
Source-/Loading-/Ledger-/Authorityvertrag bindet seine eigenen konkreten Bytes.
Ein kleines Standardbibliotheksskript kann diese Anweisung später umsetzen;
ein neues Framework ist nicht erforderlich.

## Feste Fälle und Eingangsprüfung

| Index | Paar | Bedingung | Bereits verbrauchter Entwicklungsstart |
|---:|---:|---|---:|
| 0 | 0 | original | 100001796 |
| 1 | 0 | bypass | 100001796 |
| 2 | 1 | bypass | 100001797 |
| 3 | 1 | original | 100001797 |

Der Originalhash ist e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3,
der Bypasshash48c1d5b2c30fe1431105e848be5fb924b3d7bca997959b92a6f06c394b2462a8.
Einziger Policyfaktor ist der durch `return x` ersetzte Methodenrumpf. Maximal
4096 Decisions/16384 native Frames je Fall,65536 gesamt; natürliche Enden
beenden früher. Operative Grenzen120s/Fall und600s/Serie erlauben keine
Erweiterung. Kein Seedtausch, Retry, Ersatzfall, Training, Guard oder Final.

Später alle vier vorab geplanten Slots im Bericht aufführen, einschließlich
fehlender/abgebrochener Fälle. Rawbytes, Source-/Binding-/Freeze-/Resultidentität
und tatsächliche Rootrecords mit Größe/Hash inventarisieren. Jede vorhandene
Publiczeile muss ihre Input-/Afterfolge und Endklasse behalten. Widersprüche,
fehlende Evidenz und Restunsicherheit sichtbar erhalten; kein nachträgliches
Auswählen passender Fälle. Fehlende oder falsche Fallidentität ist kein anderer
zulässiger Slot. Source-/Postfreeze-/Betriebsstatus bleiben eigene Dimensionen.

## Return und Paarmissingness

Pro Fall bestätigte Frames/Decisions, beobachteten Präfixreturn, Endklasse,
`gameplay_status`, `return_eligible`, vollständigen `bounded_return`, Primär- und
Zusatzfehler sowie Closure-/Reporting-/Rootcommitstatus getrennt berichten.
Ein natürlicher vollständiger Return und ein exakter gemeinsamer Horizonreturn
sind gemäß Collector beide zulässig; operative/kurze Guardpräfixe füllen keinen
vollständigen Return. Gültiges bestätigtes Gameplay wird durch einen späteren
Reporting-/Cleanupfehler nicht gelöscht. Ein unbekannter Prozessabschluss wird
dadurch gleichwohl nicht zu einem erfolgreichen Betriebsabschluss.

Ein Paar ist vollständig, wenn beide festen Bedingungen eine bestätigte,
endliche, gemäß eingefrorenem Vertrag eligible vollständige Returnmessung unter
passender Fall-/Quellidentität besitzen. Je vollständigem Paar
`delta = return_original - return_bypass` berichten, mit beiden Einzelwerten und
Endklassen. Der vorab feste Gesamtwert ist `(delta_796 + delta_797)/2`, nur bei
zwei vollständigen Paaren. Sonst null/unvollständig; einzelne vorhandene Returns
und vollständige Paardifferenzen bleiben deskriptiv sichtbar. Kein Fallback auf
Präfixe, natürliche Teilmengen, beste Fälle oder den Mittelwert nur verfügbarer
Paare. Nenner stets zwei geplante Paare/vier Fälle neben tatsächlich verfügbaren
Werten angeben. Root-/Lifecyclefehler sind keine stille Falllöschregel.

## Öffentliche Fähigkeit, Fenster und Reichweite

Den öffentlichen Observer auf jeder eigenen tatsächlich erhaltenen Trajektorie
anwenden und rekonstruierte Aktivierungen ausdrücklich von privaten Methodencalls
unterscheiden. Originalreihenfolge für Player-Frühreturn, jede Livesänderung,
Surface- und Returncache gilt unverändert. Inputindex, Trigger6/Oxygen<10,
Patrolpräsenz, Überlappungsgruppe, Ausgangsgeometrie/HUD und Warnsignale erhalten.
Beide Trigger können bei einer Aktivierung wahr sein. Die historischen17
Aktivierungen begründeten nur Auswahl und Horizont; neue Trajektorien müssen
weder dieselben Indices noch dieselbe Anzahl reproduzieren.

Je Aktivierung höchstens256 tatsächlich ausgeführte Transitionen einschließlich
deren letztem Afterzustand. Erfolg: sichtbarer Player.y<=46, Oxygen>=63 und
Divers=0 vor öffentlichem Livesverlust. Jede benachbarte Before/After-Livesabnahme
zählt, auch nach Bonus; Loss hat bei gleichem Sample Vorrang. Fehlender Player
oder x0-Verbergen bleibt ein eigenes Warn-/Unklarheitssignal. Ohne Antwort nach
256 Transitionen: expiry. Früheres Case-/Natural-/technisches Ende: offene Fenster
rechts begrenzt mit Grund, ohne Nachsimulation oder zugeschriebenen Misserfolg.

Secondary: bis einschließlich erstem Success-/Losssample, sonst bis Expiry oder
Casecensor, nur Afterbeobachtungen mit sichtbarem Player.y<=46. Keine zusätzliche
Oxygen-/Surfacebedingung. Der horizontale Abstand lautet
`max(0, patrol.x-(player.x+player.width), player.x-(patrol.x+patrol.width))`.
Minimum nur über sichtbare öffentliche Player-/SurfaceSubmarine-Paare. Ohne
sichtbares Paar N/A, nie Null; Patrolabwesenheit und fehlender Player bleiben
getrennt. Anzahl sichtbarer/abwesender Refill-Samples und Fensterlänge nennen,
damit ein Minimum aus einem Sample erkennbar bleibt.

Alle Aktivierungen/Fenster je Fall mit ihren jeweiligen Outcomes berichten,
einschließlich nicht aktivierter oder zensierter Situationen. Überlappungen,
erneute Aufrufe und Ereignisse innerhalb derselben Episode sind verschachtelt;
Overlapgruppen sind keine unabhängigen Aufgaben, Surfacezyklen oder Learner.
Zählungen beschreiben beobachtete Reichweite; keine Signifikanz-/Powerrechnung
mit Aktivierungen als unabhängigen Replikationen. Keine interessanten Fenster
nach dem Ergebnis auswählen.

Je Start zusätzlich Initial-Publicgleichheit und die erste Aktions-/Public-
abweichung aus den Traces direkt nachrechnen. Nur auf bis dahin identischem
öffentlichem Präfix sind lokale Aktionsgegenüberstellungen gegeben. Nach
Abweichung gehören Aktivierungen, Refillereignisse und Gapwerte zu den eigenen
Trajektorien; sie sind keine identischen gepaarten Gegenfaktualzustände. Ein
unterschiedlicher Initialzustand oder früher technischer Bruch begrenzt die
Interpretation und wird nicht durch Weglassen des Paares verborgen.

## Gesamte Betriebskosten und zulässige Schlussfolgerung

Alle vier geplanten Slots und sämtliche tatsächlichen Wirkungen berücksichtigen,
auch bei Fehler, Nullnutzen oder unvollständigem Paar. Bestätigte native Frames
und Decisions, ausstehende Wiederholung mit konservativer Obergrenze,
autoritative Rootcharges/Settlement und unbekannte Werte getrennt darstellen.
Unbekannte Charges sind nicht null. Keine doppelte Addition derselben Frames
aus Leaf und Root; ihre Abweichungen stattdessen offen abgleichen. Die65536-
Ceiling ist keine tatsächlich verbrauchte Framezahl.

Tatsächliche äußere Gesamtdauer einschließlich Start, JIT, Worker, Beobachtung,
Reporting und Cleanup sowie vorhandene Falldauern als Betriebskosten berichten.
Es gibt hier keinen kausalen Skill-CPU-Zeitvergleich: diese Zeiten enthalten
Harness-/Umgebungsaufwand, Reihenfolge- und mögliche Warmupeffekte. Auch höhere
Frames oder längere Trajektorien allein belegen keinen Planungsnutzen.

Gleiche/schlechtere Returns, Nichtaktivierung, gleiche Aktionen oder keine
ausreichenden Patrolsituationen sind gültige Befunde ohne Nachbesserung oder
neue Seeds/Horizonte. Die stärkste mögliche Aussage betrifft lokale kontrollierte
Wiederverwendung dieses historischen Learnerbausteins gegenüber der erklärten
Koordinatorablation auf genau zwei gesehenen Entwicklungsstarts. Kein allgemeiner
Lern-, Architektur-, Generalisierungs- oder Überlegenheitsanspruch. Beobachtete
Reichweite, mögliche Nutzenänderung, Kosten und unklare Teile gemeinsam angeben.
