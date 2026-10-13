# Archived learning components

These historical prototypes explore reusable parts of policy discovery: an
experience store, temporal object tracks, sticky-action beliefs, failure mining,
and counterexample-guided revision; alongside a lab that grounds typed holes in
ordinary Python policies. They are preserved for source reading and design
history. They are not the adopted scaffold used by the current result series.

The snapshot comes from NUDGE's `component-framework-archive-2026-08-30` at
`3f3bb889684f1798c38510e42fd19fddabdbdeba`. Every file under `source/` retains its
original repository-relative path and exact Git-blob bytes. The
[manifest](SOURCE_MANIFEST.json) records provenance, SHA-256 hashes and sizes.

| Selection | Files | Bytes | Reading entry point |
|---|---:|---:|---|
| Generic learning substrate | 20 | 142,230 | [Agentic learning](source/experiments/agentic_learning/README.md) |
| Typed-sketch policy lab and five pilot records | 24 | 228,684 | [Policy lab](source/experiments/agentic_policy_lab/README.md) |
| Historical pipeline analysis and idea catalog | 2 | 78,907 | [Pipeline analysis](source/experiments/AGENTIC_POLICY_LEARNING_PIPELINE_ANALYSIS.md), [idea catalog](source/experiments/AGENTIC_POLICY_LEARNING_IDEA_CATALOG.md) |
| Original root license | 1 | 1,070 | [NUDGE license](source/LICENSE) |

The two original method documents explain the autonomous Atari discovery work
that motivated these components. The pipeline analysis compares the retained
RGB policies and their development limitations; the idea catalog gives stable
proposal IDs and records the first policy-lab implementation and five pilots.
Both are exact files from the same `3f3bb88` snapshot, added on 13 October 2026.
Their dates, recommendations and implementation status remain historical. The
policy lab's original reference to the idea catalog is now available in this
source layout.

Separate [Seaquest and Frostbite tracking variants](../variants/README.md)
preserve later branch-specific module revisions and compact diagnostic records.
They were not merged into this baseline selection or the current runtime.

The two prototypes expose complementary stages; the diagram summarizes their
designs rather than claiming a completed integration:

```mermaid
flowchart LR
    subgraph Substrate[Generic learning substrate]
        O[Public object observations] --> T[Tracks and action-effect belief]
        T --> E[SQLite experience and failure evidence]
        E --> C[Counterexample-guided revision]
    end
    subgraph Lab[Typed-sketch policy lab]
        P[Python policy with typed holes] --> G[Sobol then GP or ExtraTrees grounding]
        G --> R[Complete common-seed episodes]
        R --> V[Evidence packet and structural revision]
        V --> P
    end
```

The substrate records experience, models and teacher labels and provides
tracking, belief, option and regression interfaces without choosing a controller
or policy language. The lab offers real, integer, choice and Boolean holes;
Sobol coverage precedes Gaussian-process search for numeric sketches or an
ExtraTrees uncertainty ensemble for mixed sketches. Its evidence loop retains
the unchanged incumbent on the common panel and distinguishes parameter
grounding from structural revision.

The [five-pilot portfolio](source/experiments/agentic_policy_lab/PORTFOLIO_PILOTS.md)
covers River Raid, Bank Heist, Venture, Beam Rider and Pitfall. Those records are
**exploratory search evidence**: all declared validation panels remained
untouched, and game-specific scores are not comparable across environments.
Fixed step-prefix proxies failed to preserve complete-episode candidate
rankings in all five pilots. The historical design therefore required a cheaper
fidelity to pass a paired transfer audit before using it to prune candidates.

This is a source selection, not a runnable package. Historical commands and
references inside the donor files remain unchanged. NumPy, SciPy, scikit-learn,
pytest, the donor Python environment, external discovery workspaces and their
`policy.py` / `environment.py` sources, and raw `out/` evidence are not bundled here.
The pilot adapters contain original absolute workspace defaults. No other
NUDGE directories, including its logic, PPO or teacher implementations, are part
of this selection. The donor's root MIT notice is preserved in `source/LICENSE`.
