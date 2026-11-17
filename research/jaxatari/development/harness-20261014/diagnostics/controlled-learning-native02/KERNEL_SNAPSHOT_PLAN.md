# Proposed Darwin process-snapshot revision — review before implementation

Status: plan only. No runtime source, process enumeration or new CLI probe is
introduced by this document. The current production helper remains the exact
Foundation `9e4afc0` bytes; native attempt02 qualifies its declared narrow cases
on `c0866fc`, with diagnostics-only guards separately checked on `89d7ed5`.

The retained attempt01 foreign-owner refusal has no recorded triggering row;
its cause remains unknown. Attempt02 recorded one transient connected UID0/R row
per final stop, both with absent immediate kernel recheck. A later read-only stat
confirms `/bin/ps` is setuid root. This supports an observer/race hypothesis and
does not prove that either historical row was `/bin/ps`. No UID is ignored and
no owner gate is relaxed.

## Smallest proposed scope

Replace only `process_tree.process_snapshot`'s spawned `/bin/ps` enumeration with
Darwin libproc calls in the coordinator process. Preserve the mapping of PID,
PPID, effective UID, kernel start seconds/microseconds and state; no commands,
environments, paths or name fields are decoded, retained or emitted. Existing
strict stop, same-process, per-signal lifetime/UID checks, controlled-stop/CAS,
absolute deadline, budgets, folds and session/capture seals stay unchanged. This
would be an explicit new source-gated revision, not a reinterpretation of either
native attempt or a natural/unknown-orphan closure proof.

The local SDK declares `proc_listpids(PROC_ALL_PIDS=1, 0, buffer, size)` and
`proc_pidinfo(pid, PROC_PIDTBSDINFO=3, 0, info, sizeof(info))`. Reuse the current
BSD-info structure with ignored 48-byte name padding, checking ABI size/offsets
against these pinned headers. Expected size136, status offset4, PID12, PPID16,
effective UID20, start seconds120 and microseconds128 must be qualified, not
assumed. Kernel state definitions from `sys/proc.h` are SIDL1, SRUN2, SSLEEP3,
SSTOP4 and SZOMB5. Proposed output mapping I/R/S/T/Z retains zombie exclusion;
unknown state refuses a verified closure. No text from `ps` is reused.

## Enumeration and failure contract

1. Obtain required PID-buffer bytes, allocate bounded spare capacity and retry
   size saturation at most four times. Refuse on overflow, invalid count,
   misalignment or unstable/saturated listing; do not silently truncate. An
   explicit conservative ceiling will be declared before implementation.
2. For each unique positive PID read the complete BSD-info record. ESRCH is
   treated only as a vanished PID, recorded as a snapshot race. Wrong/short
   records, PID mismatch, unavailable identity and permission/unknown errors
   fail closed, including for foreign PIDs; absent parentage cannot prove closure.
   A true zero-filled/invalid lifetime is never adopted as an identity.
3. Keep actual foreign UID/parentage visible from kernel metadata. Do not filter
   the observer, a UID, a process name or an inconvenient row. Every signal still
   rechecks the exact PID/UID/start tuple against the live kernel snapshot.
4. Collection is explicitly non-atomic. Existing stop-the-known-tree
   stabilization and conservative missing-owner refusal remain necessary. No
   claim of complete short-lived descendants, arbitrary reparented orphans,
   natural-exit closure or atomic prevention of PID reuse is added.

## Proposed qualification after Root review

First commit and send the new exact source/contract pin. Run focused zero-native
mocked-libproc cases for buffer growth/saturation, vanished PID, partial/denied
record, duplicate or mismatched PID, unknown state, foreign UID, lifetime drift,
and states I/R/S/T/Z. The foreign connected row must still refuse signals.
Then a small metadata-only local OS probe can create one own Python child and
one detached own descendant, compare Popen-known kernel identities through live,
SIGSTOP/SIGCONT and exited states, and verify the snapshot implementation spawns
no observer child. Any real signal is restricted to those exact own handles and
kernel lifetimes; use the existing strict cleanup with failure metadata. No
model, CLI, auth, gameframes, registry or reservation is involved.

A later native CLI probe needs a separate Root-reviewed source/plan. Neither
success on current c086 nor success on a metadata-only replacement qualifies
that unexecuted future composition. Existing attempts, quota consumption and
failures remain separate and immutable.

## Pinned local header evidence

The following are read-only SDK source files, not complete OS/library closure:

```json
{
  "/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/libproc.h": {
    "resolved_path": "/Library/Developer/CommandLineTools/SDKs/MacOSX27.0.sdk/usr/include/libproc.h",
    "sha256": "246d87709fc6b9157ce5cf3c475656ac48e0e1ae8bbdc46cf45acd34294448cd"
  },
  "/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/sys/proc.h": {
    "resolved_path": "/Library/Developer/CommandLineTools/SDKs/MacOSX27.0.sdk/usr/include/sys/proc.h",
    "sha256": "593af71b2740ba6248995691280bcb15f8900d46b1d9868f7345084aa0692949"
  },
  "/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h": {
    "resolved_path": "/Library/Developer/CommandLineTools/SDKs/MacOSX27.0.sdk/usr/include/sys/proc_info.h",
    "sha256": "e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc"
  }
}
```
