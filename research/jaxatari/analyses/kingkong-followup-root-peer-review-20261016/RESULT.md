# O08 two-case Root adapter: independent source review

Read-only review of `acd57d76acdf38b60d4f0a3150d430bca640447c`, completion evidence `ba34e166e5ffba9128b0fe402f984cd6c6c97f4d`. No source was imported, no tests/processes/runtime/frames/Registry effects were executed.

The new completion helper correctly requires an entirely settled/checkpointed ledger, zero uncertainty and in-flight work, and equal actual effects in Ledger, Host, Client and both fixed A/B cases. The two naturally shortened/full-horizon successes and seven rejected counterexamples support that narrow correction. Five inherited OS helper function ASTs were independently compared and remain equal to875. This preserves historical scope and does not claim a new native qualification.

One concrete fix remains. `host()` saves HOST_RESULT in finally before re-raising the original error; a save OSError replaces that original exception. `execute()` likewise performs account cleanup, ROOT_RESULT persistence and terminal Registry CAS inside its finally without separating their failures from the previously recorded result.error. A secondary failure can abort evidence or terminal settlement. The requested narrow change is to preserve the original error, record secondary failures best effort, keep unknown costs bounded conservatively, leave the claim consumed/no-auto-retry and refuse an incomplete terminal success. No new error framework or broad Closure gate is requested.

The fixed A/B original-policy reuse,8192 ceiling, inert original guards, separately selected source bridge, and acyclic Binding→Main/Registry→Authority→Intent→ClaimedRegistry→ExecutionReceipt sequence are consistent in the inspected source. Research276f/b3d5004 separately fixes the earlier Binding/Reservation parse/hash reread by carrying the actual initial raw buffers through validation and receipts; no new restfinding there.

Root has assigned the concrete reporting fix to a new isolated implementation branch from acd57d7. Historical ba34/944 records will remain unchanged. O08 still requires the actual bounded paired observation under separately frozen/claimed authority; this review creates none.
