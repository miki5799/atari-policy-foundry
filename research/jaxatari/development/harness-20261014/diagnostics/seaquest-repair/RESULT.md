# Seaquest: lokale Prüfung der vertikalen Haibewegung

Die minimale Änderung bewirkt eine nachweisbare Reaktion auf öffentliche
vertikale Haibewegung. Ein Vorteil beim Ausweichen oder Feuern ist noch nicht
belegt. Alle vier vorab festgelegten Fälle sind enthalten; kein Fall wurde
wiederholt, ersetzt oder verlängert. Die Originalpolicy bleibt erhalten.

| Paar / Start | Modus in Ausführungsreihenfolge | Frames | Begrenzter Rohreturn | Öffentliche Lebensverluste | Verluste im ersten Fenster |
|---|---|---:|---:|---:|---:|
| 0 / 100001796 | Original | 29.023 | 76.100 | 7 | 0 |
| 0 / 100001796 | Kandidat | 23.648 | 46.950 | 4 | 0 |
| 1 / 100001797 | Kandidat | 31.868 | 95.700 | 7 | 0 |
| 1 / 100001797 | Original | 20.331 | 44.100 | 5 | 0 |

Alle Episoden enden natürlich mit Game-over. Gesamtkosten: **104.870 native
Simulatorframes**, 0 Learner, 0 Modell-/Provideraufrufe, 0 Finals und 0 unsichere
Frames. Das vorab reservierte Maximum betrug 131.072 Frames. Vier nachgewiesen
leere Prozessgruppen und identische Runtimebytes vor/nach der Serie sind erhalten.
Die zwei Kangaroo-Schutzseeds bleiben unbenutzt; diese Diagnose benutzt eigene
frische Explorationsstarts.

In beiden Paaren unterscheidet sich die erste Aktion bei Entscheidung 85:
Original **FIRE (1)**, Kandidat **UPFIRE (10)**. Bis dahin erhalten beide exakt
dieselben öffentlichen Beobachtungen. Der gemeinsame Haibefund ist x=45, y=96,
geschätztes vy=-1, horizontaler Boxabstand 0, prognostizierter vertikaler Abstand 9.
Das erste chronologische Begegnungsfenster umfasst Entscheidungen 63 bis 142;
beide Arme verlieren dort kein Leben. Diese beiden frühen Mechanismusbelege
betreffen dieselbe Konfiguration vor der Seedvariation, keine zwei verschiedenen
Bedrohungssituationen. Der gesonderte Nutzen der Feuerkomponente bleibt offen.

Zwischen den Starts unterscheiden sich die öffentlichen Beobachtungen erstmals
bei Entscheidung 103; alle vorherigen Aktionen stimmen innerhalb der jeweiligen
Policy überein. Das ist positive endliche Variation für diese zwei Starts im
gewählten Seaquest-Vertrag. Es beweist weder vollständigen Determinismus noch
Generalisierung auf andere Spiele. Nach Aktionsdivergenz unterscheiden sich die
späteren Expositionen; Lebensverluste pro Begegnungszahl wären kein kausaler
Reparatureffekt. Die Returndifferenzen -29.150 und +51.600 sind deskriptiv und
begründen keine Überlegenheitsbehauptung.

[Überprüfte Auswertung](analysis-reviewed.json), [unabhängiger Review](INDEPENDENT_REVIEW.json)
und [Hashmanifest](EVIDENCE_MANIFEST.json) binden alle Fälle. Der Analyzer prüft
CLAIM/Result gegen Binding, jeden Before-/After-Step, native Frame- und
Rewardbuchhaltung, Beobachtungskontinuität, vorzeitige Enden, Lebensverluste,
Hide-Onsets und das vorab bestimmte 80-Entscheidungsfenster aus den Traces.
Die erste Auswertungsfassung bleibt als analysis.json erhalten. Bereinigte
Metadaten tragen eigene Hashes und die Originalhashes der lokalen Records;
Publictraces und Policiessnapshots sind exakt erhaltene Bytes.

Die Quelle ist die separate alte Seaquest-Reparaturbasis **40786df**, keine
Übernahme der neueren A3.2-Policy. Der koordinierte Rootclient ist kein unabhängiger
Discovery-Learner. Das tatsächliche Seatbelt-Worker-Verhalten und der äußere
120-Sekunden-Supervisor wurden vor Reservierung qualifiziert. Der Runtimefreeze
bindet 18.074 Pfade einschließlich vorhandener pyc und fünf externer Bibliotheken
samt tatsächlichen Loaderaliasen. Der Scope umfasst gewählte Paket-/Daten-/
Quellbytes und statische arm64-Ladeabhängigkeiten; Systemimages, beliebige
berechnete dlopen-/Pluginpfade und kontinuierliche Dateisystemunveränderlichkeit
sind ausdrücklich ausgenommen. Ein erster Recheck mit Parse/Hash-Identitätslücke
wurde vor Reservierung ersetzt und unverändert als Attempt01 erhalten.

O14 bleibt offen hinsichtlich des intendierten Verhaltensvorteils. Eine weitere
Hypothese benötigt einen neuen konkret begründeten lokalen Vertrag; die jetzige
Serie erteilt keine automatische Freigabe für zusätzliche Starts oder Änderungen.
