# Speicher: abgeschlossene Übernahme und Archivierung

Historische Nachweise, kein offener Arbeitsplan. Aktueller Betrieb:
[RUN_STORAGE.md](../../../docs/RUN_STORAGE.md).

| Maßnahme | Ergebnis und Grenze | Erhaltene Primärbelege |
|---|---|---|
| Migration, 19. Oktober | 403 Übernahmebesitzer, 416 Übersichten; 229 Katalogrecords. Originalidentitäten und Fehlstellen erhalten. Nachprüfung korrigierte Leser/Exporter und nahm unsichere automatische Kompression zurück; dieser damalige Abschlusszustand wurde später ersetzt. | [Migration](run-storage-migration-20261019/RESULT.json), [Nachprüfung](run-storage-migration-20261019/AUDIT.json) |
| SQLite, 22. Oktober | 52 Dateien/51 abgeschlossene Records: 5,239 auf 2,117 GiB; 3,123 GiB gespart. Neun übersprungen. Byteprüfung vor Entfernung, tatsächlicher Readback; laufende Runs unberührt. | [Dateiergebnisse](sqlite-archive-20261022/RESULT.json), [Readback](sqlite-archive-20261022/READBACK.json) |
| Hugging Face, 22. Oktober | 149 Histories ausgelagert, null Transferfehler; mindestens 16,147 GiB belegte Archive entfernt, zusätzlich 105 MB rohe SQLite. 13 unklare/Sidecar-Records ausgeschlossen. Exact-commit Download/Hashprüfung vor lokaler Entfernung. | [Ergebnis](hf-archive-20261022/RESULT.json), [Transfers](hf-archive-20261022/BULK_RESULT.json), [Remote-Locators](hf-archive-20261022/REMOTE_REFERENCES.json), weitere Pilot-/Hashbelege im selben Ordner |

Die eingesparten Mengen sind datierte Operationsbelege, keine Aussage über den
heutigen freien Speicher. Keine dieser Maßnahmen erzeugte neue Forschungsframes
oder Modellaufrufe. Policies, Resultate, Reservierungen und Quellenidentitäten
wurden nicht wissenschaftlich verändert.

Erhalten bleiben die maschinenlesbaren Hash-, Transfer- und Nachprüfbelege: Sie
begründen die Datenübernahme und Entfernung lokaler Originale. Laufende Leser
verwenden die aktuellen Runmanifeste/Relocations und Registry, nicht diesen Text.
Redundante Markdownberichte wurden entfernt; ausführliche Verlaufstexte bleiben
in Git (Stand vor Bereinigung: 2ab37c16). Registry, .runs-Manifeste und Archive
sind von der Dokumentationsbereinigung unberührt.
