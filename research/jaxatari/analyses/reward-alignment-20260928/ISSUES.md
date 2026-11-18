# Existing upstream issues — 28 September 2026

Repository: https://github.com/k4ntz/JAXAtari (the upstream remote of the user's
local clone; origin is the miki5799 fork). Live paginated GitHub REST retrieval
returned **20 open issues**, excluding pull requests. All titles/bodies were read;
comments were additionally inspected on #244, #322 and #200. The retained JSON
records the retrieval timestamp, bodies, URLs and selected comments. No issues,
comments or PRs were posted.

## Reward overlap

**No open issue explicitly reports the per-event reward/score alignment problems
being investigated here.** This is an open-issue snapshot, not an assertion that
no closed report, PR, discussion or unreviewed comment ever mentions rewards.

## Related reports worth linking rather than duplicating

| Issue | Actual scope | Relevance |
|---|---|---|
| [#187 Kangaroo todos](https://github.com/k4ntz/JAXAtari/issues/187) | Walkable gaps/platform edges, punch-duration mismatch, flying monkeys, missing bouncing coconut and wrong respawn location; also mods | Existing gameplay-bug umbrella. Does not report the reward schedule. These are upstream reports, not newly reproduced findings from this audit. |
| [#188 Seaquest todos](https://github.com/k4ntz/JAXAtari/issues/188) | Mods and minor visual differences in score display/size, lives and submarine position | Score-display wording is in the visual section; insufficient to count as reporting reward allocation. |
| [#322 MsPacMan observations](https://github.com/k4ntz/JAXAtari/issues/322) | Object observations and vulnerability; comment adds compact-index-to-ALE-action mapping | Relevant to interface compatibility, not an existing reward issue. |
| [#244 Wrapper done/lives handling](https://github.com/k4ntz/JAXAtari/issues/244) | NameThisGame lives-field mismatch, generalized lives-lost structure | Related to episode boundaries and measured returns, not event reward amounts. |
| [#190 Pong todos](https://github.com/k4ntz/JAXAtari/issues/190) | Mods and paddle speed control | No reward discrepancy. |
| [#165 Optimizations](https://github.com/k4ntz/JAXAtari/issues/165) | Includes Frostbite rendering and completed Asterix optimization item | Performance, not reward parity. |
| [#163 Step refactoring](https://github.com/k4ntz/JAXAtari/issues/163) | Includes King Kong, Frostbite, Bank Heist, Asterix and many other games | General code structure, not reward behavior. |

Other open issues cover Klax difficulty (#328), Airraid appearance/progression
(#327), modifiable constants (#256), Choppercommand radar (#247), mod dependencies
(#246), Tron assets (#236), Surround behavior (#235), documentation (#200),
packaging (#199), dependency maintenance (#196), miscellaneous other-environment
fixes (#191), and Riverraid review (#169). None directly duplicates this reward
analysis.

The web-indexed issue list was stale: it still showed
[#238 Minor issues in Pong](https://github.com/k4ntz/JAXAtari/issues/238) as open.
The live API says it closed on **17 August 2026**. It concerns score placement and
paddle motion, not rewards. Use the live API snapshot for current open status.

## Filing implication

After supervisor confirmation, a reward-alignment tracking request plus small
per-game implementation issues would cover a gap in the currently open issue
list. Link related reports where useful, but do not describe visual-score or
physics issues as already covering reward amounts. Confirm current status again
at filing time.
