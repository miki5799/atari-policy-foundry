# O08 Rawbufferfix: gezielter Metadatengegenfall bestanden

Source276f06f2912f2b75162b366d07a514ad3391222d. Nach Opsread-onlyreview wurde
Binding/Reservation auf einmalig gelesene Parse-/Hashbuffers umgestellt.
Validierung, Reservationhash, Rootreceipt und Clientclaim verwenden dieselben
Bytes; Rechecks vor Wirkung und post lehnen Dateiersetzung ab. Eine beim Lesen
gefundene Ledger-Variablenkollision wurde vor jeder Qualifikation korrigiert.
Die historischen Quellen d915/073 und deren Belege bleiben unverändert.

Ein separater Metadatenlauf02 bestand auf sauberem276f: Beide Eingabedateien
wurden im engen Gegenfall nach Parse ersetzt; geparste Daten und Digests blieben
die ursprünglichen, der Wirkungsrecheck verweigerte die ersetzte Datei. Feste
A/B-Reihenfolge, Returngleichheit, Fehlerstopp, Source-/Budgetgrenzen und138
unveränderte Foundation-Gitblobs bestanden ebenfalls.

Tatsächlich0Native-/Toyframes/Resets,0Worker/Auth/Modelle/Reservierungen/Authority.
`collect_case` wurde nicht aufgerufen. Runtime-/OS-/Ladebelege bleiben historische
Komponenten; O08 bleibt bis tatsächlichem Originalpolicyvergleich offen.
Der ergänzende ROOT_ADAPTER_PLAN.md ist nur ein azyklischer Ordnungsentwurf,
keine erzeugte Rootauthority oder reservierte Ausführung.
