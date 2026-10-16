# Pong public semantics: prepared, execution disabled

Question: do the existing public observations and ALE action translations expose
the declared paddle directions, ball geometry, scores and end/frame accounting?
This export contains no result or permission to execute. It is not a learner or
final evaluation contract.

Proposed finite ceiling:6 separately reset cases, each8 decisions at repeat4,
at most32 native frames per case and192 in total. Cases in fixed order:
NOOP(0), RIGHT(3), LEFT(4), UP(2), RIGHTFIRE(11), LEFTFIRE(12).
Every case deliberately reuses the same single public exploration seed:
UNASSIGNED; Root must reserve and bind before any use.

DevelopmentFolds uses exploration (reusable), validation-a and validation-b
(protected one-way folds). Protected assignments remain private and unused in
this plan. Metadata assignments are not seed reservations. Root must consult
the authoritative registry/main ledger, bind the actual assignments, declare the
operational deadline and freeze the full runtime before authorizing any frame.
Action repeat is4, sticky probability0 and startup no-op frames0.

All actual work counts, including early termination and failed/uncertain work.
Record geometry/rewards/end classes and complete costs; retain failures. These
deliberately repeated cases are not an independent seed panel. Existing adequate
same-source evidence can remove the need for proposed probes after Root review;
192 is a ceiling, not a required extra expenditure. No automatic retry or
extension. The14976-frame reactive-controller/replay draft is a separate question
and has no allocation or execution path here.

Public source pins (identity metadata only; no hidden state):

```json
{
  "foundation_commit": "1d7cc0a46fd4dc71360074a54f5b4ebb71439ebc",
  "native_commit": "c805a3db961c9d1a503af5791b320965d337b02c",
  "native_sha256": "241c40ccd2b931218f47ee560fc33b72e81c51a6ca21899c96e9413f48bfddcd",
  "projection_decoder_sha256": "69213f61afc88ae63f349c1f0587591c2b047678171230e7a6985d525f46cbc8",
  "revision": "a3.2-pong-public-semantics-preparation.1",
  "runtime_sha256": "796f56c62cd5786f962da2dde76a45d65c32aebe3411993157996f8e3221cead",
  "source_commit": "a295c79344fe7fbbf5290482a967f53173e17b27"
}
```
