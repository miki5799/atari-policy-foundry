# Manuscripts and research drafts

| Document | Date | Role | Reading format |
|---|---|---|---|
| [Method manuscript](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/MANUSCRIPT.docx) | 22 September 2026 | Proposed design, unfinished protocol | DOCX download |
| [Research synthesis](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/REPORT.md) | 7 September 2026 | Historical policy-discovery evidence | Markdown on GitHub |
| [Counterexample case studies](https://github.com/miki5799/atari-policy-foundry/blob/523a1016dcf3d2c14b3f406e4f2e2c7af36c9069/research/jaxatari/analysis/counterexamples-20260921/paper/REPORT.md) | 21 September 2026 | Three retrospective cases from two runs | Markdown on GitHub |

The NUDGE documents are no longer in the current tree; the links point to
their unchanged copies at published main `34a272c6`. Download
the DOCX to read or edit it; GitHub provides the Markdown reading views directly.

The retained [editable method manuscript](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/MANUSCRIPT.docx)
comes from `NUDGE@66e77f2` on 22 September 2026. Sections 3 and 4 describe a
proposed design; the remaining sections are placeholders and the experimental
protocol is unfinished. Its sticky-action proposal (0.25) differs from the
reviewed JAXAtari runs (0). It is not the evaluated specification of the current
Foundry scaffold.

The accompanying [7 September research report](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/REPORT.md)
and [57-endpoint registry](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/source/docs/research/mechanics-first-programmatic-agents/data/results.json)
consolidate heterogeneous historical policy evidence. Their original evidence
links are retained verbatim and may depend on source checkouts or local
archives. See the [archive note](https://github.com/miki5799/atari-policy-foundry/blob/34a272c68397762bc9ced23b261cd91a386f2c61/archive/nudge-foundry/research/README.md).

Foundry's [21 September counterexample case-study manuscript](https://github.com/miki5799/atari-policy-foundry/blob/523a1016dcf3d2c14b3f406e4f2e2c7af36c9069/research/jaxatari/analysis/counterexamples-20260921/paper/REPORT.md)
is retained in its own history at
`history/2026-10-08/jaxatari-scaffold-v4.1.4` (source tip `523a101`). It analyses
three selected cases from two archived JAXAtari learning runs. Its observations
separate prediction validity, local repair and episode performance; they do not
establish controlled effectiveness of the method. The linked commit fixes the
exact historical version.

For a clone containing the history branches:

```sh
git show origin/history/2026-10-08/jaxatari-scaffold-v4.1.4:research/jaxatari/analysis/counterexamples-20260921/paper/REPORT.md
```

These drafts preserve their original scope. This documentation import ran no
learners or evaluations and creates no new scientific claims. See the [project overview](../README.md) for the research
scope and the [archive](../archive/README.md) for source provenance.
