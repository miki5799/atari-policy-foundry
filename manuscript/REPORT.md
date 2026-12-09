# Report: state of the draft

What the manuscript holds so far, which records went into it, and what is open.

## What was done

- **Skeleton.** The argument from the evidence upward: the contribution, a
  verdict on each pillar, operational terms and results R0–R5, each as
  Question → Observation → Evidence → Takeaway → Limitation.
- **Evidence ledger.** One entry per claim, C1–C11, with run IDs, policy hashes,
  code lines, numbers, type, status and limitations.
- **Corrections to v0.2 of the plan (#85),** checked against candidate files,
  transcripts and the JAXtari source:
  - the training-score jumps quoted for Donkey Kong's `rivet()` state machine
    and Frostbite's `airmaxv` estimator compared tests of different lengths;
    the Frostbite door fix (160 → 5,560) is like for like (C3);
  - Enduro B's estimator identifies the halved steering under snow, yet lowers
    the score (C6);
  - Phoenix L0's held-out evaluation is incomplete; the earlier mean averaged
    the prefixes of timed-out episodes in (C10);
  - "experience transforms mechanisms" is restated: experience changes how a
    program is built (C2–C5).
- **Figures and page.** Eight figures drawn from the run store and the committed
  records, and this page, generated from the Markdown.

## New records in the draft

- **Phoenix L0, 4 → 20 starts** (P1, commit `b8867200`). Under `fast_player`,
  tracking the player's step raises the score; interaction +20,273.5, positive
  on 19 of 20 paired starts (C10, Figure 6).
- **The laser-phase ablation** (commit `5b934106`), now C11. With the measured
  offset fixed, Montezuma's Revenge D falls from 188,700 to 139,985 on its 20
  held-out starts, losing five at the first laser gate (Figure 5).
- **Replications** (commit `e418a996`). Independent learners on the same
  recipe: Montezuma's Revenge D and B (three each), Frostbite D (three), Donkey
  Kong D (two), Asterix and Phoenix L0 (four each, two evaluated).
  - All six Montezuma's Revenge learners read the laser phase from the skull,
    the three B learners from tests alone (C2).
  - Only the first learners cycle: Montezuma's Revenge D's replicates score
    64,460 and 44,450, Donkey Kong D's dies at about 208k frames; Frostbite D
    spans 241,573–455,214 (C8). Contribution 1, R5 and the non-claims are
    qualified accordingly; "one learner per cell" is replaced.
  - The record's explanations (search per frame, a taxonomy of games) are not
    taken over: each rests on two or three learners.
- **Matched-protocol baselines** (commit `b8867200`). One published baseline,
  ESBM, matched at a 20k-frame cap: context for C8, not a ranking. The record's
  sticky-action cells enter C9 (Figure 8).

## Figures

- **New:** Figure 5, the laser clock: a dial over the 128-frame laser period,
  the sweep of start-up delays and the 20 held-out starts, paired.
- **Extended:** Figure 6 now holds Phoenix L0 at 20 paired starts beside
  Enduro B, with the lines where each estimate enters. Figure 8 adds the
  steady scoring rate (return against frames played) and sticky actions for
  eight policies.
- **All eight** are numbered in the order the skeleton cites them and drawn by
  `figures/make_figures.py` from the committed `data.json`.

## How the page is built and checked

The page is static: one HTML file, its stylesheets and the figure images. It
opens from disk or from any static host and loads nothing from the network.

```sh
.venv/bin/python manuscript/figures/make_figures.py   # data.json -> figures
.venv/bin/python manuscript/build_page.py              # Markdown -> index.html
```

Before this version was committed, a static script outside the repository
checked the generated file: every in-page link and every image, stylesheet and
script path resolves, ids are unique, Figures 1–8 appear in citation order and
no claim or result reference is left unlinked. The page has not been checked in
a browser.

## Open

The open work of the evidence ledger, as it stands:
