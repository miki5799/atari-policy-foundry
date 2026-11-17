# King Kong: lesender Kandidatenabgleich vor einer Reservierung

Im erklärten Prüfumfang wurde keine Verwendung oder Reservierung der fünf
Kandidaten100001798..100001802 gefunden. Dies ist ein zeitlich begrenzter Audit,
keine Freshnessfreigabe, Reservierung oder Ausführungsautorität. Die Zuordnung
R/A/B/guard-a/guard-b ist nur der vorgeschlagene Kandidatensatz.

Der Hauptsnapshot entstand am15.10.2026 zwischen13:46:24 und13:46:58UTC.
Ausgangspunkt und unveränderter Main-Endpin waren
`fb404c4acba7d7543442e17ce69bb4b3987feba0`. Es wurden keine Implementierungen
importiert oder verändert und0 Frames, Resets, Modelle, Providerrequests,
Authimporte und echte Reservierungen ausgelöst. Authdateien, rohe Learnersessions,
Request-/Responseaufzeichnungen und Eventstreams wurden nicht gelesen.

## Autoritative und koordinierende Metadaten

Die bereits vorhandene SharedRegistry wurde unter ihrem ebenfalls vorhandenen
`run-registry.lock` zweimal mit `LOCK_SH` und einem `O_RDONLY`-Descriptor gelesen.
Es gab kein Erzeugen, Initialisieren, Schreiben oder Überschreiben der Registry
oder des Locks. Beide Reads ergaben exakt149216Bytes und SHA256
`3cfccc22897b3c48771213e7a15d71d9c2316f823d7d2e4ddefa0c4d5db5d094`:
145 Runrecords, `next_seed=100001798`, keine Kandidatennummer in einem Runrecord.
Dieser Top-Level-Zähler ist ein Allokationszeiger; er belegt keine vorherige
Reservierung oder Spielverwendung der Zahl100001798.

Die committed Main-Datei `consolidation/CONSUMED_PANELS.json` hat SHA256
`8a5e21d43890592e7b5e2c31f46b5c121f936c5c4f90dfb5a0d83f77b34dc261`.
Keine der fünf Kandidatennummern kommt darin vor; die benachbarten Nummern
100001790..100001797 sind enthalten. Zusätzlich sind IMPORTED_REFS und beide
koordinierten lokalen Ledger-/Registry-Snapshots vom13.10. mit ihren vollständigen
Hashes in `RESULT.json` gebunden und ohne Kandidatentreffer.

## Branch- und lokale Dateiabdeckung

| Repository | Aktuelle Ref-Snapshots | Verschiedene Commit-Snapshots | Unterschiedliche ausgewählte Textblobs | Kandidatentreffer |
| --- | ---: | ---: | ---: | ---: |
| Mirror | 477 | 151 | 4057 | 0 |
| Original Seaquest | 7 | 6 | 157 | 0 |
| Original Asterix | 3 | 2 | 23 | 0 |

Geprüft wurden die zum Snapshot aktuellen lokalen Heads, vorhandenen Remote-
Trackingrefs und Tags; es wurde kein Netzwerkabruf durchgeführt. Die genaue
Ref→Objektzuordnung und jeder Commit-Inventarhash stehen im vollständigen Audit.
Das ist keine Aussage über jeden historischen Zwischencommit oder unerreichbare
Gitobjekte. Die Textauswahl umfasst JSON, Markdown, Python, Text, CSV und TOML
unter expliziten Ausschlüssen für private/auth/session/request/response/event
und Installationspfade. Es wurden keine Gitblobs wegen ihrer Größe ausgelassen.

Zusätzlich wurden15164 ausgewählte lokale Text-/Metadatendateien unter den
kanonischen `runs`, `evaluations`, `diagnostics`, beiden aktuellen King-Kong-
Freezeordnern und Original-Spielmetadaten geprüft:0 Kandidatentreffer. Jeder
gelesene Dateipfad mit Größe und SHA256 ist im vollständigen Audit erhalten.
9139 Dateien wurden durch die erklärte Auswahl ausgeschlossen. Acht öffentliche
große Trajektorien-/History-JSONs oberhalb16MiB blieben ungelesen; ihre genauen
Pfade stehen in `RESULT.json`. Das sind keine ausgelassenen Reservationrecords.
Private Session-/Budgetdatenbanken und komprimierte Archive wurden nicht
geöffnet. Fehlende erwartete Original-Unterordner sind ausdrücklich gelistet.

## Aktuelle Originalrepos statt bloßer Importannahme

`consolidation/IMPORTED_REFS.json` nennt genau diese Originalrepos. Ihre heutigen
Heads und der saubere Status stimmen weiterhin mit den Importangaben überein:

- Seaquest `/Users/mikaelhailu/dev/seaquest_counterexample_distillation`:
  HEAD/main `0d95aafc3ed415c65057d0b72097d030ef4105ae`.
- Asterix `/Users/mikaelhailu/dev/asterix_discovery`:
  HEAD/pixels-only `d9bd75696330b3f2430235058e97e61af74a92d3`,
  main/privileged `f541d666fb582df0c20a1a0e7346ec28611f81ee`.

Ein ergänzender gezielter Readback prüft alle21 Seaquest-JSONs unter `envs/`
(game-Konfigurationen, gefrorene Panels und öffentliche `out`-Zusammenfassungen)
und alle11 Asterix-JSONs unter `artifacts/` (öffentliche Spielprobes/-trajektorien,
keine Learnersessions). Seaquest deklariert explizit die Seedmengen0..4,10..19
und1000..1019; Asterix nennt in den Artefakten0,1,2. Keine Kandidatennummer ist
enthalten. `ORIGINAL_RECORDS.json` bindet alle32 Bytehashes und die jeweiligen
Seedfelder; kein NPZ, Bild oder Simulator wurde dafür geladen.

## Klassifikation, Grenzen und nächster notwendiger Abgleich

Es gab in der ausgewählten Datenbasis weder echte Kandidatenverwendung/-reservierung
noch eine vorhandene Draftnennung, die mit solcher Nutzung verwechselt werden
könnte. Die Kandidatennummern in diesem neuen Audit und seinem Skript sind
Prüfziele, keine Reservierungen. Der Registryzeiger wird separat eingeordnet.

Unbekannte externe Nutzung, andere lokale Roots, ausgeschlossene private Inhalte,
komprimierte Altdaten, arithmetisch erzeugte oder nur als Bereich deklarierte
Startmengen und Änderungen nach diesem Snapshot bleiben Grenzen. Der Audit
bewertet explizite Zahlennennungen und die zusätzlich gelesenen Originalpanels;
er beweist keine weltweite Unbenutztheit oder unabhängige Simulatorzustände.

Vor einer tatsächlichen Rootreservierung müssen der dann aktuelle committed
Ledgerstand, neuere relevante Records und die bestehende SharedRegistry erneut
abgeglichen werden. Unter deren exklusivem vorhandenen Lock sind der erwartete
`next_seed`, fehlende ID/Seedclaims und unveränderte Authority zu prüfen und erst
dann die deklarierte Reservierung atomar zu schreiben. Dieser Audit konsumiert
oder blockiert keine Nummer und ersetzt keinen dieser Gates.

`evidence/AUDIT.json.gz` ist die verlustfreie Kopie des vollständigen Hauptaudits,
komprimierte und ursprüngliche Größe/Hashes sind getrennt in `RESULT.json`
gebunden. Die Rohdatei bleibt im eigenen ignorierten `.local/`-Unterordner.
Die Curation verifiziert exakten Readback, ohne den Audit oder irgendeine
Runtimeprobe zu wiederholen.
