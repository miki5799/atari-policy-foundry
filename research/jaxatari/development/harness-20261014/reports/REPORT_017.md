# Entwicklungsbericht 017 — Erstes vollständiges Learnerpaar

16. Oktober 2026. **Zwei der sechs ursprünglichen Pilotlearner sind vollständig abgeschlossen und geprüft. Der dritte, B2.control, läuft.** Weiterhin sind 25 von 27 ursprünglichen Zielen im erklärten Umfang erfüllt. O01 und O02 brauchen die gesamte vorab festgelegte Serie und bleiben offen.

## Ergebnis des ersten Paars

| Zugewiesener Arm B1 | Lernframes, tatsächlich | Separate Finalframes | Vier natürliche Finalreturns | Vollständiger Panelmittelwert |
| --- | ---: | ---: | --- | ---: |
| Journalinstruktion | 99.169 | 77.843 | 875 / 1.175 / 1.325 / 975 | 1.087,5 |
| Kontrolle | 98.144 | 53.628 | 625 / 150 / 1.025 / 900 | 675 |
| Gesamtverbrauch | **197.313** | **131.471** | acht Episoden innerhalb zweier Learner | — |

Die Differenz Journal minus Kontrolle beträgt für dieses eine vorab zugeordnete Paar **412,5 Punkte**. Das ist ein deskriptiver Einzelpaarbefund. Die vollständige Studienprimary, Streuung und Standardfehler bleiben bis zu allen drei Paaren nicht verfügbar. Acht Finalepisoden ersetzen keine unabhängigen Learnerreplikationen; sie messen die beiden jeweils eingefrorenen Policies. Weder höhere Notizmenge noch komplexerer Code wird als Erklärung des Unterschieds vorausgesetzt.

Beide Arme hatten dieselbe Obergrenze von 100.000 nativen Lernframes und 7.200 Sekunden Sicherheitszeit, einschließlich ihrer Entwicklungsauswertungen. Tatsächlicher Frameverbrauch und gewählter freiwilliger Abschluss unterscheiden sich geringfügig. Der Vergleich betrifft das gemeinsame Budgetprotokoll, keine Behauptung exakt gleicher verbrauchter Frames oder Zeit. Beide verbrauchten jeweils eine geschützte Falte aus A und B. Die am geschlossenen Freeze-Budget gemessene verstrichene Sicherheitszeit beträgt rund 936,2 beziehungsweise 920,5 Sekunden (`7200 - seconds_remaining`). Sie umfasst Warten, Werkzeuge und Abschlussaufwand bis zu diesem Budgetcut; sie ist keine reine Modellrechenzeit oder gemessene Journalzeit. Finalhorizont: maximal viermal 200.000 Frames je Learner, natürliche Enden ohne Neustart. Die Obergrenze wird nicht als tatsächlicher Verbrauch gezählt.

Providerrequests und Tokenusage sind unbekannt, weil der gehaltene Modellturn durch den eigenen verifizierten Stop keinen abgeschlossenen Usageeintrag erzeugt. Es gibt im freigegebenen Piloten keinen festen Request-/Tokendeckel. Unbekannt wird nicht als null verbucht. Das gesamte tatsächliche Frameaufkommen des ersten Paars beträgt 328.784; die Kosten des noch laufenden dritten Slots sind darin nicht enthalten.

## Abschlussbelege und Erhaltung des Vertrags

Root beobachtete beide tatsächlichen Supervisorprozesse mit Exitcode 0. Native Learnerexitcodes -9 gehören hier zum vorab festgelegten gehaltenen `finish` und verifizierten Stop des bekannten eigenen Prozessbaums. Operations prüfte für beide Slots die echte Closure, beendete Capturethreads, vollständig geschlossene Ledger und öffentliche History, keine offenen Jobs/Sessions/Receipts, alle vier Unsicherheits-/Gapdimensionen null sowie übereinstimmende gehaltene und geschlossene Buchführung. Policy-/Freezehashes stimmen mit den tatsächlichen Finals überein. Der vorhandene Auswerter behandelt diese Lifecyclefelder korrekt; seine Eignung wird aus typisierten Episoden, Panel und unverändertem Freeze bestimmt.

Für Slot2 sind 1.415 abgeschlossene/gecheckpointete Reservierungen und 24.559 decodierte Historyzeilen mit 98.144 Frames unabhängig nachgerechnet; 1.468 Receipts sind abgeschlossen. Root prüfte alle 51 Dateien des Terminalreviewmanifests. 32 kleine eigene Kapseldateien sind schreibgeschützt kopiert; 14 große beziehungsweise operative Einträge bleiben vollständig originalhashgebunden. Authdateien, Codexhomes und native Sessiondateien wurden dafür nicht gelesen oder archiviert.

Die zweite Registryannotation änderte ausschließlich Slot2-Status und Terminalbelege. Der vollständige Vorherbuffer wurde erhalten und alle anderen 154 Records sowie Namespace und Seedcursor unabhängig vom tatsächlich ausgeführten Mutator nochmals durch Root auf Gleichheit geprüft. Es gibt weiterhin sechs allozierte Slots und zwölf unterschiedliche private Starts; innerhalb von B1 war die Verwendung derselben vier Starts für beide Arme von Anfang an vorgesehen. Keine neue Allokation, Wiederholung oder Erstattung.

Ein einziger endlicher Ladepass nach Slot2 dient zugleich als Vorgate für Slot3. Quellen `898ed74`/`33f87a1`, CLI, Python, Evaluator und die ausgewählte Bindungsclosure bleiben unverändert. Tatsächlicher Gateexit 0, stderr leer, 17.408.000.000 freie Bytes gegenüber dem konservativen Einzelrunbedarf 7.138.967.637. Der Nachweis ist endlich; er behauptet keine kontinuierliche oder universelle OS-Garantie. Die nächste neue Kapsel wurde separat gegen ihre sechs Originaldateihashes geprüft.

## Prozessbefunde und Teambeurteilung

Die geprüfte Slot1-Codierung auf Research `67b3420` belegt Journalpräsenz, wiederholte Bearbeitung, konkrete Frage-/Mess-/Entscheidungsfolgen, eigene Controllerwiederverwendung und einen textlich nachgewiesenen Schlussanhang. Exakte Vorhersagetexte in allen Zwischenständen und erneute Journalreads bleiben unbekannt, weil die vorhandenen Dateiereignisse keine Patchtexte enthalten. Diese Grenze wurde nicht in eine nachträgliche Ausschluss- oder Vollcompliancepflicht umgewandelt. Der erste gescheiterte Schreibbefehl und ein korrigierter History-Inspector bleiben sichtbar.

Research prüft den Kontrolllearner nach denselben Felddefinitionen, einschließlich spontan erzeugter eigener Notizen. Die Armzuweisung bleibt Kontrolle; die untersuchte Intervention ist der zugewiesene Journalauftrag. Ein internes Forschungsdokument allein führt weder zur Umklassifikation noch zum Ausschluss. Die ersten Prozessbefunde erklären für sich keinen Leistungsunterschied.

Operations liefert konsistente tatsächliche Abschlussbelege und trennt native Framekosten von unbekannter Modellnutzung. Infrastruktur verwendet die bestehenden passenden Gates und unveränderten Mutatorhelfer; sie zählt den gemeinsamen Post-/Pregate als genau einen Aufruf. Research hat die entscheidende Interpretationsgrenze erhalten: beobachtete Nutzung, zeitlich unbekannte Details und Zuweisung sind verschiedene Aussagen. Die konstruktive Vorgabe für die weitere Arbeit bleibt, dieselben begründeten Kriterien wiederzuverwenden und keine neue Hürde aufgrund eines günstigen oder ungünstigen ersten Ergebnisses einzuführen.

## Nächste feste Schritte

B2.control startete tatsächlich um 18:28:49 UTC: Supervisor 82368, nativer Learner 82396, Root-Execsession 57211. Sicherheitsdeadline 20:28:49 UTC, entsprechend 22:28:49 Berlin. Danach folgen ausschließlich die ursprünglichen Slots B2.journal_instruction, B3.journal_instruction und B3.control. Ein Learner gleichzeitig, GPT-6.1-Sol/xhigh, dieselben 100K/7.200s-Grenzen und getrennten lokalen Finals. Die eigene Kapsel erhält keine vorherigen Policies, Notizen oder Finalbefunde.

Der positive Einzelpaarbefund verändert weder Reihenfolge noch Umfang. Keine automatischen Ersatzruns, Verlängerungen, Resume oder Erweiterung zur späteren Millionengrenze pro Learner. Nach allen sechs Slots wird der unveränderte vorab eingefrorene Reducer auf die Originalzuordnung angewendet; Fehler und fehlende Werte bleiben erhalten. Erst diese gemeinsame Auswertung trägt die erneute Prüfung von O01/O02. Lokales Main enthält die tatsächlichen Verbrauchspointer; nur der freigegebene Dokumentationsbranch darf privat veröffentlicht werden.

Belege: `diagnostics/journal-pilot-v3/SLOT02_ROOT_TERMINAL_ACCEPTANCE.json` (`07ac7049…`), `SLOT02_ACTUAL_PROCESS_EXIT.json` (`c2041d61…`), `SLOT02_INDEPENDENT_TERMINAL_REVIEW.json` (`f51db16c…`), gemeinsamer Gatebefund (`5d42adb4…`), `SLOT03_EXECUTION_AUTHORITY.json` (`e64955fb…`) und eigener Startbeleg `SLOT03_ACTUAL_START.json` (`403fa37d…`). Historische Berichte behalten ihren ursprünglichen Schnitt.
