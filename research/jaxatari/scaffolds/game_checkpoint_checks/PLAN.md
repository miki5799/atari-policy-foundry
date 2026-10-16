# Kleinster echter JAX-Spielcheckpoint — Vorschlag, nicht ausgeführt

## Fragestellung und Quellbasis

Erhält der reale A3.2-Broker nach Prozessverlust einen bereits committed
interaktiven Seaquest-Zustand so vollständig, dass dieselben nächsten Aktionen
dieselben Zustandsblätter und öffentlichen Übergänge erzeugen wie eine
ununterbrochene Referenz? Dabei muss die bereits committed Antwort derselben
Request-ID ohne neue Wirkung oder Abrechnung erscheinen.

Basis ist ausschließlich c0866fcca6bcabd02beb4e2d51c352d170c278cc, dessen18 hier
ausgewählte Runtime-/API-Dateien bytegleich zu f0e5bec sind. Die gescheiterte neue
libproc-Komponente ac7153 wird nicht übernommen. SOURCE_REVIEW.json enthält die
Hashes und die rein gelesenen Kandidaten der installierten JAX-/Spielquellen.
Es wurden keine Runtime importiert, Simulatoren zurückgesetzt, Frames ausgeführt
oder Seeds reserviert. Vor Umsetzung/Start ist ein eigener sauberer Diagnosezweig
von c086 nötig; diese Planablage ändert die Runtime nicht.

## Bereits vorhandener Mechanismus und genaue offene Lücke

- Runtime.capture() erhält den gesamten RuntimeState: nativer Seaquest-PyTree,
  sticky_key, previous_action, frame_number, episode_step und terminated;
  dazu _done und max_decisions. SeaquestState enthält unter anderem Spawnzustand,
  Positionen, Sauerstoff, Leben, Zähler und den eigenen rng_key.
- Experiments._save speichert diesen Wert je Sitzung. DurableState._payload
  nimmt sessions/checkpoints/branches sowie Historyzähler, Runtimegesamtzähler,
  Frist und monotones Settlementpräfix auf. pickle-Protokoll5 und SHA256 werden
  gemeinsam mit History/Receipt in SQLite committed.
- DurableState.restore prüft Identität/Digest/Schema und lädt die Sitzungen mit
  pickle.loads. Die frisch konstruierte Runtime hat zunächst _state=None;
  erst Experiments.steps aktiviert den gespeicherten Sitzungszustand. Deshalb
  wäre _state=None direkt nach Reopen allein kein Verlustnachweis.
- Die lokal gelesene JAX0.11.1-Implementierung serialisiert Arraywerte über den
  Host samt weak_type und rekonstruiert sie mit device_put. Environment,
  Projector und JIT-Funktionen werden aus denselben gepinnten Quellen neu gebaut.

Statisch ist damit kein fehlendes interaktives Zustandsfeld erkennbar. Nicht
belegt sind echte PyTree-/Array-Deserialisierung über einen neuen Prozess und die
nachfolgende identische Spielentwicklung. Genau das soll dieser kleine Test
klären. Asynchrone Evaluationsjobs werden bewusst terminal abgebrochen; private
Policy-Prozesszustände werden nicht wiederhergestellt. Das ist kein Gegenstand
dieses interaktiven Tests. Öffentliche clone/restore-Operationen bleiben gesperrt.

## Ein gepaarter Fall, höchstens128 native Frames

Seaquest ist bereits regulär in prepare.GAMES und im öffentlichen Environment
vertreten. Action repeat4, sticky0 und startup NOOP0 bleiben unverändert.
Ein später durch Root frisch reservierter Explorationseed wird ausdrücklich für
zwei Reproduktionsarme verwendet; das sind keine unabhängigen Lernergebnisse.
Alle echten Schritte werden gezählt, auch die Referenz und die wiederholte
Prefixsimulation. Gültige nichtleere validation-a/-b-Listen bleiben vollständig
reserved-unused. Es werden weder Schutzpanels noch Finals ausgeführt.

| Arm | Prefix | Suffix | Obergrenze |
| --- | --- | --- | --- |
| Ununterbrochene Referenz | 8 Entscheidungen | 8 Entscheidungen | 64 native Frames |
| Prozessverlust und neuer Broker | 8 Entscheidungen | 8 Entscheidungen nach Restore | 64 native Frames |
| Gesamt | zwei Resets, ein echter SIGKILL, drei Brokerinstanzen | | 128 native Frames |

Vorab festgelegte ALE-Aktionen:
Prefix [FIRE, RIGHT, RIGHT, NOOP, LEFT, LEFT, NOOP, FIRE],
Suffix [UP, NOOP, DOWN, NOOP, RIGHT, LEFT, NOOP, NOOP].
max_decisions=32 vermeidet einen künstlichen Guard bei Entscheidung16;
Framebudget64 pro Arm bleibt bindend. Ein natürliches Ende im Suffix beendet
beide Sequenzen ohne Neustart; actual Frames bleiben sichtbar. Ein bereits
terminaler Prefix erlaubt keinen Fortsetzungsschluss und ist ein erhaltener
nicht erfüllter Vorfall, kein Anlass für automatische Seed-/Aktionsänderung.

Originale operative Frist je Arm:180s einschließlich Import/JIT und beim
unterbrochenen Arm einschließlich Ausfallzeit. Sie wird beim Reopen nicht neu
gesetzt. Eine Verlängerung, Wiederholung oder zusätzliche Spielwirkung benötigt
einen neuen erklärten Vertrag. Kein versteckter Warmup-Reset oder Probeschritt.

## Geplanter Ablauf über die vorhandene API

1. Ein lokaler vorab gepinnter scripted client verwendet ausschließlich die
   exportierten environment.py/lab.py: open, reset, actions(prefix),
   actions(suffix), observe/history/status. Keine Policy-/Modellinferenz und kein
   nativer Codex-CLI-Aufruf. Der Client ist hier ein vertrauenswürdiger
   Diagnoseclient; daraus wird keine neue unabhängige Discovery-/Sandboxprüfung
   abgeleitet. Tatsächliche Simulator-, Broker- und Serializerklassen bleiben
   unersetzt; keine FakeRuntime und kein Ersatzdeserializer.
2. Die Referenz schreibt öffentliche Übergänge und private kanonische
   PyTreefingerprints nach Prefix und Suffix. Verglichen werden Pfad/Struktur,
   dtype, shape, weak_type und Leafbytes einschließlich aller RNG-Schlüssel,
   plus _done/max_decisions. Raw-Privatzustände gelangen nicht in die Kapsel.
3. Beim zweiten Arm hält ein klar gekennzeichneter Diagnosehook genau nach
   durable.complete des Prefixrequests und vor der Mailboxantwort an. Receipt,
   History, Nativepayload und Settlementpräfix müssen bereits committed sein.
   Das ist kein Eingriff in die Serialisierung oder Spielsemantik.
4. Der äußere Diagnoseparent beendet genau seinen eigenen Broker-Popen nach
   UID/PID/Kernelstartprüfung. Kein CLI-/Policy-Toolbaum wird gestartet. Dies
   ist ein enger eigener Brokerprozessverlust, keine allgemeine Orphan- oder
   natürliche Prozessclosurebehauptung. Fehler/Restzustand werden getrennt
   erhalten, fremde Identitäten nicht signalisiert.
5. Ein neuer Broker öffnet dieselben DBs mit resume=True, demselben gepinnten
   Runtimeidentitätsobjekt, Budget, Folds und ursprünglicher Frist. Vor der
   nächsten Wirkung werden gespeicherter Sitzungstoken, Prefixfingerprint,
   öffentliche9 Historyzeilen und Abrechnung geprüft. Der noch wartende Client
   erhält für seine ursprüngliche Request-ID die gespeicherte Antwort. Der
   Replay darf keinen neuen Reset, Schritt oder Budgeteintrag erzeugen.
6. Der Client setzt die8 Suffixaktionen fort. Sie müssen tatsächlich den
   deserialisierten Sitzungszustand aktivieren. Nach der Suffix-Receipt werden
   Zustandsfingerprint/Übergänge erfasst, bevor close die Sitzung entfernt.
   Erst danach kontrollierter Abschluss und Belegsicherung.

## Vorab erklärte Abnahmekriterien

Bei vollständig ausgeführten Sequenzen je Arm: charged/observed/completed64,
uncertain0, Runtimegesamtframes64/Entscheidungen16,17 öffentliche Historyzeilen.
Am Crashpunkt: entsprechend32/8/9. Replay lässt diese32 Frames/9 Zeilen
unverändert. Zwischen beiden Armen stimmen Anfang, Prefix, alle Suffixübergänge
und finaler PyTreefingerprint überein. Verglichen werden sämtliche öffentlichen
Spielbeobachtungen, Aktionen, Rewards, Endflags/-grund und Framezähler. Zufällige
Sitzungs-/Branch-/Request-IDs und Wandzeit sind keine Spielzustandswerte;
innerhalb des fortgesetzten Arms müssen seine ursprünglichen IDs erhalten sein.
Diese Normalisierung wird vor dem Freeze festgelegt, nicht nach einem Ergebnis.

Eine Digest-/Array-/Stateabweichung, frühzeitiger Prefixabschluss, Fehler beim
Deserialize oder nicht konservierte Abrechnung bleibt ein gescheiterter oder
unvollständiger Befund. Kein stiller Reset/Reinitialisieren als Wiederherstellung,
keine gelöschte Wirkung und kein automatisch wiederholter Request. Die bisherige
Toy-Uncertainty-Semantik wird nicht geändert; ein echter settle-before-checkpoint
Fall wäre ein späterer eigener, zusätzlich zu budgetierender Fall.

## Vor einem tatsächlichen Start

Root muss diesen Vertrag und den anschließend implementierten Diagnosequellpin
prüfen, die gepaarte Seedwiederverwendung/128-Frameobergrenze in kanonischem
Ledger/Register erklären und die Source-/Python-/JAX-/Upstream-/Assetidentität
frieren. Venv-Invocationpfad .local/jaxatari/venv/bin/python bleibt erhalten;
Binaryauflösung wird nur separat gehasht. Installationsroot explizit, CPU-only,
frischer Home ohne Auth, kein Provider/Netz und keine Model-/CLI-Session.
Die gelesenen Versionsmetadaten allein sind kein neuer Runtimefreeze.

Bei Erfolg wäre der reale interaktive JAX-Spielcheckpoint konkret qualifiziert.
Das wäre keine nachträgliche native CLI+Spiel-Gesamtqualifikation, keine
asynchrone Policyprozessrestauration und kein pauschaler Abschluss von O17.
