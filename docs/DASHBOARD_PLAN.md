# Separater Dashboard-Arbeitsplan

Stand: 23. Oktober 2026. Plan, keine Implementierung.
Dieser Arbeitsstrang ist kein erneutes Abnahmekriterium für den bereits
übernommenen Forschungskern. Dauerhafte Evidenzbasis:
research/jaxatari/coordination/dashboard-storage-integration-20261023/RESULT.md.

## 1. Kompakte Entwicklungsergebnisse (Priorität 1)

- Eine kleine dauerhafte Datenquelle pro Run vereinbaren: Policy-/Kandidatenidentität,
  Entwicklungsreturn, Evaluationsbedingung/Seed, Frames, Zeitpunkt/Reihenfolge,
  Vollständigkeit und Herkunft. Entwicklungs- und Finalergebnisse getrennt halten.
- Diese Zusammenfassung beim Abschluss vor der History-Auslagerung erzeugen.
  Dies ist eine Schnittstelle zum Forschungskern, keine Dashboard-Pollingaufgabe.
- Bestehende relevante Runs einmalig über den vorhandenen lokalen/Remote-
  Archivleser ergänzen. Fehlende Evidenz ausdrücklich kennzeichnen, nichts schätzen.
- Dashboard liest ausschließlich diese kleinen lokalen Daten; keine automatischen
  History-Downloads bei Seitenaufrufen oder regelmäßiger Aktualisierung.
- Abnahme: ein neu abgeschlossener und ein bereits remote archivierter Run zeigen
  ihre belegte Entwicklung; Return und Policyzuordnung stimmen mit der Quelle
  überein. Ein fehlender Feed wird als fehlend angezeigt. Keine neuen Spielruns.

## 2. Vorhandene Core-Replays veröffentlichen (Priorität 2)

- Bereits erzeugte/geprüfte Medien aus dem bestehenden Core-Exporter im
  Dashboard-Medienmanifest registrieren; Runidentität und Pfadauflösung erhalten.
- Diagnostische Episode sichtbar als solche kennzeichnen; keine Behauptung einer
  repräsentativen Finalepisode oder Medianepisode ohne entsprechenden Nachweis.
- Abnahme: vorhandenes Core-Replay in beiden Designs abspielbar, korrekte
  Run-/Policyzuordnung und Episodenkennzeichnung. Keine neuen Evaluierungen.

## Bereits erledigt / nicht erneut aufrollen

- Historische Replay-Key-/Run-Key-Zuordnung und Wiedergabe in beiden Designs.
- Remote-only-Archivkennzeichnung ohne Downloads.
- Bestehende Katalog-/Relocation-/gzip- und Learner-Heartbeat-Anbindung.

## Grenzen

Kein Dashboard-Neuentwurf, kein eigener Cloudspeicher, keine allgemeine
Replaysimulation, keine laufenden Runs verändern. Nur gezielte Prüfungen der
geänderten Schnittstellen. Dieser Plan ist versioniert und unabhängig von der Chat-Session zugänglich.
