# Reproduzierbare Übergabe ohne erneute Ausführung

Der vollständige unveränderte Reduceroutput liegt in `evidence/REDUCTION.json`, seine sechs Originalwrapper in `evidence/RECORDS.json`. Die Originalquellenbytes der fünf Finalobjekte werden über deren im Wrapper enthaltene `original_result`-Referenzen und Rootabnahmen gebunden; Slot04 hat `final:null`. `ASSEMBLY.json`, der nur als Text kopierte Assembler, die sechs Rootabnahmen, `REDUCER_INVOCATION.json` und `REDUCER_ACTUAL_EXIT.json` bewahren Eingabeherkunft und genau einen tatsächlich erfolgreichen Aufruf. Es werden keine neuen Reservierungen, Autoritäten oder Allocationdateien erzeugt.

Normative Identitäten:

- Studie `33f87a14622ade465a31c5c049758bb912c61026`, Runtime `898ed7484edd9293fc19c03b80a0ea1d693e78fb`.
- Originalwrapper SHA256 `850ed6c187efbb345e415b879c7e739b7c71ea9930326c35b9bf30a1965f1155`.
- Bereits angenommene Allocation SHA256 `60ea5f4fd29ce867aa9b43fff79d500938acd7c76e95b7349ea302484cd25445`; deren archivierte Bytekopie ist ausschließlich eine Belegkopie, keine neue Allocation/Adoption.
- Originaloutput SHA256 `0385aa093bdc7def41a19bd016fa795417fa33e372187579c5d3ce0b1247942c`.
- Finale Prozesscodierung `708d045641016feecb5f3d47b64a83823f39b4d0`, CODING SHA256 `3bcbe650d11473bc5806a52cf7771c6c88b4bf94b3c1fae21d57b17823727cb2`. Die Kopie bindet alle sechs Zeilen und über `slot_evidence_sources` die jeweiligen nativen Einzelbelege. Der gesamte vorangegangene Research-Gitverlauf bleibt nötig, um deren unveränderte native Auszüge aufzulösen.
- Unveränderter Originalplan SHA256 `5cdf5fda53f9769408f20aff4f14b31bd6f794c06870d57e7b6a34774b011996`.

Der tatsächliche vollständige argv und die sauberen Sourcezustände stehen im Invocation-/Exitreceipt. Diese Übergabe ist kein Auftrag zur Wiederholung. Sie startet/importiert keinen Reducer, keine Runtime oder Policy. `INPUTS.json` und `MANIFEST.json` binden die hier gelesenen/copierten Bytes; die eigenen Tabellen sind ausschließlich eine lesbare Ableitung aus vorhandenen Rootrecords und dem Originaloutput. Die separate Quirkerläuterung korrigiert die Interpretation, nicht den eingefrorenen Output.

Historische Scopeherkunft: `evidence/MATRIX_prior.json`/`.md` sind die unveränderte frühere Nachweismatrix. Alle O03–O27-Objekte darin werden in `OBJECTIVES.json` strukturell identisch übernommen; die historische Matrix trägt bewusst ihren damaligen unvollständigen Stand. Die genaue Originalquellenauflösung liegt weiter unter `research/jaxatari/analyses/harness-27-final-evidence-draft-20261016/`, inklusive Audit6819-, O13- und O20-Abnahmekopien. Hier gibt es keine erneute Runtime-/Test-/Scanevidenz dafür.

Auftragsende: Alle sechs ursprünglichen Learner sind terminal. Vollständige Bilanz, ursprünglicher Reducer, Prozessbelege mit Unknowns und unerfülltes ursprüngliches O02-Ziel werden übergeben. Keine weiteren Learner, Verlängerungen, Instrumentierungen, Robustheitsarbeiten, Provider- oder Spielframes sind autorisiert oder vorgeschlagen.
