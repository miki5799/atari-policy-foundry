# Kangaroo transfer figures

Generated with Matplotlib from the committed four-policy RESULTS.json. PNG exports are for viewing; SVG exports retain editable vector text. No new game execution or policy changes.

## 01_score_retention

[PNG](01_score_retention.png) · [SVG](01_score_retention.svg)

Score retention is mod return / the same frozen policy’s base return at the matched 800K cap. A linear 0–115% scale retains true zeros; numeric labels resolve sub-1% scores. The upper four rows change layout or spawn, the lower two change thrown hazards. Each cell is one deterministic trajectory, not a population mean.

## 02_duration_and_progression

[PNG](02_duration_and_progression.png) · [SVG](02_duration_and_progression.svg)

Paired panels preserve policy-condition identity and distinguish natural early endings from capped episodes. Duration uses a logarithmic axis to resolve ~2K–10K endings against the 800K cap; transition counts use a linear axis including zero. Red outlines identify three zero-progress capped trajectories. A capped trajectory is not evidence of survival; the pinned termination rule can permit repeated life decrements.

## 03_hazard_input_and_actions

[PNG](03_hazard_input_and_actions.png) · [SVG](03_hazard_input_and_actions.svg)

Recorded public observations first differ at decision 181 in all eight hazard transfers. Seven transfers nevertheless reproduce all 200K base actions. Free with raised coconuts first changes action at decision 725 and reaches natural game-over at decision 2,494. Solid segments show a matching action prefix; the dashed segment begins at the first divergent action. This is observed action invariance, not an attribution of internal policy reasoning.

## Reproduction

`python plot_results.py` with matplotlib and numpy. `manifest.json` records input/script/export hashes and library versions. No environment package is needed.

Do not add confidence intervals or interpret policy labels as independently replicated training regimes. Mod difficulty and solvability are not separated from transfer brittleness.
