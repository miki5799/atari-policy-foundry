# Single-process batching: policy boundary and measurable cost

28 October 2026. Follow-up to [the source review](REPORT.md). This narrows the
question to one JAX/evaluator process, serial policy calls and batched environment
transitions. No pool of concurrent evaluator processes or policy requests is
needed for this analysis. The existing sandboxed policy boundary can remain.
No new simulator steps or policy calls were executed.

## The boundary does not prevent batching

One evaluation round can collect one action for each of 20 independent episode
states, advance all states in one compiled batched transition, then decode the
20 observations. Python still calls the policy 20 times; the environment does
not have to be called 20 times. The policy need not itself support vectorization.
JAX's `vmap` transforms operations across the batch axis inside the evaluator
process; it does not require an OS process per environment.
[JAX vectorization documentation](https://docs.jax.dev/en/latest/automatic-vectorization.html).

With serial policy requests, the approximate cost for one round is:

```text
20 scalar decisions:  sum(P_i + D_i + E_i)
one batch of 20:      sum(P_i + D_i) + E_20 + coordination
```

Here P is the complete policy request (validation, JSON, IPC, Python policy and
response), D is host decoding/bookkeeping, E is a synchronized four-frame
transition including the approved JAX projection, and E_20 is that transition
for 20 states together. Total useful simulated work is up to80 native frames,
four per environment, in either case. The saving is approximately
`sum(E_i) - E_20 - added coordination`, with serial policy costs retained.

Thus the boundary is primarily an unchanged cost that limits total speedup.
It does not inherently add a new charge per environment compared with scalar
evaluation. A batched round waits for all its serial action calls, so individual
lane latency increases even if aggregate throughput improves. Object conversion,
action-vector construction, payload sizes and idle/finished lanes still matter.

The earlier review's policy-process architecture is not required to answer the
timing question. Scalar collection can run one episode and its sandboxed worker
at a time. Saved states/actions can then be replayed in one JAX process to
measure batching. There is no need to introduce 20 concurrent policy workers.
If “one process” instead means removing even the existing sandbox subprocess,
that removes IPC and changes the baseline; it should be a separate comparison.

## What the retained measurements already tell us

The October 6 original evaluator has two reversed-order blocks of 600 warmed
decisions per game. Recomputing sample-weighted **means from the same timed
windows** gives:

| Game | Policy request P | Full Runtime.step R | R share of P+R | Model:20 policy requests | Model:20 scalar runtime steps |
|---|---:|---:|---:|---:|---:|
| Kangaroo |103.3 µs|217.4 µs|67.8%|2.07 ms|4.35 ms|
| Frostbite |164.3 µs|248.6 µs|60.2%|3.29 ms|4.97 ms|
| Seaquest |88.2 µs|191.0 µs|68.4%|1.76 ms|3.82 ms|

R includes action boxing, the JAX transition/projection, synchronization, Python
object decoding and bookkeeping. It is **not pure simulator execution**. These
are early seed0 prefixes and historical policies, with startup/JIT and trace
hashing excluded from the measured sections. Hashing between decisions still
affected pacing. Twenty-decision columns are arithmetic scaling, not observed
20-lane batches. Two blocks do not establish a stable long-run distribution.

For Frostbite, the resulting historical per-round model is8.26 ms. If the **whole
runtime path R** became 2× faster, this would be5.77 ms, or1.43× total throughput;
at 4× it would be4.53 ms, or1.82×. The analogous 2×/4× total gains are1.51×/2.03×
for Kangaroo and1.52×/2.05× for Seaquest. These are conditional cost models.
Accelerating only the pure transition would save less because decoding and
bookkeeping remain. No 2×,4× or 20× batch gain has been newly measured.

The October 5 diagnostic separately timed the direct compiled four-frame
transition, including action boxing and the necessary host synchronization:

| Game | Median | Mean |
|---|---:|---:|
| Kangaroo |272.4 µs|288.3 µs|
| Frostbite |321.4 µs|337.8 µs|
| Seaquest |198.9 µs|227.2 µs|

This used repeated calls from one fixed nonterminal state, under different
concurrent load. Those numbers must not be subtracted from the October 6 table:
some exceed the later entire runtime cost because the fixtures and host state
differ. The original `advance_dispatch` timer also stopped before the required
host synchronization, so it is not a valid pure-execution cost by itself.

The same October 5 diagnostic made 1,000 serial policy requests on a repeated
public observation, after startup:

| Game | Frozen policy, mean/request | NOOP policy, mean/request |
|---|---:|---:|
| Kangaroo |167.1 µs|160.4 µs|
| Frostbite |355.9 µs|188.8 µs|
| Seaquest |170.2 µs|97.3 µs|

The NOOP arm approximates the minimum boundary cost for that message, rather
than pure transport in isolation. The difference includes policy work and
scheduling/pacing effects. In particular P should not be described as entirely
avoidable IPC: some policies spend appreciable time computing actions.

[Recomputed values and source hashes](SINGLE_PROCESS_COSTS_20261028.json) retain
the block means and every scenario. [summarize_costs.py](summarize_costs.py) reads
immutable Git objects and performs arithmetic only; it imports neither JAX nor
policy code. The source records remain under `analysis/v412-20m-evaluator-20261005`.

## A small measurement can fill the remaining gap

The missing quantity is E_20 for the actual transition kernel and representative
states, measured beside E_1 under the same conditions. A bounded diagnostic can
answer it without implementing a production batch scheduler:

1. In one evaluator process, collect short scalar trajectories for the selected
   frozen policy, one seed/worker at a time. Record actions, public observations,
   states and actual native frame counts in a bounded trusted diagnostic buffer.
   Time P, action construction, synchronized transition, decoding and bookkeeping
   separately. Startup/compilation is a separate cost.
2. Replay those same initial states and action streams through scalar transitions
   and `jit(vmap(advance))` at width 20. Retain the host boundary after **each
   four-frame decision**. A whole precomputed-action `lax.scan` would amortize
   barriers that the real Python-policy loop still needs, answering a different
   performance question. Warm both shapes, then reverse measurement order in
   short blocks; keep total trajectories and decisions identical.
3. Time actual completion through `np.asarray(packed)` or equivalent blocking,
   not just asynchronous dispatch. Verify the public outputs, rewards, native
   frames and final states. A measured batch 20 time divided by 20 is the effective
   per-environment transition cost. Report both timings and their ratio.
4. Measure decoding of the same 20 output rows and serial policy replay on the
   saved public stream. This yields separate policy, environment and host costs
   without 20 concurrent policy processes. Replay must reset/freshen the policy
   between episode streams; do not interleave 20 episodes through shared policy
   memory. Use a NOOP arm only if transport-versus-policy attribution is needed.

Explicitly mask finished lanes and preserve the repeat-four terminal rule; do
not silently autoreset or count discarded padded steps as useful frames.
Replay executes real transitions and therefore needs a declared diagnostic
frame cap, frozen inputs and reservation before execution, even though it is
not a new policy-score evaluation. This follow-up has not executed that probe.
[JAX benchmarking guidance](https://docs.jax.dev/en/latest/benchmarking.html)
requires separating compilation and synchronizing completed work.

## The earlier CPU/GPU comparisons

The retained September 7 Seaquest Metal report is retrievable at:

```sh
git show a9a1d67d:research/jaxatari/metal_2026-09-07/RESULT.md
```

Its same-version JAX 0.4.34 CPU/Metal initialization arms recorded:

| Operation, four environments | CPU | Metal GPU |
|---|---:|---:|
| First synchronized vectorized reset |236.78 ms|355.99 ms|
| Repeated synchronized vectorized reset |0.222 ms|3.619 ms|

These are one-shot reset measurements, not steady-state transition scaling.
The first Seaquest transition failed on Metal with
`Unable to serialize MPS module` under both JAX 0.4.34 and0.4.38. CPU controls
completed the transition smoke. This report cannot give us GPU four-frame or
20-lane gameplay speedups. Its older package versions also differ from the
research runtime's JAX 0.11.1.

There were additional untracked Pong/Metal throughput experiments. The retained
cleanup record (`6042d727:research/jaxatari/cleanup_2026-09-07/record.json`)
explicitly lists their Metal outputs among 348 locally deleted artifacts, without
a new archival copy. No recoverable later numeric batch-scaling report was
located in the inspected local checkout/source trees. Their existence should
not be converted into invented performance estimates. No Metal environment was
reactivated here.

The useful next experiment is therefore the small CPU E_1/E_20 comparison above,
with serial Python policy costs measured separately. It isolates the question
the user asked and leaves multiprocessing for later.
