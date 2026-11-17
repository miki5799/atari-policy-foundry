# Controlled production learning resume: local result

Two actual native CLI/shared production-learning-coordinator crash cases passed
on source **db09e70142e3e851641397db2c222a5c46c22796**. The selected supervisor
calls `selected_learning`; the diagnostic worker calls that same function with
explicit ToyRuntime/Folds and two fault hooks. No separate reimplementation of
CAS, session attach, native launch, broker pumping or restore is used. The full
JAX/preflight/final-evaluator Supervisor main is not claimed to have run.

| Boundary | Charged | Execution observed | Completed | Public history | Uncertain |
| --- | ---: | ---: | ---: | ---: | ---: |
| Committed native/history/reply, before mailbox file |12|12|12|12|0|
| Settled ledger, before effect checkpoint |12|12|0|0|12|

Both restored the original UUID, private home, native JSONL, mailbox, databases,
absolute deadline and consumed validation-a fold. The pending ID replayed its
committed reply or fixed interrupted reply. A protected-fold retry was refused.
Each case used four scripted loopback HTTP requests, zero external provider
requests/model inferences/authentication imports/game frames/shared reservations.
The selected gpt-6.1-sol/xhigh catalog/instructions remained byte-identical.

Two concurrent takeover processes contested the same owner generation. Exactly
one CAS succeeded and one resumed native CLI started; the loser rejected before
Broker construction or launch. There are exactly two launch receipts per case,
one initial and one same-UUID resumed. Live/unsealed owner phase, expired original
deadline, runtime identity drift, changed stop receipt, changed session receipt
bytes and changed stopped native-history bytes each rejected without changing
the owner or launch count. The attached receipt is bound to owner UUID/path/hash;
controlled stop seals immutable receipt plus exact native path/size/hash. Resume
checks these before CAS and again before native start. Document-tool output from
the original session was present unchanged in the resumed transport request.

A Root review found a separate late-deadline gap between the initial admission
check and Popen, because SQLite restore can consume time. Source **a690521** adds
the same absolute-deadline check immediately before Popen and rechecks the sealed
session after Broker construction. A focused zero-native countercase moves the
clock across the deadline inside the Brokerfactory: `Popen.assert_not_called`,
Broker closed once and every opened log handle closed. Three targeted metadata
checks passed. This additive fix was not retroactively assigned to the db09e70
native probe; no atomic OS deadline primitive is claimed.

An independent Infrastructure review then found a cleanup error path: if the
native root ended after observation but before an owner-record write failed,
finally previously skipped the saved tracker. Source **920dda5** now calls the
same known-identity cleanup whenever ownership was captured, including exited
roots. Its zero-native countercase injects the original owner-write OSError and
a second cleanup failure: the tracker is still used, the original error is
preserved, and Broker/log handles close. Four focused metadata checks passed.
This addition likewise does not change the native probe's source identity or
prove complete unknown-descendant closure.

Earlier attempts are retained: b273ffa/attempt01 failed before coordinator/native
exec because the diagnostic ToyRuntime hash used the wrong path; two direct
native sandbox preflights had run. 6b63c7c/attempt02 passed the two boundaries
before Root's session/history seal review. Attempt03 is the expanded db09e70
qualification. Raw state remains in the local diagnostic authority and hashes
are in `production-resume-evidence.json`; no old run or source was overwritten.

This is an explicit new **learning-only** revision, not complete O17 closure.
Fresh and resumed selected runs stop pending review; they cannot automatically
execute finals. Controlled stop requires a still-owned Coordinator Popen and
exact old CLI/tool identities, with the known sampling/unknown-orphan boundary.
Arbitrary already-dead coordinators, natural-exit completeness, real-game native
checkpoint behavior, independent learner performance, power loss and unavailable
storage remain unqualified. No Foundation/scoring/telemetry branch was changed.
