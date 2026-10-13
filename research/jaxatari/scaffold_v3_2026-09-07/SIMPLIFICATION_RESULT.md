> Kopie von `jaxatari-scaffold-v3@d5c586a:research/jaxatari/scaffolds/simplification_checks/RESULT.md`. Relative Evidenzpfade beziehen sich auf diesen Branch und dieses Verzeichnis.

# Scaffold v3 simplification — checks

Base: `093297b`; implementation frozen at `ff3890d` on `jaxatari-scaffold-v3`.
Canonical native reservation: main `a18d096`. New exports only.

- 42 distinct tests passed, including real isolated policy processes, 20,000-step
  full public history, deep branches, 17,000 clone/release pairs, buffered storage,
  shared CLI/API checkpoints and accounting, and synthetic supervisor finalization.
- Four actual exported capsule profiles passed. No model calls or native steps.
- Production/template Python parses; `git diff --check` passes.
- Native shared-engine checks passed on Pong, Frostbite, Kangaroo and Montezuma:
  168 frames each, 672 total, within the predeclared 1,024-frame cap. Exact replay,
  sticky variants, isolated CLI evaluation, action probes, persistent public
  checkpoints, complete histories, frame accounting and the final isolated path.
  All 4,200 pinned production/upstream/asset/check files were unchanged.
  Reused public development seed 0 only; no learner or held-out panel.

See `attempts.md` for all test attempts, including the migrated assertion failure
and duplicate test discovery corrected before the final suite.

## Observable simplification

One learning step engine and one checkpoint registry. No auto-generated death/
reward windows, snapshot expiry machinery or separate history-view quota. Direct
indexed history pages, 256-row transaction batches. One compressed transcript,
compressed public history, compact candidate/result/error records; successful RPC
files and per-step administrative events are not retained. Unique tested sources
are content-addressed. One full runtime manifest; freezes refer to its hash.

This is a structural simplification, not a large reduction in raw source size:
the same ten production files have 1,691 lines versus 1,746 at `093297b` (55 fewer).
Indexed storage, safe archive handling and explicit contract text account for
some of the removed machinery. The tested isolation modules remain separate.

Synthetic evidence: reading all 20,001 public records needs 157 indexed range
queries; 600 individual steps generate two periodic commits, then a final flush.
No wall-clock Atari/learner throughput comparison or learning-score claim.

## Limits

A hard process/host kill can lose the latest uncommitted history batch; no broker
restart or native checkpoint persistence. Public histories otherwise remain full
and are archived losslessly. Arbitrarily deep branch ancestry still costs work.
The transcript can grow large before shutdown compression, and custom learner
artifacts are not capped by this change. Previous logs/results are not deleted.
Manuals, balanced briefing, public sensor, frame skip/sticky behavior, memory
contract and final isolation are unchanged. Old CLI diagnostic flags are explicitly
removed in new exports. Original v2/v3 checks remain historical evidence.
