# v4.1.4 results — 16 September 2026

Both learners exited normally and all 20 final episodes per game reached natural
termination. No censored final episodes or evaluation errors. No new gameplay was
executed for this readout; existing final panels are now recorded as consumed.

| Game | v4.1.2 mean / HNS | v4.1.3 mean / HNS | v4.1.4 mean / HNS |
|---|---|---|---|
| seaquest | 10163 / 24.04% | 11156.5 / 26.41% | 2484.5 / 5.75% |
| frostbite | 7041.5 / 163.40% | 3736 / 85.98% | 7292 / 169.27% |

HNS = 100*(return-random)/(human-random). References: Frostbite 65.2/4334.7;
Seaquest 68.4/42054.7. Single learning replicate per version, different final seeds;
Frostbite v4.1.2/.3 retain old development folds. Seaquest comparison uses the
successful attempt-02 predecessors, with earlier failed attempts still preserved.

Frostbite: learning about 39.7 minutes, 821316 frames, 178684 frames unused.
Seaquest: learning about 18.7 minutes, 809328 frames, 190672 frames unused.
Both chose to stop early; neither exhausted the time or frame allowance. Their STOP
notes cite deteriorating tested alternatives / diminishing expected benefit, not a
technical inability to continue. This does not prove additional learning would help.

Evidence of the intended mechanism is limited. Seaquest executed
hypothesis_experiment.py successfully and stored orientation_case.json with one
forecast violation. Its proposed stale-facing death mechanism was contradicted;
the local reward ordering was supported. Frostbite's notes describe checkpoint
experiments and conditional waiting, with mixed transfer, but the completed command
records examined contain no direct calls to test_hypotheses/find_disagreement/
run_hypothesis_cases. No direct find_disagreement or run_hypothesis_cases invocation
was found in either run's checked commands; this is an execution-log observation,
not proof that no semantically similar handwritten experiment occurred.

Frostbite modestly exceeds its v4.1.2 predecessor; Seaquest is substantially worse.
These results do not establish a general improvement from the new scaffold or a
causal explanation of the Seaquest regression. Repeated local experiments and broad
adaptive evaluation did not automatically yield stronger global strategy exploration.
Sources: raw result.json/status.json, frozen MEMORY.md/STOP.json and learner command
records. Full result references and numerical summaries: results.json.
