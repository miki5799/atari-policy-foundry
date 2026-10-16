# Forschungsbericht 004 — reserviert, unbenutzt, vor Studienstart gestoppt

**17.10.2026. Zwölf S/B/R-Suchläufe sind vorbereitet, nicht gestartet oder freigegeben.** Genau eine Root-autorisierte reine Registryreservierung hat zwölf Einträge für 52 private Starts erzeugt. Studienstand: **0 Modellgenerierungen, 0 Gameplayframes, 0 A/V-/F-Jobs**. Die bereits abgeschlossene einzelne Nicht-Gameplay-Generierungsdiagnose bleibt ein separater historischer Lauf.

## Gesicherter Fortschritt

Root hat Driver `a4b1a7413f33c0a676ea441d5449cdcfb30f912f` begrenzt gelesen/angenommen, die echte Nullarbeits-Brokerdiagnose bei `abfb35d2ff74589ba7fe60f67e4691dcc5fd73c3` gelesen/angenommen und Allocator `3a5605b50d057174f2d4e464ba85e16ddc3c66fd` samt sieben synthetischen Tests gelesen. Die Brokerdiagnose öffnete, las Status und schloss mit natürlichem Exit 0: keine Reset-/Step-/Paneljobs, Modelle oder Registryoperation. Sie belegt Nullarbeitsverkabelung, keine Last-/Quotakapazität, Gameplayfunktion oder vollständige Informationsisolation. Code bleibt separat.

Die reine Reservierung ist durch [ALLOCATION_READBACK.json](/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/studies/paper-sbr-exploration-v1-20261017/proposal01/ALLOCATION_READBACK.json) belegt: einmaliger Allocatorlauf, Exit 0, unveränderte frühere 155 Einträge, neue Runroots noch abwesend. Registry **155→167**, Cursor **100001818→100001870**, neuer SHA256 `1b9d1681f55eda65a9a321186a80c3d9f1e76ef884f88011a8caf85a66456b88`. Alle Starts bleiben **reserved-unused**, keine Wiedervergabe.

| Block | A2 | V3 | F8 |
| --- | --- | --- | --- |
| B1 | 100001818–100001819 | 100001820–100001822 | 100001823–100001830 |
| B2 | 100001831–100001832 | 100001833–100001835 | 100001836–100001843 |
| B3 | 100001844–100001845 | 100001846–100001848 | 100001849–100001856 |
| B4 | 100001857–100001858 | 100001859–100001861 | 100001862–100001869 |

Innerhalb jedes Blocks ausschließlich über S/B/R geteilt; Rollen/Blöcke disjunkt. Der kanonische [Ledger](../../../../consolidation/CONSUMED_PANELS.json) enthält die vollständigen Kennungen, Rollen, Suchlaufzuordnungen und Provenienz, ohne Verbrauch zu behaupten. Aggregate Receipt: `5ad96766fc32a7b8b78a31445aa7f7809da3fe39ae8fe31737f6cacbce35ebbc`; Scientificplan: `531c5879fd10ffdfb135da3f93238ee130f14a606ec105013b6ddb9e73d6999f`; Allocationplan: `5db495dbbc3e84779ace347ed3be874b972e673a73f6e4ed293b7936c165ae8e`. Originaldateien unter `proposal01` bleiben unverändert erhalten.

## Konkreter Validitätsfehler und Entscheidung

Der native Client ergänzt `environment_context` mit `cwd` und `workspace_roots`: vorhandener [Requestbeleg](diagnostics/tool-boundary-export/builtin_off_candidate/requests.json), Zeile 202. Die geplanten Generierungsroots lassen Arm und Slot erkennen. Damit bedeutet bytegleicher **Nutzerprompt** keine Gleichheit vollständiger Modellkontexte; bisherige Nutzerprompt-/JSONabnahmen decken diesen zusätzlichen Kanal nicht ab. Es ist noch keine Studie gelaufen, also auch keine nachträgliche Umdeutung beobachteter Effekte erforderlich.

**Stop vor Studienstart.** Neutrale opaque Generierungsroots werden gerade implementiert, sind noch nicht abgenommen. Quellen-/Vertragsrevision und passende Studienfreigabe bleiben nötig; vorhandene 52 Seeds behalten, nicht neu reservieren. Frühere Proposal-/Vertragsdateien sind historische Planungsstände und werden hier nicht überschrieben. Der wissenschaftliche Antrag bleibt vier S/B/R-Blöcke, primär explorativ R−B, höchstens 20,4M Frames ohne Z; keine ergebnisabhängige Fortsetzung. Dieser Sicherungsauftrag verändert keine Registry und startet keine Tests, Modelle, Broker oder Spiele.
