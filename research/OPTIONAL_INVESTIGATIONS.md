# Optionale Untersuchungen

Ideensammlung zu Bedingungen, unter denen ein Learner Policies entwickelt. Keine
Forschungsfragen im engen Sinn, keine Aufgabenliste und kein Zeitplan; nichts
davon ist beauftragt oder Voraussetzung für die Weiterentwicklung. Wer eine Idee
aufgreift, definiert erst dann Vergleich und Auswertung. Alle bisherigen Ergebnisse
sind explorativ und begründen keinen kontrollierten Vergleich.

Die Ideen verwenden die Achsen des Frameworks (siehe [Rezepte](../docs/framework/02-rezepte.md));
die Feldnamen stehen in Klammern. Die Sammlung ist Koordinatorwissen und kein Input
für unabhängige Learner.

## Welches Ziel bekommt der Learner?

Return bis zum natürlichen Spielende oder Return innerhalb eines festen
Framehorizonts (`objective`)? Kurze Horizonte könnten frühe Punkte begünstigen,
während Überleben und Investition in spätere Phasen anders gewichtet werden. Das
sind mögliche Effekte, keine belegten Ergebnisse.

Interessant wäre ein Vergleich bei gleichem Spiel, Modell, Werkzeugzugang, Budget
und gleicher Startverteilung. Dabei Lerninstruktion und tatsächliche Bewertung
ausdrücklich benennen: Nur die Formulierung zu ändern und zugleich das operative
Ziel zu ändern sind zwei verschiedene Untersuchungen. Ein technischer Abbruch
zählt nie als vollständiger Episodenreturn. Unterschiede könnten stark vom Spiel
abhängen.

## Ändert asynchrones Testen das Lernen?

Freie Agenten testen standardmäßig asynchron, `tests.mode: sync` bleibt als
Ablation; Policytest-Bedingungen sind immer synchron. Wie verändern Weiterarbeiten
während der Tests, überlappende Jobs, Teilrückmeldung und Abbruch die
Suchstrategie? Mehr Durchsatz im selben Zeitbudget kann selbst ein Effekt sein;
Frame- und Zeitbudget getrennt betrachten. Eine allgemeine Verbesserung durch
Async ist nicht belegt.

## Feste oder frei gewählte Testhorizonte?

Der Testhorizont (`tests.frames`) ist fest (12K bei interaktiven Angeboten, 100K
bei Policytests, überschreibbar) oder wird vom Learner pro Test gewählt
(`"chosen"`). Die externe Suche verwendet vorerst einen festen Horizont von 100K.

Feste Horizonte erleichtern Kandidatenvergleich und Kostenplanung. Freie Wahl
ermöglicht kurze Vorprüfungen und längere Tests aussichtsreicher Policies, ändert
aber die Experimentiermöglichkeiten. Bei gleichem Gesamtbudget interessant:
Revisionstiefe, Erreichen später Spielphasen und endgültige Qualität. Testhorizont,
Lernbudget und Bewertungshorizont getrennt betrachten.

## Feste oder frische Entwicklungsstarts?

Nur wiederverwendbare Train-Starts (`starts.mode: fixed`) gegenüber einer
Folge frisch gezogener Episoden (`fresh`), optional mit einmaligen
Validation-Panels. Fragen: Übertragbarkeit auf neue Starts, Frameverbrauch,
veränderte Suchstrategie, Nutzen bei geringer nativer Variation. Verwandt: ein
einzelner fester Start gegenüber mehreren Starts bei gleichem Framebudget und
gleicher unabhängiger Bewertung.

## Robustheit gegenüber Spieländerungen

Verbessert Lernen unter nativer Zufälligkeit und frischen Starts die Übertragung
auf veränderte Spiele (Evaluation mit explizitem `upstream_commit`)? Weder frische
Seeds noch stochastisches Training allein belegen Robustheit; eine Untersuchung
müsste die Änderung der Spielbedingungen selbst festlegen und unverändert
einfrieren.

## Feedbackumfang

`blind`, `scalar` oder `trajectory` (`feedback`) bei sonst gleichen
Experimentiermöglichkeiten. Die genaue Gegenüberstellung der Rückgabefelder ist
eine offene Detailfrage.

## Wie beeinflusst die Informationsdarstellung die Agentenleistung?

Wie verändern Zusammenfassungen, Seitenaufteilung, Reihenfolge, Detailzugriff und
hervorgehobene Ereignisse das Untersuchungsverhalten und die Qualität der Policies?
Derselbe zugängliche Informationsbestand kann unterschiedlich nutzbar sein.
Darstellung, zusätzliches Informationsangebot und inhaltliche Auswertung durch
Helfer (etwa Policyvergleiche) sind getrennte Achsen.

Ein Vergleich hielte Modell, Werkzeuge, Informationszugang, Starts und Budgets
gleich und variierte nur die Darstellung. Neben der Policyqualität wären Kontext-
und Tokenverbrauch, Abrufaufwand und untersuchte Situationen interessant. Zeit-
und Kontextkosten können Teil der Wirkung sein; ein Vorteil kompakter Darstellung
wird nicht vorausgesetzt. Verwandt: Journal (`journal`) und der optionale
OpenCode-Snapshot (`learner.context_view`).

## Policygerüst nach einer kognitiven Architektur

Eine benannte Struktur aus Wahrnehmung, Gedächtnis, Denken und Handeln als
Orientierung für den policyerzeugenden Agenten: eine rohe `observation` wird
zusammen mit Memory zu einer `Perception` verarbeitet, die Aktionsentscheidung
arbeitet darauf. Das soll Zerlegung und geeignete Repräsentationen nahelegen,
ohne private Spielinformationen bereitzustellen.

Hilft ein solches Gerüst bei nachvollziehbarer Zerlegung und besseren Policies,
oder schränkt es hilfreiche Lösungen ein? Reine Benennung und vorgeschriebene
Verarbeitungsschritte sind verschiedene Bedingungen. Der gemeinsame Policyvertrag
(`make_policy()` oder `Policy()`, `act(observation)`, optional `reset()`) bleibt
unverändert.
