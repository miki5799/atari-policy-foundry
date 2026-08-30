# Persistent experiment memory

## Current promoted artifact

- `policies/lane_planner.py` (clone-free; passes `audit_artifact`).
- Superseded incumbents: `policies/diagnostic_repair.py` (previous promoted
  artifact), `policies/temporal_baseline.py`, `policies/snapshot_baseline.py`,
  `policies/distilled.py`.
- Shape: an explicit Seaquest geometry model + a breadth-first reachability
  safety search over the 4px movement grid + a cargo/oxygen goal machine.
  It replaces the supplied temporal layer's velocity estimates with its own
  category-aware motion model.

## Game mechanics established by probe and complete trace

- Player box 16x11, moves exactly 4px/decision in x and/or y; x clamped to
  [21,134], y to 46+4k with 141 the floor and 46 the surface.
- Enemy lanes y = 69, 93, 117, 141. Submarine/Diver 8x11 on the lane, Shark
  8x7 oscillating +-4 around it, EnemyMissile 6x4 at lane+4 moving 4-5px/step
  (as fast as the player, so evasion must be vertical).
- Player torpedo is emitted at y = player_y + 7, travels ~20px/step, one in
  flight at a time.
- Contact is an inclusive AABB overlap and is fatal. The explosion freezes the
  world for ~8-14 decisions and the player sprite persists through it, so any
  rollout-based death test needs >= 18 steps.
- Oxygen: 64 units, one unit per 8 decisions underwater, frozen at y=46.
- Surfacing is a restock and always freezes the sub: refill runs at 2
  units/step. With 6 divers it first converts every oxygen unit to points
  (20 pts/unit on delivery 1, +10 per later delivery) then hands off six
  divers (4 steps each, 50 pts each on delivery 1, +50 per later delivery).
  With 1-5 divers it costs one diver. With 0 divers it is fatal unless the
  tank is already full. Delivery dominates the score; kills are 20-90.
- SurfaceSubmarine patrols y=45 from the second delivery on, ~1px/step
  right-to-left, wrapping near x=160. Its reported 8x11 box overstates the
  lethal rows: clone probes put them at player y <= 51, so it is modelled 6
  tall.

## Commands and seeds

- Tests: `.venv/bin/python -m pytest -q seaquest_experiment/tests`.
- Search/tuning panel: seeds 10-19 plus the diagnostic panel 0-4 (15 episodes).
- Held-out panel (precommitted, untouched): 1000-1019 from `protocol.json`.
  The old 100-119 panel is burned: it was inspected in the previous run.
- Fast panel run: `.venv/bin/python tools/sweep.py --policy
  policies/lane_planner.py --seeds 0,1,2,3,4,10,11,12,13,14,15,16,17,18,19
  --grid '[{}]'` (module constants can be overridden per cell).
- Diagnosis: `tools/counterfactual_death.py` (is a death escapable, and from
  how far back), `tools/safety_audit.py` (policy safety prediction vs cloned
  ground truth per primitive), `tools/show_death.py` (raw frames into a death),
  `tools/death_stats.py`, `tools/predict_error.py`, `tools/probe_*.py`.

## Decisive counterexamples and repairs (search-panel IQM)

1. Incumbent `diagnostic_repair` died 4x per episode and converted almost no
   divers: 733 IQM on seeds 10-19.
2. Geometry + safety filter + delivery goal machine: 733 -> 6953.
3. Surfacing modelled as an oxygen restock charged in divers: -> 9052.
4. Cloned per-primitive audit showed the hold-direction safety model calling
   everything unsafe while 2-3 primitives survived; grid reachability search:
   -> 13408.
5. Patrol box shrunk to its probed lethal rows, and the doomed set ordered by
   box separation instead of goal progress: -> 17872.
6. Horizon 5 -> 7: -> 22455.
7. Delivery column chosen from the patrol's sweep: -> 23978.
8. Own category-aware motion model (measured p90 4-step error 10px on enemy
   torpedoes, 6.5px vertical on sharks): -> 31057.
   On the 15-seed panel the remaining steps read: 26726 ->
9. Patrol-window gate on every restock: -> 30017.
10. Ascent onto y=46 gated on actually wanting the restock (the planner was
    drifting onto the surface while dodging, spending a diver and freezing
    itself in the patrol's path): -> 63727 IQM, 60770 median, 161 deliveries.

## Rejected hypotheses

- Escape-count bonus on top of the hold-direction safety model: IQM 4037.
- Raising the wall-proximity penalty from 8 to 30/80: IQM 14227.
- Waiting below the patrol band before a *delivery* only (before the restock
  gate existed): IQM 20732/19353 vs 23978.
- Horizon sweeps 4-12 are flat within noise once the horizon is >= 6.
- Seed panels are highly correlated: the ALE game is deterministic and only
  the sticky-action RNG differs, so per-seed returns swing 7k-116k and small
  parameter effects are not measurable at n=15. Prefer mechanism evidence.

## Next step

Re-audit deaths under the current artifact; the shallow band (y <= 58) still
holds about half of them. Then freeze and run the untouched 1000-1019 panel.
