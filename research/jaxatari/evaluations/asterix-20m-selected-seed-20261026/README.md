# Asterix selected-seed 20M-frame evaluation

User requested one strong seed, up to 20,000,000 native frames per episode.
Seed 850019 was selected because it scored the highest original 800K-frame
return (4,563,000). This is deliberate consumed-seed reuse, not a fresh panel.

The original frozen policy 5b790ceb…735a30 is unchanged. The exact original
scaffold-v2 runtime, projector, policy isolation and final-episode function are
reused; repeat 4, sticky probability 0.25, original seed mapping, no startup NOOPs.
The decision guard is extended to 5,000,000 decisions. Natural game over ends
the episode early. No learning, policy selection, or new-seed allocation.

Python has changed from 3.12.13 to 3.12.14; all original dependency versions
match. Shared original-like sprites replaced alternative sprites on 8 September.
The current source, sprite, package and interpreter identities are frozen before
execution and checked afterward. The same episode must reproduce its original
4,563,000 return at 800,000 native frames before continuing. This check supports
trajectory compatibility at that checkpoint; it is not a full runtime identity
or ALE equivalence claim. The original run and its results are unchanged.

Private evidence: `.runs/_diagnostics/asterix-20m-selected-seed-20261026/`.
`status.json` records lifecycle; `episode.json` updates every 1,000 decisions;
`progress.jsonl` records 10,000-decision milestones; `result.json` records the
terminal outcome. No full observation history or gameplay video is recorded.

The retained original interpreter is absent, so this explicitly declared
supplemental replay does not silently resume the historical supervisor. The
small local wrapper invokes the hash-verified original final-episode function.

## Original horizon reproduced

The running episode reproduced exactly 4,563,000 at 800,000 native frames
(200,000 decisions), recorded at 16:55:50 UTC. It then continued beyond the
original guard: the observed 864,000-frame score was 4,922,500. See
`REFERENCE_CHECKPOINT.json`; this remains one selected seed, not a new panel.
