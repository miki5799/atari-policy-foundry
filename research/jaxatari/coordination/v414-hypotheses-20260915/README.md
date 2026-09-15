# v4.1.4 hypothesis experiments — 15 September 2026

One fresh Seaquest and one fresh Frostbite learner, Sol/xhigh, 7200s/1M frames.
Source is v4.1.2 plus executable hypothesis tests, bounded disagreement search
from natural arrivals/checkpoints, and replayable model experiments. Same public
access, controls, development pool, isolated policy execution and hidden finale.
Current implementation: jaxatari-scaffold-v4.1.4; V4_1_4.md on that branch.
39 tests and six real sandboxed exports passed; no diagnostic game frames needed:
Seaquest runtime/projection reused byte-for-byte, original binding proof retained.

Freshness review and reservations are committed before dispatch. launch-plan.json
pins exact worktree heads, configs, source and capsule manifests. dispatch.py is
reused from the existing launcher and prevents duplicate starts. No historical
learner findings/code transferred. No extra worker agent or global selection gate.

Source snapshots are declared provenance, not proof of runtime model use. Search
is bounded; no found counterexample is not a correctness result. This pair tests
the combined protocol and does not isolate its individual effects. Concurrent CPU
contention remains a limitation; report all scores with the established HNS values.
