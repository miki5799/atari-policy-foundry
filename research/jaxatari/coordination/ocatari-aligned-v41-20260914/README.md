# OCAtari-aligned JAX v4.1

Current implementation: **v4.1-ocatari.1**,
`jaxatari-scaffold-v4.1-ocatari@f82ed4b2b7ce7c15621fda5f6f237f7012b9517d`.
Original base: v4.2 179d639; historical v4.1 f9a970f is unchanged.

Implemented public state search, local contracts with handoffs, paired policy and
action comparisons, sequential arrival comparisons, merged event indices and
bounded evidence pages with save/load. Unreached prediction horizons are unknown.
Thirteen public files export; the instrument reference is read on demand.
The user explicitly keeps exact restore as a deliberate abstraction for exploring
simulated world models. No-restore transfer is outside the current study scope.
Privileged diagnosis remains excluded. Controls, observation access, budgets,
protected folds and final policy isolation remain fixed.

[Implemented contract](IMPLEMENTATION.md) · [Instrument reference](INSTRUMENTS.md) ·
[Adoption assessment](OCATARI_UEBERNAHMEN.md) · [Ideas](IDEENKATALOG.md) ·
[Research discussion](FORSCHUNGSFRAGE.md) · [Current verification](verification.json).

All 97 tests passed without skips, including 21 new instrument tests and real
isolated workers. Five actual CLI-sandboxed capsules imported the new instruments;
both Python commands denied all four protected source reads in each capsule.
No Atari frames, learner calls, new panels or performance/token-saving claims.
Initial fixture/path failures and successful results remain on the implementation
branch at research/jaxatari/scaffolds/revision_v41_instruments_checks/.
Relative log/source paths in copied reports resolve on that implementation branch.

The original 76-test core preparation is retained as [verification-core.json](verification-core.json),
with its original scope. Historical decision-only catalogue: 1d31ac3; prior core
implementation/diagnosis scope: b08e9d3. The catalogue's automatic scientific case
selection, regression service and strategic exploration remain unimplemented.
These coordinator copies are not independent learner inputs. Later Seaquest and
OpenCode/storage bindings remain outside this variant; no launch was performed.
