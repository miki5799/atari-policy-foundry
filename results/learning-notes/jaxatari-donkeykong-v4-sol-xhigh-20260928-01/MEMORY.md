# Run memory

- Final `policy.py` is a standard-library-only object controller (14.9 KB),
  SHA-256 `cea7525694c49256652168b26906a3e9d1244a45a85b811af0a5beb07ecc9abf`.
- It alternates a seven-stage ramp route with a four-row rivet serpent, jumps
  permanent rivet gaps, times fireballs from public one-step velocity, waits out
  the hammer, and keeps all memory on the Policy instance.
- Key robustness fixes: x=90 refuge before the upper ramp ladder; five-frame
  observable ladder-stall recovery; FIRE retries for sticky-swallowed rivet
  jumps; third-board row-2 phase gate plus stationary fireball pass.
- Predeclared prediction test: three unused sticky continuations, horizons 1/9,
  all discrete predictions correct; player-y error 1 pixel.
- Exact final policy: model-validation-2 returns 27,500/21,400/27,100/27,300;
  promotion returns 27,000/29,300/27,100/11,400 and
  28,900/27,600/25,800/29,000. Combined promotion mean 25,762.5.
- Best construction return: 36,800 on seed 0. Main unresolved tail risk is
  sticky-sensitive late fireball and ladder collision timing; no extra life was
  observed.
