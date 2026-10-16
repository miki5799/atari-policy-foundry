# Scripted game-checkpoint implementation — local qualification only

Implemented on isolated branch work/harness-game-checkpoint-20261016 from
c0866fcca6bcabd02beb4e2d51c352d170c278cc. Runtime/Common and public API bytes remain
unchanged. Source35c6a57 passed four new local checks in3.31s. Source32feb50 then
bound freeze parsing to the exact hashed bytes, kept reporting failures separate
and corrected an explicitly synthetic raw cost label; its one affected byte-
drift check passed in0.001s. The unchanged Toy process test was not repeated.
LOCAL_EVIDENCE.json gives exact source hashes, retained raw paths/hashes and
scope. The failed libproc component was not adopted or retried.

The actual Broker/Experiments/DevelopmentFolds/bounded-storage-v3 serializer,
SQLite and public Environment/Lab ran in three Broker processes and two trusted
clients. The substrate was a deterministic JAX-array ToyRuntime, with actual
pickle reconstruction across the hardkilled prefix process and the fresh
Broker. Prefix32 synthetic units/8 decisions/9 history rows survived with the
same session, branch, six complete leaf fingerprints, RNG/weak_type metadata,
original absolute deadline and original request/receipt. Its replay added no
reservation or effect. Both arms ended at64 units/16 decisions/17rows, with
charged=observed=completed=public64 and uncertainty0. Both full public histories
and private prefix/final fingerprints matched. All five known child roots were
reaped, with no cleanup errors. These are128 synthetic units, **0 actual game
frames**,0 models/provider/auth/real reservations.

The raw source35c6 output labels a synthetic exact-cost field with an imprecise
name; its synthetic_only=true and top-level actual_game_frames=0 remain visible.
Raw evidence is unchanged. Source32feb50 now emits observed_units_exact separately
and actual_game_frames_exact=0 for Toy mode. This metadata correction is not a
second process qualification. Portable evidence omits raw state/observations,
private session IDs, commands, auth and stderr contents.

No actual Seaquest constructor/reset/step was called. The real checkpoint/JAX
game continuation question is still open. Root must review the current source
and exact IMPLEMENTATION_CONTRACT.md, provide clean source/runtime/package/
asset/loader closure, canonically reserve and declare the intentionally reused
fresh exploration seed (protected folds reserved-unused), and freeze a binding
before any `--execute`. The exact original venv invocation remains un-resolved;
its binary hash is checked separately. No allocation or registry initialization
is built into this component. The intended later budget remains128 nativeframes
total,64 per arm,180s original operational safety per arm, no repeat/fallback.

A later successful real run would establish only the interactive committed-
prefix game checkpoint. Native CLI+game composition, in-flight uncertain effects,
asynchronous policyprocess restoration, natural/unknown lineage closure and full
O17 completion would still require their own relevant evidence.

## Independent review corrections

Ops identified two reporting gaps in the initial1883 evidence source. New source
f4d7f68 treats ledger reads after unclosed own roots as a nonterminal snapshot
and retains the original error if an arm result is corrupt/malformed; two
0-native SQLite/metadata countercases passed (0.008s). Source27e9056 additionally
requires successful arm completion, confirmed settled receipts and charged=
observed before exact actual-frame reporting. Its expanded affected countercase
passed (0.006s): a failed arm or charged64/observed32 yields exact=null while
known counters/charge/ceiling remain visible. All Common/worker/fingerprint/
client/Toy sources remain unchanged, so the original Toy process qualification
is reused, not relabeled as a new actual run. Ops read-only review found no
remaining required fix in its assigned scope. Original1883 evidence remains
historical; this is a separate reporting-source revision with focused evidence.
