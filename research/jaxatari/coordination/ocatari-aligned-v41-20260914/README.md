# OCAtari-aligned JAX v4.1

Current: **v4.1-ocatari.2**, `jaxatari-scaffold-v4.1-ocatari@8fb4f0b597c3774fdd9e1df22391bfdd4ef4c341`.
Original base v4.2 179d639; historical v4.1 f9a970f remains unchanged.

The user-requested minimality refactor retains adopted public instruments while
reducing instruments.py 441→211 lines, focused tests 283→145 lines/21→8 methods,
and the tool reference 177→101 lines. Four dataclasses, EventIndex inheritance,
custom persistence and duplicate APIs are removed. Contracts/context are dicts;
arrivals reuse the same comparison in a loop; one small Report keeps output compact.

All 84 tests pass (76 existing +8 instrument tests), plus five actual sandboxed
capsule checks. Thirteen public files; tests and coordinator evidence are excluded.
No native game frames, learners, panels or measured gameplay/token improvements.
Restore deliberately remains available; public access and final isolation stay fixed.

[Contract](IMPLEMENTATION.md) · [Tool reference](INSTRUMENTS.md) ·
[Verification](verification.json) · [Adoption assessment](OCATARI_UEBERNAHMEN.md) ·
[Ideas](IDEENKATALOG.md) · [Research discussion](FORSCHUNGSFRAGE.md).
Verification log/archive paths resolve on the implementation branch under
research/jaxatari/scaffolds. The 97-test .1 snapshot remains at f82ed4b; original
76-test core evidence remains in verification-core.json. Historical evidence keeps
its original scope. No automatic case ranking/regression, Seaquest binding or
later OpenCode/storage integration was added.

Static design audit: `jaxatari-scaffold-v4.1-ocatari@c3e4bb070a75f9935f0f91bf18daeb088e75c0e3`,
`research/jaxatari/scaffolds/DESIGN_AUDIT.md` on the implementation branch. Recommendations only;
runtime remains the verified 8fb4f0b implementation. No new execution/consumption.
