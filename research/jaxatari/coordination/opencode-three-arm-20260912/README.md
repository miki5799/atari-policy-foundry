# Drei OpenCode-Experimente für Ms. Pac-Man

Am 12. September 2026 vom Nutzer beauftragt: drei Varianten vorbereiten und
starten. Dies ist Koordinatorwissen und darf keine Lernkapsel erreichen.

| Arm | Veränderung | Branch |
|---|---|---|
| 1 — Übersetzung | v4-Anweisungen und öffentliche Python-Schnittstelle; OpenCode mit isoliertem Shellwerkzeug | `mspacman-opencode-v4-20260912` |
| 2 — Integration | v4-Methodik mit nativen, typisierten Werkzeugen, expliziter Kontextprojektion und formaler Abgabeprüfung | `mspacman-opencode-integrated-20260912` |
| 3 — Neuinterpretation | Strukturierter Forschungszustand für Hypothesen, Vorhersagen, Versuche, Evidenz und Revision; explizite Kandidatenabgabe | `mspacman-opencode-reimagined-20260912` |

Die konkreten Implementierungen und ihre Abweichungen werden auf den jeweiligen
Branches vor dem Lernstart festgehalten. Alle gehen von der vorbereiteten
originalen v4-Implementierung `93f07da` aus; historische Policies werden nicht
übernommen. Die genaue STOP-Schnittstelle wird offengelegt, damit der bekannte
historische Schemafehler nicht wiederholt wird.

## Gemeinsamer Vertrag

[contract.json](contract.json) legt je Arm maximal 7200 Sekunden und eine Million
native Lernframes fest, OpenCode 1.18.30 mit `openai/gpt-5.6-sol`/xhigh über den
vorhandenen OpenAI-OAuth-Zugang. Geerbte API-Schlüssel und globale Anweisungen
werden ausgeschlossen. Gleiche öffentliche Beobachtung, v4-Entwicklungsfolds,
Sticky-Wahrscheinlichkeit 0,25, vier Frames pro Aktion und keine Start-NOOPs.
Lernen und finale Auswertung sind getrennt.

Je Arm werden 20 vorher reservierte, disjunkte finale Seeds verwendet:
1500000–1500019, 1510000–1510019 und 1520000–1520019. Die Seeds 1530000,
1530001 und 1530002 sind ausschließlich für technische Vorprüfungen mit je
höchstens 2048 Frames reserviert. Gamefreie Modell-Vorprüfungen haben ein eigenes
kleines Limit im Vertrag und gehören nicht zum unabhängigen Lernkontext.

Vor der Reservierung wurden 297 lokale Konfigurations-/Panel-/Ergebnisdateien
und erreichbare Historien des Mirrors sowie zweier erhaltener Quellrepositories
geprüft. [freshness.json](freshness.json) dokumentiert keine gefundenen Treffer;
unprotokollierte externe Nutzung kann diese Prüfung nicht ausschließen.
Der Snapshot wurde **vor** Eintragung dieser neuen Reservierungen erstellt.

## Abnahme und Start

OpenCode selbst ist keine Betriebssystem-Sandbox. Deshalb läuft nur der
authentifizierte Harness-Prozess im privaten Koordinatorbereich. Die angebotenen
Tools führen öffentliche Operationen über eine unveränderliche, geprüfte
Schnittstelle aus; Shell-/Dateizugriffe unterliegen einer tatsächlichen
Betriebssystemgrenze. Der Learner darf weder Zugangsdaten, Simulatorquellen,
Finalpanels noch hostseitig geladene Plugins lesen oder verändern.

Vor dem Start werden Quelle, Binärdatei, Runtime, Konfiguration, Toolangebot und
bereinigte Kapsel eingefroren. Die Tests müssen auch Kindprozessbereinigung,
ungültige Anfragen und den tatsächlich angebotenen Toolkatalog abdecken.
Der externe Supervisor besitzt Budget, Frameabrechnung, Freeze und Evaluator.
Abbrüche, verworfene Abgaben, Teilverbrauch und Zensierungen bleiben erhalten.
Ein erfolgreich gestarteter Prozess allein belegt noch keinen funktionierenden
Lernlauf: dafür wird mindestens ein realer Modell-/Toolschritt geprüft.

## Auswertung und Aussagegrenzen

Vorab festgelegte Ergebnisgrößen sind natürliche finale Episodenreturns
(Mittelwert, Median und IQM), vollständige Episoden, Zensierungen und Fehler.
Hinzu kommen tatsächlich verbrauchte Lernframes, Laufzeit, verfügbare
Token-/Cache-/Reasoning-Zahlen, gültige Entwicklungsversuche und technische
Fehler. Finale Daten beeinflussen keine nachträgliche Kandidatenkorrektur.

Es gibt zunächst **eine unabhängige Entdeckung je Arm**. Die 20 finalen Episoden
sind Wiederholungen derselben Policy und keine 20 unabhängigen Lernläufe.
Ein höherer Score wäre daher ein explorativer Befund und kein Nachweis einer
allgemeinen Überlegenheit. Arm 2 verändert neben dem Tooltransport auch die
Kontextdarstellung; Arm 3 verändert zusätzlich die Methodik und ihre formalen
Anforderungen. Ein Unterschied lässt sich nicht eindeutig einer Einzelkomponente
zuschreiben. Gemeinsame CPU- und Aboressourcen können die Geschwindigkeit
beeinflussen; die tatsächlichen Startzeiten werden protokolliert.

## Status lesen

`status.py` liest ausschließlich vorhandene Supervisor- und Ergebnisdateien.
Es gibt keine Hinweise an Learner, startet keine Spiele und wiederholt keinen
abgebrochenen Lauf. Nach bestätigtem Start bleiben die jeweiligen Supervisoren
für Abschluss und finale Auswertung verantwortlich.

Start-/Abnahmebelege werden hier nach den Implementierungsprüfungen verlinkt.
