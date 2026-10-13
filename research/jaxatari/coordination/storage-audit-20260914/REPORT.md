# Speicherbefund und Reduktionsplan — 14. September 2026

Die großen Worktrees enthalten vor allem ignorierte Laufzeitdaten. Die Quellcode-
Checkouts selbst sind klein. Bisher **keine Daten gelöscht, keine historischen
Laufzeiten verändert und keine Versuche gestartet**. Dies ist eine Bestandsaufnahme
mit Kompressions- und Deduplikationsproben, kein bereits implementierter Archiver.

## Gemessener Bestand

`.local`: 13.322.061.133 logische Bytes, 13.480.714.240 zugeordnete Dateiblöcke
(12,55 GiB), 156.571 reguläre Dateien. `du` rundet dies auf 13G. Die Worktree-
Unterverzeichnisse belegen davon rund 9,4 GiB. `.git` belegt nur etwa 11 MiB.
Die Partition meldete 36 GiB freien Platz. Andere Projekte, globale App-Daten,
Swap und RAM wurden nicht untersucht. Symlinks wurden nicht verfolgt;
APFS-Kompression, geteilte Blöcke und Snapshots verhindern eine exakte Gleichsetzung
von summierten Dateiblöcken und tatsächlich frei werdendem Platz.

| Disjunkte Kategorie | GiB zugeordnete Dateiblöcke | Schlussfolgerung |
|---|---:|---|
| Spielhistorien SQLite/gzip | 2,443 | Wissenschaftliche Evidenz, überwiegend bereits komprimiert |
| npm-Downloadcaches | 2,362 | 26 lokale Kopien, je rund 93 MiB; erste Löschkandidaten |
| Installierte node_modules | 1,555 | 26 Kopien, je rund 61 MiB; zentralisieren oder nach Archivierung entfernen |
| Plugin-Ereignislogs | 1,204 | Wiederholte vollständige Nachrichtensichten |
| Vollständige Modellanfragen | 0,919 | Weitere Kopien derselben anwachsenden Kontexte |
| Mailbox-Dateien | 0,734 | Häufig umfangreiche Werkzeugresultate |
| Gemeinsame Python-Umgebung | 0,559 | Bereits geteilt; behalten |
| Harness-Quellklone | 0,453 | Nach Herkunftssicherung optional entfernbar |
| Werkzeug-Traces | 0,121 | Komprimieren, als Evidenz erhalten |
| Übriges | 2,205 | Unter anderem alte unkomprimierte Kapsel-JSONs |

43 vorhandene registrierte Worktrees geprüft. Zwei haben Änderungen: `frostbite-v5`
(MANUAL_PROVENANCE.json) und `mspacman-v5.1` (zwei vorgemerkte Löschungen). Diese
Änderungen wurden nicht berührt. Ein sauberer Git-Status bedeutet ausdrücklich
nicht, dass ignorierte `.local`-Daten entbehrlich sind.

Die Prozessliste enthielt zum Prüfzeitpunkt keine laufenden Forschungsprozesse.
Beide Sol-Recovery-Statusdateien melden `completed`, `accepted_submission` und
20 finale Episoden. Dies ist nur ein Statusbeleg, keine erneute Ergebnisprüfung;
es wurde keine neue Bewertung der Policies vorgenommen. Vor einer späteren
Bereinigung muss die Prozess-/Schreibsperre erneut geprüft werden.

## Sofortige und bedingte Bereinigung

1. **26 exakt inventarisierte `host/home/.npm/_cacache`-Verzeichnisse: 2,36 GiB.**
   Heruntergeladene Paketarchive/Cacheindizes sind keine Lernartefakte. Installierte
   Pakete, package.json, package-lock.json, Adaptermanifeste und Resultate bleiben
   erhalten. Das ist die erste empfohlene Aktion; nur diese Verzeichnisse, keine
   pauschale Löschung von `host/home` oder `host`. Die genaue Liste steht in
   `evidence.json` unter `cache_dependency_directories`.
2. **Installierte Abhängigkeiten: weitere ungefähr 1,5 GiB vermeidbar.** Eine
   überprüfte Paketbaum-/Lockfile-Identität zentral erhalten, bevor Kopien entfallen.
   Nicht allein auf identische Paketnamen vertrauen. Historische Pfade und
   Hashmanifeste erfordern bei Entfernung einen Archivierungsbeleg und einen
   Wiederherstellungsweg. Vorbereitete Versuche müssen vor Start rehydriert und
   erneut geprüft werden. Alternativ ausschließlich Abhängigkeiten abgeschlossener
   Diagnosen entfernen. Keine Lernkontexte oder beschreibbaren Datenbanken teilen.
3. **Alte Frostbite-/Kangaroo-Kapseln verlustfrei archivieren:** siehe Messung unten.
   Die Kapseln liegen unter `jaxatari-frostbite` bzw. `jaxatari-pong`; der Worktree-
   Name entspricht hier nicht durchgehend dem darin gespeicherten Spiel.
4. **OpenCode-Logs und Requestarchive verlustfrei komprimieren.** Leser müssen
   komprimierte Pfade unterstützen oder über Archivindex rehydrieren können.
   Vollständige Protokolle nicht ersatzlos durch Hashes ersetzen.
5. **Worktrees erst nach Auslagerung ihrer Evidenz entfernen.** Ein zentraler
   Run-Store verhindert künftig versehentliche Mitlöschung und verteilt den
   Verbrauch verständlicher. Verschieben allein spart keine Bytes. Branches
   behalten; keine aggressive Git-Garbage-Collection oder `git clean -fdx`.

Die ersten Maßnahmen betreffen mehrere GiB, ohne wissenschaftliche Inhalte zu
verwerfen. Die genaue Freigabe hängt von der gewählten Archivierung und APFS ab.
Die zentrale venv, Simulator-/Assetidentitäten, finale Policies und Journale
sind keine ersten Löschkandidaten. Ursprüngliche Seaquest-Quellen bleiben erhalten.

## Verlustfreie Kompression: gemessen, noch nicht angewandt

Die Probe liest Originaldateien und zählt die erzeugten gzip-Level-6-Bytes im
Speicher; sie ersetzt keine Originale und schreibt keine Archive.

- **Alle 716 JSON/JSONL-Dateien** in den beiden alten Frostbite-/Kangaroo-Kapseln:
  2.111.584.585 logische Bytes -> **33.939.669 Bytes** (32,4 MiB). Rund **98,4 %**
  weniger logisches Datenvolumen. Aktuell zugeordnete Blöcke dieser Dateien:
  1,758 GiB; idealisierte Freigabe bei einem gebündelten Archiv ungefähr 1,73 GiB,
  vor Archivmetadaten und APFS-Effekten.
- Drei größte OpenCode-Pluginlogs: gzip spart **61,3 / 61,6 / 63,6 %**.
- Drei große Requestdateien des integrierten Runs: jeweils etwa **51 %**.
- Bereits komprimierte SQLite-Historien sind nicht Teil dieser Einsparungsproben.

Ein sicherer Archiver braucht: Schreibsperre/abgeschlossenen Run, eindeutige
Dateiliste, Originalhashes und Größen, temporäres Archiv, vollständiges
Dekomprimieren und Vergleichen, atomare Fertigstellung, anschließend erst
Entfernung der Originale und ein dauerhaftes Pfad-/Hashmanifest. Dateirechte und
relative Pfade bewahren; Credentials weder in Git noch in ein öffentliches Archiv.
Die Archivierung muss Leser und Wiederherstellungswerkzeug gemeinsam aktualisieren.

## Warum neue OpenCode-Runs so groß werden

`common/opencode_plugin.mjs` speichert in `experimental.chat.messages.transform`
jedes Mal das gesamte `output.messages`. `common/opencode_request_audit.mjs`
schreibt zusätzlich den vollständigen effektiven HTTP-Requestbody. Bei einem
anwachsenden Verlauf entsteht bis zur Kompaktierung annähernd quadratisches
Logvolumen. Provider-Caching spart dabei keine lokalen Bytes.

`common/supervisor.py` komprimiert bisher lediglich `learner-events.jsonl` und
`public-history.sqlite`. Die neuen OpenCode-Dateien im Host-Verzeichnis werden
von diesem alten Abschlussmechanismus nicht erfasst. Deshalb tritt der Bloat
nach früheren Speicherreparaturen erneut auf.

Am Neuinterpretations-Run gemessen: **253 Requests, 188.239.625 Bytes** gespeicherte
Requestdateien. Zerlegung der Requestbodies in normalisierte JSON-Bausteine
(Inputeinträge, Tools und weitere Felder) ergibt **1.091 unterschiedliche
Bausteine**, **6.724.014 Bytes** unkomprimiert beziehungsweise **2.846.891 Bytes**
einzeln zlib-komprimiert. 110.761 Verweise benötigen bei naiven 64-Zeichen-Hashes
zusätzlich ungefähr 7,1 MB, noch ohne Index-/Metadatenaufwand.

Das belegt starke inhaltliche Wiederholung. Es ist **keine** fertige bytegenaue
Requestarchivierung und keine Zusage einer endgültigen Archivgröße. Für die
bestehenden `body_sha256`-Belege muss ein neues Format die originale Serialisierung
rekonstruieren oder eine ausdrücklich definierte zusätzliche Normalform führen.
Ein Hash ohne erhaltene Nutzdaten genügt nicht.

## Änderungen für zukünftige Runs, nach Priorität

### A. Abhängigkeiten einmal bereitstellen

Ein unveränderlicher, versionierter Paketbestand pro Lockfile/Plattform/Architektur,
mit eigenem Baumhash. Die Projektumgebung besitzt bereits eine gemeinsame Python-
Installation; dasselbe Prinzip auf Plugin-Abhängigkeiten anwenden. npm-Downloadcache
in der Vorbereitung einmal verwenden und nach Installation entfernen oder begrenzen.
Pro Run getrennte Konfiguration, Sitzungsdaten, Schreibverzeichnisse und Credentials.
Keine ungeprüften Hardlinks auf beschreibbare Forschungsdateien.

### B. Ein kanonisches Archiv statt mehrfacher Vollkopien

- Effektive Modellrequests weiterhin prüfen und dokumentieren.
- Wiederholte Instruktionen, Toolschemas und Nachrichten einmal speichern;
  Requestindex enthält Reihenfolge, Modell/Effort, Transportstatus und Verweise.
- Neue/überarbeitete Nachrichten als neue Objekte, nicht nur Textsuffixe behandeln.
  Kompaktierung, Reihenfolgeänderungen, Retries und Reasoning-Artefakte beachten.
- Pluginereignisse speichern IDs, Herkunft, Änderungen und Prüfergebnisse; komplette
  vor/nach-Transformationsdaten bei Bedarf ebenfalls referenzieren.
- Keine Headers/Cookies/Credentials protokollieren. Exakte Rekonstruktion und
  bisherige Auditfragen in Fixtures einschließlich Fehlerfällen prüfen.

### C. Große Werkzeugresultate nur einmal persistieren

Mailbox/Tooltrace/Journale referenzieren große Resultate über geschützte IDs.
Kleine Zusammenfassungen und Fehler bleiben direkt lesbar. Leser liefern bei Bedarf
exakt dieselbe vollständige öffentliche Beobachtung. Für bestehende Runarchive erst
per Hash Duplikate nachweisen, bevor eine Kopie wegfällt.

### D. Historienformat verbessern, Informationsrechte erhalten

`experiments.py` komprimiert bereits jede Beobachtungszeile separat mit zlib in
SQLite. Das erhält direkten Zugriff, nutzt Wiederholungen zwischen Zeilen aber
schlechter als blockweise Kompression. Zu prüfen: indizierte komprimierte Blöcke,
einmalige statische Geometrie, verlustfreie Deltas/typisierte Spalten.

Kein stilles Weglassen alter Beobachtungen, kein alleiniger Reward-Filter: Nullreward-
Übergänge können für Dynamikmodelle entscheidend sein. Änderungen an Historyzugang,
öffentlichen Quoten oder sichtbaren Informationen wären eine neue methodische
Versuchsbedingung. Verlustfreie physische Speicherung und logische Forschungsbudgets
getrennt definieren; bessere Kompression darf nicht heimlich mehr Lernrechte geben.

### E. Abschluss und Crashfälle vollständig archivieren

Ein einheitlicher Abschluss inventarisiert **private, capsule und host**, nicht nur
zwei bekannte Dateien. Status `archived` erst nach bestandener Hashprüfung und
lesbarem Ergebnisindex. Fehlgeschlagene und unterbrochene Runs ebenfalls behalten.
Für Platzlimits zwischen überschüssigen Diagnosekopien und unverzichtbarer Evidenz
unterscheiden. Bei Erschöpfung kontrolliert sichern/stoppen, nicht still Evidenz löschen.

## Zielgröße und wissenschaftlicher Mindestbestand

Für den reimagined Pilot liegen etwa 816 MiB vor, davon 154 MiB Paketumgebung,
427 MiB Plugin-/Requestlogs und 178 MiB bereits komprimierte Spielhistorie.
**200–300 MiB pro vergleichbarem Run** sind ein plausibles Entwicklungsziel bei
geteilten Abhängigkeiten und deduplizierter Protokollierung; das ist noch nicht
implementiert oder als Gesamtformat gemessen. Größere Historien setzen entsprechend
höhere Untergrenzen. Ein pauschales 10-MB-Limit wäre mit vollständigem Historyarchiv
nicht vereinbar.

Unbedingt erhalten: Runvertrag und Inputkapsel, Code-/Runtime-/Assetidentität,
initiale Instruktionen und Tools, effektive Modellkonfiguration, Policyquellen und
Kandidatenhashes, Forschungsjournal, ausgeführte Experimente, Nutzungs-/Budgetbuch,
Fehler/Abbrüche, belegte Abgabekriterien und Einzelergebnisse der finalen Episoden.
Kompaktbericht und voll rekonstruierbares komprimiertes Detailarchiv trennen.
Finaldaten bleiben außerhalb jedes zukünftigen Learnerkontexts.

## Artefakte dieses Audits

- `evidence.json`: Größen, genaue Cache-/Paketpfade, Worktreestatus, Messproben.
- `audit_storage.py`: wiederverwendbare rein lesende Größeninventur; begrenzte
  Ausgabe statt einer neuen 156.000-Dateien-Liste in Git.
- `PROJECT_STATE.md` und Ledger-Maintenance-Eintrag: Pointer, keine neuen Frames/Seeds.

Die Implementierungshinweise beziehen sich auf `opencode-sol-recovery-20260913`
(commit e390452, Runtime-Freeze 2bd9e89). Änderungen an einer neuen Laufzeit müssen
auf einer eigenen neuen Implementierungsrevision vorbereitet und geprüft werden.
