# Policy coding rubric

You code Python Atari policies written by language models. Read-only task: do not
run games, do not modify anything outside your output file.

Inputs:
- Policies: .runs/<game>/<run>/private/frozen/policy.py, copied as <game>__<model>__<arm>__<run>.py
  (model `sol` = GPT-6.1-sol xhigh, `ds` = DeepSeek-v4.1-flash xhigh, `glm-5.3`).
  Arm `l0` = one reply written from the manual and schema alone, no interaction, no tests.
  Other arms (l1, b, c, d) learned with feedback.
- index.json in the same folder: per policy its evaluation (mean/min/max return over
  20 fresh starts, mean native frames per episode, outcomes). Empty evaluations = not yet evaluated.
- Game manual and observation schema: configs/games/<game>/GAME.md and SCHEMA.md.
  The policy contract: `act(observation)` gets a dict with `objects` (rows with category, x, y, w, h,
  hud flag, value, orientation) and `episode_step`; it returns an action index 0..17 (ALE order:
  0 NOOP, 1 FIRE, 2 UP, 3 RIGHT, 4 LEFT, 5 DOWN, 6 UPRIGHT, 7 UPLEFT, 8 DOWNRIGHT, 9 DOWNLEFT,
  10 UPFIRE, 11 RIGHTFIRE, 12 LEFTFIRE, 13 DOWNFIRE, 14-17 diagonal+FIRE). Check a game's
  `game.json` action mapping in the same folder if relevant. `reset()` is called per episode.

For each policy, record:

1. `mechanisms`: every one that is actually used in action selection (not dead code):
   conditional_rules, finite_state_machine, graph_search (BFS/Dijkstra/A*; name it),
   forward_simulation (predicting object or own motion ahead), threat_or_utility_scoring
   (potential fields, weighted scores over candidate actions), persistent_memory
   (anything carried across steps beyond the current observation, say what),
   online_parameter_estimation, hierarchical_subpolicies (distinct routines selected by
   a higher-level choice), open_loop_script (fixed action sequences).
2. `adaptation_level`: the HIGHEST level with real evidence, being strict:
   - none: purely reactive on the current observation.
   - memory: stores past values (positions, counters, visited flags) without estimating hidden quantities.
   - state_estimation: infers a hidden instantaneous quantity (velocity from consecutive frames, ghost direction).
   - system_identification: fits a persistent dynamics/rule parameter from observations over time
     (e.g. learned paddle speed, ball speed scale, gravity, jump length) that changes later behaviour.
   - online_learning: changes its action-selection strategy from observed outcomes or rewards
     (e.g. blacklists a route after dying there, raises a margin after a collision, bandit over tactics).
   Give `adaptation_evidence`: file line numbers and a one-line quote. Cross-episode state
   that reset() wipes does not count beyond the episode.
3. `grounding`:
   - `schema_mismatches`: categories, HUD names, keys, coordinate conventions or value meanings the
     policy assumes that SCHEMA.md contradicts or does not provide (quote both sides briefly).
   - `prior_constants`: hard-coded numbers taken from prior knowledge of the game rather than the
     schema (screen positions, sprite sizes, row y-values, speeds); say whether SCHEMA.md supports them.
   - `action_assumptions`: what it assumes actions do that may be wrong (e.g. FIRE to start, jump arcs, DOWN = hyperspace).
4. `likely_failure`: given the evaluation (score, episode length), the most probable reason it
   performs as it does, citing code. Mark as hypothesis.
5. `character`: one sentence.

Output: write a JSON list (one object per policy, with `file` plus the fields above) to your
assigned output path, then reply with at most 250 words: per game, the contrast between sol
and ds (and glm) policies in mechanisms, adaptation level and grounding, and anything surprising.
Be concrete and evidential; do not speculate beyond the code.
