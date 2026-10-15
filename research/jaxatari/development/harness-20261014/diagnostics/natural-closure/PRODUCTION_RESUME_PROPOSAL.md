# Proposed A3.2 production coordinator resume revision — not implemented

Review gate: accept the forced-finish retained-orphan correction first. The
current selected source5bd5c55 closes the observed counterexample; it does not
implement production resume or complete unknown-descendant closure. This proposal
authorizes no execution. Any later local scripted-transport probe needs Root's
separate concrete contract; external provider/auth/model inference remains off.

## Selected state and admission

Create a new explicit resume revision from the accepted A3.2 storage/recovery
source, with its own config/reservation contract and source closure. Preserve
the selected model/catalog/instructions, public methods, fold semantics and
resource profile. Legacy PID-only supervisor.claim runs have no sufficient
ownership/generation evidence and are not silently upgraded.

An eligible fresh run must persist before the first broker effect:

- Exact config/reservation hashes, canonical registry and private-output paths,
  original runtime/source/interpreter/catalog/profile identities, private home,
  learning wall deadline and frame ceiling, fold contract and storage selection.
- Exclusive owner record with run ID, generation, predecessor hash, coordinator
  PID/UID/kernel-start seconds+microseconds and host boot identity. No command,
  environment, credential contents or credential hash belongs in this record.
- The original native CLI UUID and unique private native JSONL path via the
  existing learner_session.record gate. Obtain the actual thread.started event
  without exposing session contents; wait for its native file to exist. Broker
  pumping stays disabled until this receipt is durable. Never infer UUID from
  --last, an arbitrary cwd scan, a new home or the newest unrelated session.

Fresh preparation and resume are separate code paths. Resume must reuse the
original codex-home, catalog, native session, mailbox and both SQLite databases;
it must not call fresh-home preparation, export, reserve or initialize missing
state. Reconstruct only the original permitted launcher options/environment
without importing unrelated host state. Recheck original public inputs and
existing .python-bin launchers; do not recreate or replace them. Authentication
material remains private and unchanged; the planned local probe imports none.

## Ownership and claim transition

Resolve private/registry authorities before taking their local locks, reject
symlink/alias drift, then hold a canonical per-run lock through admission and an
atomic compare-and-swap of the exact previous owner-record hash/generation.
Require the existing config/reservation/registry relationship and consumption
state; update only permitted owner/phase metadata. Preserve all old generations.
Concurrent takeover losers reject before launching or pumping a broker.

Before takeover, recheck the recorded old coordinator and learner identities.
A matching live owner, unexplained lineage, missing termination evidence, foreign
UID, changed source/catalog/profile or malformed state refuses resume. A reused
PID is never signaled. The lifetime check is not an atomic kernel process handle.
Existing strict live-root termination must also close previously observed
reparented identities; the5bd5c55 fix is necessary for that property. A trusted
stop receipt may explain the known owned tree, but cannot prove absent unknown
orphans. Never promote incomplete natural cleanup into a complete ownership
certificate. Arbitrary host/coordinator death with lost lineage remains an
explicit unsupported takeover case until a complete ownership facility exists.

## Learning phase and effect restoration

Only a learning/interrupted-learning phase can resume the learner. Frozen,
evaluating and terminal phases cannot restart learning, claim replacement folds
or repeat final episodes. Persist a phase-generation transition with the owner
CAS; report an uncertain transition rather than treating a partial write as a
fresh run. Scope is process loss on available local storage, not power loss or
an unavailable filesystem.

Restore Broker(resume=True) with the exact original frozen identity. Check
original absolute wall deadline; downtime consumes wall budget. An expired
deadline never launches another learner. The frame ceiling and charged costs
remain unchanged, including unsettled/uncertain charges; no refund or implied
lossless usable remainder. A committed native/history/reply checkpoint confirms
its monotone settlement prefix. A settlement beyond that prefix remains consumed
and uncertain; do not resimulate it. Protected fold claims remain one-way.

Use learner_session.resume with the exact UUID/home and launch it with the same
source/profile/interpreter/catalog options. Record new coordinator/session
attachment metadata without changing session identity. Same mailbox ID+content
replays the saved exact reply; changed content rejects. An incomplete request
returns its fixed interrupted receipt and effect evidence, not a new simulation.
Storage/receipt/raw-record quotas remain independent binding limits. A poisoned
checkpoint process cannot pump again; a fresh coordinator must restore the
committed prefix. Status keeps observed/completed/public/uncertain dimensions.

Natural CLI exit remains failclosed for policy freeze/finals without a complete
ownership contract. Do not hide that limitation behind a successful resume case.
Existing reporting/cleanup failures remain separate and preserve original errors.

## Proposed minimal qualification after review

Use fresh private state and synthetic Runtime/Folds only. Existing actual native
CLI hardkill/resume evidence is a component input, not automatically a new
production-path result. For each new probe freeze sources/config first and
capture original/fresh coordinator phase and ownership receipts. No real frames,
accounts, external provider or real model inference. If a loopback scripted
native-CLI transport is selected, count its local HTTP requests explicitly.

| Case | Required result |
| --- | --- |
| Completed reply committed before mailboxfile | Fresh actual coordinator resumes same UUID/home, replays same-ID reply without extra execution/charge/fold claim |
| Ledger settle committed before effect checkpoint | charged/observed12, completed/public0, uncertain12; fixed interrupted response; protected fold consumed; no resimulation |
| Two concurrent takeover attempts | Exactly one owner-generation CAS wins; loser launches no learner and performs no effect |
| Deadline, source, home/UUID, fold or reservation drift | Reject before learner launch/broker pumping; retain original authority and consumption |
| Old owner live or termination/lineage unexplained | No signal to unproven identity, no fresh learner, no automatic final |

The first implementation should cover the two effect boundaries plus one CAS
loser and one deadline/identity rejection. Broader arbitrary native-game,
background-worker and whole-machine recovery remain separate requirements.
