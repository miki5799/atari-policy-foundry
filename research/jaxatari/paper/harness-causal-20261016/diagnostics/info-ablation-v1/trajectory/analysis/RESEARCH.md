# King Kong policy development

The submitted artifact is `policy.py`. It contains no imports and uses only
observations and bounded instance state. Its SHA256 is
`163b57c24d40d793c6b0320fb333eefb61e8ed4977636eaa37cb187378dda2ab`.

All three permitted evaluation attempts completed and their results were
collected synchronously. No interactive environment operations were used.

| Panel | Episodes | Native frames | Mean raw return |
|---|---:|---:|---:|
| Exploration | 2 | 12,662 | 0.00 |
| Validation A | 4 | 36,056 | 468.75 |
| Validation B | 4 | 37,390 | 493.75 |
| Total | 10 | 86,108 | |

Results and public histories are saved in the capsule. The policies evaluated
in these panels are preserved in `policy_exploration.py`,
`policy_validation_a.py`, and `policy_validation_b.py` respectively.

The final policy differs from the validation B policy. No further game rollout
was requested after the three permitted attempts were consumed. Its performance
has therefore not been measured in a live rollout.

Final changes based on recorded public trajectories:

- Let native jumps continue under NOOP. A recorded jump under NOOP continued
  left, whereas directional input during other jumps drove them right.
- Time jumps from relative bomb motion, including faster bombs after a rescue.
  Avoid initiating jumps whose projected landing lies in a platform gap.
- Retain a retreat direction while making room for a safe jump.
- Match bombs individually between observations and learn their rolling speed.
- Wait on the current side of an unsafe ladder instead of crossing underneath
  the approaching bomb to reach a fixed waiting point.
- Determine whether jumping works on the upper walkway. If it does not, compare
  the route to the final ladder with a retreat down the right ladder.
- Continue the final climb through the roof transition.

The final source was compiled, checked for its no-argument constructor and
single-observation `act` interface, and replayed over all 21,528 recorded public
decision observations. Every returned action was a Python integer in 0..17.
The replay took about 1.9 seconds in total; the largest observed `act` duration
was below 0.001 seconds. This checks interface and execution behavior on those
observations; it does not establish the return of the revised policy.

No asynchronous evaluation jobs remain outstanding. The final operation is the
held finish handshake specified in RUN.md and TOOLS.md.
