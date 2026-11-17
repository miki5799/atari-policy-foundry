# O09: independent review of the selected No-Cache decision

The corrected `harness-no-trajectory-cache.1` contract meets O09 in its declared
interpretation/accounting scope. This is **O09 scoped verified as a decision**,
not an implemented cache, a global determinism proof or a learner comparison.
The reviewed Root contract bytes and all reference hashes are recorded in
`REVIEW.json`; no Root file was edited by this reviewer.

The development plan O09:167–171 asks for an explicit treatment of reproduction,
start variation and independent learners, with versioned access/accounting
changes. It explicitly makes artificial randomness and any particular cache
method optional. Requiring complete RNG/policy determinism plus cache/broker
integration would incorrectly turn the unselected cache primitive into an O09
acceptance condition.

The selected contract separates those three units, leaves Foundation folds and
candidate selection unchanged, executes ordinary new episode requests, and
does not add trajectory/return reuse or search-budget credit. Same-ID durable
receipt delivery is correctly distinguished from a new episode/cache hit.
The six listed source hashes were independently recomputed from Foundation
Git commit `1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc`; all match. Both relative
finite-evidence paths and the cited plan, study, historical Kangaroo protocol
and optional cache source exist and were read.

One review correction was required and incorporated before these final input
hashes: the original wording about charging actual frames could imply stronger
equality/refund guarantees than the accepted ledger. The contract now preserves
ordinary reserve/settlement, conservative original charge on failure/uncertain
effects, separate observed/completed/public/uncertain dimensions, and explicitly
denies a guaranteed refund or lossless remaining budget. This matches the
Foundation settlement source, including its failed-reservation path.

The existing study uses learners/blocks as comparison units. Kangaroo's twelve
finite identical-action cases do not establish global determinism or cache
eligibility. Seaquest's two-start public divergence from decision103 belongs to
its separate old repair family; the shared earlier shark configuration is not
two independent threat examples. Historical panels, costs, retrospective
decisions and reservations retain their scope. No remaining concrete O09 gap
was found in this selected decision. Future optional cache adoption, O07 game
variation, exact study freeze and independent learners remain separate work.

This review performed only source/metadata reads:0 runtime imports, processes,
native gameframes, model/provider calls, authentication inspections/imports or
authoritative reservations.
