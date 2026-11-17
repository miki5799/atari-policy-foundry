# Entwicklungsbericht 001 — 14. Oktober 2026

Das vollständige Entwicklungsprogramm ist aktiv. Drei Agents arbeiten parallel;
Root koordiniert, prüft Änderungen, integriert Ergebnisconsumer und bearbeitet
Quellenarbeit. Alle 27 Ziele bleiben im [Statusregister](../status.json) sichtbar.
Dieser Bericht hält den ersten Implementierungsstand fest, nicht den Abschluss
des Programms. Bis zu diesem Bericht wurden keine neuen Modellinferenzaufrufe,
Gameplayframes oder Panelreservierungen ausgeführt.

## Konkrete Ergebnisse

| Verantwortung | Versionierter Stand | Nachweis und Grenzen |
|---|---|---|
| Start/Kontext — `plan_infrastructure` | A3.2 `2cae76e` (Kontextbasis `a0af1c5`), getrennt A2 `8a64067` | Erhaltene CLI0.160 verfügbar und per Hash geprüft; Gate vor Reservierung und erneut vor Start. Freeze nennt History und weitere öffentliche Zugriffe. Beide vorgesehenen A3.2-Modelle haben reale lokale CLI-Initial-/Folgerequests nach geskripteter Dokumentlektüre erzeugt; vier reale Sandboxproben. Zehn gezielte A3.2- und drei A2-Prüfungen. Providerinferenz und A2-eigener Hostkontext dadurch nicht belegt. |
| Ergebnisse/Betrieb — `implementation_operations` | `d9b33fe` und Vorfahren auf eigenem 20M-Implementierungsbranch | Natürliche Enden, erklärte Horizonte, operative Präfixe, Fehler und Reporting getrennt. Tatsächliche Historydaten von sechs20M-Verträgen zeigen bindende512MiB-Quoten unterhalb20M. Durable Budget-/Wirkungsreceipts, Native-/Historycheckpoint und Foldclaim-Baustein; echte synthetische Prozesspause behält Zustand. Lokaler HTTP429→413→200-Flow erfasst Requests, Retry, erklärte Kontextprojektion und Usage. Zerstörte CLI-Sessions und A3.2-Foldintegration sind noch offen;12GiB-Konfiguration beweist keine20M-Kapazität. |
| Forschung — `plan_research` | `da347b5`, Koordinationsübernahme `af5037e` | Ausführbare Analyse aller neun vorhandenen Learner und180 Finals;13.132.476 tatsächliche Lernframes und5.559.143 Finalframes. A3.2 Learner-CV: DK54,9%,KK11,1%; kleine Stichprobe erlaubt keine verlässliche100K-Powerprognose. Exakter historischer Natural-only-Filter auf fünf künstlichen Fällen nachgewiesen. Armexport, Learnerpaarreducer, Pilotvertrag und Seedrunner vorbereitet; zwölf Offlineprüfungen. Noch keine neue unabhängige Serie. |
| Koordination/Consumer — Root | Foundry `e3c10d2`, Dashboard `5addebf` | Portable Exporte behalten Ergebnisdimensionen, Nenner, Quoten und unsichere Reservierungen. Dashboard schließt operative/unklare Präfixe aus Vergleichsscores aus, erhält Rohbelege und Reportingfehler und prüft Finalseedidentitäten. Pflichtprüfungen des Dashboard-Repos sowie neue konkrete Consumerfälle bestanden. Quellenlektüre begrenzt Suche/Abschnittsausgabe, erlaubt Vertiefung, weist Hashdrift/veraltete Quellen ab. Literaturinventar nutzt79 vorhandene Rohreturnzeilen und17 zusätzliche beziehungsweise aktuell nachgelesene Primärquellenwerte; kein Rekordnachweis. |

## Kritische Bewertung und Anerkennung

**Start/Kontext:** Die gefundene separat erhaltene Runtime ist ein belastbarer
Fortschritt. Sie erhält die qualifizierte CLI-Version und ihre Instruktionsquellen.
Der Agent benennt die Grenze synthetischer Antworten richtig. Anerkennung für
die Quellpräzision; anschließende Verantwortung für den echten begrenzten
Folgekontextnachweis und Pi-Qualifikation. Die kleine Budgetrevision ist inzwischen vorbereitet und mit fünf gezielten
synthetischen Fällen geprüft; tatsächlicher Start und Provider-Folgekontext fehlen noch.

**Betrieb:** Besonders wertvoll sind tatsächliche Quotenbefunde und konkrete
Unterbrechungsfälle. Root fand zunächst ungültige Statuskombinationen, fehlende
Panelidentität und ungeschützte Folgefehler beim Archivieren; der Agent korrigierte
diese gezielt und prüfte anschließend Root-Consumer mit konkreten Gegenfällen.
Anerkennung für die beidseitige Reviewarbeit. Weitere Verantwortung bleibt echte
CLI-Crash-Recovery; Prozesspause und ein Speicherbaustein dürfen diese Funktion
nicht ersetzen. Eine hohe konfigurierbare Quote ist noch kein Kapazitätsnachweis.

**Forschung:** Alle Replikationen, tatsächliche Ressourcen und schwache
Unsicherheitsannahmen bleiben sichtbar. Das ist für die Methodenfrage entscheidend.
Anerkennung für die direkte Ausführung des historischen Filters, ohne daraus eine
unbewiesene Erklärung realer Suizidaktionen zu machen. Root fordert beim Seedrunner
zusätzlich echte Capsulehashprüfung und Aufnahme der Endklasse in den Trace;
vorhandene SHA-Felder allein prüfen die Identität nicht. Reale Public-API-Signaturen
und konfigurierbare Explorationseeds sind weitere Startgates.

**Root-Review:** Der Operations-Agent fand fehlende Exportfelder und zu großzügige
Dashboard-Natural-/Panelzulässigkeit. Diese wurden korrigiert und mit konkreten
Consumerfällen geprüft. Die Prüfung verbessert die tatsächlichen Endpunkte;
grüne Helfertests allein hatten die ursprünglichen Lücken nicht ausgeschlossen.

## Nächster Ausführungsblock

Der kleine Pilot untersucht ausschließlich eine kurze Journal-Arbeitsanweisung.
Drei unabhängige Learner je Arm mit je100K Lernframes ergeben höchstens600K
Lernframes insgesamt. Eine7200s-Sicherungsgrenze verhindert unbegrenzte Jobs;
bindende Zeitgrenzen werden gesondert ausgewiesen. Vier vorab reservierte private
Starts je Learner und200K native Frames je Episode ergeben eine getrennte
Finalobergrenze von4,8M Frames. Panels sind innerhalb eines erklärten Learnerpaares
gemeinsam, zwischen den drei Blöcken disjunkt. Der kleine Pilot bleibt deskriptiv.

Die Nutzerpräferenz ist zunächst kleinere Framebudgets und abschließend höchstens
1M. Die Bedeutung pro Learner beziehungsweise insgesamt ist noch offen; die erste
Pilotserie bleibt unter1M Lernframes insgesamt. Größere Stufen werden ohne Klärung
nicht vorausgesetzt. Noch notwendige Ausführungsgates: kleine gemeinsame
A3.2-Budget-/Ergebnisrevision, produktiver0-Frame-Folgekontextnachweis, eingefrorener
und reservierter Seedtest, vollständige Run-/Runtimeidentitäten und tatsächliche
Isolation vor jedem Learnerstart. Jeder Fehler und jede Wirkung bleiben erhalten.

Parallel folgen vollständige Resumeintegration, Pi-Versionreview/Adapter,
Seaquest-Traceprüfung, Fähigkeiten-/Replayfragen und protokollgenaue Literatur.
Zurückgestellte oder nur vorbereitete Implementierung gilt weiterhin als offen.
