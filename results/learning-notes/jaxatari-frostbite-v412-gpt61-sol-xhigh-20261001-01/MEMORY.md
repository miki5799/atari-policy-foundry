# Frostbite development notes

Public semantic experiments only, seeds 0–23. Returns below are adaptive development data.

* Jumping downward reaches ground y=84,109,134,159 in about eight decisions per row; shore y=56. Midair y is not the ground row.
* White landing gives 10 points at level one and one IglooProgress. All four rows blue reset the rows white. IglooProgress caps at 16.
* UP on shore at x=119 or 123 enters the completed igloo. x=127 and 131 do not. Entry animates player upwards, then player disappears, progress counts down with points, temperature counts down with points, and a new level starts at (64,56), temperature45.
* Source-level baseline v1 (fixed jump clock, x130 entrance) scored160 on seeds0,1, both complete. v2 (hazard costs, row1–4 sweep but threshold32) scored160 and failed; retained v1.
* v3 fixes threshold16 and entrance120–124, uses observation jump-phase tracking, expanded landing corridors and projected hazards. Complete returns seeds0..5:3260,5980,5380,5370,5580,4960. Retained as current policy after matched improvement on0,1 and broader complete episodes.
* Local cases: completed shore recipe passes for v3, baseline unknown. Row4 exit gap case still fails v3 after two progress points; baseline also fails. Recipes in cases.json, test functions in case_tests_v1.py, reports in repairs_candidate_v3.jsonl.
* Failures often arise when no target ice is reachable: landing() returned current x and launched into water. Additional failures are caused by lack of exit reachability from a chosen landing. Small floes (width12) appear on level2, and speed changes; ignoring width<20 prevented velocity updates.
* Bears appear later and can intercept the shore traverse. Not yet repaired.
* entry_decisions.json rejected the original x131/right-entry hypothesis. entry_location_decisions.json narrowed the position; alternatives with overlapping predictions are explicitly unknown. jump_decisions.json shows UPLEFT can reach white row3 from x93,row4 whereas UP/UPRIGHT land in water. Waiting after landing lets geese catch the player; local reward alone is insufficient.
