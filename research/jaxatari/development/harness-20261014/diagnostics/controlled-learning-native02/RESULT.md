# Controlled learning composition: separate local and native qualifications

This opt-in composition is
`jaxatari-baseline-A3.2-foundation-controlled-learning.1`, based on Foundation
telemetry `9e4afc0`. It selectively integrates the controlled O17 coordinator from
`db09e70` and separately qualified guards `a690521` / `920dda5`. Broker, durable
storage, scoring, action semantics, native session/runtime and process helper
bytes remain unchanged from the selected Foundation base. It has no automatic
final-evaluation transition.

| Source | Actual local qualification | Evidence |
| --- | --- | --- |
| `0d8db108` | Eight targeted Python / SQLite / flock / metadata checks; no native CLI | `evidence/attempt01-local.json` |
| `f0e5bec` | Three affected streaming-seal / capacity / CAS checks | `evidence/attempt02-local.json` |
| `5a6f31b` | One **failed-partial** native transport attempt; second case not started | `evidence/native-attempt01-failed.json` |
| `e107fb2` | One synthetic foreign-row / cleanup metadata guard; no native CLI | `evidence/attempt03-foreign-guard.json` |
| `c0866fc` | Two new bounded native CLI / Loopback / Toy cases pass their declared narrow criteria | `evidence/native-attempt02-qualified.json` |
| `89d7ed5` | Two synthetic diagnostic depth / poll-failure guards; no native CLI | `evidence/attempt04-diagnostic-guards.json` |

The eight initial checks cover explicit 26-field selection, drift before auth,
cumulative local-Python capture, sealed capacity/CAS, one actual flock winner,
deadline after restore, tracker cleanup after root exit, existing temporary-file
preservation and the two SQLite effect boundaries. The later streaming correction
uses reads of at most 64 KiB and parses/hashes the same bounded budget JSON bytes.
These are separate source-qualified results, not one combined fresh suite on
the latest pin.

Native attempt01 observed four loopback requests, two generations/native launches,
one CAS loser, the same UUID and the expected saved reply/public 12 units /
charged-observed-completed 12 units with refused consumed-fold retry. At its final
controlled stop, the unchanged helper refused `Descendant has another owner`.
The second case was not started. Its triggering UID/kernel row was not recorded;
the historical cause remains unknown. The old diagnostic suppressed finally
cleanup exceptions and retained no cleanup receipt. A later read-only kernel
check found all four last saved own identities absent and sent no signals. This
does not retrospectively prove complete closure or make the attempt successful.

The portable failure record exports only metadata and raw metadata hashes. It
contains no request, command, capture, header, account or session contents. Raw
private evidence remains under the ignored local attempt root recorded there.
The exact original source/hash scope of all local checks remains attached.

The subsequent diagnostic-only countercase runs the unchanged actual stop helper
with synthetic connected metadata and mocked signals. It proves foreign UID
refusal, zero signals to that identity, recorded metadata, recorded cleanup
failure/live Popen and preserved primary error. It does not establish the
historical UID cause or qualify an actual foreign-process experiment.

Native attempt02 is a new qualification of the two declared boundaries on clean
`c0866fc`. It performs four Loopback requests and two native launches/generations
per case, with one CAS winner and one loser, unchanged UUID/home, original
absolute 180-second deadline and consumed protected fold. Repeating that fold is
refused. The committed-reply case retains charged/observed/completed/public 12
synthetic units, with no uncertain charge. The settle-before-checkpoint case
retains charged/observed/uncertain 12, completed/public zero, and an interrupted
reply without effect replay. These counters are Toy units, not gameframes.

Both cases retain their original stdout/stderr prefixes, cumulative admission
and one run identity. Telemetry streams increase from one to two; admitted slots
increase from 9 to 32 and 9 to 27 respectively. Interrupted prefixes remain
explicitly incomplete. Both final controlled stops return successfully; their
cleanup records observe all 13 known Popen roots exited and final kernel
rechecks absent. This establishes the declared observed-lineage scope, not
complete unknown lineage. Attempt01 remains a separate failed-partial result.

The new stop diagnostics each retain one transient connected UID0/R row at the
final stop, with an absent immediate kernel recheck. Read-only stat/hash evidence
after attempt02 confirms setuid `/bin/ps`. This supports an observer/race
hypothesis; it identifies neither row and proves no historical root cause. One
BrokenPipeError was printed when releasing the held fourth local request after
CLI shutdown. Its case assignment is unknown; the fourth send is outside the
fixture's server-error capture. It is separately reported, with no extra request
or retry, and is not promoted to complete transport-shutdown evidence.

The later two zero-native guards explicitly mark connected-depth truncation and
record poll errors as unknown while preserving the primary error, continuing
other known-child observations and receiver release. Their source is `89d7ed5`;
they do not relabel attempt02's earlier diagnostic source. Independent read-only
review found no remaining required correction in those two reporting paths.

`KERNEL_SNAPSHOT_PLAN.md` proposes replacing spawned ps enumeration with direct
Darwin libproc metadata. It pins three local SDK headers and state definitions,
preserves foreign-owner refusal and lifetime checks, and separates mocked and
own-child OS checks from any later CLI qualification. It is review material;
no runtime implementation or new native attempt has been made.

Independent read-only review of `f0e5bec` / `5a6f31b` found no additional concrete
streaming, seal/CAS/quota/deadline/routing defect before the native failure. It is
not a successful native qualification. All work uses zero real gameframes, model
inference, external provider requests, auth imports and real reservations.

O17 remains open. No complete natural/unknown process closure, exclusive host disk
reservation, total private-byte closure, lossless uncertain remainder, complete
provider usage or final eligibility is claimed. `verify_evidence.py` verifies six
curated files and 108 historical source hashes without repeating any runtime test.
No actual CLI probe has occurred after attempt02.
