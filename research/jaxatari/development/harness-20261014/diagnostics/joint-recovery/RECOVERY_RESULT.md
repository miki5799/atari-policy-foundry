# Joint local CLI/Broker recovery — 15 October 2026

The two declared joint boundaries passed on committed source
`518ecf06c930861f5000dd488a201793d2f92f62`, using actual codex-cli 0.160.0,
native session persistence and the actual public tool sandbox. CLI and Broker
were separate processes and were both killed with SIGKILL, including observed
CLI tool descendants in separate sessions. Fresh Broker processes and the same
explicit native UUID/private home resumed without redoing the protected effect.
The resumed request retained the exact completed four-document tool output.

| Synthetic crash boundary | Charged | Observed | Completed | Uncertain | Public history |
| --- | ---: | ---: | ---: | ---: | --- |
| Native/history/exact reply committed, before mailbox file | 12 | 12 | 12 | 0 | 4 rows / 12 synthetic units |
| Budget settlement committed, before native/history/reply checkpoint | 12 | 12 | 0 | 12 | 0 rows / 0 units |

These are synthetic accounting units, not actual native-game frames. Both cases
executed zero real frames, provider requests, model inferences, credential imports
and authoritative registry reservations. Each used four unauthenticated loopback
requests to a scripted `fixture-context-model` receiver with no forwarding code.
The receiver observed no credential/account headers, and neither fresh private
home contained auth.json. The original absolute wall deadline remained in force.

The original protected request ID is `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`.
Committed response replay equals the complete saved JSON response value. The gap returns
the saved terminal interrupted response with effect evidence. In both cases the
protected fold remains consumed; another public request is rejected and produces
no additional synthetic effect. The gap retains charges and observed execution
while excluding uncertain effects from completed work and public history.

Exact resumed UUIDs are:

- committed: `01a13f2c-5bf9-7663-9468-9be16a1e6a38`;
- settlement gap: `01a13f2c-6e9b-72f3-accc-4a00698ea171`.

The first joint attempt is retained as a failure on `bfa2477`. Its timeout did
not mean Broker replay failed: killpg(CLI) left a separate-session tool alive,
and that tool consumed/deleted the correctly replayed success mailbox files.
The stored Broker receipt/history proves completion without repeated effects.
The same killpg-only behavior existed in the production Supervisor, including
a no-op after root exit. This was a genuine abort/closure gap, not merely an
unreliable file-existence assertion in the fixture.

The shared helper now stops an identity-checked live owned tree, discovers
separate tool groups while its ancestors are stopped, strictly SIGKILLs the
stable stopped tree and verifies no known live owners remain. A peer reproduced
a second counterexample against the earlier graceful branch: a SIGTERM handler
spawned a detached child and exited while the old PID set falsely passed.
That branch is rejected before any signal. No signal handler is resumed during
the qualified strict stop. Ownership loss aborts before stale parentage is used.

Attempt02 passed with a coarse ps-lstart identity; it remains labeled that way.
Attempt03 uses Darwin kernel start seconds plus microseconds, sourced from
PROC_PIDTBSDINFO, before every signal. Missing/denied kernel identity has no
fallback. The helper retains no process names, command arguments or environments.
This check is not an atomic process handle or a universal orphan proof. A root
that has already exited cannot prove unknown reparented descendants are absent;
Supervisor therefore refuses policy freeze/final. Natural completion needs a
separately qualified ownership/closure protocol before production readiness.

Two Supervisor source/error gates and five process identity/stop gates passed on
the qualification source. They include source drift in process_tree,
durable_broker and learner_session, cleanup/accounting error persistence,
same-second PID replacement, missing kernel identity, rejected cooperative stop,
an actual detached child, and an already-exited root that cannot authorize freeze.
Two earlier Broker replay/drift/deadline/missing-state cases and two existing
protected-fold gates passed before the process-only changes. Operations' fifteen
settlement checks remain separate evidence; their count is not combined with this
fixture. A later narrow status-write countercase also passed: an unavailable
status file preserves the original exception and emits only the reporting error
class to stderr (follow-up source `e3c6dbe`). That error-path-only change is not retroactively part of
Attempt03's source pin.

`integrated-recovery-summary.json` records both outcomes, earlier attempts and
limits. `integrated-recovery-evidence.json` binds selected source, request and
private receipt hashes. Eight sanitized request bodies are retained as
deterministic gzip files after a boolean secret scan. Raw private homes, native
session JSONL, session receipts and databases remain untracked; hashes/pointers
are retained without publishing their contents. The failed first attempt and
earlier success were preserved and were not overwritten by the later attempt.

O17 remains partial: this proves two synchronous synthetic evaluation boundaries,
not arbitrary native-game/background-job recovery or an automatic production
Supervisor restart. There is no lossless reusable-restbudget claim for uncertain
effects. The A3.2 public API and DevelopmentFolds remain; private persistence does
not expose a learner restore/checkpoint capability. The frozen pilot is unchanged.
O20 remains `deferred_by_user_local_only`, with no new provider attempt or approval
request. The next engineering gate is qualified natural-completion ownership and
an explicit production restart transaction, followed by separately authorized
runtime/effect qualification where needed.
