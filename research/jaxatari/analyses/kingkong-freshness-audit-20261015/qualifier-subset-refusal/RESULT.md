# Exact Freeze03 hash gate rejects a self-consistent subset

One actual invocation of the unchanged Root qualifier at
`7446cfd3da6becec30be6728ae3109cf67288468` passed this negative case.
The probe driver was committed before execution at
`5062539fa317c7009965031ccc9f23fd3628d856` (SHA256
`1879d63a4acae077179cfb447e845cabe35ea0ecd8bce4d53ffbfe5e3979f82a`).

The derived draft retains the exact8758595/5eef312 source pins and all ten
driver-file hashes. Runtime file coverage was reduced144→1 and loading file
coverage12→1, retaining actual original file hashes. The forged loading manifest
also omits the original trees and directory-alias claims. Both edited artifacts
and the unchanged two companion artifacts have self-consistent hashes in the
forged draft. No installed file, policy or original artifact was changed.

The pinned Python invocation used `-I -B` with an empty fresh HOME and no inherited
auth environment. The qualifier returned1, empty stdout and the exact final line:

```
ValueError: Only the exact reviewed complete Freeze03 draft is qualified
```

The traceback binds the early draft-hash gate, before draft JSON parsing, dynamic
imports, output directory creation and worker constructors. The requested qualifier
output directory does not exist. Zero workers/runtime effects follows from that
source-pinned early path; this is not an independent host-wide process monitor.
No success-path sandbox isolation claim, runtime qualification, new reservation,
auth import, model/provider request or gameframe measurement is made. No retry or
regular two-worker success run was performed. The raw one-shot output remains at
`.local/jaxatari/diagnostics/kingkong-qualifier-forged-draft-20261015-01` in the
canonical original mirror checkout. The root qualifier/commit remained unchanged
and clean immediately after the call.

The original complete draft SHA is
`12d4f5be9b98dde7222f04d08417b0cec943cf32a16ea1b38e0185525baeb9bc`;
the forged draft SHA is
`ef42d9155ca6497ffa2a62dfb8b970f24a78b41c5d0849a4f24d060b828824e2`.
The companion loading-scan-input and static-macho files remain only in retained
raw output; their unchanged hashes are in RESULT.json and FORGED_DRAFT.json.
