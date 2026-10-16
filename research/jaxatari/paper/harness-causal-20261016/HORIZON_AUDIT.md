# King-Kong-Archivprüfung: 5.000 native Frames als Development-/Selectionhorizont

16.10.2026. Begrenzter read-only Audit genau der sechs ursprünglichen Journalpilot-Runs. Keine Spielausführung, Modelle, Provider-/Authzugriffe, Reservierungen, Tests oder Runtime-/Quelländerungen. Nur dieser Bericht wurde geschrieben.

**Urteil: 5K ist als kurzer, tatsächlich rewardsignalhaltiger Kalibrierungshorizont geeignet. Ob 5K ein geeigneter Selektionshorizont für frische Kandidaten oder ein Proxy für die bisherigen langen Finals ist, bleibt ungeklärt.** Die Behauptung, vor 5K gebe es in King Kong überhaupt keine relevanten Rewards, wird durch die gelesenen Traces widerlegt. Eine Aussage über ausreichende Rangtrennung oder eine Erklärung ursprünglicher Scores folgt daraus nicht.

## Routing, Pins und gelesene Quellen

Zu Beginn erneut `main:PROJECT_STATE.md` und `main:AGENT_START.md` über Git gelesen. Die kanonische Koordination meldet die ursprüngliche Serie als beendet: fünf erfolgreiche Finals und einen technischen Ausfall, keine weitere Startautorität. Der vorherige Quellenreview hat die Implementierungsstände `33f87a14622ade465a31c5c049758bb912c61026` (Studie) und `898ed7484edd9293fc19c03b80a0ea1d693e78fb` (Runtime) festgestellt. Hier wurden Quellen aus genau dem Runtimeworktree gelesen:

- `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-journal-contract-20261016/research/jaxatari/scaffolds/common/runtime.py`, Zeilen 42–78 und 130–158: Repeatübergänge, Rewardaggregation, native Frame- und Entscheidungscounter, Termination/Guard.
- Derselbe Worktree, `research/jaxatari/scaffolds/common/experiments.py`, Zeilen 110–165: Historycounter, neue Episode mit Branch/Resetzeile, Übergangshistorie. Zeilen 197–236 waren im vorausgehenden Review als Schreibpfad der Übergänge gelesen.
- Derselbe Worktree, `research/jaxatari/scaffolds/games/kingkong/SCHEMA.md:1–28`: Koordinaten, öffentliche Objekte, Startup zählt normal, rohe Rewards. `GAME.md:17–27`: Manualbeschreibung von Leben, Bewegung, 25-/125-Punkten und Bonus. Das Manual erläutert die Spielsignale; es ist kein empirischer Zeitnachweis.
- [Originale sechs Ergebniswrapper](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-open-points-audit-20261014/research/jaxatari/analyses/journal-pilot-final-research-closeout-20261016/evidence/RECORDS.json), vollständig als JSON gelesen für IDs und 20 Finalendwerte, keine Rekonstruktion von Finalverläufen.
- [Ressourcenbeleg](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-open-points-audit-20261014/research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/final-closeout/RESOURCES.json), erster Teil mit Zuordnung der Originalstatuspfade.
- `/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/harness-open-points-audit-20261014/research/jaxatari/development/harness-20261014/diagnostics/journal-pilot-v3/SLOT01_ROOT_TERMINAL_ACCEPTANCE.json` bis `SLOT06_ROOT_TERMINAL_ACCEPTANCE.json`, metadatenseitig gelesen. Diese erhalten Originalstatus/Reviewzuordnungen. Der Historyhash für Slot 4 ist dort direkt vorhanden und stimmt mit der gelesenen Datei überein. Die sechs vorhandenen `MANIFEST.json` unter `.local/jaxatari/diagnostics/journal-v3-terminal-review-20261016/slot01/` bis `slot06/` wurden nur auf entsprechende Referenzen gelesen; sie enthalten vor allem kleine Review-/Kapseldateien. Es wurde keine erneute vollständige Terminalabnahme behauptet.

Die tatsächlichen Historyeingänge liegen alle unter dem absoluten Präfix

`/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/kingkong-journal-pilot-v3-20261016/preparation01/runs/`

und haben jeweils den Suffix `/private/public-history.sqlite.gz`. Die folgende Tabelle gibt die vollständige Runkomponente und neu beim Lesen berechnete SHA256 der komprimierten Datei an:

| Slot | Runkomponente unter obigem Präfix | SHA256 |
|---|---|---|
| B1 Journal | `kingkong-journal-v3-b1-journal-20261016-01` | `0a2cc4270be8b9350911815255fc2b6d79e6cc19db2b84d105841b826d133d27` |
| B1 Kontrolle | `kingkong-journal-v3-b1-control-20261016-01` | `73d0f87e71ebd97f78ffd54a1e6d83bca3db5efe151280af726f11edb43f1544` |
| B2 Kontrolle | `kingkong-journal-v3-b2-control-20261016-01` | `04a7675258b5d49cda1a41b41eb0089eb5f2dd4d75d0807b4faab581b4ba84cd` |
| B2 Journal, technischer Ausfall | `kingkong-journal-v3-b2-journal-20261016-01` | `d31ee344798c464e6c7d58b7d3b8d7e95373ef2f624c2e17370411d56379640b` |
| B3 Journal | `kingkong-journal-v3-b3-journal-20261016-01` | `abc9b53dcc8c97089cc2bb68e5bde93be616ca3e92e6f5fb3be14be7018f594a` |
| B3 Kontrolle | `kingkong-journal-v3-b3-control-20261016-01` | `4952d5c6388fbf7458ffff95fff297ad84e094c4e21e0ca8701ced82179aef69` |

## Stichprobe und Zeitbasis

Die sechs gzip-Dateien wurden nur gelesen, in RAM entpackt und mit `sqlite3.Connection.deserialize` als In-Memory-Datenbanken geöffnet; anschließend `PRAGMA query_only=ON`. Keine Quelldatenbank wurde geöffnet, geändert, entpackt auf Platte gespeichert oder per Runtime/Pickle rekonstruiert. Gelesen wurden Branchmetadaten, begrenzt die JSON-Ergebnistabelle und die ausgewählten Historybodies mit zlib/JSON.

Vor Rewardauswertung wurden je Run die **zwei längsten gespeicherten Branches** ausgewählt: `SELECT id,parent,fork,depth FROM branches ORDER BY depth DESC,id ASC LIMIT 2`. Insgesamt zwölf Traces aus sechs Runs, 25.832 Übergänge plus zwölf Resetzeilen. Alle ausgewählten Branches haben `parent=NULL, fork=-1`; es musste keine Clone-/Ahnenhistorie rekonstruiert werden. Die Datenbanken enthalten insgesamt 119 Branches; deren übrige Übergangsbodies wurden nicht ausgewertet. Die Wahl langer Branches stellt genügend Auflösung jenseits von 5K sicher und bevorzugt lange überlebende/groß budgetierte historische Verläufe. Sie ist keine Zufallsstichprobe von Kandidaten.

Die Ergebnistabelle lieferte für die zwölf ausgewählten Branches keine Zuordnung zu einer Kandidaten-SHA oder einem Seed. Die Belege werden daher als **gespeicherte Lerntrajektorien** bezeichnet, nicht als zwölf unabhängige Policies, zwölf Finalepisoden oder zwölf frische Kandidaten. Eigene interaktive Aktionen und bestehende Policyexperimente dürfen daraus nicht nachträglich auseinanderbehauptet werden.

`native_frames` ist die tatsächlich ausgeführte Zahl nativer Übergänge in einer Historyzeile; `episode_native_frames` ist deren kumulierter Episodenstand. Die Summe der Übergangsframes stimmte für jede gelesene Zeile mit `episode_native_frames` überein. Resetzeile 0 verbraucht im Historyzähler keine Steps. Die im nativen Spiel sichtbare Startsequenz läuft danach mit und zählt normal. 5.000 native Frames entsprechen hier in allen zwölf Traces exakt 1.250 Entscheidungen; das ist **kein** Limit von 5.000 Entscheidungen und keine Wandzeit in Sekunden.

Der Reward einer Historyzeile summiert bis zu vier native Übergänge (`runtime.py:60–77`). Ein nichtnull Reward mit Zeilenende 1.304 belegt deshalb das Intervall **1.301–1.304**, nicht den exakten nativen Einzelframe 1.304. Die folgende Auswertung erhält diese Auflösung. An den ersten 5.000 Frames gab es in der Stichprobe keine Repeatgrenze, die nur teilweise einbezogen werden musste.

## Tatsächlich beobachtete Rewards und Traceenden

Branch-IDs sind die vollständigen SQLschlüssel in `history.branch`; Events sind mit `history.depth` gezielt wiederauffindbar. `R≤5K` summiert die Rewards aller Übergangszeilen mit `episode_native_frames<=5000`. `RTrace` ist ausschließlich die Summe bis zum vorhandenen Traceende, kein einheitlich langer Vergleichsscore. `E≤5K` zählt positive Repeatzeilen, keine einzelnen nativen Rewardereignisse.

| Slot | Branch-ID | Erstes positives Intervall; SQLdepth | R≤5K | E≤5K | RTrace | Vorhandenes Ende, native Frames |
|---|---|---|---:|---:|---:|---|
| B1 J | `c5c6897426bb9b35d0789e8d9a80a92d` | 1301–1304; 326, +125 | 275 | 7 | 775 | 13.380, `game_over` |
| B1 J | `dc8c48f6afd9efba1945eeddc1976069` | 2129–2132; 533, +25 | 150 | 6 | 225 | 7.728, `game_over` |
| B1 K | `69be68685f1e25edfa1cedeca949e0a5` | 2325–2328; 582, +25 | 150 | 6 | 300 | 8.000, `decision_guard` |
| B1 K | `60fd7baa5c034bdd94f31e541d24fd28` | 2085–2088; 522, +25 | 100 | 4 | 250 | 7.990, `game_over` |
| B2 K | `2ab53a2fa43b840fb388e57726c26d64` | 1689–1692; 423, +25 | 475 | 7 | 1.075 | 9.923, `game_over` |
| B2 K | `e6e292d9ce3e10a916a249bdb5acba09` | 1265–1268; 317, +125 | 550 | 10 | 1.025 | 9.600, `decision_guard` |
| B2 J | `569b832c0cb2ea597b17fc3fe68b71cf` | 1689–1692; 423, +25 | 225 | 5 | 475 | 6.784, offen |
| B2 J | `3c727e66970d666e948766a4b8fa8233` | 1689–1692; 423, +25 | 225 | 5 | 225 | 6.136, offen |
| B3 J | `ac1be36f1ff28fc624d99adb954a5e88` | 2109–2112; 528, +25 | 125 | 5 | 325 | 11.200, `decision_guard` |
| B3 J | `2297ad8d3c0ad453b170ba82b72b2c26` | 2381–2384; 596, +25 | 150 | 6 | 275 | 8.800, `decision_guard` |
| B3 K | `0704919cf92b48f9c5dd600eeccd1af1` | 2033–2036; 509, +25 | 200 | 4 | 225 | 7.252, `game_over` |
| B3 K | `8c498320312e0a6e8282586e7c40c596` | 1693–1696; 424, +25 | 50 | 2 | 100 | 6.532, `game_over` |

Alle zwölf Prefixreturns sind positiv, zwischen 50 und 550; erste positive Repeatintervalle enden zwischen Frame 1.268 und 2.384. Alle zwölf haben zwei bis zehn positive Repeatzeilen innerhalb 5K. Im vorliegenden Ausschnitt ist das Skalarfeedback also nicht konstant null. Das ist eine Existenz-/Signalbeobachtung, keine Erfolgsrate neuer Generatoren.

Zur Belegauflösung zwei vollständige Rewardprefixe:

- B1 J, Branch `c5c6897426bb9b35d0789e8d9a80a92d`: +125 in 1301–1304; danach je +25 in 1569–1572, 3097–3100, 4057–4060, 4461–4464, 4713–4716 und 4961–4964. Summe 275. Der nächste +25-Repeat liegt bereits in 5197–5200.
- B3 K, Branch `8c498320312e0a6e8282586e7c40c596`: je +25 in 1693–1696 und 2029–2032, Summe 50. Weitere +25 folgen erst in 5257–5260 und 5481–5484; Traceende bei 6.532 mit `game_over`.

Die anderen aufgeführten ersten Rewards können direkt über Branch und depth gelesen werden. Es wurden keine interpolierten Rewardkurven, Sekundenachsen oder verborgenen Spielzustände konstruiert.

## Öffentlich sichtbare Bewegung, Überleben und Trunkierung

In allen zwölf ausgewählten Traces erscheint der öffentliche `Player` erstmals im gelesenen nächsten Beobachtungszustand nach Entscheidung 145, Episodenframe 580, bei x=75/y=212. Die erste von dieser Position abweichende öffentliche Koordinate folgt bei Frame 584, bei einem Trace erst 588. Diese Startphase beansprucht in dieser Stichprobe 580 der 5.000 Frames; daraus folgt keine universelle Mindeststartdauer für andere Aktionen oder Versionen.

Bis Frame 5.000 unterscheiden sich die beobachteten vertikalen Bereiche deutlich: beispielsweise y=148–212 im ersten B1-J-Trace, y=21–212 im zweiten und y=200–212 im längsten B1-K-Trace. Der öffentliche Bildschirmursprung ist oben links. Damit gibt es zeitlich aufgelöste Bewegungsinformation für einen Trajektorienarm innerhalb 5K. Ein kleinerer y-Wert alleine belegt weder erreichte Rettung noch einen dauerhaften Levelabschluss; Sprünge, Respawns und Auslassung nicht sichtbarer Objekte begrenzen die Interpretation. Kein zusätzliches Progressionsreward oder privater Levelindex wurde daraus abgeleitet.

**Alle zwölf Traces haben bei exakt Frame 5.000 `terminated=false`, `truncated=false`, `termination_reason=null`.** Ein neuer 5K-Horizont würde daher alle zwölf im laufenden Spiel abschneiden. Danach gibt es in elf Traces weitere positive Repeatzeilen. Von den später vorhandenen Enden sind sechs `game_over`, vier echte ursprüngliche `decision_guard`-Trunkierungen und zwei offene Prefixe des technisch fehlgeschlagenen B2-J-Runs. Dessen offene Enden sind keine natürlichen Todeszeitpunkte und kein Beleg unbegrenzten Überlebens. Auch ein ursprünglicher Guard ist keine natürliche Episode.

Die separat archivierten **20 Finalepisoden** der fünf erfolgreichen Learner enden sämtlich natürlich, erst nach **6.189–20.673 nativen Frames**. Ihre gesamten Returns reichen von 150 bis 2.325. Bei 5K lägen somit alle 20 vor ihrem beobachteten natürlichen Ende. Der Ergebniswrapper enthält Finalendwerte, keine Rewards je Repeat: Daraus kann man weder ihren 5K-Return berechnen noch feststellen, wann eine spätere Rettung, ein Tod oder einzelne Punkte genau auftrat. Die zwölf gelesenen Lerntraces dürfen nicht als Prefixe dieser eingefrorenen Finalpolicies ausgegeben werden.

## Konsequenz für die Vertragswahl

**Geeignet für Signal-/Mechanismenkalibrierung:** Ein deklarierter 5K-Return kann hier eine unterscheidbare frühe Spielleistung erfassen; der Trajektorienarm enthält zusätzlich Bewegung und Ereigniskontext. Für einen begrenzten Controllercheck muss der Horizont daher nicht allein wegen vermeintlich fehlender früher Rewards verworfen werden.

**Ungeklärt für Kandidatenselektion und Brücke zu Originalscores:** Die Stichprobe bevorzugt lange historische Verläufe, stammt aus adaptiv erarbeiteten Runs, hat keine sichere Kandidaten-/Seedzuordnung für die ausgewählten Branches und keine frischen unabhängigen Generierungen. Es wurden weder Nullreturnanteil frischer Kandidaten noch gleiche-Seed-Rangkorrelation zwischen 5K und langen Horizonten gemessen. Die unterschiedlichen vorhandenen Traceguards eignen sich nicht für eine nachträglich konstruierte faire Langhorizontrangliste. Frühe Punktesammlung kann andere Strategien bevorzugen als längeres Überleben oder eine spätere Rettung; das ist hier eine plausible Prognose, kein nachgewiesener Rankflip.

Für den geplanten ersten kausalen S/R-Vergleich ist 5K daher als **explizit früher, begrenzter Estimand** vertretbar. Er darf nicht stillschweigend den bisherigen Finalestimand ersetzen oder die gesamte autonome-Codex-Frage abschließen. Vor einer Behauptung, dieser Selektor erkläre die ursprünglichen Scores oder sei ausreichend für deren Policywahl, braucht es die explizite Brücke: dieselben eingefrorenen Kandidaten und vorab bestimmten Starts unter 5K und dem erklärten längeren Horizont vergleichen, mit tatsächlicher Prefix-/Langreturnbeobachtung, Failure-/Tie- und Auswahlstabilitätsauswertung. Eine solche spätere begrenzte Evaluation wäre neue Gameplayausführung; sie ist hier weder durchgeführt noch freigegeben. Ein voller neuer Lernlauf ist zur bloßen Feststellung früher Rewards durch dieses Archiv nicht erforderlich.

Die vorliegende Frage ist mit der vorhandenen Repeatauflösung beantwortet; weitere Archive oder größere Scans wurden nicht hinzugezogen. Keine historische Beobachtung wird als Ergebnis eines neuen 5K-Piloten oder als empirischer Nachweis für frische Kandidaten präsentiert.
