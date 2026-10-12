# Report Figures

This directory contains the figures accompanying [`REPORT.md`](../REPORT.md).

The four publication-style figures in `generated/` are built from the canonical
result registry by [`build_figures.py`](build_figures.py). The script selects the
headless Matplotlib `Agg` backend itself and writes both PNG and SVG versions:

```sh
.venv/bin/python docs/research/mechanics-first-programmatic-agents/figures/build_figures.py
```

| Figure | PNG | SVG |
| --- | --- | --- |
| Counterexample-guided method loop | [`generated/method-loop.png`](generated/method-loop.png) | [`generated/method-loop.svg`](generated/method-loop.svg) |
| Human-normalized endpoint results | [`generated/human-normalized-score.png`](generated/human-normalized-score.png) | [`generated/human-normalized-score.svg`](generated/human-normalized-score.svg) |
| Search-to-held-out retention | [`generated/search-heldout-retention.png`](generated/search-heldout-retention.png) | [`generated/search-heldout-retention.svg`](generated/search-heldout-retention.svg) |
| Measured mechanics-repair effects | [`generated/mechanics-repair-effects.png`](generated/mechanics-repair-effects.png) | [`generated/mechanics-repair-effects.svg`](generated/mechanics-repair-effects.svg) |

The data source is [`../data/results.json`](../data/results.json). Edit the registry
rather than hard-coding new results into the plotting functions.

## Interactive design figures

The standalone HTML files in this directory can be opened directly in a modern
browser. The editable visualization fragments live in `src/`; they are kept
separately so the figures can be revised and re-rendered without editing the
generated standalone documents.

| Figure | Standalone | Editable source |
| --- | --- | --- |
| Mechanics-first learning loop | [`mechanics-first-loop.html`](mechanics-first-loop.html) | [`src/mechanics-first-loop.fragment.html`](src/mechanics-first-loop.fragment.html) |
| Scaffold information architecture | [`scaffold-information-architecture.html`](scaffold-information-architecture.html) | [`src/scaffold-information-architecture.fragment.html`](src/scaffold-information-architecture.fragment.html) |
| Counterexample repair map | [`counterexample-repair-map.html`](counterexample-repair-map.html) | [`src/counterexample-repair-map.fragment.html`](src/counterexample-repair-map.fragment.html) |
