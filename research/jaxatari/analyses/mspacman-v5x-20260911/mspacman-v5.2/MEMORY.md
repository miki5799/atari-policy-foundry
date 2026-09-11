## Selected policy

`policy.py` is the frozen promoted candidate. It uses only the public object
observation and instance memory. It builds a conservative free-space mask from
visible walls, plans toward exact reachable pellet centers, learns blocked
movement edges from stationary outcomes, reverses early from a live ghost in
the current corridor, chases blue/flashing-white ghosts, and (after the first
frightened phase) preferentially routes toward visible power pellets.

## Evidence

- Development seeds 0..15, final selected settings: mean raw return 2566.25,
  range 600..5270; every episode ended by natural game-over.
- Protected promotion panel (seeds 16..23): mean 1610.0, range 1010..2690;
  every episode ended by natural game-over.
- Promotion was consumed once and is no longer available.
- Fixed four-frame actions and natural no-op variation were included in every
  evaluation. No episode result above is censored by a decision guard.

## Findings that affected decisions

- Treating all semantic wall rectangles as exact collision geometry creates
  false goals. Exact pellet centers inside the conservative mask are useful;
  snapping excluded pellets to wall edges is harmful.
- Recording a blocked edge when a requested direction yields no movement
  removes long stalls and lets later lives reuse navigational knowledge.
- Deliberate pursuit of edible ghosts substantially raises expected return;
  including flashing-white ghosts improved the 16-seed development mean.
- Prioritizing visible power pellets before any frightened phase is observed
  is harmful. Doing so only after the first frightened phase opens repeatable
  energizer/ghost scoring loops.
- Persistent memory of blinking power-pellet locations was screened and
  rejected: it overcommitted to bad routes despite one high outlier.
- A 48-pixel, same-corridor early reversal screened slightly better than a
  40-pixel reversal. Filtering that reversal by estimated ghost closing speed
  was worse.
