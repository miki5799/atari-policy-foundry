# Reward alignment audit — 28 September 2026

## Scope and result

Two subagents independently collected retained scaffold manuals and traced JAXAtari
source; the coordinator reviewed current upstream issues and joined the evidence.
This is a **static first-pass audit, not an ALE equivalence test**. No game frames,
training, seed reservations, or upstream writes were performed.

The manual inventory covers **13 games**, of which **10 have implementations** in
the examined JAXAtari trees. The used baseline is `c805a3db961c9d1a503af5791b320965d337b02c`;
the latest locally available development ref is `origin/dev` at
`0c2828349be1ac67e945d816865a1f38f2f7dfbc` (25 September). No fetch was performed.
These are pinned snapshots, not a claim about the latest online development state
or every historical experiment's runtime.

Main findings: explicit Montezuma reward amounts disagree with the retained manual;
King Kong omits its documented completion bonus. Neither is corrected in the local
development version. Other discrepancies below have narrower confidence or missing
reference information. These findings concern default game logic; optional mods
and asset-dependent event reachability were not audited.

## Concrete mismatches and candidates

| Game / event | Retained manual | Used JAX source | Local dev | Confidence / next evidence |
|---|---|---|---|---|
| Montezuma: sword | 100 | 1,000 | Same | Explicit mismatch; prior September 24 ALE comparison also supports 100. |
| Montezuma: amulet | 200 | 100 | Same | Explicit manual/source mismatch; no new ALE event test. |
| Montezuma: kill skull / spider | 2,000 / 3,000 | 100 for either | Same | Explicit manual/source mismatch; verify representative ALE kills before claiming ALE parity. |
| Montezuma: torch | 300 in prose; 3,000 in table | 1,000 | Same | Reference contradicts itself; inspect original scan/ALE before choosing target. |
| King Kong: successful rescue | Remaining timer bonus, initially 990 | No bonus addition; only bomb jumps change score | Same | Strong static omission, also contradicted by implementation's own scoring comment. Add a success-transition checkpoint test. |
| Kangaroo: punch thrown apple/projectile | 100 | No corresponding reward path found | Same | Static candidate; reproduce distinguishably from falling projectile, which awards 200. |
| Frostbite: six-digit score rollover | No reward API rollover rule supplied | Wrapped BCD score minus previous score can yield a large negative reward | Same | Source arithmetic is clear; expected ALE rollover behavior still needs checking. |

Two additional **gameplay-bonus omissions** are visible statically: Montezuma has
no score-triggered extra-life path for the manual's every 10,000 points, and
Kangaroo has none for every 20,000. These should be separate from scalar reward
amounts and reproduced with threshold-crossing checkpoints. Life counters may
represent reserves or total lives; this audit does not infer an initial-life bug
from their numeric representation. Seaquest's rescue-animation life-threshold
handling is another candidate for a focused test, not a confirmed ALE mismatch.

Detailed immutable source links and line references: [SOURCE.md](SOURCE.md).
Manual values and provenance: [MANUALS.md](MANUALS.md). The September24 Montezuma
ALE evidence is retained separately on `eval/montezuma-jax-transfer-20260924` at
`research/evaluations/montezuma-jax-diagnosis-20260924/RESULT.md`.

## Coverage across all games

| Game | First-pass conclusion |
|---|---|
| Montezuma's Revenge | Multiple event-amount discrepancies; key100, jewel1000 and door300 agree. |
| King Kong | Bomb jumps25/125 agree; completion bonus missing. |
| Kangaroo | Fruit100/200/400/800, monkey200, falling projectile200 and remaining-time completion bonus agree; thrown-projectile100 unaccounted for. |
| Frostbite | White-ice, fish and igloo schedules agree; temperature cap interpretation and score rollover need reference verification. |
| Ms. Pac-Man | Dot10, pellet50, fruit100–5000 and chained ghost200/400/800/1600 values agree. Dev changes timing/freezes and action mapping, not those amounts. |
| Seaquest | Enemy and diver point progressions agree with retained prose. Exact oxygen conversion, payout timing and ramming awards need a fuller reference; not established bugs. |
| Asterix | Item progression and extra-life thresholds match the retained imported instruction table. That table is not an independently verified scan. Dev fixes action decoding, not reward amounts. |
| Pong | Source returns+1/−1 per rally. Retained brief describes score differential but is not an independent original manual. |
| Bank Heist | Source table extracted; retained manual lacks numeric amounts, so numerical alignment undetermined. |
| Venture | Source awards treasure200, post-treasure kills100 and pre-treasure kills0; manual lacks numeric amounts, so alignment undetermined. |
| H.E.R.O., Pitfall!, Private Eye | Manual tables retained; no implementation in either examined JAX tree. No source comparison possible. |

“No mismatch identified” is not a certification: values alone do not establish
correct trigger conditions, timing, multiplicity, life awards or terminal behavior.
Manuals describe game score rather than the RL API. Starting displayed scores are
not earned event rewards; stock wrappers may further transform returned reward.

## Version and wrapper distinctions

Seven of ten implemented game files are byte-identical between the pins. The three
changed files are Montezuma, Asterix and Ms. Pac-Man. No changed base event amounts
were found. Montezuma adds jump-edge handling; Asterix repairs action decoding;
Ms. Pac-Man adds startup/ghost-eating freezes and movement/action changes. These can
change *when or whether* events happen despite retaining their amounts.

Stock JAX object/pixel Atari wrappers clip repeated-frame rewards to their sign by
default; raw sums require `clip_reward=False`. The inspected foundry A2 runtime
calls native steps directly and sums raw gains, stopping at terminal, so stock
clipping does not explain the listed foundry discrepancies. This is a configuration
contract to pin in later ALE comparisons, not a proposed change to normal RL clipping.

## Existing issues

All **20 live open upstream issues** were reviewed via paginated GitHub API. No
explicit open reward-alignment report was found. Related issues cover Kangaroo
physics [#187](https://github.com/k4ntz/JAXAtari/issues/187), Seaquest visuals
[#188](https://github.com/k4ntz/JAXAtari/issues/188), Ms. Pac-Man sensing/action mapping
[#322](https://github.com/k4ntz/JAXAtari/issues/322), and wrapper lives/done handling
[#244](https://github.com/k4ntz/JAXAtari/issues/244). These should not be described as
already covering the reward discrepancies. See [ISSUES.md](ISSUES.md) and the dated
API snapshot. Closed issues, PRs and discussions were not exhaustively searched.

## Minimal next steps before implementation / filing

1. Resolve the Montezuma torch contradiction and obtain full Bank Heist/Venture
   scoring references. Validate Asterix's imported table against an original scan.
2. Create isolated event tests for Montezuma item/enemy rewards and King Kong's
   success bonus, retaining before/after score and returned raw reward. Add the
   matching ALE event where feasible; no new training is needed.
3. Check Montezuma/Kangaroo extra-life thresholds, then reproduce Kangaroo's thrown-projectile event and test Frostbite rollover against
   ALE separately. Keep reward amounts, missing mechanics and wrapper behavior as
   separate issue scopes.
4. Present confirmed cases to the supervisor, then file focused issues/PRs after
   confirmation. This audit did not post anything to GitHub.

## Artifacts

- `MANUALS.md`, `manual_sources.json`: per-game tables, full retained input text,
  branch/commit/path/line provenance and SHA256s.
- `SOURCE.md`, `source_versions.json`: native rewards, wrappers, development changes
  and pinned source identities.
- `ISSUES.md`, `github-issues.json`: open-issue review and timestamped evidence.
- `audit-contract.json`: zero-frame scope and inspected foundry reward transport.

Inventory covers tracked local scaffold/source branch files, with extended manual
filename search; untracked files, external repositories and packed archives were
not exhaustively searched. Some inputs are concise paraphrases or scaffold briefs,
not primary manuals. Preserve these limitations in any proposed GitHub issue.
