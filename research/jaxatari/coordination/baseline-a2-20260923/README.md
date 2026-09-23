# Baseline-A2 prepared — 23 September 2026

Implementation branch jaxatari-baseline-A2, frozen commit
1116e2ab21245b76f56e0c519985a0cc638f4106, parent baseline-A b53e682.
Read-only public trajectory retrieval restored for interactive episodes and all
development evaluation folds. Checkpoint/restore and method helpers remain
unavailable. Prompt, budgets, dynamics, validation and submission unchanged.

Ms. Pac-Man: GPT-5.6-Sol/xhigh; Frostbite: GPT-5.6-Sol/high.
Each gets 7200 seconds and 1,000,000 learning frames. Fresh final panels
100000040–100000059 and 100000060–100000079 reserved in the shared registry.
Both sanitized six-file capsules and manifests verified. No inherited policy.
No learner or supervisor started, zero frames, panels reserved-unused.

prepared.json records exact run roots, pinned source and supervisor commands.
Launch those commands from their source directory detached, logging to each
run's supervisor.log. Do not rerun prepare --start on these reserved IDs.
The supervisor performs the actual runtime/isolation preflight before learning.
Six targeted synthetic interface/export tests passed (0.069 s); no full suite
or fresh runtime preflight was performed. Existing baseline-A runs unchanged.
