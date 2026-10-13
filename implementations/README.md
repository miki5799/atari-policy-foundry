# Read the methods

Two separate source snapshots show how the agent interacts with an Atari environment. Start with the learner interface, then follow a request through the trusted broker to the evaluator. The files retain their original contents and relative paths.

```mermaid
flowchart LR
    A[Fresh learner capsule] --> B[Public environment interface]
    B --> C[Trusted broker and frame accounting]
    C --> D[JAXAtari CPU runtime]
    A --> E[Final Python policy]
    E --> F[Isolated final evaluation]
    D --> F
```

| | [v4.1.2-20M](jaxatari-v412-20m/README.md) | [Baseline A3.2](baseline-a32/README.md) |
|---|---|---|
| Role | Rich experimental tools and repair workflow | Smaller public interface and neutral policy prompt |
| Learning interface | Steps, history, opaque checkpoints, prediction and repair tools | Steps, history and development evaluations; no checkpoint/restore |
| Learning allowance | 2 hours / 20M charged native frames | 2 hours / 1M charged native frames |
| Development seeds | Reusable pool 0–23 | Exploration plus protected A/B folds |
| Final artifact | `policy.py` or local policy package | Single `policy.py` |
| Action protocol | Repeat 4, sticky probability 0, no startup NOOPs | Repeat 4, sticky probability 0, no startup NOOPs |
| Pinned source | `67180a1` | `5bf7f66` |

These are different experimental contracts, not a matched causal comparison. Both include the deterministic Kangaroo final-seed exception: one trajectory at seed 0, which may overlap development and is not fresh held-out evidence. Actual run records determine the result protocol.

## Scope of this review tree

The snapshots are **for code reading**. They omit verbatim game manuals, the upstream simulator, installed assets, Python environments, shared registries, final-panel ledgers and raw run evidence. They cannot export complete learner capsules or launch valid experiments as provided. Copied configuration and prompts are historical source, not new run instructions. No experiment or evaluation was executed for this curation.

Each arm's `SOURCE_MANIFEST.json` lists the exact source commit, Git blob and SHA-256 of every copied file. Authored reading guides are separate editorial additions. The original prompt languages and historical names are preserved inside the source; the guides describe each selected version directly.

The two older foundries remain separate in retained history: the mirror consolidation at `consolidation/canonical-foundry-2026-09-07@cb88731` and original Seaquest-framework snapshot at `source/seaquest-framework/main@0d95aaf`. Their runtime and policy histories have not been merged into either snapshot here. Imported scores continue to describe their original artifacts and observation contracts.

JAXAtari is an external dependency from [k4ntz/JAXAtari](https://github.com/k4ntz/JAXAtari). Manual provenance is retained without manual bodies. No repository-wide license is asserted by this review package.
