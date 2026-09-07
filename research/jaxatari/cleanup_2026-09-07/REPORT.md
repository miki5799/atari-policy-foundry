# Bereinigung der JAXAtari-Branches

Am 7. September 2026 auf ausdrücklichen Nutzerwunsch abgeschlossen. Es wurden
die aktuellen Dateibäume bereinigt; Git-Historie und ursprüngliche Ergebniscommits
bleiben unverändert. Kein Lernlauf, keine Evaluation, keine neuen verbrauchten Seeds.

| Branch | Vorher | Nachher | Weniger | Bereinigter Commit |
|---|---:|---:|---:|---|
| `jaxatari` | 379 | 79 | 79.2 % | `3dafdf2` |
| `jaxatari-asterix-v2` | 429 | 81 | 81.1 % | `b3fa20e` |
| `jaxatari-frostbite` | 346 | 71 | 79.5 % | `b8dffdc` |
| `jaxatari-kangaroo` | 322 | 61 | 81.1 % | `c801c95` |
| `jaxatari-kangaroo-sol-high` | 347 | 72 | 79.3 % | `30a0a76` |
| `jaxatari-montezumarevenge` | 322 | 61 | 81.1 % | `7393b0f` |
| `jaxatari-pong` | 338 | 71 | 79.0 % | `c53d56b` |
| `jaxatari-scaffold-v2` | 398 | 64 | 83.9 % | `1e3c11a` |
| `jaxatari-scaffold-v3` | 549 | 73 | 86.7 % | `6f72207` |
| `jaxatari-v2-frostbite` | 429 | 77 | 82.1 % | `2b5c7a2` |

Die Dateizahlen beziehen sich auf versionierte Dateien, nicht lokale Installationen
oder unversionierte Arbeit. Der Basisbranch erhielt unmittelbar vor Bereinigung
noch den HNS-Datensatz; daher 379 statt der zuvor gezählten 378 Dateien.

## Entfernt

- Geerbte OCAtari-Implementierung (`arcade/`, `envs/`) und veraltete Root-Prompts.
- Exportierte Testkapseln, rohe Logs/Traces und große historische Dateimanifeste.
- Überholte Start-/Statuskopien, Diagnosezwischenstände und importierte Journale.
- Doppelte Policies/Ergebnisdaten in Koordinator-Sammelordnern; kanonische
  Spielbranches behalten ihre finalen Policies, Ergebnisse und Reservationsdaten.

## Erhalten

- Ausführbare JAXAtari-Programme und Tests, Installation/Lockdatei.
- Manuals, Prompts und Spielkonfigurationen für frische Kapselexporte.
- Finale Policies, Gedächtnis, kompakte Ergebnisse, Interventionen und
  Reservations-/Verbrauchsnachweise auf den jeweiligen Ergebnisbranches.
- Kurze historische Berichte mit explizitem Hinweis auf archivierte Rohbelege.
- Aktuelle Ergebnisvergleiche einschließlich HNS-Arbeiten.

Jeder Branch hat eine kurze README, einen main-verweisenden PROJECT_STATE-Einstieg
und ARCHIVE.md mit seinem vollständigen Vorher-Commit. Beispielsweise:

```sh
git show e12d4b9ec06344d92a164ba27efdace1c137e449:research/jaxatari/sol_pair_2026-09-07/SESSION_USAGE.json
```

Historische Berichte sind keine erneuten Prüfungen der bereinigten Branchspitze.
Die bisherigen v2/v3-Quell- und Ergebniscommits im kanonischen Bericht gelten
unverändert für ihre ursprünglichen Messungen. Die Löschungen sind gewöhnliche
Nachfolgecommits, kein History-Rewrite. Alle Vorher-/Nachher-Hashes: [record.json](record.json).

## Prüfung und Grenzen

Alle erhaltenen Python-, JSON-, TXT-Dateien sowie exportierten Spielvorlagen
wurden gegen den jeweiligen Vorher-Commit geprüft: bytegenau unverändert.
Erhaltenes Python lässt sich statisch parsen; frische Pong-Kapselexporte auf
Basisbranch, v2 und v3 funktionieren. Temporäre Exporte/Worktrees wurden entfernt.
Keine Atari-Läufe wiederholt, weil Simulator- und Policycode unverändert sind.

Vier unversionierte Diagnoseverzeichnisse im Basis-Checkout bleiben unangetastet:
`metal_conditional_patch_2026-09-07`, `metal_crossgame_2026-09-07`,
`metal_isolation_2026-09-07`, `pong_throughput_2026-09-07`. Sie besitzen keinen
gesicherten Git-Archivstand und werden nicht als gelöschter Bestand mitgezählt.
Installationen und ignorierte Laufverzeichnisse wurden ebenfalls nicht entfernt.
Vor Beginn war kein laufender JAXAtari-Supervisor sichtbar. Andere
Forschungsbranches und das ursprüngliche Seaquest-Repository bleiben unverändert.

Neue Ignore-Regeln halten generierte Testkapseln und bekannte rohe Logs aus dem
versionierten Baum. Knappe RESULT.md bleiben sichtbar. Eine Reduktion um 90 %
wurde nicht erzwungen: 79–87 % entfernen den Altbestand, ohne benötigten Code
und kompakte Forschungsergebnisse ebenfalls auszulagern.

## Nachtrag: Metal verworfen

Auf ausdrücklichen Nutzerwunsch wurden anschließend 348 lokale Metal-Diagnose-
und Patchdateien gelöscht: die drei zuvor unversionierten Metal-Verzeichnisse,
die Metal-Ausgaben des Pong-Durchsatzvergleichs und der separate lokale
Conditional-Patch. Keine zusätzliche Archivkopie angelegt.

Auf allen zehn JAXAtari-Branches wurden außerdem METAL.md und der historische
Metal-Versuchsbericht entfernt und die CPU-Entscheidung dokumentiert. Alle zehn
Änderungen sind committed; Hashes stehen in record.json unter metal_retirement.
Die vorherige Aussage über drei unangetastete unversionierte Metal-Ordner ist
damit überholt. CPU/OCAtari-Vergleichsdaten, CPU-Programme, Policies und installierte
Umgebungen bleiben unverändert. Keine Tests oder neuen Spiele erforderlich: Es
wurden Diagnoseartefakte und Dokumentation entfernt, kein Laufzeitcode geändert.

## Nachtrag: einzeln freigegebene Altbestände im Basisbranch

`jaxatari@8f3d70f` entfernt die explizit ausgewählten historischen Lern-/Installations-
und Prüfberichte, den gesamten unversionierten Pong-Durchsatzordner, den Frostbite-
Policyreview und sieben alte Seaquest-Lern-/Diagnosemodule. Deren ausschließlich
zugehörige capsule_template-Vorlage entfällt ebenfalls. Die generische Vorlage
scaffolds/template bleibt. Die unkommentiert markierte Designanalyse bleibt erhalten.

Die beiden Metal-Venvs, alle alten Scaffold-Vorschauen, die lokale Preflight-Kapsel
und die reinen arcade/envs-Bytecode-Reste wurden gelöscht. Die frühere Angabe eines
erhaltenen unversionierten Pong-Ordners ist damit überholt. Nicht ausgewählt waren
die private Seaquest-Laufablage und dessen Arbeitskapsel; diese bleiben lokal.

Basisbranch: 77 → 59 versionierte Dateien. Pre-removal commit: `02e8040`. CPU-Venv,
Upstream und Assets sowie benötigte gemeinsame Isolation/Installer bleiben erhalten.
Retained Python/config/template blobs checked unchanged; four fresh game exports
passed; no Atari frames executed. Other JAXAtari branches were not changed by this
base-tree-specific follow-up. Shared Metal environments were intentionally removed.

Old Seaquest code and results can be read through the archival commits. This is
retirement of that launcher, not a Seaquest migration into the multi-game scaffold.

## Nachtrag: auf alle übrigen JAXAtari-Checkouts übertragen

Auf ausdrücklichen Wunsch gilt dieselbe letzte Bereinigung jetzt auch auf den
neun anderen JAXAtari-Branches. Branchspezifische Programme, Spieleingaben und
finale Policies/Ergebnisdaten unter runs/ sind bytegenau unverändert. Designanalyse
und revisionsspezifische Scaffold-Prüfberichte bleiben bestehen.

| Branch | Dateien vorher → nachher | Commit |
|---|---:|---|
| `jaxatari-asterix-v2` | 79 → 62 | `98059e7` |
| `jaxatari-frostbite` | 69 → 52 | `f4839e2` |
| `jaxatari-kangaroo` | 59 → 42 | `f03edca` |
| `jaxatari-kangaroo-sol-high` | 70 → 53 | `ddcadd3` |
| `jaxatari-montezumarevenge` | 59 → 42 | `cd0df0e` |
| `jaxatari-pong` | 69 → 52 | `992c9f2` |
| `jaxatari-scaffold-v2` | 62 → 45 | `fd157da` |
| `jaxatari-scaffold-v3` | 71 → 54 | `3d6c1ba` |
| `jaxatari-v2-frostbite` | 75 → 58 | `b953377` |

Alle 37 Kapselexporte bestanden (vier Spiele je Branch, zusätzlich Asterix auf
dessen Branch). Abhängigkeiten und Python-Syntax geprüft; keine native Simulation
und keine Modelle gestartet. Vier lokale Vorschau-/Cache-Verzeichnisse wurden
zusätzlich entfernt. Temporäre Checkouts und Exporte wurden wieder entfernt.
Jeder Branch dokumentiert seinen Vorher-Commit in ARCHIVE.md. Die frühere Aussage,
dass die letzte Entfernung ausschließlich den Basisbranch betrifft, ist damit
überholt. Basisbranch bleibt `8f3d70f` mit 59 Dateien.
