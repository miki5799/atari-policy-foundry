# Seaquest checkpoint candidate audit — read-only

Main routing was reread before this separate documentation continuation; the
scripted game-checkpoint worktree and historical evidence are untouched here.
Only candidates100001803 (paired exploration),100001804/805 (unused protected
folds) are checked. Source adapts the existing f852298 current-ref/local-metadata
audit; the preexisting registry+lock are opened read-only under LOCK_SH. No
initialization, reservation, runtime/JAX import, auth/model/session stream read,
installation update or gameframe. Retained original Seaquest/Asterix heads,
refs/public game metadata and newer Mirror reservations/results are included.
Numbers in target declarations/drafts/pointers are distinct from actual use.
This is finite evidence, not global freshness or an allocation authorization.
Root must recheck atomically under EX/CAS before allocation. Root's KingKong
terminal documentation can advance during the snapshot; both Main endpoints
and committed ledger hashes are recorded rather than silently reconciled.
