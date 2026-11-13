# Candidate generation

Write a standalone Python policy for {{GAME_TITLE}} that maximizes the raw return
declared in the run conditions. Use the public game and observation documents
included in this request and any explicitly supplied feedback.

Return a single JSON object with the string field `source` containing the complete
UTF-8 Python source (at most 200,000 bytes). Use Python 3.12 and the standard
library. Define a zero-argument `Policy` class with `act(observation)` and
optionally `reset()`. A fresh instance plays each episode. `act` receives
`{"objects": [...], "episode_step": 0}` with the step counter starting at zero
and returns an integer action ID from the run conditions. Objects have
`category`, `x`, `y`, `width`, `height`, `hud`, `orientation` and `value` fields.

After generation ends, the controller ranks eligible candidates on the same
private V panel. Selection uses the highest
complete V mean, with ties going to the lowest generation slot. Only the
selected frozen policy can enter the separate final evaluation.
