# Seaquest checkpoint — current selected-byte freeze, no execution authority

The zero-frame recheck on preparation source14425ae succeeded. Actual probe
checkout remains clean7252985f8f1aefed375e8a0d30fd37a66ad246f0, code27e9056.
1883dd4 is only historical evidence, not the selected final reporting source.
The separate candidate audit803/804/805 was not modified.

Exact local output:
.local/jaxatari/diagnostics/harness-seaquest-checkpoint-20261016/freeze01/.
`runtime-freeze.json` SHA256:
b8771eb4f9f572a4184c56a3f971e57990647783137b8ac883f3469312d976e0.
`BYTE_RECHECK.json` SHA256:
5a64a281d24a064c1db4b6467d38f1a3fb5fcc3ac12bdf06e47a46efeba0a533.
Execution scope is exactly scripted-seaquest-committed-checkpoint-v1.

Reused KingKongFreeze03 DRAFT12d4f5be and driver8758595 are input provenance,
not transferred execution authority or game qualification. The unchanged
stdlib-only raw-directory-alias helper was compared with exact8758595 Git
bytes before loading. All JSON was parsed from the same bytes whose digest was
checked. Source Probe was likewise checked against7252985 before loading only
its stdlib metadata functions. No inspected game, JAX, Broker or Runtime code
was imported.

Before and after agree on all four complete chosen trees (upstream, sprites,
venv site-packages, Python stdlib) and the explicitly declared raw stdlib
site-packages directory alias. Their resolved file inventory is18053files /
762209547bytes, exactly equal to the prior loading-scan-input snapshot. All7
canonical external files and7 actual loader paths retain their expected
resolved targets and bytes. The selected-arm64 static Mach-O evidence was
reused without otool, rescan or new OS/sandbox worker.49 current Source files
are exact committed Probe/Common/Public code; the actual Seaquest source,
original venv invocation, resolved binary and pyvenv.cfg are bound separately.
The final runtime-freeze lists18127 absolute paths, including full selected
loading files, distinct actual loader paths, all current source files and
manifest/input bytes. No files were dropped because this game probe is small.
No complete host-image/dyld/dlopen claim is made.

The venv path must remain the invocation path; resolving it before invocation
would bypass venv package routing. The resolved binary SHA is30b2a6bf9706029b609327ca5db722cd458239df96efc87e1f8e37beed49db2e.
Runtimefreeze.files checks file bytes; Root must also repeat the declared tree-
set/raw-directory-alias and external actual-load-target gates before an arm.
The current full before/after recheck supplies that finite snapshot, not a
permanent filesystem lock. Computed dlopen and OS/system libraries/dyld images
remain explicit exclusions. No new Runtime/JAX import, reset, actual frame,
model/auth/CLI, reservation or authority was performed/created.

RESULT.json and MANIFEST.json bind exact local records and deterministic
compressed portable copies. Portable metadata is evidence, not a replacement
for the installed bytes, canonical ledger/register, Root reservation or a
reviewed execution binding. Root still owns all real128-frame execution gates.
