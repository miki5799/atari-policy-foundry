# Maßstab für die weitere Konsolidierung

7. November 2026. Präzisierung nach dem Nutzerauftrag; Analysebasis main
`17f0461bf6010986f1dd2cb87e6f97224187c1df`. Keine Umsetzung einer Runmigration.

## Die Sorge ist teilweise bestätigt

Die bisherigen Änderungen haben echte Infrastruktur entfernt: automatische
Quellsnapshots ersetzen manuelle Installations-/Routingentscheidungen, Spiel-
und Scaffolddateien werden komponiert und Finalevaluation ist ausgelagert.
Die alte Originalruntime wird beim normalen neuen Start nicht mehr aufgerufen.

Die innere Darstellung ist dennoch noch historisch geprägt:

- `configuration.method_profile` kopiert einen großen Profilvertrag und wendet
  `game_overrides`/`game_removed` an. Die neue Eingabegliederung ersetzt damit
  nicht sämtliche alten internen Zusammenhänge.
- `capsule_conditions.bind` ersetzt bekannte Formulierungen, feste Seedliterale
  und Pythonkonstanten in vorhandenen Templates. Die Generierung hängt noch
  von deren historischen Textformen ab.
- `capsules._foundation_contract` unterscheidet alte Exportkompositionen;
  `FoundationInstrumentation.validate_config` verlangt deren vollständige
  22-Felder-Darstellung einschließlich historischer Revisionsnamen.
- Die Codex-Kontexte binden zusätzlich Quellpfade und Hashes eines alten
  Adapterassets. Eine dokumentierte Herkunft ist sinnvoll, aber allein kein
  Grund, einen sonst kompatiblen gemeinsamen Adapter abzulehnen.

Diese Befunde belegen verbleibende Kopplung. Sie belegen nicht, dass sämtliche
methodischen Unterschiede unnötig wären oder dass alle Quellen schon damals
beliebig austauschbar waren.

## Erweiterter Zielumfang

Erhaltene historische Runs und Experimente sollen in ihrem Wesen im gemeinsamen
Framework erneut beschreibbar und ausführbar sein. Der Nutzer erlaubt dafür
Daten-/Formatmigration, Verschieben und Umstrukturieren von Artefakten,
Entfernen überflüssiger Laufzeitkopien und kleinere Divergenzen. Das frühere
Ziel, historische Ergebnisse nur lesbar zu halten und alte Ausführungen nicht
zu integrieren, reicht für diese nächste Welle ausdrücklich nicht mehr aus.

Die originale Herkunft und tatsächlich gemessenen Ergebnisse bleiben Tatsachen.
Ein migrierter Datensatz darf sie weiter dokumentieren, ohne dass der damalige
Quellhash einen künftigen Starter auswählt. Eine neue Ausführung verwendet die
gegenwärtige Quelle und zeichnet diese als ihre eigene Ausführung auf.
Migration vorhandener Evidenz ist keine Wiederholung des Experiments.

Konkrete bisherige Budgets, Feedback-/Werkzeugregeln, Kontext, Startverteilung,
Policyformat und Auswahl-/Evaluationsbedingungen müssen aus den Runbelegen
übernommen oder als bewusste Abweichung beschrieben werden. Das bloße Anwählen
eines ähnlich benannten Presets mit heutigen Defaults reicht nicht.

Fortsetzungen sind zuerst als betriebliche Abschnitte mit tatsächlichem
Eltern-/Startzustand zu verstehen, nicht automatisch als neue Forschungsmethode.
Frische unabhängige Runs erhalten dadurch keine historischen Policies/Ergebnisse.
Welche Codex-Kontexte dauerhaft interessant bleiben, kann gesondert entschieden
werden; dafür müssen nicht alle alten Launcher erhalten bleiben.

## Maßstab für Quellkompatibilität und Tags

1. **Damals austauschbar:** Gezielte Quellvergleiche belegen identischen
   ausführbaren Kern oder eine eng begrenzte kompatible Erweiterung. Identische
   Namen oder Abstammung allein reichen nicht.
2. **Heute gemeinsame Implementierung:** Die erforderlichen Bedingungen sind
   im aktuellen main konfigurierbar. Alte Run-/Ergebnisformate können noch eine
   einmalige Datenmigration benötigen.
3. **Gemeinsamer Kern nach Port:** Es fehlt eine konkrete Fähigkeit, ein
   Spiel-/Beobachtungsvertrag, ein initialer Learnerzustand oder eine
   Auswertungsregel. Das ist nicht automatisch ein dauerhaft eigenes Paket.
4. **Eigenständige Laufzeit sinnvoll:** Es gibt eine praktisch unabhängig zu
   betreibende andere Implementierung beziehungsweise Ausführungsumgebung.
   Unterschiedliche Spiele, Modelle, CLI-Versionen, Budgets, Studien, Seeds
   oder Methoden allein begründen keinen Framework-Tag.
5. **Unklar:** Fehlende oder widersprüchliche Quell-/Runbelege bleiben sichtbar;
   kein belegter Tagbedarf ist kein Beweis vollständiger Austauschbarkeit.

Zur vollständigen Konsolidierung gehört, die erhaltenen Bedingungen in einer
aktuellen Beschreibung und Implementierung tragen zu können. Die nächste
Abnahme darf deshalb nicht nur alte Vertragsdaten und Originalcapsule-Hashes
vergleichen. Sie muss auch die migrierten Ausführungsbeschreibungen und ihre
wirksamen Bedingungen im gemeinsamen Kern prüfen. Das erfordert in diesem
Analyseschritt keine echten Modell-, Spiel- oder Evaluationsruns.
