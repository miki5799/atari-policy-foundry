# Measured public model and remaining uncertainty

The final controller uses visible floor geometry, direction and action memory,
observed landing positions, and one-step matching of category/position boxes.
There are no stable object IDs. A same-category nearest-position match estimates
horizontal bomb speed; invalid or implausible matches do not drive delays.

The contact estimate is (player visible x - bomb visible x - 4) / observed speed
for right-moving same-floor bombs. If contact is 9..17 decisions away while the
player is on the ground, NOOP postpones the next jump. Otherwise it keeps FIRE.
This is a calibrated heuristic, not a collision oracle. Geometry remains an
approximation, and matching can confuse nearby bombs.

Predeclared ranking tests are saved in ladder_decisions.json,
branch_decisions.json, jump_direction_decisions.json and edge_decisions.json.
The initial alignment, steering and direct-under-ladder waiting hypotheses were
partly or wholly falsified. At the saved edge arrival, continuous jumping had
utility -975, a four-decision delay 150, and a seven-decision delay 25, where the
declared utility subtracts 1000 for an observed death. The predicted tie between
the delayed alternatives was wrong, though its chosen delay had zero observed
regret among these alternatives. This is a local result, not long-term regret.

Alternative mechanisms remain plausible: delays can alter later jump phases and
which magic bombs are intercepted; magic jumps lift and change landing timing;
upper-floor bombs can enter a lower floor before visible descent completes.
The whole-episode gains do not establish one exclusive cause. More detailed
tracking, active magic-bomb pursuit, safe rescue timing, and rare upper-floor
arrivals would need new paired complete-episode validation before promotion.

A second natural arrival distinguishes action commitment: the final policy
fails when conditioned on the incumbent's already-started jump at decision 532,
but passes from decision 531, before the next FIRE. Declared utility rankings
at the earlier arrival match all pairs. This reinforces why observation-prefix
conditioning is not proof that a candidate naturally reaches the exact case.
