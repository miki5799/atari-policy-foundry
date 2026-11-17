# Einmalige synthetische Analyzerqualifikation

Ergebnis: **3/3 Gruppen bestanden**, genau ein freigegebener Aufruf auf sauberem
Quellpin `57c3455cefadb4fa21dd11eb2edd6d4df7c874b3`, CPython3.12.14,
exit0. Der abschließende Gate meldet dieselbe saubere Source und unveränderte
Analyzer-/Qualifierbytes. Keine Wiederholung, keine neue Runtime-, Policy-,
Collector-, Observer-, SDK-, Modell-, Auth-, Registry- oder Nativewirkung.

| Gruppe | Handgesetzte Erwartungen und tatsächlich bestandene Grenze |
|---|---|
| Returns/Missingness | Vier feste Slots, zwei Paare; synthetische Deltas0/-5, Mittelwert-2.5. Fehlender Fall/hoher Fehlerpräfix erzeugt keinen Primärmittelwert. Bestätigter Return bleibt trotz nachgelagertem Cleanup-/Reportingfehler erhalten. Positive Decision-/Endpunktwidersprüche, kurze Guards und falsche/doppelte Slots werden abgewiesen. |
| Öffentliche Goldens | Signierte HUDwerte; AABB-Gap22; Player-Frühreturn, Livesbonus/Reset und späterer benachbarter Loss vor scheinbarem Success; N/A bei Abwesenheit. Expiry nach256 tatsächlichen Afterzuständen, Censor nach255; erste Aktionsdiff1/Publicdiff2 und eigene Fenster nach Abweichung. |
| Evidenz/Betriebskosten | Synthetische4×4-Framekosten16; pending-Golden8/4/4/4; unbekannter Start16384/null/null/16384. Deklarierter NoLaunch hat Framewerte0 und unbekannte Outerzeit. Collector0/Adapter1, leere stdout-Datei als fehlendes ACK, nichtleere ungültige Ausgabe als Fehler; Raw-/Receipt-/View-/Zeitabweichungen, unveränderter Lesebuffer, beschädigter gzip-Prefix sowie deaktivierter Default/Überschreibschutz. |

Diese Returns, Frames und Outerzeiten sind **erfundene Metadatenfixtures**.
Tatsächlich neue native Frames:0. Die Tool-Wallzeit des einmaligen Aufrufs war
0.170576416s; sie ist kein Skill-CPU-Benchmark oder tatsächlicher Root-Serienwert.
`INVOCATION.json` erhält die Argumente und den beobachteten Toolabschluss.
`TOOL_COMBINED_OUTPUT.txt` ist der vom Tool gelieferte kombinierte Ausgabebuffer;
eine getrennte stdout-/stderr-Aufzeichnung wird nicht behauptet.

Alle183 tatsächlich erzeugten Dateien mit134674Bytes sind unverändert im
Archiv `attempt01-all-synthetic-raw.tar.gz` erhalten und in `RAW_FILES.json`
einzeln mit Größe/Hash erfasst. Das Archiv hat19415Bytes. Einige Testvarianten
und sämtliche Publicgoldens der zweiten Gruppe existierten nur im Speicher;
ihre Eingaben/Assertions sind durch die exakten Quellsnapshots definiert.
Hier werden dafür keine nachträglichen Rawdateien erfunden. Die Rawqualification
ist zusätzlich bytegleich separat gespeichert, nicht erneut erzeugt.

RawqualificationSHA256:
`0bae9b863f50135902475d30d4616b192afd130a95b27b7504e3848b87251ff2`.
AnalyzerSHA256:
`d3fccec8e0d6b953c516f41bd08e5527c8bdbe1b1e4244055898805a5fa39387`.
QualifierSHA256:
`86eb67a0f693f41151aba65f500e4a0b3c5d175e1900889c0ea3101bf7a14f46`.

Die Quellenhistorie bleibt getrennt: `2d0b34c` war ungetestete Vorbereitung mit
zwei später rein lesend gefundenen Sourceabweichungen; `6851d93` korrigierte
diese und ergänzte das Kostenmapping. `57c3455` ist die hier tatsächlich einmal
ausgeführte Revision einschließlich konkreter Producergrenzen und drei Gruppen.
Die Snapshots der vorbereitenden README/Manifestdateien behalten ihren damaligen
Status; dieser Ergebnisbeleg ist die nachfolgende Evidenz.

Dieser Abschluss qualifiziert den engen unabhängigen Metadatenanalyzer auf den
festen synthetischen Gegenfällen. Kein echter Vierfallvergleich wurde gelesen,
kein Seaquest-Nutzen gemessen, keine Root-Kernelidentität/Authority unabhängig
bewiesen und O13 nicht abgeschlossen. Tatsächliche Nativeanalyse wartet auf
separate explizite Rawpfade nach Roots kontrollierter Ausführung.
