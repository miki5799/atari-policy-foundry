# Redesign live qualification — 14 November 2026

The authorized technical pilot completes learning, submission, freeze and a
separate fresh-seed evaluation on the designated local installation. This is
operational evidence for Seaquest/free/Codex, not a research comparison.

## Source and evidence

- Learning: `.runs/seaquest/seaquest-redesign-pilot-20261114-01`.
- Evaluation: `.runs/seaquest/seaquest-redesign-eval-20261114-01`.
- Both use package `redesign-pilot-20261113`, commit
  `ebaa7ff59b91e2b783d9b6aced3c75ecc51b71dd`.
- Learner: pinned Codex CLI 0.160.0, gpt-6.1-sol, xhigh; fresh sanitized
  capsule and private context, no coordinator messages injected.
- Inputs: `docs/framework/beispiele/portierung-pilot.json` and
  `portierung-pilot-evaluation.json` (since removed); 600 seconds, 50,000 learning frames,
  two Train starts, fixed 12,000-frame tests, two separate fresh evaluation starts.
- Frozen policy SHA-256:
  `4505e4a84e1e896be825db201d8f46207dcf57a791b7b17f314e2ca37eea188b`.

## Observed result

The learner interacts with real Seaquest, completes asynchronous sandboxed
policy tests, reads histories and explicitly submits. Learning takes about
354.5 seconds. All 3,151 ledger reservations settle: charged, completed,
observed and independently summed public-history native frames equal 49,753.
The 12 original capsule assets match their manifest and expected composition.
The frozen policy manifest verifies. The owned-process termination receipt
reports stopped and verified; SIGKILL exit -9 follows accepted submission and
is the adapter's intentional shutdown, not a failed learner run. Terminal
metadata and credential cleanup complete without errors. Maintenance remains
pending; compression and upload are not exercised.

Evaluation reserves fresh seeds 100002530 and 100002531 after freeze. Both
finish naturally with valid returns 4,540 and 28,210; the complete held-out
panel has primary mean 16,375. No learner or evaluation process remains pending
in the launched command sessions.

## Finding and fix

The original private broker events omit operation/method labels, so a direct
per-request permission audit cannot be reconstructed from that event stream.
Commit `a8c7345024777003d12a55000dcca7d0b83e11b6` adds bounded labels to the
existing effect-start event without recording request bodies or policy sources.
A targeted synthetic check passes for an accepted status request, a rejected
checkpoint request and an invalid unbounded label. The existing 22 tests pass;
a subsequent combined run passes those 22 but exposes a new test-fixture path
issue, which is corrected and the new test then passes. The complete 23-test
suite is not rerun after that fixture-only correction.

The corrected package `redesign-pilot-20261114-audit` exists but has no live
run. At the user's usage limit, the planned second learner is not started.
The first pilot must not be described as live evidence for the new audit labels.
CLI stderr also contains an auxiliary-model metadata fallback warning and one
sandbox denial; neither prevents the observed successful lifecycle. Their
underlying causes are not established here.

## Readiness checks and remaining adoption work

All 15 tracked run/evaluation examples validate. Capsules for all five offers
and external search export with the expected assets and reviewed instructions.
Package `preset-core-20261114` preserves main at
`e2704cc760b53efb725f3542b71c8a0136a56a29`; its launcher successfully inspects
main's original Seaquest recipe. The pre-fix local main/redesign merge preview
is conflict-free. No branch is merged or pushed.

Remaining: decide whether the private-metadata-only fix needs a fresh live
check before adoption; then preview/merge the chosen commit, inspect through
the default main route, and publish only with explicit authorization. OpenCode,
protected Validation, checkpoint offers, external search and maintenance are
not live-qualified by this pilot. The older PR checklist's requirement for
compression during run completion is obsolete: maintenance is separate.
