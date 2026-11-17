# Begrenzte und wiederverwendbare Quellenlektüre

Dieser Ablauf ist ein Werkzeug des Koordinators für O22. Er wird nicht in
Learner-Kapseln exportiert und verändert keine persönlichen Skills automatisch.

1. Zuerst Quellenregister und vorhandene versionierte Belege durchsuchen.
   Eine feste Paper-/Codeversion braucht keinen erneuten Fetch, solange die Frage
   ihren bereits geprüften Umfang betrifft. Veränderliche Dokumentation wird
   vor einer versionsabhängigen Entscheidung erneut geprüft.
2. Neue externe Quellen mit dem passenden Connector abrufen. Suchausgabe kurz
   halten und konkrete Dokumente/Abschnitte lesen. Lokale Codequellen zuerst
   mit `rg` durchsuchen. Ein Suchsnippet reicht nicht zur Protokollqualifikation.
3. Die erhaltene UTF-8-Quelle im lokalen Cache behalten; die URL oder lokale
   Herkunft, Version, Abrufdatum, Hash und Anlass im Register festhalten.
   Änderungen erhalten neue Snapshots. Geschützte/quotaabhängige Quellen bleiben
   bei ihrer vorgesehenen Zugriffsmethode.
4. Wiederholte Lektüre benutzt `tools/research_source_excerpt.py`. `search`
   begrenzt Treffer und Kontext, `view --section` liest einen gezielten Abschnitt.
   Beide begrenzen Ausgabezeichen; `--offset` erlaubt begründete Vertiefung.
   Zeichen sind keine Tokenmessung. Kürzung verändert den gespeicherten Text nicht.
5. `--max-age-days` kann bei veränderlichen Quellen eine aktuelle Prüfung
   verlangen. Fehlender Abschnitt, veraltete Quelle oder veränderter Hash werden
   ausdrücklich abgewiesen. Danach den Quellenstand prüfen und mit Anlass neu
   registrieren; fehlende Fakten bleiben offen.

Beispiel für einen bereits über den Connector gelesenen Dokumentstand:

```sh
python3 tools/research_source_excerpt.py --index /private/tmp/research-cache/index.json register docs-revision /private/tmp/research-cache/docs-revision.md --source https://example.org/versioned-doc --version exact-revision --reason 'Check the session lifecycle of the selected revision' --immutable
python3 tools/research_source_excerpt.py --index /private/tmp/research-cache/index.json search docs-revision --match resume --max-hits 3 --max-chars 2000
python3 tools/research_source_excerpt.py --index /private/tmp/research-cache/index.json view docs-revision --section 'Session lifecycle' --max-chars 3000
```

Der tatsächlich ausgeführte Nachweis in `coordinator-source-workflow.json`
nutzt den eingefrorenen Entwicklungsplan mit 42.501 Zeichen: erste Abschnitts-
lektüre 600 Zeichen, begründete Vertiefung 554 Zeichen, Suche 400 Zeichen.
Beide Nachlektüren benötigen keinen erneuten Netzwerkabruf. Geänderter Snapshot
und veraltete Quelle wurden abgewiesen. Die Quellenbasis der Literatur wird
ebenfalls wiederverwendet, statt die unveränderte Septemberextraktion zu wiederholen.
