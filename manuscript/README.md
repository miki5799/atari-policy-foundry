# Manuscript: When Language Models Build Agents

The paper is built from the evidence upward. The abstract and introduction come
last, so that the narrative follows the evidence and not the other way round.

| File | Holds |
|---|---|
| [SKELETON.md](SKELETON.md) | The argument: the contribution in two sentences, operational terms, and each result as Question → Observation → Evidence → Takeaway → Limitation. |
| [EVIDENCE.md](EVIDENCE.md) | One entry per claim, with run IDs, policy hashes, lines, numbers, sample sizes, type, status and limitations. |
| [figures/FIGURES.md](figures/FIGURES.md) | Figures 1–8 with captions, and `make_figures.py`, which draws them from the run store and the committed records. |
| [REPORT.md](REPORT.md) | The state of the draft: what was done, which records went in, the figures, how the page is checked, and the open work. |
| [index.html](index.html) | The files above as a static project page: contribution, argument map, figure strip and report first, then the article with each figure where the text first cites it, and the ledger and figure notes as appendices. `build_page.py` generates it; do not edit it by hand. It loads only `static/` and `figures/`, so it opens from disk or any static host. |
| [static/](static) | The page's styles and script. `bulma.min.css` is Bulma 0.9.1 (MIT); `template.css` is adapted from the [Academic Project Page Template](https://github.com/eliahuhorwitz/Academic-project-page-template), after Nerfies, and stays under its CC BY-SA 4.0 license. |

## Order of work

1. Empirical findings: what exactly we observed (EVIDENCE.md).
2. Interpretation: what each observation establishes and what it does not.
3. Contribution: what the findings teach together (SKELETON.md, top).
4. Methodology: how the evidence was obtained. The six-condition study belongs
   here; it does not organise the results.
5. Positioning and introduction.
6. Abstract, figures and language.

## Writing rules

- One claim per paragraph.
- Every empirical claim names its evidence: a claim ID in SKELETON.md, a run ID
  and record in EVIDENCE.md.
- Label each claim an observation, an intervention result or an interpretation.
- Use the terms defined in SKELETON.md in their defined sense only. Do not use
  "intelligence". Use "emergence" only in the defined sense.
- Prefer the concrete mechanism (a predicate, a constant, an estimator, the lines
  that hold it) to an abstract description of it.
- Delete any paragraph that does not advance the argument.
- A claim moves from EVIDENCE.md into the manuscript only once its status is
  *established*, or *preliminary* or *pilot* with the limitation stated next to
  it.
