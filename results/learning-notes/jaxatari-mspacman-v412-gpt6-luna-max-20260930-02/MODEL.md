# Predictive model

## Validation summary

The tested model uses public player and ghost centers plus one previous observation. Candidate actions assume four player pixels per decision and extrapolate each ghost by its last observed displacement, clipped to four pixels per axis. This is a short local estimate, not a ghost-target model.

On seed 0, the natural danger arrival at decision 68 began with player (58,82) and the nearest dangerous ghost at (57,60). Before branching, the four fixed directions were ranked by predicted minimum Chebyshev separation over four decisions: UP 5, RIGHT 14, LEFT 17, DOWN 24. Observed minima were 3, 6, 10, and 21. All six pairwise rankings matched; predicted magnitudes were optimistic. The selected direction DOWN had zero observed regret among the four tested alternatives on this arrival.

Three recorded danger arrivals from seeds 0, 1, and 2 were also tested with run_cases. The selected controller passed the 8-step survival predicate and 4-step handoff on all three. The pellet-only baseline lost a life within 2 or 3 steps. These arrivals are local, prefix-conditioned tests; the paired whole-episode development results are reported in LEARNING_REPORT.md.

## Entries

### GHOST-GAP-1 — short-horizon ghost avoidance

- Status: supported for local action ranking; return mechanism not isolated
- Observable state: current player center, normal or white ghost centers, and their centers from the preceding policy observation
- Action or action sequence: choose among the four cardinal directions for the next three decisions while keeping the requested direction fixed for scoring
- Prediction: actions with larger predicted minimum Chebyshev separation from dangerous ghosts are safer over the next few decisions
- Horizons: 3 decisions in the policy risk score; a separate four-decision branch test ranked the same alternatives
- Scope and exclusions: 1 verified natural branch for action ranking plus 3 repair arrivals; no prediction for ghost path turns, new maze layout, or long-term survival
- Evidence: decision_test.json, repair_cases.json, repair_results.json
- Counterexamples: seed 2 whole-episode return was 290 under the selected policy versus 500 for the baseline; it died at decision 251 after a close same-corridor chase. Local survival success does not guarantee a higher complete return.
- Validation: 6 of 6 action-pair rankings correct on the seed 0 branch; local repair outcomes better on all 3 arrivals; selected policy won 23 of 24 paired complete development episodes
- Confidence and next falsification: useful local signal, limited calibration; test at multiple natural arrival points with different headings and ghost approach directions
- Policy dependency: the late-decision escape correction in policy.py

### GHOST-GAP-2 — longer linear forecast

- Status: rejected
- Observable state: same as GHOST-GAP-1
- Action or action sequence: extend the constant-velocity risk simulation from 3 to 8 decisions
- Prediction: earlier turns would prevent close chases without materially disrupting pellet collection
- Horizons: 8 decisions
- Scope and exclusions: matched full episodes on seeds 2, 4, 7, and 10
- Evidence: evaluation job ba904b92cf9d04e442e0c195cd0d9f74; policy SHA-256 aef0e9d9bd5956c958cc8dc129d5b75832a463d6dc47cbbf2a264eed21f2eac6
- Counterexamples: returns were 370, 1180, 660, and 460 versus incumbent returns 290, 2730, 3780, and 800
- Validation: 1 improvement and 3 regressions; mean paired return delta -1,232.5
- Confidence and next falsification: reject this horizon; a longer model needs ghost turning or maze-path predictions, not only constant velocity
- Policy dependency: none; not included in policy.py
