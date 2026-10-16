# Entwicklungsbericht 018 — Drei Learner abgeschlossen

16. Oktober 2026. **Drei der sechs ursprünglichen Pilotlearner sind abgeschlossen und geprüft; der vierte, B2.journal_instruction, läuft.** O01 und O02 bleiben bis zur gemeinsamen Auswertung offen. Die übrigen 25 Ziele gelten weiterhin ausschließlich in ihrem angenommenen Umfang.

## Tatsächliche Ergebnisse und Kosten

| Originalslot | Lernframes | Separate Finalframes | Vier natürliche Finalreturns | Panelmittelwert |
| --- | ---: | ---: | --- | ---: |
| B1 Journalinstruktion | 99.169 | 77.843 | 875 / 1.175 / 1.325 / 975 | 1.087,5 |
| B1 Kontrolle | 98.144 | 53.628 | 625 / 150 / 1.025 / 900 | 675 |
| B2 Kontrolle | 99.756 | 44.991 | 1.575 / 1.150 / 1.125 / 725 | 1.143,75 |
| Abgeschlossene Slots gesamt | **297.069** | **176.462** | zwölf Episoden innerhalb dreier Learner | — |

Der Gesamtverbrauch dieser drei abgeschlossenen Slots beträgt 473.531 native Frames. Laufende Kosten von Slot4 sind darin nicht enthalten. Nur B1 ist ein vollständiges Paar, mit der bereits berichteten Differenz Journal minus Kontrolle von 412,5 Punkten. Der höhere Wert einer anderen Kontrolle liefert keinen zusätzlichen Paarvergleich. Studienprimary, Paarstreuung und Standardfehler bleiben bis zu drei vollständigen Paaren nicht verfügbar. Finals innerhalb eines Learners ersetzen keine unabhängigen Learner.

Die gemeinsamen Grenzen bleiben 100.000 Lernframes und 7.200 Sekunden Sicherheitszeit, einschließlich Entwicklungsvalidierungen, plus getrennt höchstens viermal 200.000 Finalframes. Slot3 nutzte je eine geschützte Validierungsfalte aus A und B. Die am geschlossenen Freeze-Budget abgelesene verstrichene Zeit beträgt rund 954,5 Sekunden. Sie umfasst Werkzeuge, Warten und Abschluss bis zum Budgetcut; reine Modellrechenzeit oder Journalzeit wurde nicht gemessen. Providerrequests und Tokens bleiben wegen des abgebrochenen gehaltenen Turns unbekannt, nicht null.

## Prüfung und unveränderter Ablauf

Root beobachtete den tatsächlichen Exit 0 des dritten Supervisors über Execsession 57211. Operations bestätigte den verifizierten Stop des bekannten eigenen Learnerbaums, vollständig beendete Capturethreads, gehaltene gleich geschlossene Abrechnung, 5.095 abgewickelte und gecheckpointete Reservierungen, 5.176 abgeschlossene Receipts sowie keine offenen Jobs, Sessions oder Checkpoints. Alle vier Unsicherheits-/Gapdimensionen sind null. Die 24.962 decodierten Historyzeilen ergeben dieselben 99.756 Frames. Die aktuelle, gehaltene und eingefrorene Policy hat denselben Hash; Runtime und Policy blieben während der Finals unverändert. Alle vier vorreservierten Starts sind gültig und natürlich beendet.

Root prüfte sämtliche 49 Manifestdateien des Terminalreviews. 30 kleine eigene Kapseldateien sind schreibgeschützt kopiert; 17 große beziehungsweise operative Einträge bleiben originalhashgebunden. Die Aussage ist endlich und enthält keine allgemeine Garantie gegen privilegierte Hoständerungen. Authdateien, Codexhomes und native Sessiondateien wurden dafür nicht gelesen. Die Registryannotation erhielt den vollständigen Vorherbuffer; Root verglich zusätzlich alle anderen 154 Records sowie Namespace und Seedcursor auf Gleichheit. Keine neue Allokation oder Wiederholung.

Genau ein unveränderter Loadingpass dient als Postgate von Slot3 und Pregate von Slot4: Exit 0, stderr leer, Quellen sauber und unverändert, 17.121.280.000 freie Bytes gegenüber dem konservativen Einzelrunbedarf von 7.138.967.637 Bytes. Die nächste Originalkapsel wurde vor ihrem exklusiven Claim separat gegen ihre sechs vorbereiteten Dateihashes geprüft. Laufzeitbedingtes Einsetzen eigener Start-/Fristzeiten in TOOLS bleibt die bereits dokumentierte Substitution.

## Prozessbefunde und kritische Teambeurteilung

Die inzwischen angenommene kumulative Researchauswertung der ersten beiden Slots bewahrt die ursprüngliche Zuweisung: Der Kontrolllearner erstellte nach seinen Messungen einen eigenen retrospektiven Abschlussbericht. Das wird weder zum Journalarm umklassifiziert noch ausgeschlossen. Alle 62 herangezogenen Ereignisprojektionen stimmen mit dem geschlossenen Original überein. Konkrete Frage-/Mess-/Entscheidungsfolgen sind belegt; frühere Notizstände und erneute Notizreads bleiben unbekannt. Die Slot1-Codierung wurde unverändert übernommen. Slot3 wird nach denselben Kriterien codiert; die Gesamtauswertung wird nicht nach beobachteter Nutzung gefiltert.

Operations überzeugt durch nachgerechnete Kosten und die klare Trennung von nativer Abrechnung und unbekannter Modellnutzung. Infrastruktur hat den gemeinsamen Post-/Pregate ausdrücklich als einen Aufruf erhalten und den bestehenden Mutator nur an den neuen tatsächlichen Slot angepasst. Research hat eine wichtige Herkunftsgrenze präzisiert: Das ursprüngliche Kriterienaudit `6819dd4` trug 23 angenommene Punkte; O13 und O20 wurden später separat angenommen. O20 gilt nur für die akzeptierte 6.1-Kombination. Die Koordination übernimmt diese Grenzen. Die konstruktive Vorgabe bleibt, vorhandene Verfahren wiederzuverwenden und weder zusätzliche Tests noch neue Abschlussbedingungen aus Zwischenbefunden abzuleiten.

## Fortsetzung und Abschlussmaßstab

Slot4 B2.journal_instruction startete tatsächlich um 18:48:35 UTC, Supervisor 87142, nativer Learner 87163, Root-Execsession 74140. Seine Sicherheitsfrist endet um 20:48:35 UTC, entsprechend 22:48:35 Berlin. Danach folgen ausschließlich B3.journal_instruction und B3.control. Ein Learner gleichzeitig, frische Kontexte, dieselben Grenzen und keine früheren Policies, Notizen oder Finalbefunde im Modellkontext. Keine Ersatzruns, Verlängerung, Resume oder automatische Ausweitung auf die spätere Millionengrenze.

O01/O02 verlangen nach den ursprünglichen Kriterien die gemeinsame Auswertung aller sechs ursprünglichen Zuweisungen einschließlich Fehlern und fehlenden Werten sowie den Nachweis der tatsächlichen Intervention und beobachteten Nutzung. Drei Paarwerte und ihre Unsicherheit bleiben beschreibend. Ein Null- oder Negativbefund ist gültig; ein positiver Effekt ist keine Abschlussbedingung. Lückenlose Zwischenpatches, zusätzlicher Read-Reuse oder ein vollständiges Faktorial werden nicht nachträglich verlangt. Main und Runtime bleiben lokal; nur der freigegebene Dokumentationsbranch wird privat veröffentlicht.

Belege: `diagnostics/journal-pilot-v3/SLOT03_ROOT_TERMINAL_ACCEPTANCE.json` (`baceef79…`), `SLOT03_ACTUAL_PROCESS_EXIT.json` (`70884962…`), `SLOT03_INDEPENDENT_TERMINAL_REVIEW.json` (`b8eae696…`), gemeinsamer Gatebefund (`18acb7bf…`), Slot4-Autorität (`cca94c91…`) und tatsächlicher Start `SLOT04_ACTUAL_START.json`. Historische Berichte behalten ihren ursprünglichen Schnitt.
