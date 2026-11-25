# Interactive access and scalar feedback studies

**Status (24 November 2026).** Block one of S1 and S2 is finished. The installation
its package used was removed, so this plan and scheduler no longer run; further
blocks use a newer package and need a new plan.

S1 compares interactive sessions plus whole-policy testing (`free`) with
whole-policy testing alone (`policy-tests`). Both arms receive trajectory
feedback. S2 follows S1 and compares trajectory with scalar feedback within
`policy-tests`, with its own contemporaneous controls. Each study has four
blocks with one independent learner per game (Seaquest and Ms. Pac-Man) and
arm in each block. [The queue](plan.json) fixes the within-block order,
shuffled independently from the same recorded seed used to generate the plan
(`interactive-access-20261116` with Python's `random.Random`).

All arms use synchronous tests, learner-chosen test length, fixed Train and
protected Validation pools, Codex `gpt-6.1-sol` with `xhigh`, 7,200 seconds,
1 million native learning frames, sticky probability zero and 1–30 startup
NOOPs. The first run of each arm qualifies the condition. Every learner starts
with a fresh capsule. The pinned runtime package applies to all learners and
evaluations. Use one serial worker.

Each valid frozen policy gets 20 independently allocated fresh evaluation
starts and a cap of 108,000 policy frames per episode. Resolve learning
outcomes in each block before its evaluations (blocks one of S1 and S2). From
18 November 2026 each frozen policy is evaluated right after its learner, in the
background on a GitHub-hosted `ubuntu-24.04` runner with the remote-capable
package `mod-transfer-remote-20261117`; evaluation results never enter a
learner, and the runner platform is not treated as a condition. Report the per-policy primary
mean, per-episode returns, cap counts and between-learner spread per arm and
game. Report budget, test and session use from the run records. The learner
is the unit of replication. The primary test per study is a two-sided exact
blocked permutation of the arm labels within each game and block, with the
sum of within-game rank differences as statistic. Report directions for both
games and interpret a pooled result as evidence for a common direction only
if both directions agree. Report available-case results as sensitivity.

A learner that finishes under the contract without an evaluable policy and a
policy lacking a complete evaluation mean rank below scored policies in the
same game. Replace only failures attributable to quota or clearly before the
learner starts, in the same block and with a fresh run ID. Preserve their
claims and evidence. An unclassified failure after learner startup pauses the
queue for review before the block is evaluated. Scientific outcomes never
trigger a replacement. All classifications precede evaluation of the block.

The first launch and two retry times are in the plan. A failed learner attempt
pauses new learners until the next listed time. After the last retry time, the
queue stops on its next failure and retains its remaining work. A successful
queue continues serially. The worker uses the existing run registry and
records its attempts and pause in
`.runs/_studies/interactive-access-20261116/progress.json`. It compresses only
closed study evidence when disk space is low, using the framework archive
implementation and retaining the compressed evidence locally.
