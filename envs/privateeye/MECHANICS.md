# Mechanics: privateeye

> **Imported state.** The frozen policy solved five major case transitions but
> timed out while carrying Le Fiend. Its route program is intentionally labelled
> grounded.

## Task state

- **rule**: visible carried-item objects and large score deltas identify case phase without RAM
  - id: task.public-phase
  - evidence: trace
  - confidence: high
  - source: six frozen complete episodes
- **rule**: the observed major transition deltas occurred at approximately 5k, 10k, 15k, 20k and 25k
  - id: score.major-transitions
  - evidence: statistical
  - confidence: high
  - scope: default ALE case used by the historical run
  - source: search and held-out traces
- **rule**: the useful phase order was Gun acquisition, Gun return, Money_Bag acquisition, Money_Bag return and Le Fiend acquisition
  - id: task.case-prefix
  - evidence: statistical
  - confidence: high
  - scope: default ALE case
  - source: all six frozen episodes

## Navigation and hazards

- **rule**: jumping when a named visible road hazard is geometrically near prevents many collisions
  - id: safety.hazard-jump
  - evidence: trace
  - confidence: high
  - source: object-geometry baseline reaching the Gun
- **rule**: Badguy_Head is a public telegraph for an incoming Knife and should be treated as a hazard
  - id: safety.knife-telegraph
  - evidence: trace
  - confidence: high
  - source: first repeated Money_Bag loss
- **rule**: sixteen recent horizontal observations were enough to detect the useful stall; thirty-two lost the Money_Bag capability
  - id: control.stall-window
  - evidence: statistical
  - confidence: medium
  - scope: grounded case-one policy
  - source: historical threshold comparison
- **rule**: passage traversal is a closed-loop skill with visible alignment and cooldown termination
  - id: control.passage-skill
  - evidence: trace
  - confidence: high
  - source: historical phase machine
- **rule**: after the Money_Bag return, the useful passage-choice program was skip, enter, enter, enter while moving left
  - id: route.post-bag
  - evidence: statistical
  - confidence: medium
  - scope: default case and grounded route
  - source: bounded skill-program search

## Extraction caveats

- **rule**: the artifact used no scene id, map, seed, RGB, RAM or clone state
  - id: extract.public-only
  - evidence: trace
  - confidence: high
  - source: frozen artifact audit

## Open questions

- Find the public route from carrying Le Fiend to police headquarters and case
  closure; the historical policy retained him safely until timeout.
