# Manual-derived reward and score inventory

Read-only audit, 2026-09-28. Inventory search covered tracked paths across all local branch heads for MANUAL.md and GAME.md. Thirteen game inputs were found; one representative per game is retained below. No gameplay was run and no external manual was substituted. This covers manuals ported into local scaffolds, not every game implemented by JAXAtari.

**Interpretation:** cartridge manuals specify game score and life bonuses, not the RL `step()` reward API. Values below are claims in the retained documents, not new ALE measurements. Missing values mean unknown, not zero; life loss is not automatically a negative score reward. Full selected text, immutable commits, hashes and all matching inventory locations are collected in `manual_sources.json`.

Coverage check: alternative tracked filenames containing manual/instruction/gameplay, plus PDF/HTML/TXT files under scaffold/capsule/env paths, found no additional manuals or games. Game-directory union is the same thirteen plus the empty template. README candidates concern policy/tools/scaffold coordination; reference README files inspected contain controller provenance, not manuals. Untracked files, external repositories and manuals only inside packed archives were not exhaustively searched.

## asterix

Source: `source/asterix/main@f541d666fb58:GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Cauldron / helmet / shield / lamp | 50 / 100 / 200 / 300 | 26–29 |
| Apple / fish / wild-boar leg / mug / surprise object | 400 / 500 / 500 / 500 / 500 | 30–34 |
| Extra lives | 10,000; 30,000; 50,000; 80,000; 110,000; every 40,000 thereafter | 9–11 |

Retained source scaffold instruction document, not a scan. The newer JAX adapted GAME.md omits numerical values, so this fuller imported source was selected. It says each group lasts 50 collected objects and the highest score is 1,000,000 (lines 13–17, 36). These claims need original/ALE verification before treating them as normative.

## bankheist

Source: `main@17d268609bd6:envs/bankheist/MANUAL.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Rob bank / destroy police / bonus objectives | Points awarded, amounts absent | 10–14 |
| Nine banks robbed in one town | Bonus car (not points) | 8–9 |

Concise paraphrase explicitly warns exact values remain hypotheses. Missing values are unknown, not zero.

## frostbite

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/frostbite/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Land on white ice (blue gives no points) | 10 × min(level, 9) | 53–57, 77–89 |
| Enter completed igloo | 160 × min(level, 9) | 77–89 |
| Catch fish | 200 | 91 |
| Remaining-temperature bonus at igloo entry | 10 × degrees × level; see cap ambiguity below | 89–93 |
| Extra life | Every 5,000; at most nine reserves | 44–46 |

Transcription cross-checked against AtariAge according to its own provenance. “Scoring remains constant after the ninth level” precedes the temperature formula; applying min(level,9) to that formula is plausible but should be checked against ALE. Reverse-floe costs an igloo block, not an explicitly stated score penalty (37–39).

## hero

Source: `main@17d268609bd6:envs/hero/MANUAL.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Destroy creature | 50 | 13 |
| Unused dynamite at level end | 50 per stick | 13 |
| Dynamite wall | 75 | 13 |
| Rescue miner | 1,000 + remaining-power bonus (formula absent) | 14 |

Concise retained paraphrase. No remaining-power conversion or extra-life rule supplied.

## kangaroo

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/kangaroo/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Punch monkey | 200 | 59–60 |
| Punch falling / thrown apple | 200 / 100 | 61–62 |
| Strawberry / tomato / cherry / pineapple | 100 / 200 / 400 / 800 | 63–68 |
| Rescue baby | Remaining bonus timer; starts at 2,000, decreases with time | 71–74 |
| Extra life | Every 20,000 | 70 |

Booklet-derived text with non-gameplay omissions. Timer expiry costs a life; elapsed bonus loss is not described as an immediate score penalty.

## kingkong

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/kingkong/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Jump ordinary / magic bomb | 25 / 125 | 27 |
| Reach top | Remaining bonus; starts 990, decreases 10 per second | 27 |

User-supplied manual text; provenance file records conversation import on 2026-09-24. Timer expiry kills the player; no explicit score penalty or extra-life rule.

## montezumarevenge

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/montezumarevenge/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Key / sword | 100 / 100 | 115–117, 134–135 |
| Amulet / jewel | 200 / 1,000 | 136–137 |
| Torch | 300 in prose; 3,000 in scoring table (contradiction) | 119, 138 |
| Open door | 300 | 90, 145 |
| Eliminate skull / spider | 2,000 / 3,000 | 100–104, 140–142 |
| Extra life | Every 10,000; six total lives maximum | 147–148 |

Full supplied HTML gameplay transcript, with scan review recorded in provenance. Preserve the torch contradiction rather than choose a value. Treasure-room jewels are collectable under a time limit (121–124); no separate completion bonus specified. Six initial lives (62).

## mspacman

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/mspacman/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Dot / energy pill | 10 / 50 | 182–183 |
| Cherry / strawberry / orange / pretzel | 100 / 200 / 500 / 700 | 185–188 |
| Apple / pear / banana | 1,000 / 2,000 / 5,000 | 189–191 |
| Ghosts 1 / 2 / 3 / 4 on same energy pill | 200 / 400 / 800 / 1,600 | 91–95, 193–196 |
| Extra life | Once, after first 10,000 points | 178 |

User-supplied transcript, not independently checked against a scan. Extra life is explicitly first 10,000, not every 10,000.

## pitfall

Source: `main@17d268609bd6:envs/pitfall/MANUAL.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Money bag / silver bar / gold bar / diamond ring | 2,000 / 3,000 / 4,000 / 5,000 | 12–13 |
| Open hole / rolling log | Score deducted; amounts absent | 8–9 |
| Initial displayed score | 2,000 (not earned reward) | 13–14 |

Concise paraphrase includes an editorial ALE-return statement. That statement is not evidence that a cartridge manual defines an RL reward API. No new ALE verification performed.

## pong

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/pong/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Point won / point lost | Description defines cumulative native reward as points won minus points lost; numeric per-event mapping not independently specified | 9–16 |

Not an original manual: retained JAX game description explicitly disclaims original-manual provenance. Use only as scaffold contract, not independent proof of ALE semantics.

## privateeye

Source: `main@17d268609bd6:envs/privateeye/MANUAL.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Pothole / brick / flowerpot / rat / bird / dagger | −1 / −100 / −200 / −300 / −400 / −1,000 | 65–70 |
| Empty-handed questionable character | 100 | 71 |
| Find / verify evidence | 5,000 / 10,000 | 72, 74 |
| Find / return stolen property | 15,000 / 20,000 | 73, 75 |
| Catch / book Le Fiend | 25,000 / 25,000 | 76–77 |
| Initial displayed score | 1,000 (not earned reward) | 61 |

Concise original-instructions paraphrase with a full merit table. Starting score is a baseline; do not count it as an event reward.

## seaquest

Source: `jaxatari-baseline-A2@ae47b81d815d:research/jaxatari/scaffolds/games/seaquest/GAME.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Destroy shark / enemy submarine | 20 initially; +10 after each six-diver delivery, capped at 90 | 37–39 |
| Rescued diver | 50 initially; +50 after each successful delivery, capped at 1,000 | 39–40 |
| Surface with six divers | Remaining-oxygen bonus; formula absent | 40–41 |
| Extra life | Every 10,000; at most six reserves visible | 31–33 |

Concise original-instructions paraphrase. Diver payout timing is not sufficiently precise to distinguish pickup versus delivery, nor whether a delivery uses the pre- or post-increment rate; consult the original manual/ALE before raising timing defects.

## venture

Source: `main@17d268609bd6:envs/venture/MANUAL.md`. Line references below refer to this exact file.

| Event | Points / rule | Lines |
|---|---|---|
| Treasure / enemies | No numerical scoring supplied | 3–12 |

Concise gameplay paraphrase with no numeric score table, bonus threshold or penalty amount. Need original manual before numerical comparison.
