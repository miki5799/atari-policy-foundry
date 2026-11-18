# Predictive model

## Validation summary

The controller was constructed on exploration seeds 0--3, checked on unused
exploration arrivals 4--7, then frozen for model-validation fold 1 (seeds 8--11)
and promotion fold 1 (seeds 16--19). All returns are natural game-over episodes.
A fixed prediction test used exact checkpoint `5745a425574fcbec352bc5a51442d782`
on seed 4. Both one- and four-decision predictions had zero reward/position
error and exact termination/lives outcomes (histories
`2510bf9f3641a53661025ea351bb1e49:4` and
`f159f511531b92942a89db3ef27e605f:4`). Final policy SHA-256:
`522d47f40d542c5aea002376860673e6049d1f18adc69d34597c0be6176597ac`.

## Entries

### M1 — queued cardinal control and reward timing

- Status: supported
- Observable state: Player position, prior Player position, pellets and HUD lives.
- Action or action sequence: repeated cardinal action.
- Prediction: a valid direction advances about four pixels per decision; an invalid turn is queued while corridor motion continues. At seed-4 initial `(29,101)`, DOWN reaches y=104 after one decision and y=116 with cumulative reward 10 after four; UP remains y=101 with reward 0.
- Horizons: 1 and 4 decisions.
- Scope and known exclusions: turns can snap 1--3 pixels and tunnels wrap.
- Evidence: the two fixed prediction histories above and seed-0 checkpoint branches.
- Counterexamples: first movement after a turn can be three rather than four pixels.
- Validation: seed-4 targets were fixed before execution; every target had zero error.
- Confidence and next falsification: high locally; repeat at tunnels and later mazes.
- Policy dependency: direction inference, queued routing and stall fallback.

### M2 — wall-derived occupancy routing

- Status: supported with exclusions
- Observable state: Player, Wall and reward-object rectangles.
- Action or action sequence: breadth-first route on two-pixel candidate positions.
- Prediction: filtering destinations whose 10x10 Player box intersects a Wall box avoids persistent blocked-turn failures and reaches more reward-bearing corridors than direct attraction.
- Horizons: next decision and full episode.
- Scope and known exclusions: Wall boxes are background bounds, not proven collision geometry; tunnels and pellets inside Wall bounding boxes are under-modeled.
- Evidence: direct baseline `baseline-a.json` returned 220/720/310/670; occupancy candidate `route-b.json` returned 1130/1930/1180/510.
- Counterexamples: no maze clear; tunnel positions to x=2 occurred despite conservative bounds.
- Validation: all exploration and protected arrivals exercised this component.
- Confidence and next falsification: medium; learn traversability from successful transitions.
- Policy dependency: ordinary dot, pill, fruit and blue-ghost routing.

### M3 — aligned-ghost closest-approach avoidance

- Status: supported but weakly calibrated
- Observable state: Player direction, current/prior named colored-ghost positions and walls.
- Action or action sequence: for x/y alignment under 15 pixels and Manhattan separation under 82, simulate feasible cardinal directions for eight decisions using observed ghost displacement.
- Prediction: corridor gating prevents the fatal two-position oscillation caused by broad replanning and improves expected return over broad alerts.
- Horizons: 1--8 decisions and natural episode.
- Scope and known exclusions: identity is lost while blue/white; future turns and a second unaligned ghost are not modeled.
- Evidence: oscillations in `route-b.json`; G `route-g.json` returned 2760/1910/2450/2440 (mean 2390). Broad H `route-h.json` mean 1450.
- Counterexamples: unused exploration mean 1257.5, model-validation mean 1215, promotion mean 840. Direct-away M survived longer on some seeds but mean return was only 1097.5 (`route-m-unused.json`).
- Validation: exploration 4--7, model-validation fold 1 and promotion fold 1 were unused during construction.
- Confidence and next falsification: medium-low globally; test graph-distance, multi-ghost predictions at pre-death checkpoints.
- Policy dependency: survival override before reward routing.

### M4 — frightened-ghost reward ladder

- Status: supported
- Observable state: PowerPellet, BlueGhost/WhiteGhost and reward/score events.
- Action or action sequence: consume a pill, then route toward BlueGhost.
- Prediction: consecutive contacts yield about 200, 400, 800 and 1600 points, sometimes plus a dot.
- Horizons: one power interval and full episode.
- Scope and known exclusions: power duration and blue identity are unobservable; WhiteGhost is treated as dangerous due to imminent expiry.
- Evidence: final/G traces contain 200/400/800; global staging I produced 1600 and return 5090 on seed 2 (`route-i.json`).
- Counterexamples: I collapsed to 310 on seed 1 and 160/680/1550/220 on unused seeds (`route-i-unused.json`); local staging also collapsed (`route-j.json`).
- Validation: reward values repeated across arrivals; staging failed the unused split.
- Confidence and next falsification: high for values, low for deliberate collection.
- Policy dependency: final chases BlueGhost within 52 pixels only when colored threats exceed 75 Manhattan pixels.

### M5 — lives and terminal phase

- Status: supported
- Observable state: HUD Lives, Player motion/freeze and termination.
- Action or action sequence: natural play.
- Prediction: Lives starts at 2 reserve icons, drops to 1 then 0; a third collision at zero reserves ends after a non-scoring death animation.
- Horizons: tens to hundreds of decisions.
- Scope and known exclusions: animation duration varies and Player may remain visible/frozen.
- Evidence: all complete final-policy histories.
- Counterexamples: Lives=0 is not terminal because one active life remains.
- Validation: sixteen unused/protected natural episodes show the sequence.
- Confidence and next falsification: high; test whether 10,000 points increments reserves.
- Policy dependency: clear motion memory after a reserve decrement and wait through animation.
