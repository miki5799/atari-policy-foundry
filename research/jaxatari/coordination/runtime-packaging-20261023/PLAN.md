# Betriebscode und schlanke Installation: Umsetzungsplan

Stand: 23. Oktober 2026. Verbindlicher Arbeitsauftrag dieser Session.

## Ziel und Entscheidungen

Forschung startet aus main über einen verständlichen gemeinsamen Einstieg für
Scaffolds, Studienkonfigurationen und Runs. Pins bleiben nachvollziehbar, ohne
die alltägliche Auswahl zu dominieren. Neue Runs erzeugen keine Entwicklungscheckouts.
Betriebscode hat eine gepflegte Quelle unter src/ und tools/, Konfigurationen
unter configs/, wissenschaftliche Auswertungen unter research/.
Installationen sind ableitbare, unveränderliche Produkte mit begrenzter Dateiauswahl,
kein weiterer Arbeitsbereich. Vollständige Git-Checkouts sind kein Ziel für Installationen.
Der endgültige Ort installierter Codekopien bleibt offen; .local enthält keine
originär gepflegten Quellen. Keine neue projektspezifische Worktree-Verwaltung.
Worktrees sind optionale Isolation konkreter paralleler Entwicklung, keine
Voraussetzung für Runstart, Scaffoldwahl oder Paketbildung aus einem Commit.
Speicherersparnis UND verständliche Zuständigkeiten sind Abnahmekriterien.

## Reihenfolge und Verantwortlichkeiten

1. Agent A: aktiven Betriebscode und echte Abhängigkeiten gezielt inventarisieren;
   ausschließlich/abweichend lokal gepflegte Funktionen in reguläre Quellen
   integrieren. Aktive Betriebslogik aus research nach src/tools führen, notwendige
   Übergangsadapter erhalten. Herkunftsreferenzen nicht mit Laufzeitabhängigkeiten
   verwechseln. Keine pauschale Übernahme historischer Quellen.
   Lieferpunkt STEP1.md: Dateien, Abhängigkeiten, Commit, Checks, offene Grenzen.
2. Agent B beginnt ERST nach Root-Abnahme von Schritt 1: historische Verträglichkeit
   lesend untersuchen. Schwerpunkt A2/A3 und v3/v4; ältere JAXAtari/OCAtari nur
   Archivgrenzen. Git-/Pfad-/Paketannahmen und erforderliche Übergänge dokumentieren.
   Keine historischen Laufumgebungen rekonstruieren, keine Runs starten.
3. Agent A nach Schritt 1: begrenzte Paketbildung aus festgelegtem Commit mit
   Manifest/Hashes implementieren. Erforderliche Quellen/Profile/Ressourcen explizit
   auswählen; Forschungsbestände nicht pauschal kopieren. Ortsentscheidung offen
   halten und Root vor produktiver Umstellung vorlegen. Alte Pins unverändert.
4. Agent A: Entwicklung und gezielte Prüfung mit begrenzter Checkoutauswahl
   ermöglichen. Kein Worktree-Manager; echte Abhängigkeiten explizit machen.
   Paket- und Checkoutumfang nachvollziehbar messen. Nur nötige gezielte Tests.
5. Root: Ergebnisse integrieren und historische Grenzen übersichtlich zusammenführen.
   Aktuelle Plan-/Evidenzdokumente dürfen ergänzt werden. AGENTS.md, AGENT_START.md,
   CONTRIBUTING.md und operative Einstiegsanweisungen erst am Schluss in genauer
   Abstimmung mit dem Nutzer ändern. Keine vorgezogene allgemeine Dokumentationskorrektur.

Schritte 2 und 3/4 dürfen nach dem Schritt-1-Gate parallel laufen.

## Abnahme und Grenzen

- Aktiver Betriebscode regulär versioniert, keine verborgene lokal gepflegte Kopie.
- Neues Paket ohne vollständigen Checkout erzeugbar; enthaltene Bytes überprüfbar.
- Bestehende Ergebnisse, Registry, laufende Runs und installierte Pins unverändert.
- Notwendige Betriebsschnittstellen funktionieren aus begrenzter Dateiauswahl;
  keine unveränderten Vollsuiten und keine wissenschaftlichen Modell-/Spielläufe.
- Historische Einschränkungen konkret dokumentiert, keine pauschale Paritätsbehauptung.
- Produktionsumschaltung erst nach Root-Review; endgültiger Installationsort und
  Einstiegsdokumentation bedürfen der vorgesehenen Abstimmung.
- Checkout-Bereinigung ist ausdrücklich NICHT Bestandteil dieses Plans; keine
  Bestands-/Löschuntersuchung dazu. Dashboard bleibt separater Arbeitsstrang.

## Permanente gemeinsame Arbeitsfläche

Dieser versionierte Ordner im Hauptcheckout ist die gemeinsame Kommunikationsebene,
auch wenn Agenten in anderen Worktrees implementieren. Absolute Basis:
/Users/mikaelhailu/dev/atari_policy_foundry_mirror/research/jaxatari/coordination/runtime-packaging-20261023/
Root pflegt STATUS.md und Entscheidungen. Agent A pflegt AGENT_A.md und STEP1.md;
Agent B später AGENT_B.md und COMPATIBILITY.md. Zustände, Commit/Arbeitsort,
konkrete Aufgaben, Prüfbelege, Blocker und nächste Aktion werden dort festgehalten.
Nachrichten melden Meilensteine; entscheidender Kontext steht zusätzlich in Dateien.
Keine Geheimnisse oder großen Logs ablegen. Agenten committen nur ihre eigenen Dateien.

## Bestätigte Paketentscheidungen und Schritt-1-Gate — 23. Oktober

Nutzer bestätigt: unveränderliches begrenztes Quellenpaket unter .local;
Quellcommit plus Dateimanifest; gemeinsame Python-Umgebung soweit Abhängigkeiten
kompatibel; expliziter Installationskontext für Runablage/Registry.
Frameworkinstallation und Learner-Umgebung bleiben getrennt. Jeder Learner
arbeitet in seiner eigenen Capsule, nicht im Paket oder Hauptcheckout. Gemeinsamer
Interpreter bedeutet keinen gemeinsamen beschreibbaren Learner-Arbeitsbereich
und keinen erweiterten Zugriff auf private Daten oder andere Runs.
Root hat Schritt1-Diff/Übergabe geprüft und die zwei gezielten OperationalSources-
Integrationstests selbst bestanden. Schritt1 ist als Quellenintegration abgenommen,
keine Produktionsumschaltung und keine allgemeine historische Paritätsbehauptung.
Die noch studienspezifische Queue wird nicht als beliebiger Studienorchestrator
beworben. Schritte3/4 und historische Prüfung dürfen parallel beginnen.
Übergangsadapter nur für konkret belegte aktuelle Aufrufer; historische eingefrorene
Pins allein begründen sie nicht. Keine Adapter ohne Bedarf ins neue Paket aufnehmen.
