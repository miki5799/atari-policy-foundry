# Model tests

These claims use public observations and own history; sprite colors do not expose
identity, modes or timers. All arrivals are adaptive development data.

| Claim | Predeclared multiple-action test | Finding and policy dependence |
|---|---|---|
| Blocked turns continue movement; action phase matters. | `turn_decision_test*.json`, `turn_setup_decision_test.json`; `respawn_turn_decision_test.json` | Naive diagonal/setup rankings failed. At respawn, RIGHT,LEFT,DOWN utility 10 beats repeated LEFT,RIGHT 0. Final uses short turn buffering; broader reversal-memory variants rejected. |
| Tunnels wrap horizontally. | `wrap_decision_test.json`: RIGHT 4 −2 versus alternating RIGHT/LEFT −14. `new_tunnel_decision_test.json`: RIGHT 4 −7 versus LEFT 4 −25. | Both negative circular-distance rankings correct. Final uses modulo edges and wrap-corrected turn signs; clipped sprite centers remain approximate. |
| Route travel increases ghost risk. | `interception_decision_test.json`: DOWN 12 utility 40, UP 12 −970, LEFT 12 10. Utility reward minus1,000 per lost life. | DOWN above UP correctly predicted; LEFT declared uncertain. Final uses graph-distance potential with elapsed travel, not a calibrated collision probability. |
| A colored ghost near the chamber top can approach the exit soon. | `emergence_motion_test.json`, natural v22 seed 3 decision 269: UP 2 separation predicted 33–37, observed 33; DOWN 2 predicted 47–51, observed 49. | Local ranking supported. v52 projects danger at graph cell nearest(80,58), delayed by public y-distance. Episodic causal attribution remains uncertain. |
| Immediate WhiteGhost pursuit yields more reward than moving away. | `flash_capture_decision_test.json`: DOWN 8 predicted 200–1,620; UP 8 predicted 0–40; both observed 1,600. | Ranking rejected. DOWN captures earlier, UP eventually captures after wall stop. Final targets BlueGhost only; timer/white alternatives not promoted. |
| Outer tunnel waiting is safer than going inward when surrounded. | `portal_safety_seed0.json`, `portal_safety_seed2.json`: alternating RIGHT/LEFT 64 utility 0 versus inward −970/−990 and −980/−1,000. | Correct outer-versus-interior ordering at two arrivals. Universal exclusion of ghosts unproved. Tunnel-specific policies failed episodic comparison, so final has no special waiting. |

Two-pixel navigation and radius-five wall clearance are inferred approximations.
Saved reports retain predictions fixed before branch execution, public histories
and wrong rankings. They are not held-out validation or proof of native dynamics.
