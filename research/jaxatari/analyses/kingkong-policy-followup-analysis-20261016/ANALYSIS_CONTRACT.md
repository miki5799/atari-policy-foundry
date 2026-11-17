# O08 independent terminal read-only analysis

This source is pinned before its one intended terminal-data invocation. It imports
only Python Stdlib. No tests, game/Runtime/JAX/worker/policy execution, models, auth,
seed allocation, Registry mutation, or private native checkpoint/Pickle decoding.
The original sourcee0301d1, client276f06f, collector5eef312 and Rep1 policycea515
remain separate exact pins. Actual gameplay belongs exclusively to Rootexecution01.

Root supplied terminal exit0 and final hashes after its once-only execution. A
separate hash-bound input index specifies immutable raw paths/hashes plus the
terminal Registry hash. The analyzer checks each regular input via NOFOLLOW and
stable descriptor/path identity, <=128MiB each/512MiB total, and hashes/parses the
same bytes. Inputs are rechecked afterwards. The index is metadata, not a new
execution authority or reservation. No input source module is imported.

Both original-policy cases are reconstructed regardless of any case-specific
failure. Completed statuses require their public prefixes, per-step decisions,
actions, rewards, end classes, frame counts and trace digests to agree. Journal
intent/returned rows are reconciled independently with monotonic case clocks and
known/in-flight costs. Failure and uncertainty remain explicit; an analysis error
produces a retained failed record and authorizes no repeat.

The comparison selects prior six-phase indices3=replay-A and5=replay-B in their
original chronology, never repeat-A/best-of. Original frozen R-action identity is
verified. Public-prefix/action/observation divergences and bounded returns are
calculated before comparison with producer metadata. This is the original policy
versus fixed R-action intervention on deliberately reused diagnosed development
starts. It does not establish fresh/independent/final superiority. Different run
times, worker scheduling and the finite two-case horizon remain limitations.

Budget/public-history SQLite bytes are copied to a temporary own directory and
opened mode=ro&immutable=1. Original DB/WAL/SHM are never opened by SQLite. Closed
originals must have no WAL/SHM. Only reservations, fold metadata/claims, public
history and JSON request/response receipts are selected; no checkpoint/Pickle
columns are queried. Request IDs associate public steps and budget reservations,
while reset seed receipts associate each public history branch with its case.
Charged/observed/completed/uncertain, public history, host/client/root results and
terminal receipt must reconcile. Missing artifacts never imply zero cost.

Root requested terminal Registryed06 hash before and after: existing LOCK_SH,
byte hash only, no Registry JSON parsing or mutation. Old allocation snapshot
state/native_frames/runtime_started are not treated as current terminal costs.
Root's later explicit metadata correction will be a separate chronology item;
the original terminal receipt remains bound to historicaled06. Sources, Root
authority/intent/execution/terminal chain, committed preexecution ledger, policy
bytes, reused seeds and unchanged unused protected guards are checked separately.

Invoke only after source commit and Root terminal hash handoff:

```
python3 -I -B <absolute analyze.py> --inputs <index.json> --inputs-sha256 <sha> \
  --source-commit <sourcepin> --output <new retained analysis directory>
```

The output is a compact analysis.json with exact input identities, recomputed
case/comparison/accounting evidence, preserved errors and narrow limitations.
No automatic rerun, repair, reservation or new execution follows any result.

## Retained attempt01 and targeted decoder correction

713483c's single full terminal-data invocation is retained as analysis-failed: its
authority/case/journal/comparison and Registry-before/after stages passed. SQL
request/response fields use the already selected5eef storage PREFIX plus compressed
JSON, not direct JSON. The correction accepts exactly foundry-zlib-json-v1\0 and
bounded zlib JSON (<=1MiB, complete stream, no extra/trailing data), without importing
that project module. Public-history decoding is unchanged. Input raw SHA checks
always precede parsing/decoding. Native/Pickle state is never selected.

Root separately authorized exactly one SQL/reconciliation-only invocation using
`--sql-only-prior <attempt01/analysis.json> --prior-sha256 <original hash>`. It binds
the original analyzer Git bytes and input manifest, rereads unchanged raw inputs
by hash, and carries successful prior stages by exact record hash. They are not
reexecuted or relabeled a jointly successful whole-stage run. Original SQL and
consequent reconciliation errors remain visible in the new provenance. No native
run, source policy, seed, authority, Registry state or reservation is repeated.

The one targeted5d541f5 invocation is also retained as analysis-failed: decoded
requests correctly, then the analyzer's reset lookup incorrectly expected
`op=reset`. Exact5eef public Environment.request sends `op=experiment`, with
`method=reset` or `method=steps`; Experiments.dispatch selects that method. The
next source correction binds that envelope and counts/matches methods. This is
an analysis-assumption correction, never a repeated native reset or run. Any
further SQL-only invocation requires a separate Root authorization and new
retained output; both prior failures remain part of the final provenance.
