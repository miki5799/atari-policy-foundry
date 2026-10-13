# Research lineage

Atari Policy Foundry studies coding agents that develop executable game-playing
policies through experiments, mechanics discovery and code revision. Its
historical branches preserve distinct runtime and observation contracts; a
strong retained policy is not by itself evidence that the discovery method is
reliable or that a later simulator reproduces ALE.

| Period | Retained material | Scope |
|---|---|---|
| August–7 September 2026 | Original mirror foundry; imported Seaquest framework and Asterix discovery histories | Separate implementations and policy histories, preserved as exact Git refs |
| 7 September 2026 | Selected research report from NUDGE | Retrospective register of 57 heterogeneous endpoints and pivotal ablations |
| September–October 2026 | Versioned Foundry JAXAtari scaffolds, runs and simulator diagnostics | Each result retains its recorded observation, budget, runtime and evaluation scope |
| 21 September 2026 | Foundry counterexample case-study manuscript | Retrospective analysis of three selected cases from two JAXAtari runs |
| 22 September 2026 | Selected method manuscript from NUDGE | Proposed design with unfinished experimental sections |
| 12 October 2026 | Selective documentation import | Exact document bytes and provenance; no new experiments or result revisions |

The Seaquest and Asterix imports are actual research Git histories. Their source
refs and exact tips are mapped in the [history index](../archive/README.md) and
[branch manifest](../archive/branches.json). The original source checkouts remain
separate; the imports are snapshots rather than automatic synchronization.

NUDGE is a separate project. Selected author research documents, archived
generic component prototypes and five Foundry figures are copied into this
publication tree, with [source manifests](../archive/nudge-foundry/README.md)
and original license notices. Its Git history, fuzzy-logic and symbolic-repair work
are outside this import. The [archive note](../archive/nudge-foundry/research/README.md)
explains the documents' historical links and limitations.

The September drafts are historical research artifacts, not a merged current
protocol. In particular, the NUDGE method draft proposes sticky actions at 0.25,
whereas the reviewed JAXAtari run contract uses 0. Read the [current method note](METHOD.md),
[paper guide](../paper/README.md) and each result's frozen contract together.
