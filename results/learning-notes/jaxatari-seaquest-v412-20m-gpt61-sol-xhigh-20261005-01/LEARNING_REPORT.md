# Seaquest learning result

Selected artifact: `policy.py`, byte-identical to `v34.py`, 6955 bytes.
SHA256: `e21f2876d0816d0fdf571271b268fa19289125ce46222772b016a8310f40baa3`.

All 24 development episodes completed at native game over with the same
20000-decision guard. Mean return **47917.92**, median **43515**,
range **10120..99120**. These are adaptive development data,
not independent validation. Final seeds and final evaluation feedback were
inaccessible. `RESULTS.json` preserves per-seed returns and source job IDs.

## Selection evidence

| Full development panel | Mean return | Evidence |
| --- | ---: | --- |
| v03, 24 seeds | 8932.50 | comparison_v14_v03_24.json |
| v14, 24 seeds | 14875.42 | comparison_v14_v03_24.json |
| v23, 24 seeds | 16619.58 | comparison_v23_v14_24.json |
| v33, 24 seeds | 44662.50 | comparison_v34_v33_24.json |
| v34, 24 seeds | 47917.92 | comparison_v34_v23_24.json |

v34 improves all 24 seeds against v23 (mean delta +31298.33). Against the closest
alternative v33, it has 15 gains and 9 losses (mean delta +3255.42). There are no
incomplete pairs. Sources and earlier incumbents are preserved as versioned
files; `policy.py` is the sole final entry.

The policy continuously fires, approaches divers, hunts enemies when no diver
is present, and returns with six divers or low oxygen. Memory tracks actual
horizontal movement, observed body speeds and patrol motion. Candidate actions
balance target progress with body/missile avoidance. Approximate shot arrival
versus collision timing reduces excessive avoidance when firing is likely to
remove an enemy first. The return-column planner estimates patrol exposure
during immobile refill. These are heuristics supported by experiments, not
claims of exact native mechanics.

## Repairs, rejected mechanisms and limitations

`cases.json` and `case_tests.py` preserve six executable public-prefix recipes
and version-1 contracts. In `repairs_compatible.jsonl`, v34 passes five cases;
the bottom-boundary approach fails. All setups are tested with zero unknowns
or setup mismatches. Prefix heading is reconstructed from public horizontal
movement and life resets; other memories remain observation-prefix conditioned.
These tests do not establish natural reachability. Complete episodes provide
the performance evidence.

v38 passes all six cases but loses 8676.25 mean return over eight complete
matched seeds (four gains/four losses). v39 applies the reduced avoidance only
near the bottom; its bottom case fails and eight complete seeds lose 8027.5
mean return (four gains/four losses). Neither replaces v34. See the comparison
JSON files and `experiment_v39.md` for the declared hypothesis and expansion.

Low-difficulty farming, partial-cargo banking, broader edge margins, proactive
turning, bottom-target changes, and earlier trajectory forecasts were also
tested and rejected where broader full episodes did not improve the incumbent.
Observed-motion heading alone was weaker; it helps in the selected combination.

Multiple-action predictions and ranking results are retained in the
`decision_*.json` files with their executable experiment sources. Wrong
predictions are retained: the initial missile is an unreliable heading measure;
one upward alignment step was insufficient in the bottom case; delayed firing
was not supported by the two-step alignment contrast. The patrol-return ranking
supports selecting a wider refill gap but does not prove its approximate modulo
wrap model. `MEMORY.md` records these measurement corrections.

Important open situations are bottom escape under pressure from the lane above,
fast coincident enemies, exact firing/collision bands, and patrol absence/reentry
timing. No claim that all observed failures are repaired is made.

## Artifact validation and stopping

The exact root artifact ran in isolation on seed 1 and reproduced return 10120,
3054 decisions and 12216 native frames, ending at game over. Its hash matches
all three v34 development jobs. This is an entry/freeze reproducibility check,
not an additional independent sample. All submitted jobs have terminal results;
no live sessions or checkpoints remain.

At the stopping snapshot, 6,037,801 of 20,000,000 native
frames were charged, with 1007 seconds left. History
uses 533,698,757 of 536,870,912
bytes, leaving only 3,172,155 bytes. Remaining time and frames are
not exhausted. Retained history storage limits another broad full-episode
comparison, and the last two local geometry repairs lowered broader return.
`STOP.json` records the remaining budgets, alternative memory/model hypotheses,
understudied situations and expected value of further work.

Reproduction from the public interface, within an available learning budget:
`python3 evaluate.py policy.py replay.json --seeds 1 --steps 20000`.
Case suite: `python3 check_cases_compatible.py replay_cases.jsonl --policies v34 v33 v38 --baseline v34`.
Identical deterministic replays add no independent evidence.
