# Retained findings

Final entry: `policy.py`, byte-identical to `candidate_v52.py`. Frozen hash:
`787ef8f62577354ef00a28ebdd3ab7d10779ddf4890329008e4de20d93853565`.
All information came from GAME.md and public capsule observations/experiments.
Seeds 0–23 are adaptive development data; hidden final seeds were inaccessible.

Matched isolated episodes on all 24 seeds, with guard 30,000, all ended in native
game-over. Mean returns: baseline v1 1,799.58; previous winner v22 6,638.33;
selected v52 6,960.42. Final versus v22:6 gains,2 losses,16 ties,0 incomplete.
Seed13 regresses 12,380 to 6,480; seed 12 improves 3,700 to 10,610. VALIDATION.json
retains every return, source hash, guard, job and public history reference.

Five observed pellet refills support five maze completions across four episodes:
seed 3 twice,11/12/17 once each. Deepest arrival is a third maze. Detection rule
and events: MAZE_PROGRESS.json.

- Initial observations include 236 ordinary pellets, but 150 lie on the inferred
  traversable graph. Wall geometry is an approximation, not native collision data.
- Blocked turns preserve movement, and four-frame decisions skip junctions.
  Buffering turns helped. Naive diagonal/setup predictions also failed.
- v3's wrap-sign bug caused thousands of quiet tunnel actions. Its cancelled
  evaluation was not a victory. Wrap fixes passed rankings at two arrivals.
- Elapsed route distance in ghost penalties helped unevenly. Energizer priority
  under nearby danger gave the durable v22 gain and repaired the off-center case.
- Short chamber-exit motion predictions were correct; v52 improves episodic mean.
  Causality is unresolved: routes, randomness and memory during pauses may contribute.
- Reversal setup fixes a local oscillation, but memory variants lose on broader
  episodes despite high four-seed means.
- A WhiteGhost contrast captured 1,600 under both alternatives, contradicting its
  declared reward ranking. Timer/WhiteGhost variants did not improve full return.
- Outer tunnel waiting won two local survival contrasts. Tunnel-specific danger
  and active waiting policies nevertheless reduced complete-episode return.
- Directional danger, hard gates, multi-food planning, alternate power thresholds
  and clustered-blue-ghost targets did not beat the winner on tested cohorts.

`repair_cases.json` and `repair_tests_v1.py` retain five executable versioned
cases. Final paired report `repair_candidate_v22_vs_candidate_v52.jsonl` has
five passes for each policy, zero unknown/setup mismatch. Prefix-conditioned
memory does not prove natural reachability; full episodes provide separate evidence.
Failed sources and prediction reports remain. Later mazes, frightened expiry and
longer capture planning remain headroom. STOP.json records the stopping rationale.
