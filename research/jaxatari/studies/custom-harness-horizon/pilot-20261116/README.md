# Seaquest horizon-choice pilot, 16 November 2026

Can a learner use selectable policy-test horizons to make more informative use
of a small frame budget? This feasibility block uses one fresh custom learner
per arm. Inspect requested and realized test lengths, tests completed, revisions,
frame and token use, and whether each learner submits an evaluable policy.

Run chosen first, then fixed at 4,000 policy frames. The fixed value preserves
the qualified trajectory-feedback recipe. The learning inputs differ only in
`tests.frames`; both use synchronous trajectory feedback, a 4,000-frame
objective and gpt-6.1-sol low through the qualified account route. Each learner
has 300 seconds, 16,000 native frames, and 20 requests. Use the pinned
`custom-harness-qualification-20261115-r1` package and scientific interpreter.

After both learners close, score each accepted frozen policy on one fresh
held-out start, up to 4,000 action frames plus startup, with a five-minute
evaluation deadline. Preserve no-policy outcomes. Stop on infrastructure,
transport or accounting failure. The entire block permits at most 40 model
attempts, 32,000 learning frames, two evaluations, and zero retries. S1 and S2
remain paused. The two observed policies and their scores are feasibility
evidence; this block cannot estimate the distribution across learners.
